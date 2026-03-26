"""Base integration classes with OAuth 2.0 support.

Patterns reused from PersonalOS whoop_sync.py.
"""

import json
import time
from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

from reaper.core.config import settings


@dataclass
class TokenData:
    """OAuth token container."""
    access_token: str
    refresh_token: str | None = None
    expires_at: float | None = None
    token_type: str = "Bearer"

    @property
    def is_expired(self) -> bool:
        """Check if access token is expired (with 60s buffer)."""
        if self.expires_at is None:
            return False
        return time.time() >= self.expires_at - 60


class BaseIntegration(ABC):
    """
    Base class for all external service integrations.

    Provides:
    - HTTP client with retry logic
    - Rate limiting
    - Error handling
    """

    BASE_URL: str = ""
    TIMEOUT: int = 30

    def __init__(self):
        self.client = httpx.Client(
            base_url=self.BASE_URL,
            timeout=self.TIMEOUT,
            headers=self._default_headers(),
        )

    def _default_headers(self) -> dict[str, str]:
        """Default HTTP headers."""
        return {
            "User-Agent": "Reaper/1.0",
            "Accept": "application/json",
        }

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
    )
    def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        json_data: dict[str, Any] | None = None,
        headers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        """
        Make HTTP request with retry logic.

        Args:
            method: HTTP method (GET, POST, etc.)
            path: API path
            params: Query parameters
            json_data: JSON body
            headers: Additional headers

        Returns:
            Parsed JSON response
        """
        response = self.client.request(
            method=method,
            url=path,
            params=params,
            json=json_data,
            headers=headers,
        )
        response.raise_for_status()
        return response.json()

    def get(self, path: str, **kwargs) -> dict[str, Any]:
        return self._request("GET", path, **kwargs)

    def post(self, path: str, **kwargs) -> dict[str, Any]:
        return self._request("POST", path, **kwargs)

    def put(self, path: str, **kwargs) -> dict[str, Any]:
        return self._request("PUT", path, **kwargs)

    def delete(self, path: str, **kwargs) -> dict[str, Any]:
        return self._request("DELETE", path, **kwargs)

    def close(self):
        """Close HTTP client."""
        self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()


class OAuthIntegration(BaseIntegration):
    """
    Base class for OAuth 2.0 integrations.

    Provides:
    - Token caching
    - Automatic refresh
    - Authorization flow helpers
    """

    TOKEN_URL: str = ""
    AUTH_URL: str = ""
    SCOPES: str = ""

    def __init__(self, token_cache_path: str | None = None):
        super().__init__()
        self.token_cache_path = Path(
            token_cache_path or f"~/.config/reaper/tokens/{self.__class__.__name__.lower()}.json"
        ).expanduser()
        self._tokens: TokenData | None = None

    def _load_cached_tokens(self) -> TokenData | None:
        """Load tokens from cache file."""
        if not self.token_cache_path.exists():
            return None

        try:
            data = json.loads(self.token_cache_path.read_text())
            return TokenData(
                access_token=data["access_token"],
                refresh_token=data.get("refresh_token"),
                expires_at=data.get("expires_at"),
            )
        except (json.JSONDecodeError, KeyError):
            return None

    def _save_tokens(self, tokens: TokenData) -> None:
        """Save tokens to cache file."""
        self.token_cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.token_cache_path.write_text(
            json.dumps({
                "access_token": tokens.access_token,
                "refresh_token": tokens.refresh_token,
                "expires_at": tokens.expires_at,
            }, indent=2)
        )
        self.token_cache_path.chmod(0o600)

    @abstractmethod
    def _get_client_credentials(self) -> tuple[str, str]:
        """Return (client_id, client_secret) tuple."""
        pass

    def refresh_tokens(self, refresh_token: str) -> TokenData:
        """
        Refresh access token using refresh token.

        Args:
            refresh_token: OAuth refresh token

        Returns:
            New TokenData with fresh access token
        """
        client_id, client_secret = self._get_client_credentials()

        response = httpx.post(
            self.TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": refresh_token,
                "client_id": client_id,
                "client_secret": client_secret,
            },
            timeout=self.TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        tokens = TokenData(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token", refresh_token),
            expires_at=time.time() + data.get("expires_in", 3600),
        )
        self._save_tokens(tokens)
        return tokens

    def exchange_code(self, code: str, redirect_uri: str) -> TokenData:
        """
        Exchange authorization code for tokens.

        Args:
            code: Authorization code from callback
            redirect_uri: Redirect URI used in auth flow

        Returns:
            TokenData with access and refresh tokens
        """
        client_id, client_secret = self._get_client_credentials()

        response = httpx.post(
            self.TOKEN_URL,
            data={
                "grant_type": "authorization_code",
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
            },
            timeout=self.TIMEOUT,
        )
        response.raise_for_status()
        data = response.json()

        tokens = TokenData(
            access_token=data["access_token"],
            refresh_token=data.get("refresh_token"),
            expires_at=time.time() + data.get("expires_in", 3600),
        )
        self._save_tokens(tokens)
        return tokens

    def get_access_token(self) -> str:
        """
        Get valid access token, refreshing if necessary.

        Returns:
            Valid access token string
        """
        # Try cached tokens first
        if self._tokens is None:
            self._tokens = self._load_cached_tokens()

        # If no tokens, raise error (need to authorize first)
        if self._tokens is None:
            raise ValueError(
                f"No tokens found. Run authorization flow first for {self.__class__.__name__}."
            )

        # Refresh if expired
        if self._tokens.is_expired and self._tokens.refresh_token:
            self._tokens = self.refresh_tokens(self._tokens.refresh_token)

        return self._tokens.access_token

    def _default_headers(self) -> dict[str, str]:
        """Include Authorization header if tokens available."""
        headers = super()._default_headers()
        try:
            headers["Authorization"] = f"Bearer {self.get_access_token()}"
        except ValueError:
            pass  # No tokens yet
        return headers

    def build_auth_url(self, redirect_uri: str, state: str) -> str:
        """
        Build OAuth authorization URL.

        Args:
            redirect_uri: Callback URL
            state: CSRF state token

        Returns:
            Full authorization URL
        """
        from urllib.parse import urlencode

        client_id, _ = self._get_client_credentials()
        params = {
            "client_id": client_id,
            "redirect_uri": redirect_uri,
            "response_type": "code",
            "scope": self.SCOPES,
            "state": state,
        }
        return f"{self.AUTH_URL}?{urlencode(params)}"
