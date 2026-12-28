"""HTTP client for BrsApi TSETMC endpoints."""

from __future__ import annotations

import json
import os
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any

from config.settings import BRSAPI_KEY

import requests

from src.loaders.exceptions import (
    LoaderConfigurationError,
    SourceAccessError,
)

from .models import TsetmcSnapshot

from config.logging_config import get_logger

logger = get_logger("tsetmc")


TSETMC_API_BASE_URL = (
    "https://api.brsapi.ir/Tsetmc/AllSymbols.php"
)

DEFAULT_TIMEOUT = (10, 30)
DEFAULT_CHUNK_SIZE = 64 * 1024

DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 6.1; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36 OPR/106.0.0.0"
    ),
    "Accept": "application/json, text/plain, */*",
}

ProgressCallback = Callable[
    [str, dict[str, Any]],
    None,
]

def _report_progress(
    callback: ProgressCallback | None,
    event: str,
    **details: Any,
) -> None:
    """Report an optional ingestion progress event."""

    if callback is not None:
        callback(event, details)

@dataclass(frozen=True, slots=True)
class TsetmcClientConfig:
    """Configuration for the BrsApi TSETMC client."""

    api_key: str
    base_url: str = TSETMC_API_BASE_URL
    timeout: tuple[int, int] = DEFAULT_TIMEOUT

    def __post_init__(self) -> None:
        if not self.api_key or not self.api_key.strip():
            raise LoaderConfigurationError(
                "BrsApi API key is required."
            )

        if not self.base_url.startswith("https://"):
            raise LoaderConfigurationError(
                "TSETMC API base URL must use HTTPS."
            )

        if (
            len(self.timeout) != 2
            or any(value <= 0 for value in self.timeout)
        ):
            raise LoaderConfigurationError(
                "timeout must contain two positive values."
            )

    @classmethod
    def from_env(cls) -> "TsetmcClientConfig":
        """Create configuration from environment variables."""
        
        if not BRSAPI_KEY:
            raise LoaderConfigurationError(
                "Environment variable BRSAPI_KEY is not set."
            )

        return cls(api_key=BRSAPI_KEY)


class TsetmcClient:
    """Client for retrieving all TSETMC symbols from BrsApi."""

    def __init__(
        self,
        config: TsetmcClientConfig,
        session: requests.Session | None = None,
    ) -> None:
        self.config = config
        self.session = session or requests.Session()

    def fetch_all_symbols(
        self,
        *,
        symbol_type: str | int | None = None,
        progress_callback: ProgressCallback | None = None,
    ) -> TsetmcSnapshot:
        """Fetch all available symbols.

        The optional API parameter ``type`` is omitted when None.
        The API response is preserved without field-level modification.
        """
        if isinstance(symbol_type, bool):
            raise ValueError("symbol_type cannot be boolean.")

        if symbol_type is not None and not isinstance(
            symbol_type, (str, int)
        ):
            raise TypeError("symbol_type must be str, int, or None.")

        params: dict[str, str | int] = {
            "key": self.config.api_key,
        }

        if symbol_type is not None:
            params["type"] = symbol_type

        _report_progress(
            progress_callback,
            "request_started",
            attempt=1,
        )

        response = None
        chunks: list[bytes] = []
        received_bytes = 0
        
        try:
            response = self.session.get(
                self.config.base_url,
                params=params,
                headers=DEFAULT_HEADERS,
                timeout=self.config.timeout,
                stream=True,
            )
            response.raise_for_status()

            _report_progress(
                progress_callback,
                "response_received",
                status_code=response.status_code,
            )

            for chunk in response.iter_content(
                chunk_size=DEFAULT_CHUNK_SIZE
            ):
                if not chunk:
                    continue

                chunks.append(chunk)
                received_bytes += len(chunk)

                _report_progress(
                    progress_callback,
                    "data_chunk_received",
                    received_bytes=received_bytes,
                )

        except requests.RequestException as exc:
            # Do not include request parameters or the API key in errors.
            logger.exception(
                "TSETMC HTTP request failed."
            )

            _report_progress(
                progress_callback,
                "request_failed",
                error_type=type(exc).__name__,
            )
                
            raise SourceAccessError(
                "Failed to retrieve TSETMC all-symbol data."
            ) from exc

        finally:
            if response is not None:
                response.close()

        raw_data = b"".join(chunks)

        try:
            payload: Any = json.loads(raw_data)

        except (json.JSONDecodeError, UnicodeDecodeError) as exc:

            logger.exception(
                "TSETMC returned invalid JSON response."
            )

            raise SourceAccessError(
                "BrsApi returned an invalid JSON response."
            ) from exc

        if not isinstance(payload, list):

            logger.error(
                "Unexpected TSETMC response schema. "
                "Expected JSON list, received: %s",
                type(payload).__name__
            )

            raise SourceAccessError(
                "Unexpected BrsApi response schema: "
                "expected a JSON list."
            )

        if any(not isinstance(item, dict) for item in payload):

            logger.error(
                "Invalid TSETMC response: "
                "one or more symbol records are not JSON objects."
            )
            
            raise SourceAccessError(
                "Unexpected BrsApi response: "
                "each symbol record must be a JSON object."
            )

        _report_progress(
            progress_callback,
            "json_parsed",
            record_count=len(payload),
            received_bytes=received_bytes,
        )

        safe_params = {
            key: value
            for key, value in params.items()
            if key != "key"
        }

        return TsetmcSnapshot(
            fetched_at=datetime.now(UTC),
            endpoint=self.config.base_url,
            request_params=safe_params,
            records=tuple(payload),
        )