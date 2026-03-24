# Redis MCP Server

MCP server for the zhiya project Redis instance.

It is aligned with the existing `postgresql-mcp-server` style:
- TypeScript
- `stdio` by default, optional Streamable HTTP
- focused read-only tools plus one general command executor

The project Redis endpoint described in `zhiya/docs/部署与测试环境说明.md` is:

```text
redis://:careerpass@139.196.125.225:6380/0
```

## Tools

- `redis_ping`
- `redis_info`
- `redis_scan`
- `redis_read_key`
- `redis_execute_command`

`redis_execute_command` supports arbitrary Redis commands, but intentionally rejects commands that:
- switch connection state
- start pub/sub or monitor streams
- block indefinitely on the server

## Install

```bash
npm install
```

## Configuration

1. Copy `.env.example` to `.env`
2. Adjust values if needed

```env
REDIS_URL=redis://:careerpass@139.196.125.225:6380/0
MCP_TRANSPORT=stdio
PORT=3000
REDIS_CONNECT_TIMEOUT_MS=10000
REDIS_COMMAND_TIMEOUT_MS=10000
REDIS_MAX_ITEMS=100
REDIS_MAX_FIELD_LENGTH=4000
```

Alternative split env vars are also supported:

```env
REDIS_HOST=139.196.125.225
REDIS_PORT=6380
REDIS_PASSWORD=careerpass
REDIS_DB=0
```

## Run

Development:

```bash
npm run dev
```

Build:

```bash
npm run build
```

Stdio mode:

```bash
npm start
```

HTTP mode:

```bash
MCP_TRANSPORT=http npm start
```

Windows PowerShell:

```powershell
$env:MCP_TRANSPORT="http"
npm start
```

## Codex MCP Example

```json
{
  "mcpServers": {
    "career-redis": {
      "command": "node",
      "args": [
        "G:\\Compete\\zhiya\\redis-mcp-server\\dist\\index.js"
      ],
      "cwd": "G:\\Compete\\zhiya\\redis-mcp-server",
      "env": {
        "REDIS_URL": "redis://:careerpass@139.196.125.225:6380/0",
        "MCP_TRANSPORT": "stdio",
        "REDIS_CONNECT_TIMEOUT_MS": "10000",
        "REDIS_COMMAND_TIMEOUT_MS": "10000",
        "REDIS_MAX_ITEMS": "100",
        "REDIS_MAX_FIELD_LENGTH": "4000"
      }
    }
  }
}
```

## Example Calls

Scan keys:

```text
Call redis_scan
{
  "match": "*",
  "count": 50,
  "response_format": "markdown"
}
```

Read a key:

```text
Call redis_read_key
{
  "key": "celery",
  "max_items": 20,
  "response_format": "json"
}
```

Execute a command:

```text
Call redis_execute_command
{
  "command": "DEL",
  "args": ["temp:key"],
  "response_format": "json"
}
```
