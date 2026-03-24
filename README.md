# zhiya

项目中文名：知涯。

知涯是一个面向大学生职业规划场景的大学生职业规划智能体项目。本仓库当前承载前端、后端、数据库迁移与协作文档底座。

业务基线以 `docs/需求文档-大学生职业规划智能体-V1.2.md` 为准，接口与 JSON 基线以 `docs/API接口清单.md` 为准。

## 当前完成度

当前仓库已经完成的底座能力：

1. 前端 Vue 3 + TypeScript + Vite 工程及学生端、管理端页面骨架。
2. 后端 FastAPI 工程、统一响应结构、统一异常处理、Trace ID 中间件、Mock 身份中间件。
3. 底座级文件上传接口、统一任务查询接口、健康检查接口。
4. Alembic 迁移骨架，以及 PostgreSQL 扩展、核心表、AGE 图初始化脚本。
5. API、数据库、联调、协作和环境文档统一收敛。

当前仍未完成的业务实现：

1. 简历解析、岗位导入解析、岗位画像、图谱构建、人岗匹配的真实业务逻辑。
2. 报告草稿生成、PDF 导出、人工复核回写等业务接口实现。
3. 真实数据库持久化接入，当前文件上传与任务查询仍以内存仓储占位。

## 目录结构

```text
zhiya/
  frontend/   Vue 3 + TypeScript + Vite
  backend/    FastAPI + Alembic + SQLAlchemy
  docs/       需求、接口、数据库、联调与环境文档
```

## 文档索引

1. `docs/需求文档-大学生职业规划智能体-V1.2.md`：唯一业务基线。
2. `docs/API接口清单.md`：唯一接口与 JSON 契约来源。
3. `docs/数据库表定义.md`：数据库结构、索引、图谱与迁移建议。
4. `docs/联调与Mock数据约定.md`：Mock 身份、统一响应与联调规则。
5. `docs/部署与测试环境说明.md`：云端测试环境说明与访问约束。
6. `docs/协作与Git规范.md`：协作流程与文档同步顺序。
7. `docs/开发规范.md`：注释语言、编码、路径写法与文档同步要求。
8. `docs/人员分工-大学生职业规划智能体-V1.2.md`：并行业务分工建议。

## 云端测试环境说明

当前项目组件统一部署在云端测试服务器，仓库文档仅保留云端测试环境相关说明。

已知基础依赖如下：

1. 云测试服务器：`139.196.125.225`
2. PostgreSQL：`career_planner`
3. PostgreSQL 用户：`career_user`
4. Redis：`139.196.125.225:6380`
5. Redis 密码：`careerpass`

推荐连接串：

```text
postgresql://career_user:career_pass@139.196.125.225:5432/career_planner
redis://:careerpass@139.196.125.225:6380/0
```

扩展安装与 `career_graph` 初始化仍以 [bootstrap_extensions_and_graph.sql](backend/sql/admin/bootstrap_extensions_and_graph.sql) 为准，应由具备相应权限的管理员在云端环境完成。

更多环境约束请参考 `docs/部署与测试环境说明.md`。
