from pydantic_settings import BaseSettings, SettingsConfigDict

from task2plan import __version__


class Settings(BaseSettings):
    service_name: str = "task2plan"
    model_name: str = "stub-planner"
    prompt_version: str = __version__

    model_config = SettingsConfigDict(env_prefix="TASK2PLAN_", extra="ignore")


settings = Settings()
