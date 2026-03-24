from typing import Any, Dict, List, Tuple

from app.core.errors import AppError
from app.repositories.match_result_repository import MatchResultRecord, match_result_repository
from app.repositories.student_profile_repository import student_profile_repository
from app.services.task_service import task_service


class MatchService:
    def run_match(
        self,
        *,
        mock_student_id: int,
        trace_id: str,
        student_id: int,
        top_k: int,
    ) -> Tuple[MatchResultRecord, Dict[str, Any]]:
        if mock_student_id != student_id:
            raise AppError(
                code="FORBIDDEN",
                message="student_id must match mock identity",
                status_code=403,
                details=[
                    {
                        "field": "student_id",
                        "reason": "request body student_id does not match X-Mock-Student-Id",
                    }
                ],
            )

        profile_record = student_profile_repository.get(student_id)
        if profile_record is None:
            raise AppError(
                code="NOT_FOUND",
                message="student profile not found",
                status_code=404,
                details=[{"field": "student_id", "reason": "profile must be saved before match"}],
            )

        profile_data = profile_record.profile_data
        intent_category_ids = profile_data.get("intent_category_ids") or []
        if not intent_category_ids:
            raise AppError(
                code="VALIDATION_ERROR",
                message="intent category is required for match",
                status_code=422,
                details=[{"field": "intent_category_ids", "reason": "at least one intent category required"}],
            )

        intent_category_id = int(intent_category_ids[0])

        top_jobs = self._build_mock_top_jobs(profile_data=profile_data, top_k=top_k)
        dimension_scores = self._build_dimension_scores(profile_data=profile_data)
        overall_score = max(0, min(100, round(sum(dimension_scores.values()) / len(dimension_scores))))

        gap_analysis = self._build_gap_analysis(profile_data=profile_data, top_jobs=top_jobs)
        advice = self._build_advice(gap_analysis=gap_analysis)

        result_record = match_result_repository.create(
            student_id=student_id,
            intent_category_id=intent_category_id,
            overall_score=overall_score,
            dimension_scores=dimension_scores,
            gap_analysis=gap_analysis,
            advice=advice,
            top_jobs=top_jobs,
        )

        task = task_service.create_task(
            task_type="match_run",
            task_params={
                "student_id": student_id,
                "intent_category_id": intent_category_id,
                "top_k": top_k,
                "match_id": result_record.id,
            },
            status="success",
            trace_id=trace_id,
        )

        task_payload = {
            "task_id": task.task_id,
            "task_type": task.task_type,
            "status": task.status,
            "trace_id": task.trace_id,
            "match_id": result_record.id,
        }
        return result_record, task_payload

    def get_match_result(self, *, mock_student_id: int, match_id: int) -> MatchResultRecord:
        record = match_result_repository.get(match_id)
        if record is None:
            raise AppError(
                code="NOT_FOUND",
                message="match result not found",
                status_code=404,
                details=[{"field": "match_id", "reason": "match result does not exist"}],
            )

        if record.student_id != mock_student_id:
            raise AppError(
                code="FORBIDDEN",
                message="match result does not belong to current student",
                status_code=403,
                details=[{"field": "match_id", "reason": "result ownership mismatch"}],
            )

        return record

    def _build_mock_top_jobs(self, *, profile_data: Dict[str, Any], top_k: int) -> List[Dict[str, Any]]:
        skills = profile_data.get("optional_fields", {}).get("skills") or []
        major = str(profile_data.get("major") or "")
        city = str(profile_data.get("current_city") or "")
        local_only = bool(profile_data.get("local_only"))

        seed_jobs = [
            {"job_id": 1001, "job_name": "后端开发工程师", "company_name": "智涯科技", "city": city or "上海", "salary_min_month": 11000, "salary_max_month": 16000, "category_id": 101, "required_skills": ["Python", "SQL", "FastAPI"]},
            {"job_id": 1002, "job_name": "数据分析师", "company_name": "星图数据", "city": city or "上海", "salary_min_month": 10000, "salary_max_month": 15000, "category_id": 102, "required_skills": ["SQL", "Python", "BI"]},
            {"job_id": 1003, "job_name": "算法工程师", "company_name": "云脑智能", "city": city or "杭州", "salary_min_month": 14000, "salary_max_month": 22000, "category_id": 103, "required_skills": ["Python", "机器学习", "模型部署"]},
            {"job_id": 1004, "job_name": "产品运营专员", "company_name": "未来互联", "city": city or "北京", "salary_min_month": 9000, "salary_max_month": 13000, "category_id": 104, "required_skills": ["数据分析", "沟通", "活动策划"]},
            {"job_id": 1005, "job_name": "测试开发工程师", "company_name": "质能软件", "city": city or "上海", "salary_min_month": 10000, "salary_max_month": 15000, "category_id": 105, "required_skills": ["Python", "自动化测试", "CI/CD"]},
            {"job_id": 1006, "job_name": "Java开发工程师", "company_name": "链合信息", "city": city or "深圳", "salary_min_month": 12000, "salary_max_month": 18000, "category_id": 106, "required_skills": ["Java", "Spring", "MySQL"]},
            {"job_id": 1007, "job_name": "前端开发工程师", "company_name": "像素网络", "city": city or "广州", "salary_min_month": 10000, "salary_max_month": 16000, "category_id": 107, "required_skills": ["Vue", "TypeScript", "工程化"]},
            {"job_id": 1008, "job_name": "运维工程师", "company_name": "云塔科技", "city": city or "上海", "salary_min_month": 9500, "salary_max_month": 14500, "category_id": 108, "required_skills": ["Linux", "网络", "监控"]},
            {"job_id": 1009, "job_name": "数据工程师", "company_name": "数维平台", "city": city or "南京", "salary_min_month": 12000, "salary_max_month": 18000, "category_id": 109, "required_skills": ["Python", "ETL", "SQL"]},
            {"job_id": 1010, "job_name": "AI产品助理", "company_name": "灵感智能", "city": city or "上海", "salary_min_month": 10500, "salary_max_month": 15500, "category_id": 110, "required_skills": ["AI基础", "需求分析", "沟通"]},
            {"job_id": 1011, "job_name": "信息安全工程师", "company_name": "安盾网络", "city": city or "北京", "salary_min_month": 13000, "salary_max_month": 19000, "category_id": 111, "required_skills": ["安全基础", "渗透测试", "脚本"]},
            {"job_id": 1012, "job_name": "技术支持工程师", "company_name": "协同科技", "city": city or "成都", "salary_min_month": 8000, "salary_max_month": 12000, "category_id": 112, "required_skills": ["沟通", "排障", "文档"]},
        ]

        scored: List[Dict[str, Any]] = []
        skill_set = set(str(item).strip().lower() for item in skills if str(item).strip())

        for index, job in enumerate(seed_jobs):
            if local_only and city and job["city"] != city:
                continue

            required_set = set(item.lower() for item in job["required_skills"])
            overlap = len(required_set & skill_set)
            major_bonus = 8 if major and ("计算机" in major or "软件" in major) else 0
            score = max(45, min(98, 50 + overlap * 12 + major_bonus - index))

            scored.append(
                {
                    "job_id": job["job_id"],
                    "job_name": job["job_name"],
                    "company_name": job["company_name"],
                    "city": job["city"],
                    "salary_min_month": job["salary_min_month"],
                    "salary_max_month": job["salary_max_month"],
                    "category_id": job["category_id"],
                    "match_score": score,
                    "matched_skills": sorted(required_set & skill_set),
                    "missing_skills": sorted(required_set - skill_set)[:3],
                    "reason": "技能重合度与基础画像匹配结果",
                }
            )

        if not scored:
            scored = [
                {
                    "job_id": 1999,
                    "job_name": "城市外远程实习岗位",
                    "company_name": "通用岗位池",
                    "city": city or "上海",
                    "salary_min_month": 7000,
                    "salary_max_month": 10000,
                    "category_id": 999,
                    "match_score": 52,
                    "matched_skills": [],
                    "missing_skills": ["沟通", "岗位基础技能"],
                    "reason": "当前城市过滤后可选岗位不足，给出兜底建议岗位",
                }
            ]

        scored.sort(key=lambda item: int(item["match_score"]), reverse=True)
        return scored[:top_k]

    def _build_dimension_scores(self, *, profile_data: Dict[str, Any]) -> Dict[str, int]:
        optional_fields = profile_data.get("optional_fields", {})
        skills_count = len(optional_fields.get("skills") or [])
        internships_count = len(optional_fields.get("internships") or [])
        projects_count = len(optional_fields.get("projects") or [])
        gpa_value = profile_data.get("gpa_value")

        skill_score = min(100, 45 + skills_count * 8)
        practice_score = min(100, 40 + internships_count * 15 + projects_count * 10)
        education_score = 65
        if profile_data.get("degree_level") in {"硕士", "博士及以上"}:
            education_score += 15
        elif profile_data.get("degree_level") == "本科":
            education_score += 8

        if isinstance(gpa_value, (int, float)):
            education_score = min(100, education_score + int(float(gpa_value) * 2))

        intent_score = 75 if profile_data.get("intent_category_ids") else 55

        return {
            "skill": int(skill_score),
            "practice": int(practice_score),
            "education": int(min(100, education_score)),
            "intent": int(intent_score),
        }

    def _build_gap_analysis(self, *, profile_data: Dict[str, Any], top_jobs: List[Dict[str, Any]]) -> Dict[str, Any]:
        combined_missing: List[str] = []
        for job in top_jobs[:3]:
            for skill in job.get("missing_skills", []):
                if skill not in combined_missing:
                    combined_missing.append(skill)

        expected_salary_min = profile_data.get("expected_salary_min_month")
        salary_gap = "unknown"
        if isinstance(expected_salary_min, int):
            top_job_salary = int(top_jobs[0]["salary_min_month"]) if top_jobs else 0
            salary_gap = "fit" if top_job_salary >= expected_salary_min else "below_expectation"

        return {
            "core_missing_skills": combined_missing[:6],
            "salary_gap_status": salary_gap,
            "city_constraint": bool(profile_data.get("local_only")),
        }

    def _build_advice(self, *, gap_analysis: Dict[str, Any]) -> Dict[str, List[str]]:
        missing = gap_analysis.get("core_missing_skills") or []
        short_term = ["完成 1 个和目标岗位相关的实战项目", "完善简历中的可量化成果描述"]
        if missing:
            short_term.insert(0, "优先补齐核心缺口技能：%s" % "、".join(missing[:3]))

        mid_term = ["针对 Top3 岗位定制不同版本简历", "每周至少完成 2 次模拟面试复盘"]
        long_term = ["建立持续学习节奏并沉淀作品集", "根据投递反馈动态修订求职策略"]

        return {
            "short_term": short_term,
            "mid_term": mid_term,
            "long_term": long_term,
        }


match_service = MatchService()
