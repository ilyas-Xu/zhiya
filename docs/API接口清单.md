# 知涯 API 接口清单

项目中文名：知涯。

本文档是知涯项目当前唯一的接口与 JSON 契约来源。业务范围、状态机、固定评分规则以《需求文档-大学生职业规划智能体-V1.2》为准；所有请求体、响应体、枚举、字段约束和示例以本文档为准。

## 1. 通用约定

### 1.1 接口前缀

统一前缀：

`/api/v1`

### 1.2 编码、时间与命名

1. 所有请求与响应统一使用 UTF-8。
2. 时间字段统一使用 ISO 8601，包含时区偏移，例如 `2026-03-18T12:00:00+08:00`。
3. JSON 字段统一使用 `snake_case`。
4. 标识字段统一使用正整数或固定字符串枚举，不使用自由文本 ID。

### 1.3 Mock 身份规则

当前阶段不引入正式登录，统一使用 Mock 请求头：

1. 学生端只允许传 `X-Mock-Student-Id`。
2. 管理端只允许传 `X-Mock-Admin-Id`。
3. 同一个请求不允许同时传两个 Mock 头。
4. Mock ID 必须是正整数。
5. 请求体中的 `student_id` 不能覆盖 `X-Mock-Student-Id` 对应身份；若接口需要 `student_id` 字段，其值必须与请求头一致。
6. `GET /api/v1/health`、OpenAPI 文档页不要求 Mock 头。
7. `GET /api/v1/tasks/{task_id}` 允许学生端或管理端任一合法 Mock 头访问。

### 1.4 内容类型

1. JSON 写接口：`application/json`
2. 文件上传接口：`multipart/form-data`
3. PDF 下载接口：`application/pdf`

### 1.5 通用成功响应

```json
{
  "code": "OK",
  "message": "success",
  "data": {},
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

字段说明：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `code` | string | 固定为 `OK` |
| `message` | string | 固定为 `success` |
| `data` | object/null | 业务返回内容 |
| `trace_id` | string | 请求链路跟踪 ID |

### 1.6 通用失败响应

```json
{
  "code": "MOCK_HEADER_INVALID",
  "message": "mock header must be a positive integer",
  "details": [
    {
      "field": "X-Mock-Student-Id",
      "reason": "value must be greater than 0"
    }
  ],
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

字段说明：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `code` | string | 错误码 |
| `message` | string | 面向调用方的错误说明 |
| `details` | array | 字段级错误详情，可为空数组 |
| `trace_id` | string | 请求链路跟踪 ID |

### 1.7 分页响应

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "items": [],
    "total": 0,
    "page": 1,
    "page_size": 20
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

### 1.8 任务响应

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 1001,
    "task_type": "resume_parse",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

### 1.9 错误码

1. `OK`
2. `VALIDATION_ERROR`
3. `MOCK_HEADER_REQUIRED`
4. `MOCK_HEADER_INVALID`
5. `MOCK_HEADER_CONFLICT`
6. `FORBIDDEN`
7. `NOT_FOUND`
8. `FILE_TYPE_NOT_SUPPORTED`
9. `FILE_TOO_LARGE`
10. `TASK_NOT_FOUND`
11. `TASK_FAILED`
12. `REPORT_DRAFT_NOT_FOUND`
13. `REPORT_EXPORT_FAILED`
14. `REVIEW_CONFLICT`
15. `INTERNAL_ERROR`

### 1.10 固定枚举

#### 1.10.1 学历层次

`大专以下`、`大专`、`本科`、`硕士`、`博士及以上`

#### 1.10.2 联系方式类型

`手机号`、`邮箱`、`微信`、`QQ`

#### 1.10.3 简历解析状态

`uploaded`、`extracting`、`parsed`、`need_manual_entry`、`failed`

#### 1.10.4 岗位导入批次状态

`created`、`validating`、`cleaning`、`llm_parsing`、`persisting`、`success`、`partial_success`、`failed`

#### 1.10.5 任务状态

`pending`、`running`、`success`、`retrying`、`failed`

#### 1.10.6 复核状态

`pending`、`approved`、`rejected`、`revised_approved`

#### 1.10.7 岗位层级

`实习级`、`初级`、`中级`、`高级`、`管理级`

## 2. 复用 JSON 对象

### 2.1 StudentContact

| 字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `contact_type` | string | 是 | 枚举：手机号/邮箱/微信/QQ |
| `contact_value` | string | 是 | 1-255 字符 |
| `is_primary` | boolean | 是 | 是否主联系方式 |

### 2.2 StudentProfileSaveRequest

| 字段 | 类型 | 必填 | 约束 |
| --- | --- | --- | --- |
| `student_id` | integer | 是 | 必须与 `X-Mock-Student-Id` 一致 |
| `name` | string | 是 | 1-100 字符 |
| `age` | integer | 是 | 15-49 |
| `school_name` | string | 是 | 1-255 字符 |
| `degree_level` | string | 是 | 固定学历枚举 |
| `major` | string | 是 | 1-100 字符 |
| `gpa_value` | number/null | 否 | 0.00-5.00，最多 2 位小数 |
| `gpa_scale` | number/null | 否 | 仅允许 `4.0`、`5.0` |
| `contacts` | array | 是 | 1-5 条 `StudentContact` |
| `intent_category_ids` | array | 是 | 1-5 个正整数 |
| `optional_fields` | object | 否 | 结构见示例 |

示例：

```json
{
  "student_id": 10001,
  "name": "张三",
  "age": 21,
  "school_name": "某某大学",
  "degree_level": "本科",
  "major": "计算机科学与技术",
  "gpa_value": 3.7,
  "gpa_scale": 4.0,
  "contacts": [
    {
      "contact_type": "邮箱",
      "contact_value": "zhangsan@example.com",
      "is_primary": true
    }
  ],
  "intent_category_ids": [101, 102],
  "optional_fields": {
    "skills": ["Python", "SQL"],
    "certificates": ["英语六级"],
    "awards": ["数学建模省奖"],
    "projects": ["职业规划系统项目"],
    "internships": ["某科技公司后端实习"],
    "researches": []
  }
}
```

### 2.3 StudentProfileDetailResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `student_id` | integer | 学生 ID |
| `required_fields` | object | 强制字段结果 |
| `optional_fields` | object | 可选字段结果 |
| `intent_category_ids` | array | 求职意向类别 |
| `contacts` | array | 联系方式列表 |
| `completeness_score` | number | 完整度评分 |
| `competitiveness_score` | number | 竞争力评分 |
| `tags` | array | 能力标签 |
| `profile_version` | string | 画像版本 |
| `updated_at` | string | 更新时间 |

### 2.4 StudentProfileGenerateResultResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `student_id` | integer | 学生 ID |
| `completeness_score` | number | 完整度评分 |
| `competitiveness_score` | number | 竞争力评分 |
| `tags` | array | 标签列表 |
| `embedding_version` | string | 向量模型版本 |
| `profile_version` | string | 画像版本 |

### 2.5 ResumeFileResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `resume_file_id` | integer | 简历文件 ID |
| `student_id` | integer | 学生 ID |
| `file_name` | string | 原始文件名 |
| `file_type` | string | `pdf/doc/docx` |
| `storage_path` | string | 存储路径 |
| `parse_status` | string | 简历解析状态 |
| `created_at` | string | 上传时间 |

### 2.6 TaskRunResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `task_id` | integer | 任务 ID |
| `task_type` | string | 任务类型 |
| `status` | string | 通用任务状态 |
| `trace_id` | string | 任务链路 ID |
| `task_params` | object | 任务参数 |
| `retry_count` | integer | 重试次数 |
| `error_msg` | string/null | 错误信息 |
| `started_at` | string/null | 开始时间 |
| `finished_at` | string/null | 结束时间 |

### 2.7 MatchResultResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | integer | 匹配结果 ID |
| `student_id` | integer | 学生 ID |
| `intent_category_id` | integer | 意向类别 ID |
| `overall_score` | number | 综合分 |
| `dimension_scores` | object | 四维评分 |
| `gap_analysis` | object | 差距分析 |
| `advice` | object | 建议结果 |
| `top_jobs` | array | Top-K 岗位列表 |
| `created_at` | string | 创建时间 |

### 2.8 ReportDraftContent

报告草稿必须至少包含以下固定章节：

1. `cover`
2. `table_of_contents`
3. `student_overview`
4. `intent_market_overview`
5. `top_k_results`
6. `gap_analysis`
7. `career_paths`
8. `action_plan_30_90_180`
9. `appendix`
10. `disclaimer`

固定免责声明：

`本报告基于现有数据与模型生成，仅供参考。`

### 2.9 ReportDraftResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `draft_id` | integer | 草稿 ID |
| `student_id` | integer | 学生 ID |
| `match_result_id` | integer | 匹配结果 ID |
| `template_version` | string | 模板版本 |
| `version` | string | 草稿版本 |
| `status` | string | `draft/exporting/exported` |
| `editable_sections` | array | 可编辑章节 |
| `content` | object | `ReportDraftContent` |
| `updated_at` | string | 更新时间 |

### 2.10 ReportExportResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | integer | 报告 ID |
| `student_id` | integer | 学生 ID |
| `match_result_id` | integer | 匹配结果 ID |
| `draft_id` | integer | 来源草稿 ID |
| `pdf_path` | string | PDF 存储路径 |
| `download_url` | string | 下载地址 |
| `template_version` | string | 模板版本 |
| `disclaimer_text` | string | 固定免责声明 |
| `created_at` | string | 导出时间 |

### 2.11 JobCategoryResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `id` | integer | 类别 ID |
| `category_code` | string | 类别编码 |
| `category_name` | string | 类别名称 |
| `parent_code` | string/null | 父类编码 |
| `description` | string/null | 描述 |
| `sort_order` | integer | 排序值 |
| `is_active` | boolean | 是否启用 |
| `created_at` | string | 创建时间 |
| `updated_at` | string | 更新时间 |

### 2.12 JobImportBatchResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `batch_id` | integer | 批次 ID |
| `status` | string | 批次状态 |
| `source_file` | string | 原始文件名 |
| `total_rows` | integer | 总行数 |
| `valid_rows` | integer | 有效行数 |
| `dup_rows` | integer | 去重行数 |
| `error_rows` | integer | 错误行数 |
| `created_at` | string | 创建时间 |
| `finished_at` | string/null | 完成时间 |

### 2.13 ReviewQueueItemResponse

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `record_id` | integer | 复核记录 ID |
| `record_type` | string | 记录类型 |
| `batch_id` | integer | 导入批次 ID |
| `job_code` | string/null | 岗位编码 |
| `job_name` | string | 岗位名称 |
| `company_name` | string | 公司名称 |
| `parse_status` | string | 解析状态 |
| `parse_confidence` | number | 解析置信度 |
| `review_status` | string | 复核状态 |
| `error_msg` | string/null | 错误信息 |
| `created_at` | string | 创建时间 |

## 3. 底座接口

### 3.1 `GET /api/v1/health`

用途：健康检查。

请求头：无强制 Mock 头。

查询参数：无。

请求体：无。

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `status` | string | 固定为 `ok` |
| `app_name` | string | 应用名称 |
| `app_version` | string | 应用版本 |
| `environment` | string | 当前环境 |

失败响应说明：仅在服务异常时返回 `INTERNAL_ERROR`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "status": "ok",
    "app_name": "zhiya-backend",
    "app_version": "0.2.0",
    "environment": "dev"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：该接口可用于负载均衡健康检查和联调连通性验证。

### 3.2 `POST /api/v1/files/upload`

用途：底座级通用文件上传，占位承接简历、岗位文件等后续业务上传。

请求头：

1. 学生侧上传时传 `X-Mock-Student-Id`
2. 管理侧上传时传 `X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | 上传文件 |
| `category` | string | 否 | 业务分类，示例：`resume`、`job_import` |

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `file_id` | integer | 文件记录 ID |
| `file_name` | string | 原始文件名 |
| `content_type` | string | MIME 类型 |
| `size` | integer | 文件大小，字节 |
| `category` | string | 文件分类 |
| `storage_path` | string | 存储路径 |
| `uploaded_by` | object | 上传身份摘要 |
| `created_at` | string | 上传时间 |

失败响应说明：

1. 文件为空时返回 `VALIDATION_ERROR`
2. 类型不支持时返回 `FILE_TYPE_NOT_SUPPORTED`
3. 上传身份缺失时返回 `MOCK_HEADER_REQUIRED`

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "file_id": 501,
    "file_name": "resume.pdf",
    "content_type": "application/pdf",
    "size": 234567,
    "category": "resume",
    "storage_path": "uploads/resume/20260318/000501_resume.pdf",
    "uploaded_by": {
      "role": "student",
      "id": 10001
    },
    "created_at": "2026-03-18T12:00:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：本接口为底座能力；学生简历上传和岗位文件导入可在业务接口中复用该能力。

### 3.3 `GET /api/v1/tasks/{task_id}`

用途：统一任务状态查询接口。

请求头：任一合法 Mock 头。

查询参数：无。

请求体：无。

成功响应字段：见 `TaskRunResponse`。

失败响应说明：

1. 未带任何 Mock 头时返回 `MOCK_HEADER_REQUIRED`
2. 任务不存在时返回 `TASK_NOT_FOUND`

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 3001,
    "task_type": "match_run",
    "status": "success",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c",
    "task_params": {
      "student_id": 10001,
      "intent_category_id": 101
    },
    "retry_count": 0,
    "error_msg": null,
    "started_at": "2026-03-18T12:50:00+08:00",
    "finished_at": "2026-03-18T12:51:30+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：管理端页面与学生端任务轮询统一复用该接口。

## 4. 学生端接口

### 4.1 `POST /api/v1/resume/upload`

用途：上传学生简历原文件。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | 支持 `pdf/doc/docx` |

成功响应字段：见 `ResumeFileResponse`。

失败响应说明：

1. 未传学生 Mock 头返回 `MOCK_HEADER_REQUIRED`
2. 同时传两个 Mock 头返回 `MOCK_HEADER_CONFLICT`
3. 文件类型不支持返回 `FILE_TYPE_NOT_SUPPORTED`

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "resume_file_id": 1,
    "student_id": 10001,
    "file_name": "resume.pdf",
    "file_type": "pdf",
    "storage_path": "uploads/resume/20260318/000001_resume.pdf",
    "parse_status": "uploaded",
    "created_at": "2026-03-18T12:00:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：不接受请求体中的 `student_id`。

### 4.2 `POST /api/v1/resume/parse`

用途：触发简历解析任务。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `resume_file_id` | integer | 是 | 简历文件 ID |
| `force_ocr` | boolean | 否 | 是否强制 OCR |

成功响应字段：任务响应结构。

失败响应说明：`VALIDATION_ERROR`、`NOT_FOUND`、`TASK_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 2001,
    "task_type": "resume_parse",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：`resume_file_id` 必须归属于当前学生。

### 4.3 `PUT /api/v1/student/profile`

用途：学生确认并保存画像数据。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：见 `StudentProfileSaveRequest`。

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `student_id` | integer | 学生 ID |
| `updated_at` | string | 更新时间 |

失败响应说明：`VALIDATION_ERROR`、`MOCK_HEADER_INVALID`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "student_id": 10001,
    "updated_at": "2026-03-18T12:20:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：`student_id` 必须与 Mock 头一致。

### 4.4 `POST /api/v1/student/profile/generate`

用途：生成学生画像评分、标签与 embedding。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `student_id` | integer | 是 | 必须与 `X-Mock-Student-Id` 一致 |

成功响应字段：见 `StudentProfileGenerateResultResponse`。

失败响应说明：`VALIDATION_ERROR`、`NOT_FOUND`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "student_id": 10001,
    "completeness_score": 88,
    "competitiveness_score": 76,
    "tags": ["后端开发", "数据分析基础"],
    "embedding_version": "text-embedding-v1",
    "profile_version": "v1"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：先保存画像，再触发生成。

### 4.5 `POST /api/v1/match/run`

用途：发起人岗匹配任务。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `student_id` | integer | 是 | 必须与 Mock 头一致 |
| `intent_category_id` | integer | 是 | 意向类别 ID |
| `top_k` | integer | 否 | 默认 10，允许范围 5-20 |

成功响应字段：任务响应结构。

失败响应说明：`VALIDATION_ERROR`、`TASK_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 3001,
    "task_type": "match_run",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：`top_k` 超出范围按校验错误处理，不自动截断。

### 4.6 `GET /api/v1/match/{match_id}`

用途：查询匹配结果。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体：无。

成功响应字段：见 `MatchResultResponse`。

失败响应说明：`NOT_FOUND`、`FORBIDDEN`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "id": 5001,
    "student_id": 10001,
    "intent_category_id": 101,
    "overall_score": 78.5,
    "dimension_scores": {
      "base": 80,
      "skill": 75,
      "potential": 82,
      "quality": 76
    },
    "gap_analysis": {
      "missing_skills": ["Redis", "系统设计"],
      "missing_experience": ["大型项目经验"],
      "qualification_gaps": []
    },
    "advice": {
      "short_term": ["补齐 Redis", "完善项目经历"],
      "mid_term": ["参与真实实习", "加强系统设计能力"],
      "long_term": ["向中高级岗位能力模型靠拢"]
    },
    "top_jobs": [],
    "created_at": "2026-03-18T13:00:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：仅允许查询当前学生自己的匹配结果。

### 4.7 `POST /api/v1/report/draft/generate`

用途：根据匹配结果生成可编辑报告草稿。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `student_id` | integer | 是 | 必须与 Mock 头一致 |
| `match_result_id` | integer | 是 | 匹配结果 ID |
| `template_version` | string | 否 | 默认 `v1` |

成功响应字段：见 `ReportDraftResponse`，可先返回草稿摘要。

失败响应说明：`NOT_FOUND`、`TASK_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "draft_id": 8001,
    "student_id": 10001,
    "match_result_id": 5001,
    "template_version": "v1",
    "version": "v1",
    "status": "draft",
    "editable_sections": [
      "student_overview",
      "intent_market_overview",
      "top_k_results",
      "gap_analysis",
      "career_paths",
      "action_plan_30_90_180"
    ],
    "content": {
      "cover": {},
      "table_of_contents": {},
      "student_overview": {},
      "intent_market_overview": {},
      "top_k_results": {},
      "gap_analysis": {},
      "career_paths": {},
      "action_plan_30_90_180": {},
      "appendix": {},
      "disclaimer": {
        "text": "本报告基于现有数据与模型生成，仅供参考。"
      }
    },
    "updated_at": "2026-03-18T13:10:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：生成草稿是导出 PDF 的前置步骤。

### 4.8 `GET /api/v1/report/draft/{draft_id}`

用途：获取报告草稿详情。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体：无。

成功响应字段：见 `ReportDraftResponse`。

失败响应说明：`REPORT_DRAFT_NOT_FOUND`、`FORBIDDEN`。

完整 JSON 示例：同 4.7。

约束说明：草稿必须保留固定免责声明章节，不允许删除。

### 4.9 `PUT /api/v1/report/draft/{draft_id}`

用途：编辑并保存报告草稿。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `content` | object | 是 | 局部或完整草稿内容 |

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `draft_id` | integer | 草稿 ID |
| `updated_at` | string | 更新时间 |
| `version` | string | 新版本号 |

失败响应说明：`REPORT_DRAFT_NOT_FOUND`、`VALIDATION_ERROR`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "draft_id": 8001,
    "updated_at": "2026-03-18T13:15:00+08:00",
    "version": "v2"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：固定免责声明内容只能回填同义说明，不允许置空或删除。

### 4.10 `POST /api/v1/report/export-pdf`

用途：基于报告草稿发起 PDF 导出任务。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `draft_id` | integer | 是 | 草稿 ID |

成功响应字段：任务响应结构。

失败响应说明：`REPORT_DRAFT_NOT_FOUND`、`REPORT_EXPORT_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 4001,
    "task_type": "report_export",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：导出来源必须是 `report_drafts`，不能绕过草稿直接生成 PDF。

### 4.11 `GET /api/v1/report/{report_id}`

用途：查询报告导出结果。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体：无。

成功响应字段：见 `ReportExportResponse`。

失败响应说明：`NOT_FOUND`、`FORBIDDEN`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "id": 6001,
    "student_id": 10001,
    "match_result_id": 5001,
    "draft_id": 8001,
    "pdf_path": "reports/20260318/report_6001.pdf",
    "download_url": "/api/v1/report/6001/file",
    "template_version": "v1",
    "disclaimer_text": "本报告基于现有数据与模型生成，仅供参考。",
    "created_at": "2026-03-18T13:20:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：报告一经导出，仍需保留与草稿版本的关联。

### 4.12 `GET /api/v1/report/{report_id}/file`

用途：下载已导出的 PDF 报告。

请求头：`X-Mock-Student-Id`

查询参数：无。

请求体：无。

成功响应字段：文件流，不使用 JSON 包装。

失败响应说明：`NOT_FOUND`、`FORBIDDEN`。

完整示例：返回 `application/pdf` 文件流。

约束说明：下载地址固定暴露为该接口，后端内部可用鉴权或签名 URL 实现。

## 5. 管理端接口

### 5.1 `POST /api/v1/admin/job-categories/import`

用途：批量导入岗位类别。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | 列格式：`category_code,category_name,parent_code` |

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `imported_count` | integer | 导入成功数量 |
| `skipped_count` | integer | 跳过数量 |

失败响应说明：`FILE_TYPE_NOT_SUPPORTED`、`VALIDATION_ERROR`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "imported_count": 120,
    "skipped_count": 0
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：`category_code` 必须全局唯一。

### 5.2 `GET /api/v1/admin/job-categories`

用途：获取岗位类别列表。

请求头：`X-Mock-Admin-Id`

查询参数：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `keyword` | string | 否 | 模糊搜索 |
| `parent_code` | string | 否 | 父类编码 |
| `is_active` | boolean | 否 | 是否启用 |
| `page` | integer | 否 | 默认 1 |
| `page_size` | integer | 否 | 默认 20 |

请求体：无。

成功响应字段：分页返回 `JobCategoryResponse`。

失败响应说明：`VALIDATION_ERROR`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "items": [
      {
        "id": 101,
        "category_code": "DEV_BACKEND",
        "category_name": "后端开发",
        "parent_code": "DEV",
        "description": "后端研发相关岗位",
        "sort_order": 10,
        "is_active": true,
        "created_at": "2026-03-18T11:00:00+08:00",
        "updated_at": "2026-03-18T11:00:00+08:00"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：分页结构统一，不另起新格式。

### 5.3 `POST /api/v1/admin/job-categories`

用途：新增岗位类别。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `category_code` | string | 是 | 唯一编码 |
| `category_name` | string | 是 | 类别名称 |
| `parent_code` | string | 否 | 父类编码 |
| `description` | string | 否 | 描述 |
| `sort_order` | integer | 否 | 默认 0 |
| `is_active` | boolean | 否 | 默认 true |

成功响应字段：见 `JobCategoryResponse`。

失败响应说明：`VALIDATION_ERROR`。

完整 JSON 示例：同列表对象。

约束说明：`parent_code` 可空，但若存在必须引用已知父类。

### 5.4 `PUT /api/v1/admin/job-categories/{category_id}`

用途：更新岗位类别。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：同 5.3。

成功响应字段：见 `JobCategoryResponse`。

失败响应说明：`NOT_FOUND`、`VALIDATION_ERROR`。

完整 JSON 示例：同列表对象。

约束说明：更新不改变 `category_code` 唯一性规则。

### 5.5 `DELETE /api/v1/admin/job-categories/{category_id}`

用途：停用岗位类别。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体：无。

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `category_id` | integer | 类别 ID |
| `is_active` | boolean | 固定返回 `false` |

失败响应说明：`NOT_FOUND`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "category_id": 101,
    "is_active": false
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：逻辑删除，不物理删除历史数据。

### 5.6 `POST /api/v1/admin/jobs/import`

用途：上传岗位数据文件并创建导入批次。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `file` | file | 是 | 支持 `xls/xlsx/csv` |

成功响应字段：见 `JobImportBatchResponse` 的批次摘要。

失败响应说明：`FILE_TYPE_NOT_SUPPORTED`、`VALIDATION_ERROR`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "batch_id": 7001,
    "status": "created",
    "source_file": "jobs.xlsx",
    "total_rows": 0,
    "valid_rows": 0,
    "dup_rows": 0,
    "error_rows": 0,
    "created_at": "2026-03-18T11:30:00+08:00",
    "finished_at": null
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：创建批次后再进入解析流程。

### 5.7 `GET /api/v1/admin/jobs/import/{batch_id}`

用途：查询导入批次状态与统计。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体：无。

成功响应字段：见 `JobImportBatchResponse`。

失败响应说明：`NOT_FOUND`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "batch_id": 7001,
    "status": "llm_parsing",
    "source_file": "jobs.xlsx",
    "total_rows": 1000,
    "valid_rows": 920,
    "dup_rows": 50,
    "error_rows": 30,
    "created_at": "2026-03-18T11:30:00+08:00",
    "finished_at": null
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：状态机必须使用固定枚举。

### 5.8 `POST /api/v1/admin/jobs/parse`

用途：触发指定批次岗位解析。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `batch_id` | integer | 是 | 批次 ID |
| `batch_size` | integer | 否 | 默认 20 |

成功响应字段：任务响应结构。

失败响应说明：`NOT_FOUND`、`TASK_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 7002,
    "task_type": "job_parse",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：批大小仅允许正整数。

### 5.9 `POST /api/v1/admin/jobs/profile/build`

用途：构建岗位画像与类别向量。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `category_ids` | array | 是 | 类别 ID 列表 |
| `sample_size` | integer | 否 | 抽样条数 |
| `force_rebuild` | boolean | 否 | 是否强制重建 |

成功响应字段：任务响应结构。

失败响应说明：`VALIDATION_ERROR`、`TASK_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 7101,
    "task_type": "job_profile_build",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：至少传 1 个类别 ID。

### 5.10 `POST /api/v1/admin/graph/rebuild`

用途：重建岗位图谱。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `category_ids` | array | 是 | 类别 ID 列表 |
| `rebuild_mode` | string | 否 | `incremental/full` |

成功响应字段：任务响应结构。

失败响应说明：`VALIDATION_ERROR`、`TASK_FAILED`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "task_id": 7201,
    "task_type": "graph_rebuild",
    "status": "pending",
    "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：图名称固定为 `career_graph`。

### 5.11 `GET /api/v1/admin/review-queue`

用途：查询人工复核队列。

请求头：`X-Mock-Admin-Id`

查询参数：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `review_status` | string | 否 | 固定复核状态 |
| `record_type` | string | 否 | 记录类型 |
| `page` | integer | 否 | 默认 1 |
| `page_size` | integer | 否 | 默认 20 |

请求体：无。

成功响应字段：分页返回 `ReviewQueueItemResponse`。

失败响应说明：`VALIDATION_ERROR`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "items": [
      {
        "record_id": 90001,
        "record_type": "job_raw_record",
        "batch_id": 7001,
        "job_code": "JOB_0001",
        "job_name": "后端开发工程师",
        "company_name": "某科技公司",
        "parse_status": "failed",
        "parse_confidence": 0.42,
        "review_status": "pending",
        "error_msg": "文本噪声过高",
        "created_at": "2026-03-18T12:40:00+08:00"
      }
    ],
    "total": 1,
    "page": 1,
    "page_size": 20
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：前端展示字段应直接复用此响应，不再另造结构。

### 5.12 `POST /api/v1/admin/review-queue/{record_id}/approve`

用途：复核通过。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `review_comment` | string | 否 | 复核说明 |

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `record_id` | integer | 记录 ID |
| `review_status` | string | 固定 `approved` |
| `reviewed_at` | string | 复核时间 |

失败响应说明：`NOT_FOUND`、`REVIEW_CONFLICT`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "record_id": 90001,
    "review_status": "approved",
    "reviewed_at": "2026-03-18T12:50:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：所有复核动作必须写入审计日志。

### 5.13 `POST /api/v1/admin/review-queue/{record_id}/reject`

用途：复核驳回。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：同 5.12。

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `record_id` | integer | 记录 ID |
| `review_status` | string | 固定 `rejected` |
| `reviewed_at` | string | 复核时间 |

失败响应说明：`NOT_FOUND`、`REVIEW_CONFLICT`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "record_id": 90001,
    "review_status": "rejected",
    "reviewed_at": "2026-03-18T12:52:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：驳回后可重新进入修订流程。

### 5.14 `POST /api/v1/admin/review-queue/{record_id}/revise`

用途：修订后通过。

请求头：`X-Mock-Admin-Id`

查询参数：无。

请求体字段：

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `review_comment` | string | 否 | 复核说明 |
| `job_patch` | object | 是 | 人工修订后的字段补丁 |

成功响应字段：

| 字段 | 类型 | 说明 |
| --- | --- | --- |
| `record_id` | integer | 记录 ID |
| `review_status` | string | 固定 `revised_approved` |
| `reviewed_at` | string | 复核时间 |

失败响应说明：`NOT_FOUND`、`REVIEW_CONFLICT`。

完整 JSON 示例：

```json
{
  "code": "OK",
  "message": "success",
  "data": {
    "record_id": 90001,
    "review_status": "revised_approved",
    "reviewed_at": "2026-03-18T12:55:00+08:00"
  },
  "trace_id": "b6efb4b4191f49e6a4c5cc4d35ab8e1c"
}
```

约束说明：`job_patch` 只允许覆盖明确可修订的岗位字段。

## 6. 对齐说明

1. 本文档已吸收原独立 Schema 文档中的公共 JSON 结构、枚举和示例，不再维护独立 `公共JSON Schema定义.md`。
2. `report_drafts` 是报告编辑链路的必需承接对象；`report_exports` 仅承接最终 PDF 产物。
3. Mock 规则、报告结构、任务状态和错误码在本文件、需求文档、联调约定、数据库文档中必须保持一致。
