"""SportRadar Tennis API client.

Handles authenticated HTTP requests, rate limiting (1 QPS), transient error retries,
JSON parsing, and strict credential protection.
"""

from __future__ import annotations

import time
from typing import Any, Dict, Optional, Tuple
import requests

from src.config import Config, mask_api_key
from src.logger import get_logger

logger = get_logger(__name__)


class SportRadarAPIError(Exception):
    """Base exception for SportRadar API client errors."""

    def __init__(self, message: str, status_code: Optional[int] = None, response_text: Optional[str] = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_text = response_text


class AuthenticationError(SportRadarAPIError):
    """Raised when authentication fails (HTTP 401, 403). Non-retryable."""


class NotFoundError(SportRadarAPIError):
    """Raised when a resource or endpoint is not found (HTTP 404). Non-retryable."""


class RateLimitError(SportRadarAPIError):
    """Raised when the API rate limit is exceeded (HTTP 429). Retryable."""


class ServerError(SportRadarAPIError):
    """Raised when a 5xx server-side error occurs. Retryable."""


class SportRadarClient:
    """Production-quality HTTP client for SportRadar Tennis API v3."""

    def __init__(
        self,
        api_key: Optional[str] = None,
        base_url: Optional[str] = None,
        access_level: Optional[str] = None,
        version: Optional[str] = None,
        language: Optional[str] = None,
        response_format: Optional[str] = None,
        rate_limit_delay: Optional[float] = None,
        timeout: Optional[int] = None,
        max_retries: Optional[int] = None,
    ):
        self.api_key = api_key if api_key is not None else Config.API_KEY
        self.base_url = (base_url or Config.BASE_URL).rstrip("/")
        self.access_level = access_level or Config.ACCESS_LEVEL
        self.version = version or Config.API_VERSION
        self.language = language or Config.LANGUAGE
        self.response_format = response_format or Config.FORMAT
        self.rate_limit_delay = rate_limit_delay if rate_limit_delay is not None else Config.RATE_LIMIT_DELAY
        self.timeout = timeout or Config.REQUEST_TIMEOUT
        self.max_retries = max_retries if max_retries is not None else Config.MAX_RETRIES

        self._last_request_time: float = 0.0
        self._session = requests.Session()

        if not self.api_key:
            logger.warning("SportRadarClient initialized without API key.")
        else:
            logger.info("SportRadarClient initialized. Key: %s, Access: %s, Version: %s",
                        mask_api_key(self.api_key), self.access_level, self.version)

    def _wait_for_rate_limit(self) -> None:
        """Enforce 1 QPS rate limit with safety margin."""
        now = time.monotonic()
        elapsed = now - self._last_request_time
        if elapsed < self.rate_limit_delay:
            sleep_time = self.rate_limit_delay - elapsed
            logger.debug("Rate limiter: sleeping for %.2fs", sleep_time)
            time.sleep(sleep_time)
        self._last_request_time = time.monotonic()

    def build_url(self, endpoint: str) -> str:
        """Construct standard SportRadar REST URL for an endpoint."""
        # Ensure endpoint has proper extension if not already present
        clean_endpoint = endpoint.strip("/")
        if not clean_endpoint.endswith(f".{self.response_format}"):
            clean_endpoint = f"{clean_endpoint}.{self.response_format}"

        return f"{self.base_url}/{self.access_level}/{self.version}/{self.language}/{clean_endpoint}"

    def get(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
    ) -> Tuple[int, Dict[str, Any], Dict[str, str]]:
        """Execute a GET request with rate-limiting, retries, and error handling.
        
        Returns:
            Tuple of (status_code, response_json_dict, response_headers_dict)
        """
        if not self.api_key:
            raise AuthenticationError("API Key is missing. Check .env configuration.")

        url = self.build_url(endpoint)
        headers = {
            "accept": "application/json",
            "x-api-key": self.api_key,
            "User-Agent": "TennisAnalytics/1.0",
        }

        # Masked URL for logging (endpoints do not contain credentials, but let's be clean)
        logger.info("Executing GET request to endpoint: %s", endpoint)

        for attempt in range(1, self.max_retries + 1):
            self._wait_for_rate_limit()

            try:
                response = self._session.get(
                    url,
                    headers=headers,
                    params=params,
                    timeout=self.timeout,
                )
            except requests.exceptions.Timeout as exc:
                logger.warning("Request timeout on attempt %d/%d for %s: %s",
                               attempt, self.max_retries, endpoint, exc)
                if attempt == self.max_retries:
                    raise SportRadarAPIError(f"Request timed out after {self.max_retries} attempts.") from exc
                time.sleep(Config.BACKOFF_FACTOR ** attempt)
                continue
            except requests.exceptions.ConnectionError as exc:
                logger.warning("Connection error on attempt %d/%d for %s: %s",
                               attempt, self.max_retries, endpoint, exc)
                # Reset session to clear stale sockets
                try:
                    self._session.close()
                except Exception:
                    pass
                self._session = requests.Session()
                if attempt == self.max_retries:
                    raise SportRadarAPIError(f"Connection failed after {self.max_retries} attempts.") from exc
                time.sleep(Config.BACKOFF_FACTOR ** attempt)
                continue
            except requests.exceptions.RequestException as exc:
                logger.error("Network request exception for %s: %s", endpoint, exc)
                raise SportRadarAPIError(f"Network request failed: {exc}") from exc

            status_code = response.status_code
            logger.info("Response received for %s: HTTP %d", endpoint, status_code)

            # Success
            if status_code == 200:
                try:
                    data = response.json()
                    return status_code, data, dict(response.headers)
                except ValueError as exc:
                    logger.error("Failed to parse JSON response from %s: %s", endpoint, exc)
                    raise SportRadarAPIError(f"Malformed JSON response from {endpoint}") from exc

            # Permanent Authentication / Authorization Errors (DO NOT RETRY)
            if status_code in (401, 403):
                msg = (
                    f"Authentication/Authorization failed (HTTP {status_code}) for endpoint '{endpoint}'. "
                    f"Verify API key validity, subscription package, and trial access."
                )
                logger.error("%s Response: %s", msg, response.text[:200])
                raise AuthenticationError(msg, status_code=status_code, response_text=response.text)

            # Permanent Resource Not Found (DO NOT RETRY)
            if status_code == 404:
                msg = f"Resource or endpoint not found (HTTP 404): '{endpoint}'."
                logger.error("%s Response: %s", msg, response.text[:200])
                raise NotFoundError(msg, status_code=status_code, response_text=response.text)

            # Rate Limit (429) - Retryable
            if status_code == 429:
                retry_after_str = response.headers.get("Retry-After")
                try:
                    retry_wait = float(retry_after_str) if retry_after_str else (Config.BACKOFF_FACTOR ** attempt)
                except ValueError:
                    retry_wait = Config.BACKOFF_FACTOR ** attempt

                logger.warning("Rate limit hit (HTTP 429) on attempt %d/%d. Waiting %.2fs before retry.",
                               attempt, self.max_retries, retry_wait)
                if attempt == self.max_retries:
                    raise RateLimitError(
                        f"Rate limit exceeded after {self.max_retries} attempts.",
                        status_code=status_code,
                        response_text=response.text,
                    )
                time.sleep(retry_wait)
                continue

            # Server Errors (5xx) - Retryable
            if 500 <= status_code < 600:
                logger.warning("Server error (HTTP %d) on attempt %d/%d for %s.",
                               status_code, attempt, self.max_retries, endpoint)
                if attempt == self.max_retries:
                    raise ServerError(
                        f"Server error HTTP {status_code} persists after {self.max_retries} attempts.",
                        status_code=status_code,
                        response_text=response.text,
                    )
                time.sleep(Config.BACKOFF_FACTOR ** attempt)
                continue

            # Any other unhandled HTTP error
            msg = f"Unexpected HTTP status {status_code} for endpoint '{endpoint}'."
            logger.error("%s Response: %s", msg, response.text[:200])
            raise SportRadarAPIError(msg, status_code=status_code, response_text=response.text)

        raise SportRadarAPIError(f"Request to {endpoint} failed after all retries.")

    def test_connection(self) -> Dict[str, Any]:
        """Test API connectivity using a minimal request without consuming excessive quota."""
        logger.info("Testing SportRadar API connectivity...")
        try:
            status_code, data, headers = self.get("competitions")
            return {
                "success": True,
                "status_code": status_code,
                "message": "Successfully authenticated and connected to SportRadar Tennis API.",
                "sample_keys": list(data.keys()) if isinstance(data, dict) else [],
            }
        except AuthenticationError as e:
            return {
                "success": False,
                "status_code": e.status_code or 401,
                "message": f"Authentication failed: {e}",
            }
        except SportRadarAPIError as e:
            return {
                "success": False,
                "status_code": e.status_code,
                "message": f"API connection error: {e}",
            }
        except Exception as e:
            return {
                "success": False,
                "status_code": None,
                "message": f"Unexpected error during connectivity test: {e}",
            }
