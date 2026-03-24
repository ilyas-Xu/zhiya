export const DEFAULT_STATEMENT_TIMEOUT_MS = Number(process.env.SQL_STATEMENT_TIMEOUT_MS ?? 30_000);
export const DEFAULT_MAX_ROWS = Number(process.env.SQL_MAX_ROWS ?? 200);
export const DEFAULT_MAX_FIELD_LENGTH = Number(process.env.SQL_MAX_FIELD_LENGTH ?? 4_000);
export const CHARACTER_LIMIT = 25_000;
export const DEFAULT_PORT = Number(process.env.PORT ?? 3000);
export const DEFAULT_TRANSPORT = process.env.MCP_TRANSPORT ?? "stdio";
export const AGE_SEARCH_PATH = 'ag_catalog, "$user", public';
