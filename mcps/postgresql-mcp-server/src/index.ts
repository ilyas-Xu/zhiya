#!/usr/bin/env node

import "dotenv/config";
import express from "express";
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { StdioServerTransport } from "@modelcontextprotocol/sdk/server/stdio.js";
import { StreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/streamableHttp.js";
import { DEFAULT_PORT, DEFAULT_TRANSPORT } from "./constants.js";
import {
  ageCypherInputSchema,
  describeTableInputSchema,
  executeSqlInputSchema,
  listAgeGraphsInputSchema,
  listExtensionsInputSchema,
  listSchemasInputSchema,
  listTablesInputSchema,
  vectorSearchInputSchema
} from "./schemas.js";
import {
  describeTable,
  escapeSqlLiteral,
  executeSql,
  getVectorDimension,
  listAgeGraphs,
  listExtensions,
  listSchemas,
  listTables,
  pool,
  quoteIdentifier,
  toPgVectorLiteral
} from "./services/database.js";
import { formatTable, toTextContent } from "./utils/format.js";

function response<T extends object>(text: string, structuredContent?: T) {
  return {
    content: [{ type: "text" as const, text }],
    ...(structuredContent !== undefined ? { structuredContent: structuredContent as Record<string, unknown> } : {})
  };
}

function buildServer(): McpServer {
  const server = new McpServer({
    name: "postgresql-mcp-server",
    version: "1.0.0"
  });

  server.registerTool(
    "postgresql_list_schemas",
    {
      title: "List PostgreSQL Schemas",
      description: "List available PostgreSQL schemas in the configured database, optionally including system schemas.",
      inputSchema: listSchemasInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ includeSystemSchemas, response_format }) => {
      const schemas = await listSchemas(includeSystemSchemas);
      const payload = {
        database: process.env.PGDATABASE,
        schemas
      };

      const markdown = [
        `Database: ${process.env.PGDATABASE}`,
        "",
        ...schemas.map((item) => `- ${item.schema}${item.owner ? ` (owner: ${item.owner})` : ""}`)
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_list_tables",
    {
      title: "List PostgreSQL Tables and Views",
      description: "List tables, views, materialized views, and foreign tables. Useful before writing SQL.",
      inputSchema: listTablesInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ schema, scope, includeSystemSchemas, limit, offset, response_format }) => {
      const relations = await listTables({ schema, scope, includeSystemSchemas, limit, offset });
      const payload = { relations, limit, offset };
      const markdown = [
        `Database: ${process.env.PGDATABASE}`,
        `Returned: ${relations.length}`,
        "",
        ...(relations.length
          ? relations.map((item) => `- ${item.schema}.${item.name} [${item.type}]${item.comment ? ` - ${item.comment}` : ""}`)
          : ["No matching relations found."])
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_describe_table",
    {
      title: "Describe PostgreSQL Table",
      description: "Describe a table or view, including column types, defaults, nullability, and primary keys.",
      inputSchema: describeTableInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ schema, table, response_format }) => {
      const payload = await describeTable(schema, table);

      if (!payload.relation) {
        return response(`Relation ${schema}.${table} was not found.`, payload);
      }

      const markdown = [
        `Relation: ${payload.relation.schema}.${payload.relation.name}`,
        `Type: ${payload.relation.type}`,
        payload.relation.owner ? `Owner: ${payload.relation.owner}` : undefined,
        payload.relation.comment ? `Comment: ${payload.relation.comment}` : undefined,
        "",
        "Columns:",
        ...payload.columns.map((column) => {
          const flags = [
            column.isPrimaryKey ? "pk" : null,
            column.isNullable ? null : "not null"
          ].filter(Boolean).join(", ");

          return `- ${column.name}: ${column.dataType}${flags ? ` [${flags}]` : ""}${column.defaultValue ? ` default=${column.defaultValue}` : ""}`;
        })
      ].filter(Boolean).join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_list_extensions",
    {
      title: "List PostgreSQL Extensions",
      description: "List installed PostgreSQL extensions, including pgvector and Apache AGE if present.",
      inputSchema: listExtensionsInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ response_format }) => {
      const extensions = await listExtensions();
      const payload = { extensions };
      const markdown = [
        "Installed extensions:",
        "",
        ...extensions.map((item) => `- ${item.name} ${item.version}${item.schema ? ` (schema: ${item.schema})` : ""}`)
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_execute_sql",
    {
      title: "Execute Arbitrary PostgreSQL SQL",
      description: `Execute arbitrary SQL against the configured PostgreSQL database.

This tool supports SELECT, INSERT, UPDATE, DELETE, DDL, pgvector SQL, and AGE-related SQL. It can modify or delete data.

Returns a summary with command, rowCount, fields, rows, notices, and truncation state.`,
      inputSchema: executeSqlInputSchema,
      annotations: {
        readOnlyHint: false,
        destructiveHint: true,
        idempotentHint: false,
        openWorldHint: false
      }
    },
    async ({ sql, max_rows, statement_timeout_ms, initialize_age, response_format }) => {
      const payload = await executeSql(sql, {
        maxRows: max_rows,
        statementTimeoutMs: statement_timeout_ms,
        initializeAge: initialize_age
      });

      const statementLines = payload.statements?.length
        ? [
            "Statements:",
            ...payload.statements.map(
              (statement, index) =>
                `${index + 1}. ${statement.command} | rows=${statement.rowCount}${statement.truncated ? ` | truncated to ${max_rows}` : ""}`
            ),
            ""
          ]
        : [];

      const markdown = [
        `Command: ${payload.command}`,
        `Rows affected/returned: ${payload.rowCount}`,
        payload.truncated ? `Rows in response truncated to ${max_rows}.` : undefined,
        payload.notices.length ? `Notices: ${payload.notices.join(" | ")}` : undefined,
        ...statementLines,
        "",
        formatTable(payload.rows)
      ].filter(Boolean).join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_list_age_graphs",
    {
      title: "List Apache AGE Graphs",
      description: "List Apache AGE graphs registered in the current PostgreSQL database.",
      inputSchema: listAgeGraphsInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ response_format }) => {
      const graphs = await listAgeGraphs();
      const payload = { graphs };
      const markdown = [
        "Apache AGE graphs:",
        "",
        ...(graphs.length ? graphs.map((graph) => `- ${graph.graph_name} (namespace: ${graph.namespace})`) : ["No graphs found."])
      ].join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_run_age_cypher",
    {
      title: "Run Apache AGE Cypher",
      description: `Run a Cypher query through Apache AGE.

Provide the Cypher body only. Example:
MATCH (n:Job) RETURN n LIMIT 5

If the query returns multiple columns, define them in returns with column name and PostgreSQL type, usually agtype.`,
      inputSchema: ageCypherInputSchema,
      annotations: {
        readOnlyHint: false,
        destructiveHint: true,
        idempotentHint: false,
        openWorldHint: false
      }
    },
    async ({ graph_name, cypher, returns, max_rows, statement_timeout_ms, response_format }) => {
      const columnDefinition = returns.length
        ? returns.map((item) => `${quoteIdentifier(item.name)} ${item.type}`).join(", ")
        : `"result" agtype`;

      const sql = `
        SELECT *
        FROM cypher(${escapeSqlLiteral(graph_name)}, $$${cypher}$$) AS (${columnDefinition})
      `;

      const payload = await executeSql(sql, {
        maxRows: max_rows,
        statementTimeoutMs: statement_timeout_ms,
        initializeAge: true
      });

      const markdown = [
        `Graph: ${graph_name}`,
        `Rows affected/returned: ${payload.rowCount}`,
        payload.truncated ? `Rows in response truncated to ${max_rows}.` : undefined,
        "",
        formatTable(payload.rows)
      ].filter(Boolean).join("\n");

      return response(
        toTextContent(response_format === "markdown" ? markdown : payload, response_format),
        payload
      );
    }
  );

  server.registerTool(
    "postgresql_vector_search",
    {
      title: "Run pgvector Similarity Search",
      description: `Run a nearest-neighbor search against a pgvector column.

This helper validates vector dimensions, chooses the distance operator, and returns matched rows with a computed distance column.`,
      inputSchema: vectorSearchInputSchema,
      annotations: {
        readOnlyHint: true,
        destructiveHint: false,
        idempotentHint: true,
        openWorldHint: false
      }
    },
    async ({ schema, table, vector_column, query_vector, metric, filter_sql, select_columns, limit, response_format }) => {
      const dimension = await getVectorDimension(schema, table, vector_column);
      if (dimension === null) {
        throw new Error(`Column ${schema}.${table}.${vector_column} was not found or is not a vector column.`);
      }

      if (dimension !== query_vector.length) {
        throw new Error(`Vector dimension mismatch. Column expects ${dimension}, but query_vector has ${query_vector.length} values.`);
      }

      const metricOperator = metric === "l2" ? "<->" : metric === "inner_product" ? "<#>" : "<=>";
      const selectedColumns = select_columns.length === 1 && select_columns[0] === "*"
        ? "*"
        : select_columns.map((column) => quoteIdentifier(column)).join(", ");
      const relation = `${quoteIdentifier(schema)}.${quoteIdentifier(table)}`;
      const vectorColumn = quoteIdentifier(vector_column);
      const vectorLiteral = escapeSqlLiteral(toPgVectorLiteral(query_vector));
      const sql = `
        SELECT ${selectedColumns}, ${vectorColumn} ${metricOperator} ${vectorLiteral}::vector AS distance
        FROM ${relation}
        ${filter_sql ? `WHERE ${filter_sql}` : ""}
        ORDER BY ${vectorColumn} ${metricOperator} ${vectorLiteral}::vector
        LIMIT ${limit}
      `;

      const result = await executeSql(sql, {
        maxRows: limit,
        statementTimeoutMs: 30_000
      });

      const payload = {
        schema,
        table,
        vector_column,
        metric,
        dimension,
        matches: result.rows
      };

      const markdown = [
        `Vector search: ${schema}.${table}.${vector_column}`,
        `Metric: ${metric}`,
        `Dimension: ${dimension}`,
        "",
        formatTable(result.rows)
      ].join("\n");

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
    console.error(`postgresql-mcp-server listening on http://localhost:${DEFAULT_PORT}/mcp`);
  });
}

async function main(): Promise<void> {
  await pool.query("SELECT 1");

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
