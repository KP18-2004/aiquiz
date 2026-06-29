from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


class UserSafeError(RuntimeError):
    """Error whose message can be shown to users without exposing secrets."""


class ConfigurationError(UserSafeError):
    pass


@dataclass(frozen=True)
class AppConfig:
    project_root: Path
    database_path: Path
    secret_key_path: Path


def find_project_root(start: Path | None = None) -> Path:
    current = (start or Path.cwd()).resolve()
    for candidate in [current, *current.parents]:
        if (candidate / ".specify").exists() or (candidate / "secret_key.txt").exists():
            return candidate
    return current


def build_config(project_root: Path | None = None, database_path: Path | None = None) -> AppConfig:
    root = find_project_root(project_root)
    return AppConfig(
        project_root=root,
        database_path=database_path or root / "aiquiz.db",
        secret_key_path=root / "secret_key.txt",
    )


def load_ai_secret(secret_path: Path) -> str:
    try:
        raw = secret_path.read_text(encoding="utf-8")
    except FileNotFoundError as exc:
        raise ConfigurationError("AI credential file secret_key.txt is missing.") from exc
    except OSError as exc:
        raise ConfigurationError("AI credential file secret_key.txt cannot be read.") from exc

    secret = raw.strip()
    if not secret:
        raise ConfigurationError("AI credential file secret_key.txt is empty.")
    return secret
