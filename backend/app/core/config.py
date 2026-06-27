import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path


def _load_env_files() -> None:
    candidates = [
        Path.cwd() / ".env",
        Path.cwd().parent / ".env",
        Path(__file__).resolve().parents[3] / ".env",
    ]
    for candidate in candidates:
        if not candidate.exists():
            continue
        for raw_line in candidate.read_text(encoding="utf-8", errors="ignore").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


@dataclass(frozen=True)
class Settings:
    app_name: str = "Personal Knowledge Manager"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./knowledge.db"
    upload_dir: Path = Path("uploads")
    export_dir: Path = Path("exports")
    ai_provider: str = "mock"
    ai_api_key: str | None = None
    ai_base_url: str | None = None
    ai_model: str = "gpt-4o-mini"
    onlyoffice_server_url: str = "http://localhost:8080"
    backend_public_url: str = "http://host.docker.internal:8000"
    jwt_enabled: bool = False
    onlyoffice_jwt_secret: str | None = None
    libreoffice_path: str | None = None


@lru_cache
def get_settings() -> Settings:
    _load_env_files()
    return Settings(
        app_name=os.getenv("APP_NAME", "Personal Knowledge Manager"),
        api_prefix=os.getenv("API_PREFIX", "/api"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///./knowledge.db"),
        upload_dir=Path(os.getenv("UPLOAD_DIR", "uploads")),
        export_dir=Path(os.getenv("EXPORT_DIR", "exports")),
        ai_provider=os.getenv("AI_PROVIDER", "mock"),
        ai_api_key=os.getenv("AI_API_KEY"),
        ai_base_url=os.getenv("AI_BASE_URL"),
        ai_model=os.getenv("AI_MODEL", "gpt-4o-mini"),
        onlyoffice_server_url=os.getenv("ONLYOFFICE_SERVER_URL", "http://localhost:8080").rstrip("/"),
        backend_public_url=os.getenv("BACKEND_PUBLIC_URL", "http://host.docker.internal:8000").rstrip("/"),
        jwt_enabled=os.getenv("JWT_ENABLED", "false").strip().lower() in {"1", "true", "yes", "on"},
        onlyoffice_jwt_secret=(os.getenv("ONLYOFFICE_JWT_SECRET") or "").strip() or None,
        libreoffice_path=(os.getenv("LIBREOFFICE_PATH") or "").strip() or None,
    )
