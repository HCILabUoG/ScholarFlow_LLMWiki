from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

PACKAGE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = PACKAGE_ROOT.parent


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(REPO_ROOT / ".env",),
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    app_name: str = Field(
        default="LLM Wiki Knowledge Base Service",
        validation_alias="APP_NAME",
    )
    environment: str = Field(default="local", validation_alias="ENVIRONMENT")
    api_v1_prefix: str = Field(default="/api/v1", validation_alias="API_V1_PREFIX")
    cors_origins: str = Field(
        default="http://127.0.0.1:3000,http://localhost:3000",
        validation_alias="CORS_ORIGINS",
    )

    database_url: str = Field(default="sqlite:///./llm_wiki.db", validation_alias="DATABASE_URL")
    llm_wiki_service_token: str = Field(
        default="local-dev-token",
        validation_alias="LLM_WIKI_SERVICE_TOKEN",
    )

    saas_api_base_url: str | None = Field(default=None, validation_alias="SAAS_API_BASE_URL")
    saas_api_key: str | None = Field(default=None, validation_alias="SAAS_API_KEY")
    saas_service_token: str | None = Field(default=None, validation_alias="SAAS_SERVICE_TOKEN")
    saas_timeout_seconds: float = Field(default=10, validation_alias="SAAS_TIMEOUT_SECONDS")
    saas_retry_count: int = Field(default=2, validation_alias="SAAS_RETRY_COUNT")
    saas_use_mock: bool = Field(default=True, validation_alias="SAAS_USE_MOCK")
    saas_mock_fixture_path: Path = Field(
        default=PACKAGE_ROOT / "data" / "mock_saas.json",
        validation_alias="SAAS_MOCK_FIXTURE_PATH",
    )

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def saas_token(self) -> str | None:
        return self.saas_service_token or self.saas_api_key


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
