import { createClient, type RedisClientOptions } from "redis";
import {
  DEFAULT_COMMAND_TIMEOUT_MS,
  DEFAULT_CONNECT_TIMEOUT_MS,
  DEFAULT_MAX_FIELD_LENGTH,
  DEFAULT_MAX_ITEMS
} from "../constants.js";
import type { JsonValue, RedisCommandSummary, RedisKeySummary, RedisScanResult } from "../types.js";

type RedisClient = ReturnType<typeof createClient>;

const UNSUPPORTED_COMMANDS = new Set([
  "AUTH",
  "HELLO",
  "MONITOR",
  "PSUBSCRIBE",
  "PUNSUBSCRIBE",
  "QUIT",
  "RESET",
  "SELECT",
  "SSUBSCRIBE",
  "SUBSCRIBE",
  "SUNSUBSCRIBE",
  "UNSUBSCRIBE",
  "BLMOVE",
  "BLMPOP",
  "BLPOP",
  "BRPOP",
  "BRPOPLPUSH",
  "BZPOPMAX",
  "BZPOPMIN",
  "XREAD",
  "XREADGROUP"
]);

function parseBoolean(value: string | undefined): boolean | undefined {
  if (!value) {
    return undefined;
  }

  return ["1", "true", "yes", "on"].includes(value.toLowerCase());
}

function buildClientOptions(): RedisClientOptions {
  if (process.env.REDIS_URL) {
    return {
      url: process.env.REDIS_URL,
      socket: {
        connectTimeout: DEFAULT_CONNECT_TIMEOUT_MS
      }
    };
  }

  if (!process.env.REDIS_HOST) {
    throw new Error("Missing Redis configuration. Set REDIS_URL or REDIS_HOST.");
  }

  return {
    socket: {
      host: process.env.REDIS_HOST,
      port: Number(process.env.REDIS_PORT ?? 6379),
      tls: parseBoolean(process.env.REDIS_TLS),
      connectTimeout: DEFAULT_CONNECT_TIMEOUT_MS
    },
    username: process.env.REDIS_USERNAME,
    password: process.env.REDIS_PASSWORD,
    database: Number(process.env.REDIS_DB ?? 0)
  };
}

function createRedisClient(): RedisClient {
  const client = createClient(buildClientOptions());

  client.on("error", (error) => {
    console.error(`[redis-mcp-server] ${error instanceof Error ? error.message : String(error)}`);
  });

  return client;
}

export const redisClient = createRedisClient();

export async function ensureRedisConnected(client: RedisClient = redisClient): Promise<RedisClient> {
  if (!client.isOpen) {
    await client.connect();
  }

  return client;
}

async function closeClient(client: RedisClient): Promise<void> {
  if (!client.isOpen) {
    return;
  }

  try {
    await client.quit();
  } catch {
    client.disconnect();
  }
}

function truncateString(value: string, maxFieldLength: number): string {
  return value.length > maxFieldLength
    ? `${value.slice(0, maxFieldLength)}... [truncated ${value.length - maxFieldLength} chars]`
    : value;
}

function normalizeValue(
  value: unknown,
  options: { maxItems?: number; maxFieldLength?: number } = {}
): { value: JsonValue; truncated: boolean } {
  const maxItems = options.maxItems ?? DEFAULT_MAX_ITEMS;
  const maxFieldLength = options.maxFieldLength ?? DEFAULT_MAX_FIELD_LENGTH;

  if (value === null || value === undefined) {
    return { value: null, truncated: false };
  }

  if (typeof value === "string") {
    const truncatedValue = truncateString(value, maxFieldLength);
    return { value: truncatedValue, truncated: truncatedValue !== value };
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return { value, truncated: false };
  }

  if (typeof value === "bigint") {
    return { value: value.toString(), truncated: false };
  }

  if (Buffer.isBuffer(value)) {
    return { value: `<Buffer ${value.toString("base64")}>`, truncated: false };
  }

  if (Array.isArray(value)) {
    let truncated = value.length > maxItems;
    const normalizedItems = value.slice(0, maxItems).map((item) => {
      const normalized = normalizeValue(item, { maxItems, maxFieldLength });
      truncated ||= normalized.truncated;
      return normalized.value;
    });

    if (value.length > maxItems) {
      normalizedItems.push(`... [truncated ${value.length - maxItems} items]`);
    }

    return { value: normalizedItems, truncated };
  }

  if (value instanceof Map) {
    return normalizeValue(Object.fromEntries(value.entries()), { maxItems, maxFieldLength });
  }

  if (typeof value === "object") {
    const entries = Object.entries(value as Record<string, unknown>);
    let truncated = entries.length > maxItems;
    const limitedEntries = entries.slice(0, maxItems).map(([key, nestedValue]) => {
      const normalized = normalizeValue(nestedValue, { maxItems, maxFieldLength });
      truncated ||= normalized.truncated;
      return [key, normalized.value] as const;
    });

    const objectValue = Object.fromEntries(limitedEntries) as Record<string, JsonValue>;

    if (entries.length > maxItems) {
      objectValue.__truncated__ = `${entries.length - maxItems} keys omitted`;
    }

    return { value: objectValue, truncated };
  }

  return { value: String(value), truncated: false };
}

function normalizeFlatPairs(values: string[], maxItems: number): { value: JsonValue; truncated: boolean } {
  const objectValue: Record<string, JsonValue> = {};
  const pairLimit = Math.min(values.length / 2, maxItems);
  let truncated = values.length / 2 > maxItems;

  for (let index = 0; index < pairLimit * 2; index += 2) {
    const normalized = normalizeValue(values[index + 1]);
    truncated ||= normalized.truncated;
    objectValue[values[index] ?? `field_${index}`] = normalized.value;
  }

  if (values.length / 2 > maxItems) {
    objectValue.__truncated__ = `${values.length / 2 - maxItems} fields omitted`;
  }

  return { value: objectValue, truncated };
}

function normalizeZRangeWithScores(values: string[], maxItems: number): { value: JsonValue; truncated: boolean } {
  const items: JsonValue[] = [];
  const pairCount = Math.floor(values.length / 2);
  let truncated = pairCount > maxItems;

  for (let index = 0; index < Math.min(pairCount, maxItems); index += 1) {
    items.push({
      member: values[index * 2] ?? "",
      score: Number(values[index * 2 + 1] ?? "0")
    });
  }

  if (pairCount > maxItems) {
    items.push(`... [truncated ${pairCount - maxItems} items]`);
  }

  return { value: items, truncated };
}

function parseScanReply(reply: unknown): { cursor: string; values: string[] } {
  if (!Array.isArray(reply) || reply.length < 2 || !Array.isArray(reply[1])) {
    throw new Error(`Unexpected Redis SCAN reply: ${JSON.stringify(reply)}`);
  }

  return {
    cursor: String(reply[0]),
    values: reply[1].map((item) => String(item))
  };
}

function coerceInfoValue(value: string): JsonValue {
  if (/^-?\d+$/.test(value)) {
    return Number(value);
  }

  if (/^-?\d+\.\d+$/.test(value)) {
    return Number(value);
  }

  if (value.includes(",") && value.includes("=")) {
    const nested: Record<string, JsonValue> = {};
    for (const item of value.split(",")) {
      const [key, nestedValue] = item.split("=", 2);
      if (!key) {
        continue;
      }

      nested[key] = nestedValue === undefined ? "" : coerceInfoValue(nestedValue);
    }
    return nested;
  }

  return truncateString(value, DEFAULT_MAX_FIELD_LENGTH);
}

function parseInfo(rawInfo: string): Record<string, JsonValue> {
  const sections: Record<string, JsonValue> = {};
  let currentSection = "default";
  let currentValues: Record<string, JsonValue> = {};

  const flushSection = () => {
    if (Object.keys(currentValues).length > 0) {
      sections[currentSection] = currentValues;
    }
  };

  for (const line of rawInfo.split(/\r?\n/)) {
    if (!line) {
      continue;
    }

    if (line.startsWith("#")) {
      flushSection();
      currentSection = line.replace(/^#\s*/, "").trim() || currentSection;
      currentValues = {};
      continue;
    }

    const separatorIndex = line.indexOf(":");
    if (separatorIndex === -1) {
      continue;
    }

    const key = line.slice(0, separatorIndex);
    const value = line.slice(separatorIndex + 1);
    currentValues[key] = coerceInfoValue(value);
  }

  flushSection();
  return sections;
}

async function sendSharedCommand(command: string[]): Promise<unknown> {
  const client = await ensureRedisConnected();
  return client.sendCommand(command);
}

async function withIsolatedClient<T>(timeoutMs: number, executor: (client: RedisClient) => Promise<T>): Promise<T> {
  const client = createRedisClient();
  let timedOut = false;
  let timeoutHandle: NodeJS.Timeout | undefined;

  try {
    await ensureRedisConnected(client);

    const timeoutPromise = new Promise<T>((_, reject) => {
      timeoutHandle = setTimeout(() => {
        timedOut = true;
        if (client.isOpen) {
          client.disconnect();
        }
        reject(new Error(`Redis command timed out after ${timeoutMs} ms.`));
      }, timeoutMs);
    });

    return await Promise.race([executor(client), timeoutPromise]);
  } finally {
    if (timeoutHandle) {
      clearTimeout(timeoutHandle);
    }

    if (!timedOut) {
      await closeClient(client);
    }
  }
}

async function scanCollection(
  key: string,
  command: "HSCAN" | "SSCAN" | "ZSCAN",
  maxItems: number
): Promise<{ values: string[]; truncated: boolean }> {
  let cursor = "0";
  const values: string[] = [];
  let iterations = 0;

  do {
    const reply = await sendSharedCommand([command, key, cursor, "COUNT", String(Math.min(maxItems, DEFAULT_MAX_ITEMS))]);
    const parsed = parseScanReply(reply);
    cursor = parsed.cursor;
    values.push(...parsed.values);
    iterations += 1;

    if (values.length >= maxItems * 2 || iterations >= 20) {
      return {
        values: values.slice(0, maxItems * 2),
        truncated: true
      };
    }
  } while (cursor !== "0");

  return {
    values,
    truncated: false
  };
}

export async function pingRedis(message?: string): Promise<string> {
  const response = await sendSharedCommand(message ? ["PING", message] : ["PING"]);
  return String(response);
}

export async function getRedisInfo(section?: string): Promise<{ raw: string; parsed: Record<string, JsonValue> }> {
  const reply = await sendSharedCommand(section ? ["INFO", section] : ["INFO"]);
  const raw = String(reply);
  return {
    raw: truncateString(raw, DEFAULT_MAX_FIELD_LENGTH * 2),
    parsed: parseInfo(raw)
  };
}

export async function scanKeys(params: {
  cursor: string;
  match?: string;
  count: number;
  type?: string;
}): Promise<RedisScanResult> {
  const command = ["SCAN", params.cursor];

  if (params.match) {
    command.push("MATCH", params.match);
  }

  command.push("COUNT", String(params.count));

  if (params.type) {
    command.push("TYPE", params.type);
  }

  const reply = await sendSharedCommand(command);
  const parsed = parseScanReply(reply);

  return {
    cursor: parsed.cursor,
    keys: parsed.values,
    count: parsed.values.length
  };
}

export async function readKey(key: string, maxItems = DEFAULT_MAX_ITEMS): Promise<RedisKeySummary> {
  const type = String(await sendSharedCommand(["TYPE", key]));

  if (type === "none") {
    return {
      key,
      exists: false,
      type: null,
      ttlSeconds: null,
      size: null,
      truncated: false,
      value: null
    };
  }

  const ttlReply = await sendSharedCommand(["TTL", key]);
  const ttlSeconds = Number(ttlReply);
  let size: number | null = null;
  let value: JsonValue | null = null;
  let truncated = false;

  if (type === "string") {
    size = Number(await sendSharedCommand(["STRLEN", key]));
    const normalized = normalizeValue(await sendSharedCommand(["GET", key]), { maxItems, maxFieldLength: DEFAULT_MAX_FIELD_LENGTH });
    value = normalized.value;
    truncated = normalized.truncated;
  } else if (type === "list") {
    size = Number(await sendSharedCommand(["LLEN", key]));
    const normalized = normalizeValue(await sendSharedCommand(["LRANGE", key, "0", String(Math.max(maxItems - 1, 0))]), { maxItems });
    value = normalized.value;
    truncated = normalized.truncated || size > maxItems;
  } else if (type === "set") {
    size = Number(await sendSharedCommand(["SCARD", key]));
    const scanned = await scanCollection(key, "SSCAN", maxItems);
    const normalized = normalizeValue(scanned.values.slice(0, maxItems), { maxItems });
    value = normalized.value;
    truncated = normalized.truncated || scanned.truncated || size > maxItems;
  } else if (type === "zset") {
    size = Number(await sendSharedCommand(["ZCARD", key]));
    const normalized = normalizeZRangeWithScores(
      (await sendSharedCommand(["ZRANGE", key, "0", String(Math.max(maxItems - 1, 0)), "WITHSCORES"])) as string[],
      maxItems
    );
    value = normalized.value;
    truncated = normalized.truncated || size > maxItems;
  } else if (type === "hash") {
    size = Number(await sendSharedCommand(["HLEN", key]));
    const scanned = await scanCollection(key, "HSCAN", maxItems);
    const normalized = normalizeFlatPairs(scanned.values, maxItems);
    value = normalized.value;
    truncated = normalized.truncated || scanned.truncated || size > maxItems;
  } else if (type === "stream") {
    size = Number(await sendSharedCommand(["XLEN", key]));
    const normalized = normalizeValue(await sendSharedCommand(["XRANGE", key, "-", "+", "COUNT", String(maxItems)]), { maxItems });
    value = normalized.value;
    truncated = normalized.truncated || size > maxItems;
  } else {
    const normalized = normalizeValue(await sendSharedCommand(["DUMP", key]), { maxItems });
    value = normalized.value;
    truncated = normalized.truncated;
  }

  return {
    key,
    exists: true,
    type,
    ttlSeconds: ttlSeconds >= 0 ? ttlSeconds : null,
    size,
    truncated,
    value
  };
}

export async function executeRedisCommand(
  commandName: string,
  args: string[],
  options: { maxItems?: number; timeoutMs?: number } = {}
): Promise<RedisCommandSummary> {
  const normalizedCommand = commandName.trim().toUpperCase();
  if (!normalizedCommand) {
    throw new Error("Command name cannot be empty.");
  }

  if (UNSUPPORTED_COMMANDS.has(normalizedCommand)) {
    throw new Error(
      `Command ${normalizedCommand} is not supported by this MCP server because it changes connection state or requires a long-lived stream.`
    );
  }

  const result = await withIsolatedClient(options.timeoutMs ?? DEFAULT_COMMAND_TIMEOUT_MS, async (client) => {
    return client.sendCommand([normalizedCommand, ...args]);
  });

  const normalized = normalizeValue(result, { maxItems: options.maxItems ?? DEFAULT_MAX_ITEMS });

  return {
    command: normalizedCommand,
    args,
    result: normalized.value,
    truncated: normalized.truncated
  };
}
