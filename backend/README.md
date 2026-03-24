# backend

项目中文名：知涯。
该目录是知涯项目的后端基础工程，技术栈为 FastAPI + SQLAlchemy + Alembic。

## 当前已提供能力
1. `app.main` 应用入口。
2. `/api/v1/health` 健康检查，返回统一响应体。
3. `/api/v1/files/upload` 底座级文件上传接口。
4. `/api/v1/resume/upload` 学生简历上传接口。
5. `/api/v1/resume/parse` 发起简历解析任务。
6. `/api/v1/resume/parse/result/{task_id}` 查询解析结果。
7. `/api/v1/tasks/{task_id}` 统一任务状态查询接口。
8. Mock 身份中间件、Trace ID 中间件、统一异常处理、JSON 结构化日志。
9. Alembic 迁移骨架与核心表初始化脚本。

## 当前仍为占位的部分
1. 真实数据库持久化尚未接入运行链路，当前上传与解析结果暂以内存仓储承接。
2. 人岗匹配、岗位导入、报告导出等业务接口尚未完成。
3. 异步任务调度暂未接入 Celery/Redis Worker，当前解析任务在请求内同步完成并落任务记录。

## 简历解析能力说明
1. 解析流程：读取上传文件 -> 文本抽取（pdf/docx/doc）-> LLM 结构化抽取（DashScope）-> 失败时规则回退。
2. 当未配置 `DASHSCOPE_API_KEY` 或 LLM 调用失败时，自动启用规则回退，保证功能可用。
3. 返回字段与前端当前契约保持一致：`task_id`、`parse_status`、`parsed_profile`、`field_suggestions`。

## 云端环境说明
当前测试与联调统一使用云端测试服务器，不再在仓库文档中维护本地部署步骤。
数据库扩展安装和 `career_graph` 初始化需以 [sql/admin/bootstrap_extensions_and_graph.sql](sql/admin/bootstrap_extensions_and_graph.sql) 为准，并由具备相应权限的管理员在云端环境完成。

## 当前约束
1. 不在文档中提供本地 Compose、本地数据库或本地缓存服务的启动说明。
2. 与环境相关的联调约束统一参考 `../docs/部署与测试环境说明.md`。
3. 注释语言、编码与路径写法统一参考 `../docs/开发规范.md`。

## 关键环境变量
1. `APP_NAME`
2. `APP_ENV`
3. `APP_VERSION`
4. `API_V1_PREFIX`
5. `FRONTEND_ORIGINS`
6. `DATABASE_URL`
7. `REDIS_URL`
8. `DASHSCOPE_API_KEY`
9. `RESUME_PARSE_LLM_MODEL`
10. `RESUME_PARSE_LLM_ENDPOINT`
11. `RESUME_PARSE_LLM_TIMEOUT_SEC`
12. `RESUME_PARSE_PROMPT_LIMIT_CHARS`
13. `RESUME_PARSE_TEXT_LIMIT_CHARS`
14. `UPLOAD_DIR`
15. `MAX_UPLOAD_SIZE_MB`
16. `TASK_RETRY_DELAYS`

## 参考文档
1. `../docs/API接口清单.md`
2. `../docs/数据库表定义.md`
3. `../docs/联调与mock数据约定.md`
4. `../docs/部署与测试环境说明.md`
5. `../docs/开发规范.md`
