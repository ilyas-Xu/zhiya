import pg, { type Pool, type PoolClient, type QueryResult } from "pg";
import { AGE_SEARCH_PATH, DEFAULT_MAX_FIELD_LENGTH, DEFAULT_MAX_ROWS, DEFAULT_STATEMENT_TIMEOUT_MS } from "../constants.js";
import type { ColumnSummary, JsonValue, QueryExecutionOptions, QueryResultSummary, StatementResultSummary, TableSummary } from "../types.js";

const { Pool: PgPool } = pg;

function parseSslMode(mode: string | undefined): false | { rejectUnauthorized: boolean } {
  if (!mode || mode === "disable") {
    return false;
  }

  return { rejectUnauthorized: mode === "verify-full" || mode === "verify-ca" };
}

function createPool(): Pool {
  if (!process.env.PGHOST || !process.env.PGDATABASE || !process.env.PGUSER || !process.env.PGPASSWORD) {
    throw new Error("Missing PostgreSQL environment variables. Set PGHOST, PGDATABASE, PGUSER, and PGPASSWORD.");
  }

  return new PgPool({
    host: process.env.PGHOST,
    port: Number(process.env.PGPORT ?? 5432),
    database: process.env.PGDATABASE,
    user: process.env.PGUSER,
    password: process.env.PGPASSWORD,
    ssl: parseSslMode(process.env.PGSSLMODE),
    max: Number(process.env.PGPOOL_MAX ?? 10),
    idleTimeoutMillis: Number(process.env.PG_IDLE_TIMEOUT_MS ?? 30_000),
    connectionTimeoutMillis: Number(process.env.PG_CONNECT_TIMEOUT_MS ?? 10_000),
    application_name: "postgresql-mcp-server"
  });
}

export const pool = createPool();

function normalizeValue(value: unknown): JsonValue {
  if (value === null || value === undefined) {
    return null;
  }

  if (typeof value === "string") {
    return value.length > DEFAULT_MAX_FIELD_LENGTH
      ? `${value.slice(0, DEFAULT_MAX_FIELD_LENGTH)}... [truncated ${value.length - DEFAULT_MAX_FIELD_LENGTH} chars]`
      : value;
  }

  if (typeof value === "number" || typeof value === "boolean") {
    return value;
  }

  if (typeof value === "bigint") {
    return value.toString();
  }

  if (value instanceof Date) {
    return value.toISOString();
  }

  if (Buffer.isBuffer(value)) {
    return `<Buffer ${value.toString("base64")}>`;
  }

  if (Array.isArray(value)) {
    return value.map((item) => normalizeValue(item));
  }

  if (value instanceof Map) {
    return Object.fromEntries(Array.from(value.entries()).map(([key, nestedValue]) => [String(key), normalizeValue(nestedValue)]));
  }

  if (typeof value === "object") {
    return Object.fromEntries(
      Object.entries(value as Record<string, unknown>).map(([key, nestedValue]) => [key, normalizeValue(nestedValue)])
    );
  }

  return String(value);
}

function summarizeSingleResult(
  result: QueryResult<Record<string, unknown>>,
  maxRows: number
): StatementResultSummary {
  const rows = result.rows.slice(0, maxRows).map((row) => {
    return Object.fromEntries(Object.entries(row).map(([key, value]) => [key, normalizeValue(value)]));
  });

  return {
    command: result.command,
    rowCount: result.rowCount ?? rows.length,
    fields: result.fields.map((field) => field.name),
    rows,
    truncated: result.rows.length > maxRows
  };
}

function summarizeResult(
  result: QueryResult<Record<string, unknown>> | Array<QueryResult<Record<string, unknown>>>,
  maxRows: number,
  notices: string[]
): QueryResultSummary {
  const statements = (Array.isArray(result) ? result : [result]).map((item) => summarizeSingleResult(item, maxRows));
  const lastStatement = statements[statements.length - 1];
  const totalRowCount = statements.reduce((sum, item) => sum + item.rowCount, 0);

  return {
    command: statements.map((item) => item.command).join("; "),
    rowCount: totalRowCount,
    fields: lastStatement?.fields ?? [],
    rows: lastStatement?.rows ?? [],
    notices,
    truncated: statements.some((item) => item.truncated),
    ...(statements.length > 1 ? { statements } : {})
  };
}

async function openSession(statementTimeoutMs: number, initializeAge: boolean): Promise<{
  client: PoolClient;
  notices: string[];
  close: () => void;
}> {
  const client = await pool.connect();
  const notices: string[] = [];
  const onNotice = (notice: { message?: string }) => {
    if (notice.message) {
      notices.push(notice.message);
    }
  };

  client.on("notice", onNotice);

  try {
    await client.query(`SET statement_timeout = ${statementTimeoutMs}`);

    if (initializeAge) {
      await client.query("LOAD 'age'");
      await client.query(`SET search_path = ${AGE_SEARCH_PATH}`);
    }
  } catch (error) {
    client.removeListener("notice", onNotice);
    client.release();
    throw error;
  }

  return {
    client,
    notices,
    close: () => {
      client.removeListener("notice", onNotice);
      client.release();
    }
  };
}

export async function executeSql(sql: string, options: QueryExecutionOptions = {}): Promise<QueryResultSummary> {
  const maxRows = options.maxRows ?? DEFAULT_MAX_ROWS;
  const statementTimeoutMs = options.statementTimeoutMs ?? DEFAULT_STATEMENT_TIMEOUT_MS;
  const session = await openSession(statementTimeoutMs, options.initializeAge ?? false);

  try {
    const result = await session.client.query<Record<string, unknown>>(sql);
    return summarizeResult(result, maxRows, session.notices);
  } finally {
    session.close();
  }
}

export async function queryOne<T extends object>(sql: string, values?: unknown[]): Promise<T | null> {
  const result = await pool.query<T>(sql, values);
  return result.rows[0] ?? null;
}

export async function queryMany<T extends object>(sql: string, values?: unknown[]): Promise<T[]> {
  const result = await pool.query<T>(sql, values);
  return result.rows;
}

export async function listSchemas(includeSystemSchemas: boolean): Promise<Array<{ schema: string; owner: string | null }>> {
  const filters: string[] = [];

  if (!includeSystemSchemas) {
    filters.push("schema_name NOT IN ('pg_catalog', 'information_schema')");
    filters.push("schema_name NOT LIKE 'pg_toast%'");
    filters.push("schema_name NOT LIKE 'pg_temp_%'");
  }

  const whereClause = filters.length ? `WHERE ${filters.join(" AND ")}` : "";

  return queryMany<{ schema: string; owner: string | null }>(`
    SELECT schema_name AS schema, schema_owner AS owner
    FROM information_schema.schemata
    ${whereClause}
    ORDER BY schema_name
  `);
}

export async function listTables(params: {
  schema?: string;
  scope: "all" | "tables" | "views";
  includeSystemSchemas: boolean;
  limit: number;
  offset: number;
}): Promise<TableSummary[]> {
  const values: unknown[] = [];
  const filters: string[] = [];

  if (params.schema) {
    values.push(params.schema);
    filters.push(`n.nspname = $${values.length}`);
  }

  if (!params.includeSystemSchemas) {
    filters.push("n.nspname NOT IN ('pg_catalog', 'information_schema')");
    filters.push("n.nspname NOT LIKE 'pg_toast%'");
    filters.push("n.nspname NOT LIKE 'pg_temp_%'");
  }

  if (params.scope === "tables") {
    filters.push("c.relkind IN ('r', 'p', 'f')");
  } else if (params.scope === "views") {
    filters.push("c.relkind IN ('v', 'm')");
  } else {
    filters.push("c.relkind IN ('r', 'p', 'f', 'v', 'm')");
  }

  values.push(params.limit);
  values.push(params.offset);
  const whereClause = filters.length ? `WHERE ${filters.join(" AND ")}` : "";

  return queryMany<TableSummary>(
    `
      SELECT
        n.nspname AS schema,
        c.relname AS name,
        CASE c.relkind
          WHEN 'r' THEN 'table'
          WHEN 'p' THEN 'partitioned_table'
          WHEN 'f' THEN 'foreign_table'
          WHEN 'v' THEN 'view'
          WHEN 'm' THEN 'materialized_view'
          ELSE 'other'
        END AS type,
        pg_get_userbyid(c.relowner) AS owner,
        pg_catalog.obj_description(c.oid, 'pg_class') AS comment
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
      ${whereClause}
      ORDER BY n.nspname, c.relname
      LIMIT $${values.length - 1} OFFSET $${values.length}
    `,
    values
  );
}

export async function describeTable(schema: string, table: string): Promise<{
  relation: TableSummary | null;
  columns: ColumnSummary[];
}> {
  const relation = await queryOne<TableSummary>(
    `
      SELECT
        n.nspname AS schema,
        c.relname AS name,
        CASE c.relkind
          WHEN 'r' THEN 'table'
          WHEN 'p' THEN 'partitioned_table'
          WHEN 'f' THEN 'foreign_table'
          WHEN 'v' THEN 'view'
          WHEN 'm' THEN 'materialized_view'
          ELSE 'other'
        END AS type,
        pg_get_userbyid(c.relowner) AS owner,
        pg_catalog.obj_description(c.oid, 'pg_class') AS comment
      FROM pg_class c
      JOIN pg_namespace n ON n.oid = c.relnamespace
      WHERE n.nspname = $1 AND c.relname = $2
    `,
    [schema, table]
  );

  const columns = await queryMany<ColumnSummary>(
    `
      SELECT
        cols.column_name AS name,
        CASE
          WHEN cols.data_type = 'USER-DEFINED' THEN cols.udt_name
          WHEN cols.character_maximum_length IS NOT NULL THEN cols.data_type || '(' || cols.character_maximum_length || ')'
          WHEN cols.numeric_precision IS NOT NULL AND cols.numeric_scale IS NOT NULL THEN cols.data_type || '(' || cols.numeric_precision || ',' || cols.numeric_scale || ')'
          ELSE cols.data_type
        END AS "dataType",
        cols.is_nullable = 'YES' AS "isNullable",
        cols.column_default AS "defaultValue",
        EXISTS (
          SELECT 1
          FROM information_schema.table_constraints tc
          JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.table_schema = kcu.table_schema
            AND tc.table_name = kcu.table_name
          WHERE tc.constraint_type = 'PRIMARY KEY'
            AND tc.table_schema = cols.table_schema
            AND tc.table_name = cols.table_name
            AND kcu.column_name = cols.column_name
        ) AS "isPrimaryKey"
      FROM information_schema.columns cols
      WHERE cols.table_schema = $1 AND cols.table_name = $2
      ORDER BY cols.ordinal_position
    `,
    [schema, table]
  );

  return { relation, columns };
}

export async function listExtensions(): Promise<Array<{ name: string; version: string; schema: string | null }>> {
  return queryMany<{ name: string; version: string; schema: string | null }>(`
    SELECT extname AS name, extversion AS version, n.nspname AS schema
    FROM pg_extension e
    LEFT JOIN pg_namespace n ON n.oid = e.extnamespace
    ORDER BY extname
  `);
}

export async function listAgeGraphs(): Promise<Array<{ graph_name: string; namespace: string }>> {
  const session = await openSession(DEFAULT_STATEMENT_TIMEOUT_MS, true);

  try {
    const result = await session.client.query<{ graph_name: string; namespace: string }>(`
      SELECT name AS graph_name, namespace::regnamespace::text AS namespace
      FROM ag_catalog.ag_graph
      ORDER BY name
    `);
    return result.rows;
  } finally {
    session.close();
  }
}

export async function getVectorDimension(schema: string, table: string, vectorColumn: string): Promise<number | null> {
  const row = await queryOne<{ dimension_text: string | null; dimension_typmod: number | null }>(
    `
      SELECT
        substring(pg_catalog.format_type(a.atttypid, a.atttypmod) FROM 'vector\\(([0-9]+)\\)') AS dimension_text,
        CASE WHEN a.atttypmod > 0 THEN a.atttypmod ELSE NULL END AS dimension_typmod
      FROM pg_attribute a
      JOIN pg_class c ON c.oid = a.attrelid
      JOIN pg_namespace n ON n.oid = c.relnamespace
      WHERE n.nspname = $1
        AND c.relname = $2
        AND a.attname = $3
        AND a.atttypid = 'vector'::regtype
        AND a.attnum > 0
        AND NOT a.attisdropped
    `,
    [schema, table, vectorColumn]
  );

  if (!row) {
    return null;
  }

  if (row.dimension_text !== null) {
    return Number(row.dimension_text);
  }

  return row.dimension_typmod;
}

export function quoteIdentifier(identifier: string): string {
  return `"${identifier.replace(/"/g, "\"\"")}"`;
}

export function toPgVectorLiteral(vector: number[]): string {
  return `[${vector.join(",")}]`;
}

export function escapeSqlLiteral(value: string): string {
  return `'${value.replace(/'/g, "''")}'`;
}
