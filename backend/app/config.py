"""Configuração por variáveis de ambiente. Nenhum segredo fica no código ou no frontend."""
import os
from dataclasses import dataclass, field


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).lower() in ("1", "true", "yes", "on")


@dataclass(frozen=True)
class Settings:
    env: str = field(default_factory=lambda: os.getenv("AIIX_ENV", "development"))
    database_url: str = field(default_factory=lambda: os.getenv("DATABASE_URL", "postgresql://aiix_app@localhost:5432/aiix"))
    jwt_secret: str = field(default_factory=lambda: os.getenv("JWT_SECRET", ""))
    jwt_ttl_minutes: int = field(default_factory=lambda: int(os.getenv("JWT_TTL_MINUTES", "720")))
    cors_origins: list[str] = field(default_factory=lambda: [o for o in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",") if o])
    trial_days: int = field(default_factory=lambda: int(os.getenv("TRIAL_DAYS", "14")))
    trial_plan: str = field(default_factory=lambda: os.getenv("TRIAL_PLAN", "professional"))
    trial_credits: int = field(default_factory=lambda: int(os.getenv("TRIAL_CREDITS", "50")))
    # Integrações (vazias = pendentes)
    brasilapi_enabled: bool = field(default_factory=lambda: _bool("BRASILAPI_ENABLED", True))
    brasilapi_base: str = field(default_factory=lambda: os.getenv("BRASILAPI_BASE", "https://brasilapi.com.br/api"))
    smtp_host: str = field(default_factory=lambda: os.getenv("SMTP_HOST", ""))
    geocoder_provider: str = field(default_factory=lambda: os.getenv("GEOCODER_PROVIDER", ""))
    geocoder_api_key: str = field(default_factory=lambda: os.getenv("GEOCODER_API_KEY", ""))
    llm_provider: str = field(default_factory=lambda: os.getenv("LLM_PROVIDER", ""))
    llm_api_key: str = field(default_factory=lambda: os.getenv("LLM_API_KEY", ""))
    llm_model: str = field(default_factory=lambda: os.getenv("LLM_MODEL", "claude-opus-5-5"))
    asaas_api_key: str = field(default_factory=lambda: os.getenv("ASAAS_API_KEY", ""))
    redis_url: str = field(default_factory=lambda: os.getenv("REDIS_URL", ""))
    allow_demo_data: bool = field(default_factory=lambda: _bool("ALLOW_DEMO_DATA", False))

    @property
    def is_dev(self) -> bool:
        return self.env in ("development", "test")


settings = Settings()

if not settings.jwt_secret:
    if settings.is_dev:
        object.__setattr__(settings, "jwt_secret", "dev-only-insecure-secret-change-me")
    else:
        raise RuntimeError("JWT_SECRET é obrigatório fora do ambiente de desenvolvimento")
