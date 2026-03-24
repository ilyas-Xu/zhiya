import { z } from "zod";

export const metadataScopeSchema = z.enum(["all", "tables", "views"]).default("all");
export const formatSchema = z.enum(["markdown", "json"]).default("markdown");

export const listSchemasInputSchema = z.object({
  includeSystemSchemas: z.boolean().default(false).describe("Whether to include PostgreSQL internal schemas."),
  response_format: formatSchema
}).strict();

export const listTablesInputSchema = z.object({
  schema: z.string().min(1).max(128).optional().describe("Restrict results to a schema, for example public."),
  scope: metadataScopeSchema.describe("Whether to return tables, views, or both."),
  includeSystemSchemas: z.boolean().default(false).describe("Whether to include PostgreSQL internal schemas."),
  limit: z.number().int().min(1).max(500).default(100).describe("Maximum number of relations to return."),
  offset: z.number().int().min(0).default(0).describe("Number of relations to skip."),
  response_format: formatSchema
}).strict();

export const describeTableInputSchema = z.object({
  schema: z.string().min(1).max(128).describe("Schema name, for example public."),
  table: z.string().min(1).max(128).describe("Table or view name."),
  response_format: formatSchema
}).strict();

export const executeSqlInputSchema = z.object({
  sql: z.string().min(1).max(100_000).describe("Raw SQL to execute. Supports SELECT, DML, DDL, extension functions, and multi-statement SQL."),
  max_rows: z.number().int().min(1).max(2_000).default(200).describe("Maximum number of returned rows to include in the response."),
  statement_timeout_ms: z.number().int().min(1_000).max(300_000).default(30_000).describe("Statement timeout for this execution in milliseconds."),
  initialize_age: z.boolean().default(false).describe("Whether to preload Apache AGE in the current session before executing the SQL."),
  response_format: formatSchema
}).strict();

export const ageCypherInputSchema = z.object({
  graph_name: z.string().min(1).max(128).describe("Apache AGE graph name."),
  cypher: z.string().min(1).max(100_000).describe("Cypher statement body without the outer SELECT wrapper."),
  returns: z.array(
    z.object({
      name: z.string().min(1).max(128).describe("Returned column alias."),
      type: z.string().min(1).max(128).default("agtype").describe("PostgreSQL type for the returned column, usually agtype.")
    }).strict()
  ).default([]).describe("Returned column definitions used in the AS (...) clause."),
  max_rows: z.number().int().min(1).max(2_000).default(200).describe("Maximum number of rows to return."),
  statement_timeout_ms: z.number().int().min(1_000).max(300_000).default(30_000).describe("Statement timeout for the Cypher query."),
  response_format: formatSchema
}).strict();

export const listAgeGraphsInputSchema = z.object({
  response_format: formatSchema
}).strict();

export const vectorSearchInputSchema = z.object({
  schema: z.string().min(1).max(128).describe("Schema containing the vector table."),
  table: z.string().min(1).max(128).describe("Vector table name."),
  vector_column: z.string().min(1).max(128).describe("Column of type vector."),
  query_vector: z.array(z.number()).min(1).max(8_192).describe("Query embedding values."),
  metric: z.enum(["l2", "cosine", "inner_product"]).default("cosine").describe("Distance metric to use."),
  filter_sql: z.string().max(20_000).optional().describe("Optional SQL expression appended to WHERE. Example: status = 'active'."),
  select_columns: z.array(z.string().min(1).max(128)).default(["*"]).describe("Columns to return. Use ['*'] for all columns."),
  limit: z.number().int().min(1).max(500).default(10).describe("Maximum number of neighbors to return."),
  response_format: formatSchema
}).strict();

export const listExtensionsInputSchema = z.object({
  response_format: formatSchema
}).strict();
