from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # CORS
    cors_allow_origins: List[str] = ["*"]

    # External Auth (Mecanaut)
    mecanaut_sign_in_url: str = (
        "https://mecanautbk-fffeemd3bqdwebce.centralus-01.azurewebsites.net/api/v1/authentication/sign-in"
    )

    # LangChain / NIM (por defecto NVIDIA AI Endpoints - OpenAI compatible)
    nim_base_url: str = "https://integrate.api.nvidia.com/v1"
    nim_api_key: str = "x"
    nim_model: str = "meta/llama-3.1-8b-instruct"
    nim_temperature: float = 0.0

    # Database (MySQL)
    mysql_user: str = "root"
    mysql_password: str = "password"
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_db: str = "mecanaut"
    mysql_connect_timeout: int = 5
    pool_recycle: int = 1800
    pool_timeout: int = 10

    # Feature flags
    enable_sql_heuristic: bool = True

    # Limits / Safety
    sql_max_limit: int = 500
    request_timeout_seconds: int = 30

    class Config:
        env_file = ".env"


settings = Settings()


