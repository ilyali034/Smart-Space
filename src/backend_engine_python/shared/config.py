import os
from dataclasses import dataclass


def _bool(name: str, default: bool = False) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    db_echo: bool = False
    db_pool_size: int = 10
    db_max_overflow: int = 20
    mqtt_host: str = "localhost"
    mqtt_port: int = 1883
    mqtt_username: str | None = None
    mqtt_password: str | None = None
    mqtt_topic_prefix: str = "smart-space/devices"
    mqtt_tls: bool = False
    mqtt_keepalive: int = 30
    # --- production ---
    environment: str = "development"  # "production" turns on strict checks and hides /docs
    log_level: str = "INFO"
    log_json: bool = False
    cors_origins: tuple[str, ...] = ()
    maintenance_interval: float = 5.0  # seconds between expiry/timeout sweeps
    ack_timeout: int = 60  # dispatched command without ack becomes timed_out after this
    command_rate_limit: int = 100  # commands per device per minute
    # --- optional AI assistant (off by default) ---
    assistant_enabled: bool = False
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_timeout: float = 120.0
    ollama_keep_alive: str = "30m"
    assistant_language: str = "ru"

    @property
    def is_production(self) -> bool:
        return self.environment == "production"

    @classmethod
    def from_env(cls) -> "Settings":
        url = os.getenv("DATABASE_URL")
        if not url:
            raise RuntimeError("DATABASE_URL is not set")
        cors = tuple(o.strip() for o in os.getenv("CORS_ORIGINS", "").split(",") if o.strip())
        return cls(
            database_url=url,
            db_echo=_bool("DB_ECHO"),
            db_pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
            db_max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20")),
            mqtt_host=os.getenv("MQTT_HOST", "localhost"),
            mqtt_port=int(os.getenv("MQTT_PORT", "1883")),
            mqtt_username=os.getenv("MQTT_USERNAME") or None,
            mqtt_password=os.getenv("MQTT_PASSWORD") or None,
            mqtt_topic_prefix=os.getenv("MQTT_TOPIC_PREFIX", "smart-space/devices").strip("/"),
            mqtt_tls=_bool("MQTT_TLS"),
            mqtt_keepalive=int(os.getenv("MQTT_KEEPALIVE", "30")),
            environment=os.getenv("APP_ENV", "development").strip().lower(),
            log_level=os.getenv("LOG_LEVEL", "INFO").upper(),
            log_json=_bool("LOG_JSON"),
            cors_origins=cors,
            maintenance_interval=float(os.getenv("MAINTENANCE_INTERVAL", "5")),
            ack_timeout=int(os.getenv("ACK_TIMEOUT_SECONDS", "60")),
            command_rate_limit=int(os.getenv("COMMAND_RATE_LIMIT", "100")),
            assistant_enabled=_bool("ASSISTANT_ENABLED"),
            ollama_url=os.getenv("OLLAMA_URL", "http://localhost:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen2.5:7b"),
            ollama_timeout=float(os.getenv("OLLAMA_TIMEOUT", "120")),
            ollama_keep_alive=os.getenv("OLLAMA_KEEP_ALIVE", "30m"),
            assistant_language=os.getenv("ASSISTANT_LANG", "ru"),
        )

    def validate_for_production(self) -> None:
        """Refuse to start with obviously unsafe settings."""
        problems: list[str] = []
        if "change_me" in self.database_url or ":password@" in self.database_url:
            problems.append("DATABASE_URL contains a placeholder password")
        if self.mqtt_host not in {"localhost", "127.0.0.1"} and not (self.mqtt_username and self.mqtt_password):
            problems.append("MQTT_USERNAME/MQTT_PASSWORD are required for a remote broker")
        if problems:
            raise RuntimeError("unsafe production configuration: " + "; ".join(problems))
