import axios, { type AxiosRequestConfig } from 'axios'

export type MockRole = 'student' | 'admin' | 'none'
export type AuthenticatedMockRole = Exclude<MockRole, 'none'>
export type TaskStatus = 'pending' | 'running' | 'success' | 'retrying' | 'failed'

export interface ApiEnvelope<T> {
  code: string
  message: string
  data: T
  trace_id: string | null
}

export interface ApiErrorDetail {
  field: string
  reason: string
}

export interface HealthData {
  status: string
  app_name: string
  app_version: string
  environment: string
}

export interface TaskData {
  task_id: number
  task_type: string
  status: TaskStatus
  trace_id: string | null
  task_params: Record<string, unknown>
  retry_count: number
  error_msg: string | null
  started_at: string | null
  finished_at: string | null
}

export interface ResumeUploadData {
  resume_file_id: number
  student_id: number
  file_name: string
  file_type: string
  storage_path: string
  parse_status: string
  created_at: string
}

export interface ResumeParseTaskData {
  task_id: number
  task_type: string
  status: string
  trace_id: string | null
}

export interface ResumeParseResultData {
  task_id: number
  parse_status: string
  parsed_profile: Record<string, unknown>
  field_suggestions: Array<{
    field: string
    current_value: string
    suggested_value: string
  }>
}

export interface StudentContact {
  contact_type: '手机号' | '邮箱' | '微信' | 'QQ'
  contact_value: string
  is_primary: boolean
}

export interface StudentProfileSaveRequest {
  student_id: number
  name: string
  age: number
  school_name: string
  degree_level: '大专以下' | '大专' | '本科' | '硕士' | '博士及以上'
  major: string
  gpa_value: number | null
  gpa_scale: 4.0 | 5.0 | null
  contacts: StudentContact[]
  intent_category_ids: number[]
  current_city: string
  local_only: boolean
  expected_salary_min_month: number | null
  expected_salary_max_month: number | null
  optional_fields: {
    skills?: string[]
    certificates?: string[]
    awards?: string[]
    projects?: string[]
    internships?: string[]
    researches?: string[]
  }
}

export interface StudentProfileSaveData {
  student_id: number
  profile_version: string
  updated_at: string
}

export interface StudentProfileGenerateData {
  student_id: number
  profile_version: string
  completeness_score: number
  competitiveness_score: number
  competitiveness_breakdown: Record<string, number>
  tags: string[]
  embedding_version: string
  score_history_id: number
  updated_at: string
}

export interface StudentScoreHistoryItem {
  history_id: number
  profile_version: string
  completeness_score: number
  competitiveness_score: number
  competitiveness_breakdown: Record<string, number>
  created_at: string
}

export interface StudentScoreHistoryPage {
  items: StudentScoreHistoryItem[]
  total: number
  page: number
  page_size: number
}

export interface MatchRunTaskData {
  task_id: number
  task_type: string
  status: string
  trace_id: string | null
  match_id: number
}

export interface MatchResultData {
  id: number
  student_id: number
  intent_category_id: number
  overall_score: number
  dimension_scores: Record<string, number>
  gap_analysis: {
    core_missing_skills: string[]
    salary_gap_status: string
    city_constraint: boolean
  }
  advice: {
    short_term: string[]
    mid_term: string[]
    long_term: string[]
  }
  top_jobs: Array<{
    job_id: number
    job_name: string
    company_name: string
    city: string
    salary_min_month: number
    salary_max_month: number
    category_id: number
    match_score: number
    matched_skills: string[]
    missing_skills: string[]
    reason: string
  }>
  created_at: string
}

export interface ApiRequestConfig<T = unknown> extends AxiosRequestConfig<T> {
  mockRole?: MockRole
}

export class ApiError extends Error {
  code: string
  traceId: string | null
  details: ApiErrorDetail[]
  status?: number

  constructor(params: {
    code: string
    message: string
    traceId?: string | null
    details?: ApiErrorDetail[]
    status?: number
  }) {
    super(params.message)
    this.name = 'ApiError'
    this.code = params.code
    this.traceId = params.traceId ?? null
    this.details = params.details ?? []
    this.status = params.status
  }
}

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1'
const DEFAULT_STUDENT_ID = import.meta.env.VITE_MOCK_STUDENT_ID ?? '10001'
const DEFAULT_ADMIN_ID = import.meta.env.VITE_MOCK_ADMIN_ID ?? '90001'

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 10000,
  headers: {
    Accept: 'application/json',
  },
})

function buildMockHeaders(mockRole: MockRole): Record<string, string> {
  if (mockRole === 'student') {
    return { 'X-Mock-Student-Id': DEFAULT_STUDENT_ID }
  }

  if (mockRole === 'admin') {
    return { 'X-Mock-Admin-Id': DEFAULT_ADMIN_ID }
  }

  return {}
}

function unwrapEnvelope<T>(payload: ApiEnvelope<T>): T {
  if (payload.code !== 'OK') {
    throw new ApiError({
      code: payload.code,
      message: payload.message,
      traceId: payload.trace_id,
    })
  }

  return payload.data
}

function normalizeApiError(error: unknown): ApiError {
  if (error instanceof ApiError) {
    return error
  }

  if (axios.isAxiosError(error)) {
    const responsePayload = error.response?.data as
      | { code?: string; message?: string; trace_id?: string | null; details?: ApiErrorDetail[] }
      | undefined

    if (responsePayload?.code) {
      return new ApiError({
        code: responsePayload.code,
        message: responsePayload.message ?? 'request failed',
        traceId: responsePayload.trace_id ?? null,
        details: responsePayload.details ?? [],
        status: error.response?.status,
      })
    }

    return new ApiError({
      code: 'NETWORK_ERROR',
      message: error.message || 'network error',
      status: error.response?.status,
    })
  }

  return new ApiError({
    code: 'UNKNOWN_ERROR',
    message: error instanceof Error ? error.message : 'unknown error',
  })
}

export async function apiRequest<T>(config: ApiRequestConfig = {}): Promise<T> {
  const { mockRole = 'none', headers, ...rest } = config

  try {
    const response = await apiClient.request<ApiEnvelope<T>>({
      ...rest,
      headers: {
        ...buildMockHeaders(mockRole),
        ...(headers ?? {}),
      },
    })

    return unwrapEnvelope(response.data)
  } catch (error) {
    throw normalizeApiError(error)
  }
}

export function getHealth() {
  return apiRequest<HealthData>({
    method: 'GET',
    url: '/health',
  })
}

export function getTask(taskId: number, mockRole: AuthenticatedMockRole) {
  return apiRequest<TaskData>({
    method: 'GET',
    url: `/tasks/${taskId}`,
    mockRole,
  })
}

export function uploadResume(file: File) {
  const formData = new FormData()
  formData.append('file', file)

  return apiRequest<ResumeUploadData>({
    method: 'POST',
    url: '/resume/upload',
    mockRole: 'student',
    data: formData,
  })
}

export function startResumeParse(resumeFileId: number) {
  return apiRequest<ResumeParseTaskData>({
    method: 'POST',
    url: '/resume/parse',
    mockRole: 'student',
    data: {
      resume_file_id: resumeFileId,
    },
  })
}

export function getResumeParseResult(taskId: number) {
  return apiRequest<ResumeParseResultData>({
    method: 'GET',
    url: `/resume/parse/result/${taskId}`,
    mockRole: 'student',
  })
}

export function saveStudentProfile(payload: StudentProfileSaveRequest) {
  return apiRequest<StudentProfileSaveData>({
    method: 'PUT',
    url: '/student/profile',
    mockRole: 'student',
    data: payload,
  })
}

export function generateStudentProfile(studentId: number) {
  return apiRequest<StudentProfileGenerateData>({
    method: 'POST',
    url: '/student/profile/generate',
    mockRole: 'student',
    data: {
      student_id: studentId,
    },
  })
}

export function listStudentScoreHistories(page = 1, pageSize = 20) {
  return apiRequest<StudentScoreHistoryPage>({
    method: 'GET',
    url: '/student/profile/score-histories',
    mockRole: 'student',
    params: {
      page,
      page_size: pageSize,
    },
  })
}

export function runMatch(studentId: number, topK = 10) {
  return apiRequest<MatchRunTaskData>({
    method: 'POST',
    url: '/match/run',
    mockRole: 'student',
    data: {
      student_id: studentId,
      top_k: topK,
    },
  })
}

export function getMatchResult(matchId: number) {
  return apiRequest<MatchResultData>({
    method: 'GET',
    url: `/match/${matchId}`,
    mockRole: 'student',
  })
}

export async function pollTask(
  taskId: number,
  mockRole: AuthenticatedMockRole,
  options: {
    intervalMs?: number
    timeoutMs?: number
  } = {},
) {
  const intervalMs = options.intervalMs ?? 1500
  const timeoutMs = options.timeoutMs ?? 15000
  const startedAt = Date.now()

  while (Date.now() - startedAt < timeoutMs) {
    const task = await getTask(taskId, mockRole)

    if (task.status === 'success' || task.status === 'failed') {
      return task
    }

    await new Promise((resolve) => window.setTimeout(resolve, intervalMs))
  }

  throw new ApiError({
    code: 'TASK_POLL_TIMEOUT',
    message: 'task polling timed out',
  })
}
