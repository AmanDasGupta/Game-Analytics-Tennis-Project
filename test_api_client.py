"""Unit tests for SportRadar API Client (using unittest.mock to protect API quota)."""

import json
from unittest.mock import MagicMock, patch
import pytest
import requests

from src.api_client import (
    AuthenticationError,
    NotFoundError,
    RateLimitError,
    ServerError,
    SportRadarAPIError,
    SportRadarClient,
)
from src.config import mask_api_key


class TestAPIClientConfig:
    """Tests for API client configuration and key masking."""

    def test_api_key_masking(self):
        assert mask_api_key(None) == "<NOT_SET>"
        assert mask_api_key("") == "<NOT_SET>"
        assert mask_api_key("12345") == "***"
        assert mask_api_key("test_mock_api_key_string_12345_sample") == "test...ple"

    def test_url_construction(self):
        client = SportRadarClient(
            api_key="mock_key_12345",
            base_url="https://api.sportradar.com/tennis",
            access_level="trial",
            version="v3",
            language="en",
            response_format="json",
        )
        url = client.build_url("competitions")
        assert url == "https://api.sportradar.com/tennis/trial/v3/en/competitions.json"

        url_with_ext = client.build_url("complexes.json")
        assert url_with_ext == "https://api.sportradar.com/tennis/trial/v3/en/complexes.json"


class TestAPIClientResponses:
    """Tests for HTTP response handling with mocked network calls."""

    @pytest.fixture
    def client(self):
        return SportRadarClient(
            api_key="mock_test_key_123",
            rate_limit_delay=0.0,
            max_retries=2,
            timeout=5,
        )

    def test_successful_200_json_response(self, client):
        mock_data = {"generated_at": "2026-11-22T00:00:00Z", "competitions": []}
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = mock_data
        mock_resp.headers = {"Content-Type": "application/json"}

        with patch.object(client._session, "get", return_value=mock_resp) as mock_get:
            status, data, headers = client.get("competitions")
            assert status == 200
            assert data == mock_data
            assert "Content-Type" in headers
            mock_get.assert_called_once()
            call_headers = mock_get.call_args[1]["headers"]
            assert call_headers["x-api-key"] == "mock_test_key_123"
            assert call_headers["accept"] == "application/json"

    def test_authentication_error_401_no_retry(self, client):
        mock_resp = MagicMock()
        mock_resp.status_code = 401
        mock_resp.text = "Unauthorized - Invalid API Key"

        with patch.object(client._session, "get", return_value=mock_resp) as mock_get:
            with pytest.raises(AuthenticationError) as exc_info:
                client.get("competitions")
            assert "HTTP 401" in str(exc_info.value)
            # Permanent error must NOT retry
            assert mock_get.call_count == 1

    def test_authorization_error_403_no_retry(self, client):
        mock_resp = MagicMock()
        mock_resp.status_code = 403
        mock_resp.text = "Forbidden - Subscription access restricted"

        with patch.object(client._session, "get", return_value=mock_resp) as mock_get:
            with pytest.raises(AuthenticationError) as exc_info:
                client.get("competitions")
            assert "HTTP 403" in str(exc_info.value)
            assert mock_get.call_count == 1

    def test_not_found_error_404_no_retry(self, client):
        mock_resp = MagicMock()
        mock_resp.status_code = 404
        mock_resp.text = "Not Found"

        with patch.object(client._session, "get", return_value=mock_resp) as mock_get:
            with pytest.raises(NotFoundError) as exc_info:
                client.get("invalid_endpoint")
            assert "HTTP 404" in str(exc_info.value)
            assert mock_get.call_count == 1

    def test_rate_limit_429_retries_and_raises(self, client):
        mock_resp = MagicMock()
        mock_resp.status_code = 429
        mock_resp.headers = {"Retry-After": "0.01"}
        mock_resp.text = "Too Many Requests"

        with patch.object(client._session, "get", return_value=mock_resp) as mock_get:
            with patch("time.sleep"):
                with pytest.raises(RateLimitError):
                    client.get("competitions")
                assert mock_get.call_count == client.max_retries

    def test_server_error_500_retries_and_raises(self, client):
        mock_resp = MagicMock()
        mock_resp.status_code = 500
        mock_resp.text = "Internal Server Error"

        with patch.object(client._session, "get", return_value=mock_resp) as mock_get:
            with patch("time.sleep"):
                with pytest.raises(ServerError):
                    client.get("competitions")
                assert mock_get.call_count == client.max_retries

    def test_malformed_json_raises_api_error(self, client):
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.side_effect = ValueError("Invalid JSON token")

        with patch.object(client._session, "get", return_value=mock_resp):
            with pytest.raises(SportRadarAPIError) as exc_info:
                client.get("competitions")
            assert "Malformed JSON" in str(exc_info.value)

    def test_missing_api_key_raises_auth_error(self):
        client = SportRadarClient(api_key="")
        with pytest.raises(AuthenticationError):
            client.get("competitions")
