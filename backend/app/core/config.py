from functools import lru_cache
from pathlib import Path
from typing import List

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = Field(default="zhiya-backend", alias="APP_NAME")
    app_env: str = Field(default="dev", alias="APP_ENV")
    app_version: str = Field(default="0.2.0", alias="APP_VERSION")
    api_v1_prefix: str = Field(default="/api/v1", alias="API_V1_PREFIX")
    frontend_origins_raw: str = Field(default="http://localhost:5173,http://127.0.0.1:5173", alias="FRONTEND_ORIGINS")
    database_url: str = Field(
        default="postgresql://career_user:career_pass@139.196.125.225:5432/career_planner",
        alias="DATABASE_URL",
    )
    redis_url: str = Field(default="redis://:careerpass@139.196.125.225:6380/0", alias="REDIS_URL")
    dashscope_api_key: str = Field(default="", alias="DASHSCOPE_API_KEY")
    resume_parse_llm_model: str = Field(default="qwen-plus", alias="RESUME_PARSE_LLM_MODEL")
    resume_parse_llm_endpoint: str = Field(
        default="https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
        alias="RESUME_PARSE_LLM_ENDPOINT",
    )
    resume_parse_llm_timeout_sec: int = Field(default=25, alias="RESUME_PARSE_LLM_TIMEOUT_SEC")
    resume_parse_prompt_limit_chars: int = Field(default=12000, alias="RESUME_PARSE_PROMPT_LIMIT_CHARS")
    resume_parse_text_limit_chars: int = Field(default=20000, alias="RESUME_PARSE_TEXT_LIMIT_CHARS")
    upload_dir_raw: str = Field(default="./uploads", alias="UPLOAD_DIR")
    max_upload_size_mb: int = Field(default=10, alias="MAX_UPLOAD_SIZE_MB")
    task_retry_delays_raw: str = Field(default="30,120,300", alias="TASK_RETRY_DELAYS")

    @property
    def frontend_origins(self) -> List[str]:
        return [origin.strip() for origin in self.frontend_origins_raw.split(",") if origin.strip()]

    @property
    def upload_dir(self) -> Path:
        return Path(self.upload_dir_raw).resolve()

    @property
    def task_retry_delays(self) -> List[int]:
        return [int(item.strip()) for item in self.task_retry_delays_raw.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
