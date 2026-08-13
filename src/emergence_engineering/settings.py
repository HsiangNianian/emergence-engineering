"""Environment-backed configuration."""

from typing import Any

from pydantic import AnyHttpUrl, Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and an optional .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    openai_api_key: SecretStr | None = Field(default=None, validation_alias="OPENAI_API_KEY")
    openai_model: str = Field(default="gpt-5.6", validation_alias="OPENAI_MODEL")
    openai_baseurl: AnyHttpUrl | None = Field(
        default=None,
        validation_alias="OPENAI_BASEURL",
    )

    @field_validator("openai_baseurl", mode="before")
    @classmethod
    def blank_openai_baseurl_is_unset(cls, value: Any) -> Any:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    def require_openai_api_key(self) -> str:
        if self.openai_api_key is None:
            raise ValueError("OPENAI_API_KEY is required for LLM-backed proposals")
        return self.openai_api_key.get_secret_value()
