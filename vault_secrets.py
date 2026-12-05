from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import hvac

DEFAULT_VAULT_ADDR = "http://127.0.0.1:8200"
DEFAULT_VAULT_MOUNT = "secret"
DEFAULT_TOKEN_PATH = "~/.vault-token"


class VaultSecretError(RuntimeError):
    """Raised when a secret or Vault session cannot be retrieved."""


def resolve_vault_token(token_path: str | Path | None = None) -> str:
    if env_token := os.getenv("VAULT_TOKEN"):
        return env_token.strip()

    resolved_path = Path(
        token_path or os.getenv("VAULT_TOKEN_PATH", DEFAULT_TOKEN_PATH)
    ).expanduser()

    if not resolved_path.is_file():
        raise VaultSecretError(f"Vault token file not found at {resolved_path}")

    token = resolved_path.read_text(encoding="utf-8").strip()
    if not token:
        raise VaultSecretError(f"Vault token file is empty at {resolved_path}")

    return token


def get_vault_client(
    url: str | None = None,
    token: str | None = None,
    token_path: str | Path | None = None,
) -> hvac.Client:
    vault_url = (url or os.getenv("VAULT_ADDR") or DEFAULT_VAULT_ADDR).strip()
    vault_token = (token or resolve_vault_token(token_path)).strip()

    client = hvac.Client(url=vault_url, token=vault_token)
    if not client.is_authenticated():
        raise VaultSecretError(
            f"Vault authentication failed for {vault_url}; check token or unseal status"
        )

    return client


def read_kv_secret(
    path: str,
    mount_point: str = DEFAULT_VAULT_MOUNT,
    client: hvac.Client | None = None,
    version: int | None = None,
) -> dict[str, Any]:
    active_client = client or get_vault_client()
    clean_path = path.strip("/")

    try:
        response = active_client.secrets.kv.v2.read_secret_version(
            path=clean_path,
            mount_point=mount_point,
            version=version,
            raise_on_deleted_version=True,
        )
    except Exception as exc:
        raise VaultSecretError(
            f"Failed to read KV v2 secret '{mount_point}/data/{clean_path}': {exc}"
        ) from exc

    data = response.get("data", {}).get("data")
    if not isinstance(data, dict) or not data:
        raise VaultSecretError(
            f"No secret data dictionary found at '{mount_point}/data/{clean_path}'"
        )

    return dict(data)


def get_gemini_api_key(
    env_var: str = "GEMINI_API_KEY",
    client: hvac.Client | None = None,
) -> str:
    if env_key := os.getenv(env_var):
        return env_key.strip()

    secret_data = read_kv_secret("gemini", mount_point=DEFAULT_VAULT_MOUNT, client=client)
    api_key = str(secret_data.get("api_key", "")).strip()
    if not api_key:
        raise VaultSecretError("Missing or empty 'api_key' in secret/data/gemini")

    return api_key


def get_portfolio_credentials(client: hvac.Client | None = None) -> dict[str, str]:
    secret_data = read_kv_secret(
        "portfolio", mount_point=DEFAULT_VAULT_MOUNT, client=client
    )
    required_keys = ("WEBULL_APP_KEY", "WEBULL_APP_SECRET", "WEBULL_ENVIRONMENT")
    missing = [key for key in required_keys if not str(secret_data.get(key, "")).strip()]
    if missing:
        raise VaultSecretError(
            f"Missing keys in secret/data/portfolio: {', '.join(missing)}"
        )

    return {
        key: str(secret_data[key]).strip()
        for key in required_keys
    }
