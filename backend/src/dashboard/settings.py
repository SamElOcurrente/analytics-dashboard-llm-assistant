from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    data_source: str = "/data/table.parquet"
    llm_base_url: str = "http://localhost:8000/v1"
    llm_model: str = "your-tool-calling-model"
    llm_api_key: str = ""
    llm_max_tool_rounds: int = 5
    auth_enabled: bool = True
    keycloak_url: str = "http://localhost:8080"
    keycloak_realm: str = "dashboard"
    keycloak_client_id: str = "dashboard-frontend"
    keycloak_jwks_url: str | None = None


settings = Settings()
