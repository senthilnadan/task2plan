from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict

from task2plan import __version__


class Settings(BaseSettings):
    service_name: str = "task2plan"
    backend: Literal["stub", "ollama", "openai_compatible"] = "stub"
    model_name: str = "stub-planner"
    prompt_version: str = __version__
    model_temperature: float = 0.0
    request_timeout_seconds: float = 30.0
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_reasoning_model: str = "deepseek-r1:7b"
    ollama_formatting_model: str = "qwen2.5:7b"
    openai_base_url: str = "http://127.0.0.1:8000/v1"
    openai_model: str = "gpt-4o-mini"
    openai_reasoning_model: str = "gpt-4o-mini"
    openai_formatting_model: str = "gpt-4o-mini"
    openai_api_key: str | None = None

    model_config = SettingsConfigDict(env_prefix="TASK2PLAN_", extra="ignore")


settings = Settings()
