import { z } from "zod";

export const formatSchema = z.enum(["markdown", "json"]).default("markdown");
export const redisValueTypeSchema = z.enum(["string", "list", "set", "zset", "hash", "stream"]);

export const pingInputSchema = z.object({
  message: z.string().min(1).max(512).optional().describe("Optional message passed to PING."),
  response_format: formatSchema
}).strict();

export const infoInputSchema = z.object({
  section: z.string().min(1).max(64).optional().describe("Optional INFO section such as server, clients, memory, stats, keyspace."),
  response_format: formatSchema
}).strict();

export const scanInputSchema = z.object({
  cursor: z.string().regex(/^\d+$/).default("0").describe("SCAN cursor as a decimal string. Use the returned cursor for the next page."),
  match: z.string().min(1).max(512).optional().describe("Optional SCAN MATCH pattern."),
  count: z.number().int().min(1).max(1_000).default(100).describe("Suggested number of keys to scan in this page."),
  type: redisValueTypeSchema.optional().describe("Optional Redis type filter supported by SCAN TYPE."),
  response_format: formatSchema
}).strict();

export const readKeyInputSchema = z.object({
  key: z.string().min(1).max(1_024).describe("Redis key to inspect."),
  max_items: z.number().int().min(1).max(1_000).default(100).describe("Maximum number of collection items or fields returned in the sampled value."),
  response_format: formatSchema
}).strict();

export const executeCommandInputSchema = z.object({
  command: z.string().min(1).max(128).describe("Redis command name, for example GET, SET, HGETALL, DEL, or FLUSHDB."),
  args: z.array(z.string().max(20_000)).max(2_000).default([]).describe("Command arguments as strings, in order."),
  max_items: z.number().int().min(1).max(1_000).default(100).describe("Maximum number of array/object items to include in the normalized response."),
  timeout_ms: z.number().int().min(1_000).max(120_000).default(10_000).describe("Per-command timeout for isolated execution."),
  response_format: formatSchema
}).strict();
