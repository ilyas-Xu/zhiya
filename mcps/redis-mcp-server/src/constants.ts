export const DEFAULT_MAX_ITEMS = Number(process.env.REDIS_MAX_ITEMS ?? 100);
export const DEFAULT_MAX_FIELD_LENGTH = Number(process.env.REDIS_MAX_FIELD_LENGTH ?? 4_000);
export const DEFAULT_COMMAND_TIMEOUT_MS = Number(process.env.REDIS_COMMAND_TIMEOUT_MS ?? 10_000);
export const DEFAULT_CONNECT_TIMEOUT_MS = Number(process.env.REDIS_CONNECT_TIMEOUT_MS ?? 10_000);
export const CHARACTER_LIMIT = 25_000;
export const DEFAULT_PORT = Number(process.env.PORT ?? 3000);
export const DEFAULT_TRANSPORT = process.env.MCP_TRANSPORT ?? "stdio";
