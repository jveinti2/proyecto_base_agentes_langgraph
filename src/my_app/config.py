from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    app_env: str = "local"

    llm_provider: str = "azure"
    llm_temperature: float = 0.0

    azure_openai_api_key: SecretStr = SecretStr("")
    azure_openai_endpoint: str = ""
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_deployment: str = ""

    aws_region: str = "us-east-1"
    dynamodb_checkpoints_table: str = "langgraph-checkpoints"
    dynamodb_writes_table: str = "langgraph-writes"
    dynamodb_endpoint_url: str | None = None

    langfuse_public_key: SecretStr = SecretStr("")
    langfuse_secret_key: SecretStr = SecretStr("")
    langfuse_base_url: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
