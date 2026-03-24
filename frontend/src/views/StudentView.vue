<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'

import BaseStatusBanner from '../components/BaseStatusBanner.vue'
import {
  ApiError,
  generateStudentProfile,
  getMatchResult,
  getResumeParseResult,
  listStudentScoreHistories,
  runMatch,
  saveStudentProfile,
  startResumeParse,
  uploadResume,
  type MatchResultData,
  type StudentScoreHistoryItem,
} from '../lib/api'

const STUDENT_ID = Number(import.meta.env.VITE_MOCK_STUDENT_ID ?? '10001')

type DegreeLevel = '大专以下' | '大专' | '本科' | '硕士' | '博士及以上'
type ContactType = '手机号' | '邮箱' | '微信' | 'QQ'

const form = reactive({
  student_id: STUDENT_ID,
  name: '',
  age: 21,
  school_name: '',
  degree_level: '本科' as DegreeLevel,
  major: '',
  gpa_value_raw: '',
  gpa_scale_raw: '',
  contact_type: '邮箱' as ContactType,
  contact_value: '',
  intent_category_ids_raw: '101',
  current_city: '',
  local_only: true,
  expected_salary_min_month_raw: '',
  expected_salary_max_month_raw: '',
  skills_raw: '',
  certificates_raw: '',
  awards_raw: '',
  projects_raw: '',
  internships_raw: '',
  researches_raw: '',
})

const selectedResumeFile = ref<File | null>(null)
const uploadedResume = ref<{
  resume_file_id: number
  file_name: string
  parse_status: string
} | null>(null)
const parseTaskId = ref<number | null>(null)
const parseSuggestions = ref<Array<{ field: string; suggested_value: string }>>([])

const uploading = ref(false)
const parsing = ref(false)
const saving = ref(false)
const generating = ref(false)
const matching = ref(false)
const statusMessage = ref('请填写信息后保存或生成画像。')
const statusTone = ref<'info' | 'success' | 'warning' | 'danger'>('info')
const latestScores = ref<{
  completeness_score: number
  competitiveness_score: number
  competitiveness_breakdown: Record<string, number>
  tags: string[]
  profile_version: string
} | null>(null)
const histories = ref<StudentScoreHistoryItem[]>([])
const historyLoading = ref(false)
const latestMatchResult = ref<MatchResultData | null>(null)

function splitCsv(value: string): string[] {
  return value
    .split(/[,，\n]/)
    .map((item) => item.trim())
    .filter(Boolean)
}

function parseOptionalNumber(raw: string): number | null {
  if (!raw.trim()) {
    return null
  }
  const parsed = Number(raw)
  return Number.isFinite(parsed) ? parsed : null
}

function parseGpaScale(raw: string): 4.0 | 5.0 | null {
  if (!raw) {
    return null
  }
  if (raw === '4.0') {
    return 4.0
  }
  if (raw === '5.0') {
    return 5.0
  }
  return null
}

const intentCategoryIds = computed(() => {
  return splitCsv(form.intent_category_ids_raw)
    .map((item) => Number(item))
    .filter((item) => Number.isInteger(item) && item > 0)
})

const savePayload = computed(() => ({
  student_id: form.student_id,
  name: form.name.trim(),
  age: Number(form.age),
  school_name: form.school_name.trim(),
  degree_level: form.degree_level,
  major: form.major.trim(),
  gpa_value: parseOptionalNumber(form.gpa_value_raw),
  gpa_scale: parseGpaScale(form.gpa_scale_raw),
  contacts: [
    {
      contact_type: form.contact_type,
      contact_value: form.contact_value.trim(),
      is_primary: true,
    },
  ],
  intent_category_ids: intentCategoryIds.value,
  current_city: form.current_city.trim(),
  local_only: form.local_only,
  expected_salary_min_month: parseOptionalNumber(form.expected_salary_min_month_raw),
  expected_salary_max_month: parseOptionalNumber(form.expected_salary_max_month_raw),
  optional_fields: {
    skills: splitCsv(form.skills_raw),
    certificates: splitCsv(form.certificates_raw),
    awards: splitCsv(form.awards_raw),
    projects: splitCsv(form.projects_raw),
    internships: splitCsv(form.internships_raw),
    researches: splitCsv(form.researches_raw),
  },
}))

function mapApiError(error: unknown): string {
  if (!(error instanceof ApiError)) {
    return '请求失败，请稍后重试。'
  }

  const mapping: Record<string, string> = {
    VALIDATION_ERROR: '表单校验失败，请检查必填项和格式。',
    FORBIDDEN: '当前用户无权限提交该学生信息。',
    NOT_FOUND: '目标数据不存在，请确认是否先完成上传或保存。',
    MOCK_HEADER_REQUIRED: '缺少学生身份信息，请检查 Mock 头。',
    MOCK_HEADER_INVALID: '学生身份信息格式错误。',
    FILE_TOO_LARGE: '文件过大，请压缩后重试。',
    FILE_TYPE_NOT_SUPPORTED: '文件格式不支持，请上传 pdf/doc/docx。',
    NETWORK_ERROR: '网络异常，请检查后端服务连接。',
    TASK_POLL_TIMEOUT: '任务轮询超时，请重试。',
  }

  return mapping[error.code] ?? `${error.message}${error.traceId ? `（trace_id: ${error.traceId}）` : ''}`
}

async function refreshHistories() {
  historyLoading.value = true
  try {
    const page = await listStudentScoreHistories(1, 20)
    histories.value = page.items
  } catch (error) {
    statusTone.value = 'warning'
    statusMessage.value = `历史评分加载失败：${mapApiError(error)}`
  } finally {
    historyLoading.value = false
  }
}

function onResumeFileChange(event: Event) {
  const target = event.target as HTMLInputElement
  const file = target.files?.[0] ?? null
  selectedResumeFile.value = file
}

async function onUploadResume() {
  if (!selectedResumeFile.value) {
    statusTone.value = 'warning'
    statusMessage.value = '请先选择简历文件。'
    return
  }

  uploading.value = true
  try {
    const result = await uploadResume(selectedResumeFile.value)
    uploadedResume.value = {
      resume_file_id: result.resume_file_id,
      file_name: result.file_name,
      parse_status: result.parse_status,
    }
    statusTone.value = 'success'
    statusMessage.value = `简历上传成功：${result.file_name}`
  } catch (error) {
    statusTone.value = 'danger'
    statusMessage.value = `简历上传失败：${mapApiError(error)}`
  } finally {
    uploading.value = false
  }
}

async function onStartParse() {
  if (!uploadedResume.value) {
    statusTone.value = 'warning'
    statusMessage.value = '请先上传简历再开始解析。'
    return
  }

  parsing.value = true
  try {
    const task = await startResumeParse(uploadedResume.value.resume_file_id)
    parseTaskId.value = task.task_id

    let attempts = 0
    while (attempts < 20) {
      attempts += 1
      const result = await getResumeParseResult(task.task_id)
      if (result.parse_status === 'parsed') {
        applyParsedProfile(result.parsed_profile)
        parseSuggestions.value = (result.field_suggestions || []).map((item) => ({
          field: item.field,
          suggested_value: item.suggested_value,
        }))
        statusTone.value = 'success'
        statusMessage.value = '简历解析完成，已回填到表单。'
        parsing.value = false
        return
      }
      await new Promise((resolve) => window.setTimeout(resolve, 1000))
    }

    throw new ApiError({ code: 'TASK_POLL_TIMEOUT', message: 'task polling timed out' })
  } catch (error) {
    statusTone.value = 'danger'
    statusMessage.value = `简历解析失败：${mapApiError(error)}`
    parsing.value = false
  }
}

function applyParsedProfile(profile: Record<string, unknown>) {
  const parsedName = String(profile.name ?? '').trim()
  if (!form.name && parsedName) {
    form.name = parsedName
  }

  const parsedAge = Number(profile.age ?? 0)
  if (!Number.isNaN(parsedAge) && parsedAge > 0 && !form.age) {
    form.age = parsedAge
  }

  const parsedSchool = String(profile.school_name ?? '').trim()
  if (!form.school_name && parsedSchool) {
    form.school_name = parsedSchool
  }

  const parsedDegree = String(profile.degree_level ?? '')
  if (!form.degree_level && parsedDegree) {
    form.degree_level = parsedDegree as DegreeLevel
  }

  const parsedMajor = String(profile.major ?? '').trim()
  if (!form.major && parsedMajor) {
    form.major = parsedMajor
  }

  const parsedGpaValue = Number(profile.gpa_value)
  if (!form.gpa_value_raw && Number.isFinite(parsedGpaValue) && parsedGpaValue > 0) {
    form.gpa_value_raw = String(parsedGpaValue)
  }

  const parsedGpaScale = Number(profile.gpa_scale)
  if (!form.gpa_scale_raw && (parsedGpaScale === 4 || parsedGpaScale === 5)) {
    form.gpa_scale_raw = parsedGpaScale.toFixed(1)
  }

  const contacts = Array.isArray(profile.contacts) ? profile.contacts : []
  if (!form.contact_value && contacts.length > 0) {
    const first = contacts[0] as Record<string, unknown>
    form.contact_type = String(first.contact_type || '邮箱') as ContactType
    form.contact_value = String(first.contact_value || '')
  }

  const optionalFields = (profile.optional_fields as Record<string, unknown>) || {}
  const skills = Array.isArray(optionalFields.skills) ? optionalFields.skills : []
  if (!form.skills_raw && skills.length > 0) {
    form.skills_raw = skills.map((item) => String(item)).join(',')
  }

  const projects = Array.isArray(optionalFields.projects) ? optionalFields.projects : []
  if (!form.projects_raw && projects.length > 0) {
    form.projects_raw = projects.map((item) => String(item)).join(',')
  }
}

function applySuggestionOverwrite(field: string, value: string) {
  if (field === 'major') {
    form.major = value
    return
  }

  if (field === 'skills') {
    form.skills_raw = value
    return
  }
}

async function copySuggestion(value: string) {
  try {
    await navigator.clipboard.writeText(value)
    statusTone.value = 'success'
    statusMessage.value = '建议值已复制到剪贴板。'
  } catch {
    statusTone.value = 'warning'
    statusMessage.value = '复制失败，请手动复制。'
  }
}

async function onSave() {
  saving.value = true
  try {
    const result = await saveStudentProfile(savePayload.value)
    statusTone.value = 'success'
    statusMessage.value = `保存成功，画像版本 ${result.profile_version}，更新时间 ${result.updated_at}`
  } catch (error) {
    statusTone.value = 'danger'
    statusMessage.value = `保存失败：${mapApiError(error)}`
  } finally {
    saving.value = false
  }
}

async function onGenerate() {
  generating.value = true
  try {
    await saveStudentProfile(savePayload.value)
    const result = await generateStudentProfile(form.student_id)
    latestScores.value = {
      completeness_score: result.completeness_score,
      competitiveness_score: result.competitiveness_score,
      competitiveness_breakdown: result.competitiveness_breakdown,
      tags: result.tags,
      profile_version: result.profile_version,
    }
    statusTone.value = 'success'
    statusMessage.value = `生成成功，画像版本 ${result.profile_version}，已写入历史记录 #${result.score_history_id}`
    await refreshHistories()
  } catch (error) {
    statusTone.value = 'danger'
    statusMessage.value = `生成失败：${mapApiError(error)}`
  } finally {
    generating.value = false
  }
}

async function onRunMatch() {
  matching.value = true
  try {
    const task = await runMatch(form.student_id, 10)
    const result = await getMatchResult(task.match_id)
    latestMatchResult.value = result
    statusTone.value = 'success'
    statusMessage.value = `匹配完成，返回 ${result.top_jobs.length} 条岗位结果。`
  } catch (error) {
    statusTone.value = 'danger'
    statusMessage.value = `人岗匹配失败：${mapApiError(error)}`
  } finally {
    matching.value = false
  }
}

onMounted(async () => {
  await refreshHistories()
})
</script>

<template>
  <div class="stack">
    <BaseStatusBanner
      title="学生信息上传与画像生成"
      description="支持单份简历上传、点击开始解析并回填表单。新增字段：所在城市（必填）、是否仅本地公司（必填）、期望薪资（选填）。"
      tone="info"
    />

    <BaseStatusBanner
      title="状态"
      :description="statusMessage"
      :tone="statusTone"
    />

    <section class="panel">
      <p class="eyebrow">Resume</p>
      <div class="section-head">
        <h2>简历上传与解析</h2>
        <p>上传文件用于辅助填写表单。若同名字段已有内容，可使用“覆盖/复制”手动处理建议值。</p>
      </div>

      <div class="resume-row">
        <input type="file" accept=".pdf,.doc,.docx" @change="onResumeFileChange" />
        <button class="btn" :disabled="uploading || parsing" @click="onUploadResume">
          {{ uploading ? '上传中...' : '上传简历' }}
        </button>
        <button class="btn" :disabled="parsing || !uploadedResume" @click="onStartParse">
          {{ parsing ? '解析中...' : '开始解析' }}
        </button>
      </div>

      <p class="section-note" v-if="uploadedResume">
        当前简历：{{ uploadedResume.file_name }}（ID: {{ uploadedResume.resume_file_id }}）
      </p>
      <p class="section-note" v-if="parseTaskId">解析任务 ID：{{ parseTaskId }}</p>

      <div class="suggestion-list" v-if="parseSuggestions.length">
        <h3>解析建议</h3>
        <div class="suggestion-item" v-for="item in parseSuggestions" :key="item.field">
          <span>{{ item.field }}: {{ item.suggested_value }}</span>
          <div class="suggestion-actions">
            <button class="btn" @click="applySuggestionOverwrite(item.field, item.suggested_value)">直接覆盖</button>
            <button class="btn" @click="copySuggestion(item.suggested_value)">复制</button>
          </div>
        </div>
      </div>
    </section>

    <section class="panel">
      <p class="eyebrow">Profile Form</p>
      <div class="section-head">
        <h2>信息上传表单</h2>
        <p>支持手动填写；解析成功后会尝试填充空字段。</p>
      </div>

      <div class="form-grid">
        <label class="field">
          <span>姓名（必填）</span>
          <input v-model="form.name" type="text" />
        </label>

        <label class="field">
          <span>年龄（必填）</span>
          <input v-model.number="form.age" type="number" min="15" max="49" />
        </label>

        <label class="field">
          <span>学校全称（必填）</span>
          <input v-model="form.school_name" type="text" />
        </label>

        <label class="field">
          <span>学历层次（必填）</span>
          <select v-model="form.degree_level">
            <option value="大专以下">大专以下</option>
            <option value="大专">大专</option>
            <option value="本科">本科</option>
            <option value="硕士">硕士</option>
            <option value="博士及以上">博士及以上</option>
          </select>
        </label>

        <label class="field">
          <span>专业（必填）</span>
          <input v-model="form.major" type="text" />
        </label>

        <label class="field">
          <span>GPA（选填）</span>
          <input v-model="form.gpa_value_raw" type="number" step="0.01" min="0" max="5" />
        </label>

        <label class="field">
          <span>GPA制度（选填）</span>
          <select v-model="form.gpa_scale_raw">
            <option value="">自动判断</option>
            <option value="4.0">4.0</option>
            <option value="5.0">5.0</option>
          </select>
        </label>

        <label class="field">
          <span>联系方式类型（必填）</span>
          <select v-model="form.contact_type">
            <option value="手机号">手机号</option>
            <option value="邮箱">邮箱</option>
            <option value="微信">微信</option>
            <option value="QQ">QQ</option>
          </select>
        </label>

        <label class="field">
          <span>联系方式值（必填）</span>
          <input v-model="form.contact_value" type="text" />
        </label>

        <label class="field">
          <span>意向类别ID（必填，逗号分隔）</span>
          <input v-model="form.intent_category_ids_raw" type="text" />
        </label>

        <label class="field">
          <span>所在城市（必填）</span>
          <input v-model="form.current_city" type="text" />
        </label>

        <label class="field checkbox-field">
          <span>是否只选择在本城市的公司（必填）</span>
          <input v-model="form.local_only" type="checkbox" />
        </label>

        <label class="field">
          <span>期望薪资下限（选填，月薪）</span>
          <input v-model="form.expected_salary_min_month_raw" type="number" min="1" />
        </label>

        <label class="field">
          <span>期望薪资上限（选填，月薪）</span>
          <input v-model="form.expected_salary_max_month_raw" type="number" min="1" />
        </label>

        <label class="field full">
          <span>技能（选填，逗号分隔）</span>
          <input v-model="form.skills_raw" type="text" />
        </label>

        <label class="field full">
          <span>证书（选填，逗号分隔）</span>
          <input v-model="form.certificates_raw" type="text" />
        </label>

        <label class="field full">
          <span>竞赛获奖（选填，逗号分隔）</span>
          <input v-model="form.awards_raw" type="text" />
        </label>

        <label class="field full">
          <span>项目经历（选填，逗号分隔）</span>
          <input v-model="form.projects_raw" type="text" />
        </label>

        <label class="field full">
          <span>实习经历（选填，逗号分隔）</span>
          <input v-model="form.internships_raw" type="text" />
        </label>

        <label class="field full">
          <span>科研经历（选填，逗号分隔）</span>
          <input v-model="form.researches_raw" type="text" />
        </label>
      </div>

      <div class="actions-row">
        <button class="btn" :disabled="saving || generating || matching" @click="onSave">
          {{ saving ? '保存中...' : '保存' }}
        </button>
        <button class="btn primary" :disabled="saving || generating || matching" @click="onGenerate">
          {{ generating ? '生成中...' : '生成画像' }}
        </button>
        <button class="btn" :disabled="saving || generating || matching" @click="onRunMatch">
          {{ matching ? '匹配中...' : '发起匹配（Top10）' }}
        </button>
      </div>
    </section>

    <section class="panel" v-if="latestScores">
      <p class="eyebrow">Latest Result</p>
      <div class="section-head">
        <h2>最新画像评分</h2>
        <p>版本：{{ latestScores.profile_version }}</p>
      </div>

      <div class="score-grid">
        <article class="score-card">
          <h3>完整度</h3>
          <p>{{ latestScores.completeness_score }}</p>
        </article>
        <article class="score-card">
          <h3>竞争力</h3>
          <p>{{ latestScores.competitiveness_score }}</p>
        </article>
      </div>

      <p class="section-note">分项：{{ JSON.stringify(latestScores.competitiveness_breakdown) }}</p>
      <p class="section-note">标签：{{ latestScores.tags.join(' / ') }}</p>
    </section>

    <section class="panel" v-if="latestMatchResult">
      <p class="eyebrow">Match Result</p>
      <div class="section-head">
        <h2>人岗匹配结果（Mock Top10）</h2>
        <p>匹配结果 ID：{{ latestMatchResult.id }}，综合分：{{ latestMatchResult.overall_score }}</p>
      </div>

      <p class="section-note">四维评分：{{ JSON.stringify(latestMatchResult.dimension_scores) }}</p>
      <p class="section-note">差距分析：{{ JSON.stringify(latestMatchResult.gap_analysis) }}</p>

      <div class="table-wrap" v-if="latestMatchResult.top_jobs.length">
        <table class="data-table">
          <thead>
            <tr>
              <th>岗位</th>
              <th>公司</th>
              <th>城市</th>
              <th>薪资范围</th>
              <th>匹配分</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="job in latestMatchResult.top_jobs" :key="job.job_id">
              <td>{{ job.job_name }}</td>
              <td>{{ job.company_name }}</td>
              <td>{{ job.city }}</td>
              <td>{{ job.salary_min_month }} - {{ job.salary_max_month }}</td>
              <td>{{ job.match_score }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <p class="section-note">短期建议：{{ latestMatchResult.advice.short_term.join('；') }}</p>
    </section>

    <section class="panel">
      <p class="eyebrow">History</p>
      <div class="section-head">
        <h2>评分历史（最近20条）</h2>
        <p v-if="historyLoading">加载中...</p>
      </div>

      <div class="table-wrap" v-if="histories.length">
        <table class="data-table">
          <thead>
            <tr>
              <th>记录ID</th>
              <th>画像版本</th>
              <th>完整度</th>
              <th>竞争力</th>
              <th>生成时间</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in histories" :key="item.history_id">
              <td>{{ item.history_id }}</td>
              <td>{{ item.profile_version }}</td>
              <td>{{ item.completeness_score }}</td>
              <td>{{ item.competitiveness_score }}</td>
              <td>{{ item.created_at }}</td>
            </tr>
          </tbody>
        </table>
      </div>
      <p v-else class="section-note">暂无评分历史，先点击“生成画像”。</p>
    </section>
  </div>
</template>

<style scoped>
.form-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
}

.field {
  display: grid;
  gap: 6px;
}

.field span {
  font-size: 13px;
  font-weight: 600;
  color: #4a617c;
}

.field input,
.field select {
  width: 100%;
  border: 1px solid rgba(18, 32, 51, 0.12);
  border-radius: 12px;
  padding: 10px 12px;
  background: #fff;
}

.field.full {
  grid-column: 1 / -1;
}

.checkbox-field {
  align-content: end;
}

.checkbox-field input {
  width: 20px;
  height: 20px;
}

.resume-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  align-items: center;
}

.suggestion-list {
  margin-top: 12px;
  display: grid;
  gap: 8px;
}

.suggestion-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  border: 1px solid rgba(18, 32, 51, 0.1);
  border-radius: 10px;
  padding: 8px 10px;
}

.suggestion-actions {
  display: flex;
  gap: 8px;
}

.actions-row {
  margin-top: 18px;
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.btn {
  border: 1px solid rgba(18, 32, 51, 0.14);
  background: #fff;
  color: #122033;
  border-radius: 10px;
  padding: 10px 18px;
  cursor: pointer;
}

.btn.primary {
  background: linear-gradient(135deg, #0b6fa4, #0f97a6);
  color: #fff;
  border: none;
}

.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.score-grid {
  display: grid;
  gap: 12px;
  grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
}

.score-card {
  border: 1px solid rgba(18, 32, 51, 0.1);
  border-radius: 14px;
  padding: 14px;
  background: #f8fbff;
}

.score-card h3 {
  margin: 0;
  font-size: 14px;
  color: #3d5673;
}

.score-card p {
  margin: 8px 0 0;
  font-size: 24px;
  font-weight: 700;
}

.section-note {
  color: #4b6079;
  margin: 8px 0 0;
}
</style>
