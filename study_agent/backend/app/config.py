import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from dotenv import load_dotenv

load_dotenv()

class Settings(BaseSettings):
    LLM_PROVIDER: str = "groq"  # Default to groq now that key is provided
    GOOGLE_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    GROQ_API_KEY: str = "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"
    DATABASE_URL: str = "sqlite:///./tutor.db"
    BACKEND_URL: str = "http://localhost:8000"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

settings = Settings()

# Ensure api keys can be loaded from standard environment variables if not set in .env
if not settings.GOOGLE_API_KEY and "GOOGLE_API_KEY" in os.environ:
    settings.GOOGLE_API_KEY = os.environ["GOOGLE_API_KEY"]
if not settings.OPENAI_API_KEY and "OPENAI_API_KEY" in os.environ:
    settings.OPENAI_API_KEY = os.environ["OPENAI_API_KEY"]
if not settings.GROQ_API_KEY and "GROQ_API_KEY" in os.environ:
    settings.GROQ_API_KEY = os.environ["GROQ_API_KEY"]
