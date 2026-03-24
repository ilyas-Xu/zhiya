# PostgreSQL MCP Server

一个自定义 MCP 服务器，用于连接远程 PostgreSQL 数据库 `career_planner`，并同时兼容：

- 普通 PostgreSQL 表/视图元数据发现
- 任意 SQL 执行
- `pgvector` 向量相似度检索
- `Apache AGE` 图查询与 Cypher 执行

默认按你提供的连接信息准备了环境变量模板：

- Host: `139.196.125.225`
- Database: `career_planner`
- User: `career_user`

## 已提供的 MCP 工具

- `postgresql_list_schemas`
- `postgresql_list_tables`
- `postgresql_describe_table`
- `postgresql_list_extensions`
- `postgresql_execute_sql`
- `postgresql_list_age_graphs`
- `postgresql_run_age_cypher`
- `postgresql_vector_search`

## 目录结构

```text
postgresql-mcp-server/
  package.json
  tsconfig.json
  .env.example
  src/
```

## 安装

```bash
npm install
```

## 配置

1. 复制 `.env.example` 为 `.env`
2. 根据实际情况调整参数

```env
PGHOST=139.196.125.225
PGPORT=5432
PGDATABASE=career_planner
PGUSER=career_user
PGPASSWORD=career_pass
PGSSLMODE=disable
MCP_TRANSPORT=stdio
PORT=3000
SQL_STATEMENT_TIMEOUT_MS=30000
SQL_MAX_ROWS=200
SQL_MAX_FIELD_LENGTH=4000
```

## 运行

开发模式：

```bash
npm run dev
```

构建：

```bash
npm run build
```

标准输入输出模式：

```bash
npm start
```

HTTP 模式：

```bash
MCP_TRANSPORT=http npm start
```

Windows PowerShell:

```powershell
$env:MCP_TRANSPORT="http"
npm start
```

## MCP 客户端接入示例

以 `stdio` 模式为例，客户端可以指向构建后的入口文件：

```json
{
  "mcpServers": {
    "career-postgres": {
      "command": "node",
      "args": [
        "G:\\Compete\\zhiya\\postgresql-mcp-server\\dist\\index.js"
      ],
      "cwd": "G:\\Compete\\zhiya\\postgresql-mcp-server",
      "env": {
        "PGHOST": "139.196.125.225",
        "PGPORT": "5432",
        "PGDATABASE": "career_planner",
        "PGUSER": "career_user",
        "PGPASSWORD": "career_pass",
        "PGSSLMODE": "disable",
        "MCP_TRANSPORT": "stdio"
      }
    }
  }
}
```

## 使用示例

列出所有业务表：

```text
调用 postgresql_list_tables
{
  "schema": "public",
  "scope": "tables",
  "response_format": "markdown"
}
```

执行任意 SQL：

```text
调用 postgresql_execute_sql
{
  "sql": "SELECT * FROM public.users LIMIT 10;",
  "response_format": "json"
}
```

执行 AGE Cypher：

```text
调用 postgresql_run_age_cypher
{
  "graph_name": "career_graph",
  "cypher": "MATCH (n) RETURN n LIMIT 5",
  "returns": [
    { "name": "n", "type": "agtype" }
  ],
  "response_format": "json"
}
```

执行 pgvector 检索：

```text
调用 postgresql_vector_search
{
  "schema": "public",
  "table": "job_embeddings",
  "vector_column": "embedding",
  "query_vector": [0.12, 0.98, 0.33],
  "metric": "cosine",
  "limit": 5,
  "response_format": "json"
}
```

## 说明

- `postgresql_execute_sql` 和 `postgresql_run_age_cypher` 都可能改写数据，适合你们内部受控使用场景。
- `postgresql_vector_search` 会先校验向量维度，避免把错误长度的 embedding 直接打到数据库。
- `Apache AGE` 查询会在当前会话内自动执行 `LOAD 'age'` 并设置 `search_path`。
- 结果做了行数和字段长度截断，避免 MCP 上下文被超大结果集撑爆。
