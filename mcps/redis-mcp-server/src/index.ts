#!/usr/bin/env node

import "dotenv/config";
import express from "express";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { DEFAULT_PORT, DEFAULT_TRANSPORT } from "./constants.js";
import {
  executeCommandInputSchema,
  infoInputSchema,
  pingInputSchema,
  readKeyInputSchema,
  scanInputSchema
} from "./schemas.js";
import {
  ensureRedisConnected,
  executeRedisCommand,
  getRedisInfo,
  pingRedis,
  readKey,
  redisClient,
  scanKeys
} from "./services/redis.js";
import { formatValue, toTextContent } from "./utils/format.js";

function response<T extends object>(text: string, structuredContent?: T) {
  return {
    content: [{ type: "text" as const, text }],
    ...(structuredContent !== undefined ? { structuredContent: structuredContent as Record<string, unknown> } : {})
  };
}

function buildServer(): McpServer {
  const server = new McpServer({
    name: "redis-mcp-server",
    version: "1.0.0"
  });

  server.registerTool(
    "redis_ping",
    {
      title: "Ping Redis",
      description: "Send a Redis PING command to validate connectivity to the configured server.",
      inputSchema: pingInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ message, response_format }) => {
      const pong = await pingRedis(message);
      const payload = {
        endpoint: process.env.REDIS_URL ?? `${process.env.REDIS_HOST}:${process.env.REDIS_PORT ?? "6379"}`,
        response: pong
      };

      const markdown = [
        `Endpoint: ${payload.endpoint}`,
        `Response: ${pong}`
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "redis_info",
    {
      title: "Inspect Redis INFO",
      description: "Run Redis INFO and return the raw response plus a parsed section map.",
      inputSchema: infoInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ section, response_format }) => {
      const info = await getRedisInfo(section);
      const payload = {
        section: section ?? "all",
        parsed: info.parsed,
        raw: info.raw
      };

      const markdown = [
        `Section: ${payload.section}`,
        "",
        info.raw
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "redis_scan",
    {
      title: "Scan Redis Keys",
      description: "Incrementally scan Redis keys with optional MATCH and TYPE filters.",
      inputSchema: scanInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ cursor, match, count, type, response_format }) => {
      const payload = await scanKeys({ cursor, match, count, type });
      const markdown = [
        `Next cursor: ${payload.cursor}`,
        `Returned: ${payload.count}`,
        "",
        ...(payload.keys.length ? payload.keys.map((key) => `- ${key}`) : ["No keys returned."])
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "redis_read_key",
    {
      title: "Read Redis Key",
      description: "Inspect a Redis key, detect its type, and return a sampled value with TTL and size metadata.",
      inputSchema: readKeyInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ key, max_items, response_format }) => {
      const payload = await readKey(key, max_items);

      const markdown = payload.exists
        ? [
            `Key: ${payload.key}`,
            `Type: ${payload.type}`,
            `TTL (seconds): ${payload.ttlSeconds ?? "persistent or unavailable"}`,
            `Size: ${payload.size ?? "n/a"}`,
            payload.truncated ? "Sample truncated." : undefined,
            "",
            formatValue(payload.value)
          ].filter(Boolean).join("\n")
        : `Key ${key} was not found.`;

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "redis_execute_command",
    {
      title: "Execute Redis Command",
      description: `Execute a Redis command against the configured server.

This tool can modify or delete data. Commands that require pub/sub streams, blocking reads, or connection-state changes are intentionally rejected.`,
      inputSchema: executeCommandInputSchema,
      annotations: {
        readOnlyHint: false,
        destructiveHint: true,
        idempotentHint: false,
        openWorldHint: false
      }
    },
    async ({ command, args, max_items, timeout_ms, response_format }) => {
      const payload = await executeRedisCommand(command, args, {
        maxItems: max_items,
        timeoutMs: timeout_ms
      });

      const markdown = [
        `Command: ${payload.command} ${payload.args.join(" ")}`.trim(),
        payload.truncated ? "Response truncated." : undefined,
        "",
        formatValue(payload.result)
      ].filter(Boolean).join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  return server;
}

async function runStdio(): Promise<void> {
  const server = buildServer();
  const transport = new StdioServerTransport();
  await server.connect(transport);
}

async function runHttp(): Promise<void> {
  const app = express();
  app.use(express.json());

  app.post("/mcp", async (req, res) => {
    try {
      const server = buildServer();
      const transport = new StreamableHTTPServerTransport({
        sessionIdGenerator: undefined,
        enableJsonResponse: true
      });

      res.on("close", () => {
        void transport.close();
      });

      await server.connect(transport);
      await transport.handleRequest(req, res, req.body);
    } catch (error) {
      res.status(500).json({
        error: error instanceof Error ? error.message : String(error)
      });
    }
  });

  app.listen(DEFAULT_PORT, () => {
    console.error(`redis-mcp-server listening on http://localhost:${DEFAULT_PORT}/mcp`);
  });
}

async function main(): Promise<void> {
  await ensureRedisConnected(redisClient);
  await pingRedis();

  if (DEFAULT_TRANSPORT === "http") {
    await runHttp();
    return;
  }

  await runStdio();
}

main().catch((error) => {
  console.error(error instanceof Error ? error.message : String(error));
  process.exit(1);
});
