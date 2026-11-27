from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent
ENV_FILE_PATH = BACKEND_DIR / ".env"


class Settings(BaseSettings):
    supabase_url: str = ""
    supabase_secret_key: str = ""
    supabase_publishable_key: str = ""
    frontend_origin: str = "http://localhost:5173"

    # Admin passcode for protected management endpoints (set ADMIN_PASSCODE in .env)
    admin_passcode: str = ""

    # Food detector model selection — set FOOD_DETECTOR_VERSION=v2 in .env to roll back
    food_detector_version: str = "v4"   # "v4" (default) or "v2" for rollback
    food_detector_v4_path: str = ""     # Optional override within project; leave blank for default
    food_detector_v2_path: str = ""     # Optional override within project; leave blank for default

    # Gemini AI integration (loads securely from Gemi_.txt or environment variables)
    gemini_enabled: bool = True
    gemini_credentials_file: str = "Gemi_.txt"
    gemini_api_key: str = ""
    gemini_app_name: str = ""
    gemini_project_name: str = ""
    gemini_project_number: str = ""
    gemini_primary_model: str = "gemini-3.5-flash"
    gemini_timeout_seconds: float = 25.0

    model_config = SettingsConfigDict(env_file=str(ENV_FILE_PATH), extra="ignore")


settings = Settings()
