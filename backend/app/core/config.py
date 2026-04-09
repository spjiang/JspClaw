from __future__ import annotations

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# 固定指向 backend/.env，无论从哪个目录运行都能找到
_ENV_FILE = Path(__file__).resolve().parents[3] / "backend" / ".env"


class Settings(BaseSettings):
    """全局配置，所有值均可通过 .env 文件或环境变量覆盖。"""

    # ── 项目基本信息 ──────────────────────────────────
    PROJECT_NAME: str = "JspClaw"
    CORS_ORIGINS: list[str] = ["http://localhost:5173"]

    # ── 数据库 ────────────────────────────────────────
    DATABASE_URL: str = "sqlite+aiosqlite:///./dev.db"

    # ── DeepSeek ──────────────────────────────────────
    DEEPSEEK_API_KEY: str = ""
    DEEPSEEK_BASE_URL: str = "https://api.deepseek.com"
    DEEPSEEK_MODEL: str = "deepseek-chat"

    # ── OpenAI（备用） ────────────────────────────────
    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"
    OPENAI_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=str(_ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()

