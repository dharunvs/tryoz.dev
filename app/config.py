"""Application configuration."""

from dataclasses import dataclass
from os import getenv
from pathlib import Path

from dotenv import load_dotenv


DOTENV_PATH = Path(__file__).resolve().parent.parent / ".env"


class SettingsError(ValueError):
    """An application setting has an invalid value."""


@dataclass(frozen=True, slots=True)
class Settings:
    database_url: str
    openai_api_key: str | None
    openai_base_url: str
    embedding_model: str
    embedding_dimensions: int
    # "openai" calls any OpenAI-compatible /embeddings endpoint; "local" runs a
    # small ONNX model in-process so a deployment needs no external provider.
    embedding_provider: str = "openai"
    reranker_enabled: bool = False
    reranker_model: str = "Xenova/ms-marco-MiniLM-L-6-v2"
    max_remote_repository_bytes: int = 1 * 1024 * 1024 * 1024
    max_git_metadata_bytes: int = 256 * 1024 * 1024
    require_preclone_size_check: bool = True
    trusted_git_hosts: tuple[str, ...] = ()
    # Public demos set this so visitors can search but not start ingestion.
    read_only: bool = False


def get_settings() -> Settings:
    """Load settings from the project .env file and process environment."""
    load_dotenv(DOTENV_PATH)
    embedding_dimensions = _embedding_dimensions()
    return Settings(
        database_url=getenv(
            "DATABASE_URL", "postgresql+psycopg://tryoz:tryoz@localhost:5432/tryoz"
        ),
        openai_api_key=getenv("OPENAI_API_KEY"),
        openai_base_url=getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/"),
        embedding_model=getenv("EMBEDDING_MODEL", "text-embedding-3-small"),
        embedding_dimensions=embedding_dimensions,
        embedding_provider=_choice("EMBEDDING_PROVIDER", "openai", {"openai", "local"}),
        reranker_enabled=_flag("RERANKER_ENABLED", False),
        reranker_model=getenv("RERANKER_MODEL", "Xenova/ms-marco-MiniLM-L-6-v2"),
        max_remote_repository_bytes=_positive_int("MAX_REMOTE_REPOSITORY_BYTES", 1 * 1024 * 1024 * 1024),
        max_git_metadata_bytes=_positive_int("MAX_GIT_METADATA_BYTES", 256 * 1024 * 1024),
        require_preclone_size_check=getenv("REQUIRE_PRECLONE_SIZE_CHECK", "true").lower() not in {"0", "false", "no"},
        trusted_git_hosts=tuple(item.strip().lower() for item in getenv("TRUSTED_GIT_HOSTS", "").split(",") if item.strip()),
        read_only=_flag("READ_ONLY", False),
    )


def _embedding_dimensions() -> int:
    value = getenv("EMBEDDING_DIMENSIONS", "1536")
    try:
        dimensions = int(value)
    except ValueError as error:
        raise SettingsError("EMBEDDING_DIMENSIONS must be an integer.") from error
    if dimensions < 1:
        raise SettingsError("EMBEDDING_DIMENSIONS must be positive.")
    return dimensions


def _choice(name: str, default: str, allowed: set[str]) -> str:
    value = getenv(name, default).strip().lower()
    if value not in allowed:
        raise SettingsError(f"{name} must be one of: {', '.join(sorted(allowed))}.")
    return value


def _flag(name: str, default: bool) -> bool:
    value = getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _positive_int(name: str, default: int) -> int:
    try:
        value = int(getenv(name, str(default)))
    except ValueError as error:
        raise SettingsError(f"{name} must be an integer.") from error
    if value < 1:
        raise SettingsError(f"{name} must be positive.")
    return value
