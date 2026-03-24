import json
import re
from typing import Any, Dict, List, Optional, Tuple

from app.core.config import settings

try:
    import httpx
except Exception:  # pragma: no cover - import guard
    httpx = None


DEGREE_CANDIDATES = [
    "\u535a\u58eb\u53ca\u4ee5\u4e0a",
    "\u535a\u58eb",
    "\u7855\u58eb",
    "\u672c\u79d1",
    "\u5927\u4e13",
    "\u5927\u4e13\u4ee5\u4e0b",
]
CONTACT_PATTERNS = {
    "\u624b\u673a\u53f7": re.compile(r"(?<!\d)(1[3-9]\d{9})(?!\d)"),
    "\u90ae\u7bb1": re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}"),
    "\u5fae\u4fe1": re.compile(r"(?:\u5fae\u4fe1|wechat|wx)[:\uFF1A\s]*([A-Za-z][A-Za-z0-9_-]{5,19})", re.IGNORECASE),
    "QQ": re.compile(r"(?:QQ|qq)[:\uFF1A\s]*([1-9][0-9]{4,10})"),
}


class LLMResumeParserService:
    def parse_resume_text(self, *, resume_text: str, file_name: str) -> Dict[str, Any]:
        if settings.dashscope_api_key and httpx is not None:
            parsed = self._parse_with_dashscope(resume_text=resume_text, file_name=file_name)
            if parsed is not None:
                return parsed

        return self._parse_with_rules(resume_text=resume_text, file_name=file_name)

    def _parse_with_dashscope(self, *, resume_text: str, file_name: str) -> Optional[Dict[str, Any]]:
        schema_hint = {
            "name": "string",
            "age": "integer|null",
            "school_name": "string",
            "degree_level": "\u5927\u4e13\u4ee5\u4e0b|\u5927\u4e13|\u672c\u79d1|\u7855\u58eb|\u535a\u58eb\u53ca\u4ee5\u4e0a",
            "major": "string",
            "gpa_value": "number|null",
            "gpa_scale": "4.0|5.0|null",
            "contacts": [
                {
                    "contact_type": "\u624b\u673a\u53f7|\u90ae\u7bb1|\u5fae\u4fe1|QQ",
                    "contact_value": "string",
                    "is_primary": "boolean",
                }
            ],
            "optional_fields": {
                "skills": ["string"],
                "projects": ["string"],
                "internships": ["string"],
                "certificates": ["string"],
                "awards": ["string"],
                "researches": ["string"],
            },
        }

        system_prompt = (
            "\u4f60\u662f\u7b80\u5386\u7ed3\u6784\u5316\u62bd\u53d6\u5668\u3002\u4f60\u53ea\u80fd\u8f93\u51fa\u4e00\u4e2a JSON \u5bf9\u8c61\uff0c\u4e0d\u80fd\u8f93\u51fa\u4efb\u4f55\u989d\u5916\u6587\u672c\u3002"
            "\u5fc5\u987b\u6ee1\u8db3\u7ed9\u5b9a\u5b57\u6bb5\u7ed3\u6784\uff1b\u65e0\u6cd5\u786e\u5b9a\u5c31\u586b null \u6216\u7a7a\u5b57\u7b26\u4e32/\u7a7a\u6570\u7ec4\u3002"
        )
        user_prompt = (
            f"\u6587\u4ef6\u540d: {file_name}\n"
            f"\u8f93\u51fa JSON \u6a21\u677f\u8bf4\u660e: {json.dumps(schema_hint, ensure_ascii=False)}\n"
            "\u8bf7\u4ece\u4ee5\u4e0b\u7b80\u5386\u6587\u672c\u4e2d\u62bd\u53d6\u7ed3\u6784\u5316\u5b57\u6bb5:\n"
            f"{resume_text[: settings.resume_parse_prompt_limit_chars]}"
        )

        payload = {
            "model": settings.resume_parse_llm_model,
            "input": {
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ]
            },
            "parameters": {
                "temperature": 0.1,
                "result_format": "message",
            },
        }

        try:
            with httpx.Client(timeout=settings.resume_parse_llm_timeout_sec) as client:
                response = client.post(
                    settings.resume_parse_llm_endpoint,
                    headers={
                        "Authorization": "Bearer %s" % settings.dashscope_api_key,
                        "Content-Type": "application/json",
                    },
                    json=payload,
                )

            if response.status_code >= 400:
                return None

            body = response.json()
            content = self._extract_dashscope_content(body)
            if not content:
                return None

            parsed = self._safe_json_loads(content)
            if not isinstance(parsed, dict):
                return None

            normalized = self._normalize_parsed_payload(parsed)
            return normalized
        except Exception:
            return None

    def _extract_dashscope_content(self, body: Dict[str, Any]) -> str:
        output = body.get("output")
        if isinstance(output, dict):
            choices = output.get("choices")
            if isinstance(choices, list) and choices:
                first = choices[0]
                if isinstance(first, dict):
                    message = first.get("message")
                    if isinstance(message, dict):
                        content = message.get("content")
                        if isinstance(content, list) and content:
                            item = content[0]
                            if isinstance(item, dict):
                                text = item.get("text")
                                if isinstance(text, str):
                                    return text
                        if isinstance(content, str):
                            return content

        return ""

    def _safe_json_loads(self, raw: str) -> Any:
        content = raw.strip()
        if not content:
            return None

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            match = re.search(r"\{[\s\S]*\}", content)
            if not match:
                return None
            try:
                return json.loads(match.group(0))
            except json.JSONDecodeError:
                return None

    def _parse_with_rules(self, *, resume_text: str, file_name: str) -> Dict[str, Any]:
        lines = [line.strip() for line in resume_text.splitlines() if line.strip()]
        line_blob = "\n".join(lines)

        name = self._extract_name(lines=lines, file_name=file_name)
        age = self._extract_age(line_blob)
        school_name = self._extract_school(lines)
        degree_level = self._extract_degree(line_blob)
        major = self._extract_major(lines)
        gpa_value, gpa_scale = self._extract_gpa(line_blob)
        contacts = self._extract_contacts(line_blob)

        skills = self._extract_list_after_keywords(
            text=line_blob,
            keywords=["\u6280\u80fd", "\u6280\u672f\u6808", "\u638c\u63e1", "skills", "skill"],
        )
        projects = self._extract_section_items(
            lines=lines,
            section_keywords=["\u9879\u76ee\u7ecf\u5386", "\u9879\u76ee", "projects", "project"],
        )
        internships = self._extract_section_items(
            lines=lines,
            section_keywords=["\u5b9e\u4e60\u7ecf\u5386", "\u5b9e\u4e60", "internship", "work experience"],
        )
        certificates = self._extract_list_after_keywords(
            text=line_blob,
            keywords=["\u8bc1\u4e66", "certification", "certificate"],
        )
        awards = self._extract_list_after_keywords(
            text=line_blob,
            keywords=["\u83b7\u5956", "\u5956\u9879", "award", "prize"],
        )
        researches = self._extract_section_items(
            lines=lines,
            section_keywords=["\u79d1\u7814\u7ecf\u5386", "\u7814\u7a76\u7ecf\u5386", "research", "publication"],
        )

        parsed = {
            "name": name,
            "age": age,
            "school_name": school_name,
            "degree_level": degree_level,
            "major": major,
            "gpa_value": gpa_value,
            "gpa_scale": gpa_scale,
            "contacts": contacts,
            "optional_fields": {
                "skills": skills,
                "projects": projects,
                "internships": internships,
                "certificates": certificates,
                "awards": awards,
                "researches": researches,
            },
        }
        return self._normalize_parsed_payload(parsed)

    def _normalize_parsed_payload(self, parsed: Dict[str, Any]) -> Dict[str, Any]:
        contacts = parsed.get("contacts")
        normalized_contacts: List[Dict[str, Any]] = []
        if isinstance(contacts, list):
            for item in contacts:
                if not isinstance(item, dict):
                    continue
                contact_type = str(item.get("contact_type", "")).strip()
                contact_value = str(item.get("contact_value", "")).strip()
                if contact_type not in {"\u624b\u673a\u53f7", "\u90ae\u7bb1", "\u5fae\u4fe1", "QQ"}:
                    continue
                if not contact_value:
                    continue
                normalized_contacts.append(
                    {
                        "contact_type": contact_type,
                        "contact_value": contact_value,
                        "is_primary": bool(item.get("is_primary", False)),
                    }
                )

        if normalized_contacts and not any(item["is_primary"] for item in normalized_contacts):
            normalized_contacts[0]["is_primary"] = True

        optional_fields = parsed.get("optional_fields") if isinstance(parsed.get("optional_fields"), dict) else {}
        normalized_optional: Dict[str, List[str]] = {}
        for key in ["skills", "projects", "internships", "certificates", "awards", "researches"]:
            values = optional_fields.get(key)
            if not isinstance(values, list):
                normalized_optional[key] = []
                continue
            normalized_optional[key] = self._dedupe_non_empty([str(item).strip() for item in values])

        degree = self._normalize_degree(str(parsed.get("degree_level", "") or ""))

        gpa_value = self._to_float(parsed.get("gpa_value"))
        gpa_scale = self._to_float(parsed.get("gpa_scale"))
        if gpa_scale not in (4.0, 5.0):
            gpa_scale = None

        age_raw = parsed.get("age")
        age = None
        try:
            if age_raw is not None and str(age_raw).strip() != "":
                age_candidate = int(float(str(age_raw)))
                if 15 <= age_candidate <= 49:
                    age = age_candidate
        except Exception:
            age = None

        normalized = {
            "name": str(parsed.get("name", "") or "").strip(),
            "age": age,
            "school_name": str(parsed.get("school_name", "") or "").strip(),
            "degree_level": degree,
            "major": str(parsed.get("major", "") or "").strip(),
            "gpa_value": gpa_value,
            "gpa_scale": gpa_scale,
            "contacts": normalized_contacts,
            "optional_fields": normalized_optional,
        }

        return normalized

    def _extract_name(self, *, lines: List[str], file_name: str) -> str:
        name_patterns = [
            re.compile(r"(?:\u59d3\u540d|Name)[:\uFF1A\s]*([\u4e00-\u9fa5A-Za-z\u00B7]{2,30})"),
            re.compile(r"^([\u4e00-\u9fa5]{2,4})$"),
        ]
        for line in lines[:12]:
            for pattern in name_patterns:
                match = pattern.search(line)
                if match:
                    return match.group(1).strip()

        stem = file_name.rsplit(".", 1)[0]
        stem = re.sub(r"[_\-\d\s]+", "", stem)
        if 2 <= len(stem) <= 16:
            return stem
        return ""

    def _extract_age(self, text: str) -> Optional[int]:
        patterns = [
            re.compile(r"(?:\u5e74\u9f84|Age)[:\uFF1A\s]*(\d{2})"),
            re.compile(r"(\d{2})\s*\u5c81"),
        ]
        for pattern in patterns:
            match = pattern.search(text)
            if not match:
                continue
            candidate = int(match.group(1))
            if 15 <= candidate <= 49:
                return candidate
        return None

    def _extract_school(self, lines: List[str]) -> str:
        school_pattern = re.compile(r"(?:\u5b66\u6821|\u6bd5\u4e1a\u9662\u6821|School)[:\uFF1A\s]*([^,\uFF0C|\n]{2,80})")
        for line in lines:
            match = school_pattern.search(line)
            if match:
                return match.group(1).strip()

            if "\u5927\u5b66" in line or "\u5b66\u9662" in line:
                if len(line) <= 80:
                    return line.strip()
        return ""

    def _extract_degree(self, text: str) -> str:
        return self._normalize_degree(text)

    def _normalize_degree(self, text: str) -> str:
        if "\u535a\u58eb" in text:
            return "\u535a\u58eb\u53ca\u4ee5\u4e0a"
        if "\u7855\u58eb" in text or "\u7814\u7a76\u751f" in text:
            return "\u7855\u58eb"
        if "\u672c\u79d1" in text or "\u5b66\u58eb" in text:
            return "\u672c\u79d1"
        if "\u5927\u4e13" in text or "\u4e13\u79d1" in text:
            return "\u5927\u4e13"
        for candidate in DEGREE_CANDIDATES:
            if candidate in text:
                return "\u535a\u58eb\u53ca\u4ee5\u4e0a" if candidate == "\u535a\u58eb" else candidate
        return ""

    def _extract_major(self, lines: List[str]) -> str:
        major_pattern = re.compile(r"(?:\u4e13\u4e1a|Major)[:\uFF1A\s]*([^,\uFF0C|\n]{2,80})")
        for line in lines:
            match = major_pattern.search(line)
            if match:
                return match.group(1).strip()

            if "\u4e13\u4e1a" in line and len(line) <= 80:
                parts = re.split(r"[:\uFF1A]", line, maxsplit=1)
                if len(parts) == 2 and parts[1].strip():
                    return parts[1].strip()
        return ""

    def _extract_gpa(self, text: str) -> Tuple[Optional[float], Optional[float]]:
        candidates: List[Tuple[float, Optional[float]]] = []

        ratio_patterns = [
            re.compile(r"GPA[^\d]{0,8}(\d(?:\.\d{1,2})?)\s*/\s*(4(?:\.0)?|5(?:\.0)?)", re.IGNORECASE),
            re.compile(r"\u7ee9\u70b9[^\d]{0,8}(\d(?:\.\d{1,2})?)\s*/\s*(4(?:\.0)?|5(?:\.0)?)", re.IGNORECASE),
        ]
        for pattern in ratio_patterns:
            for match in pattern.finditer(text):
                gpa = float(match.group(1))
                scale = float(match.group(2))
                candidates.append((gpa, scale))

        single_patterns = [
            re.compile(r"GPA[^\d]{0,8}(\d(?:\.\d{1,2})?)", re.IGNORECASE),
            re.compile(r"\u7ee9\u70b9[^\d]{0,8}(\d(?:\.\d{1,2})?)", re.IGNORECASE),
        ]
        for pattern in single_patterns:
            for match in pattern.finditer(text):
                gpa = float(match.group(1))
                if 0 <= gpa <= 5:
                    inferred = 5.0 if gpa > 4 else 4.0
                    candidates.append((gpa, inferred))

        if not candidates:
            return None, None

        candidates.sort(key=lambda item: item[0], reverse=True)
        best = candidates[0]
        return round(best[0], 2), best[1]

    def _extract_contacts(self, text: str) -> List[Dict[str, Any]]:
        contacts: List[Dict[str, Any]] = []

        for label, pattern in CONTACT_PATTERNS.items():
            match = pattern.search(text)
            if not match:
                continue
            value = match.group(1) if match.groups() else match.group(0)
            value = value.strip()
            if not value:
                continue
            contacts.append(
                {
                    "contact_type": label,
                    "contact_value": value,
                    "is_primary": False,
                }
            )

        priority = ["\u624b\u673a\u53f7", "\u90ae\u7bb1", "\u5fae\u4fe1", "QQ"]
        contacts.sort(key=lambda item: priority.index(item["contact_type"]))
        if contacts:
            contacts[0]["is_primary"] = True

        return contacts

    def _extract_list_after_keywords(self, *, text: str, keywords: List[str]) -> List[str]:
        escaped = "|".join(re.escape(keyword) for keyword in keywords)
        pattern = re.compile(r"(?:%s)[:\uFF1A\s]*([^\n]{2,200})" % escaped, re.IGNORECASE)
        match = pattern.search(text)
        if not match:
            return []

        raw = match.group(1)
        parts = re.split(r"[,\uFF0C;\uFF1B/\u3001|]", raw)
        return self._dedupe_non_empty([part.strip() for part in parts])

    def _extract_section_items(self, *, lines: List[str], section_keywords: List[str]) -> List[str]:
        lowered_keywords = [item.lower() for item in section_keywords]
        items: List[str] = []
        in_section = False

        for line in lines:
            lowered = line.lower()
            if any(keyword in lowered for keyword in lowered_keywords):
                in_section = True
                continue

            if in_section:
                if len(line) <= 2:
                    continue
                if self._looks_like_next_section(line):
                    break
                items.append(line)
                if len(items) >= 5:
                    break

        return self._dedupe_non_empty(items)

    def _looks_like_next_section(self, line: str) -> bool:
        anchors = [
            "\u6559\u80b2\u80cc\u666f",
            "\u9879\u76ee\u7ecf\u5386",
            "\u5b9e\u4e60\u7ecf\u5386",
            "\u5de5\u4f5c\u7ecf\u5386",
            "\u6280\u80fd",
            "\u8bc1\u4e66",
            "\u83b7\u5956",
            "\u81ea\u6211\u8bc4\u4ef7",
            "research",
            "projects",
            "experience",
            "skills",
        ]
        normalized = line.strip().lower()
        return any(anchor.lower() in normalized for anchor in anchors)

    def _dedupe_non_empty(self, values: List[str]) -> List[str]:
        result: List[str] = []
        seen = set()
        for value in values:
            trimmed = value.strip()
            if not trimmed:
                continue
            if trimmed in seen:
                continue
            seen.add(trimmed)
            result.append(trimmed)
        return result

    def _to_float(self, value: Any) -> Optional[float]:
        try:
            if value is None:
                return None
            if isinstance(value, str) and not value.strip():
                return None
            parsed = float(value)
            return round(parsed, 2)
        except Exception:
            return None


llm_resume_parser_service = LLMResumeParserService()
