export type JsonPrimitive = string | number | boolean | null;

export type JsonValue = JsonPrimitive | JsonValue[] | { [key: string]: JsonValue };

export interface StatementResultSummary {
  readonly command: string;
  readonly rowCount: number;
  readonly fields: string[];
  readonly rows: Array<Record<string, JsonValue>>;
  readonly truncated: boolean;
}

export interface QueryExecutionOptions {
  readonly maxRows?: number;
  readonly statementTimeoutMs?: number;
  readonly initializeAge?: boolean;
}

export interface QueryResultSummary {
  readonly command: string;
  readonly rowCount: number;
  readonly fields: string[];
  readonly rows: Array<Record<string, JsonValue>>;
  readonly notices: string[];
  readonly truncated: boolean;
  readonly statements?: StatementResultSummary[];
}

export interface TableSummary {
  readonly schema: string;
  readonly name: string;
  readonly type: "table" | "view" | "materialized_view" | "foreign_table" | "partitioned_table" | "other";
  readonly owner: string | null;
  readonly comment: string | null;
}

export interface ColumnSummary {
  readonly name: string;
  readonly dataType: string;
  readonly isNullable: boolean;
  readonly defaultValue: string | null;
  readonly isPrimaryKey: boolean;
}
