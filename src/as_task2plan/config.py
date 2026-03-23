from pydantic_settings import BaseSettings, SettingsConfigDict


class AsTask2PlanSettings(BaseSettings):
    # Splitter model — tested at 7/7 accuracy, ~2.8s avg
    splitter_model: str = "huihui_ai/phi4-mini-abliterated:latest"
    splitter_max_tokens: int = 500

    # Planner model — single-step direct DSTT generation
    planner_model: str = "qwen2.5:3b"
    planner_max_tokens: int = 2000

    # Shared Ollama / OpenAI-compatible settings
    ollama_base_url: str = "http://127.0.0.1:11434"
    openai_base_url: str = "http://127.0.0.1:8000/v1"
    openai_api_key: str | None = None
    backend: str = "ollama"
    model_temperature: float = 0.0

    model_config = SettingsConfigDict(env_prefix="AS_TASK2PLAN_", extra="ignore")


settings = AsTask2PlanSettings()
