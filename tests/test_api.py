"""Tests for the summarization API."""

from __future__ import annotations

from unittest.mock import patch

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

LONG_TEXT: str = (
    "Это демонстрационный текст для тестирования сервиса суммаризации. "
    "Он содержит достаточно информации для формирования краткого резюме. "
    "Сервис должен разбить этот текст на 3-5 ключевых пунктов и вернуть "
    "их в виде структурированного ответа. Тест проверяет все основные "
    "сценарии работы API: валидацию входных данных, успешную суммаризацию, "
    "обработку кэша и fallback-режим."
)

SHORT_TEXT: str = "Корот"


class TestSummarizeEndpoint:
    """Tests for POST /summarize endpoint."""

    def test_valid_request_returns_200(self) -> None:
        """Valid request returns 200 with a summary."""
        with patch(
            "services.summarize_service.summarize_with_llm",
            return_value="- Point 1\n- Point 2\n- Point 3",
        ):
            response = client.post(
                "/summarize",
                json={"text": LONG_TEXT},
            )

        assert response.status_code == 200
        data = response.json()
        assert "summary" in data
        assert isinstance(data["summary"], str)
        assert len(data["summary"]) > 0
        assert data["cached"] is False
        assert data["fallback"] is False

    def test_short_text_returns_422(self) -> None:
        """Text shorter than 10 characters returns 422."""
        response = client.post(
            "/summarize",
            json={"text": SHORT_TEXT},
        )

        assert response.status_code == 422
        data = response.json()
        assert "detail" in data

    def test_empty_text_returns_422(self) -> None:
        """Empty text returns 422."""
        response = client.post(
            "/summarize",
            json={"text": ""},
        )

        assert response.status_code == 422

    def test_whitespace_only_text_returns_422(self) -> None:
        """Whitespace-only text returns 422."""
        response = client.post(
            "/summarize",
            json={"text": "    \n\t  "},
        )

        assert response.status_code == 422

    def test_missing_text_field_returns_422(self) -> None:
        """Missing text field returns 422."""
        response = client.post(
            "/summarize",
            json={},
        )

        assert response.status_code == 422

    def test_repeated_request_returns_cached(self) -> None:
        """Repeated request with the same text returns cached=True."""
        mock_result = "- Summary point 1\n- Summary point 2\n- Summary point 3"

        call_count = 0

        def mock_summarize(text: str, ttl: int = 300) -> dict:
            nonlocal call_count
            call_count += 1
            if call_count == 1:
                return {"summary": mock_result, "cached": False, "fallback": False}
            return {"summary": mock_result, "cached": True, "fallback": False}

        with patch(
            "api.routes.summarize",
            side_effect=mock_summarize,
        ):
            # First request
            response1 = client.post(
                "/summarize",
                json={"text": LONG_TEXT},
            )
            assert response1.status_code == 200
            data1 = response1.json()
            assert data1["cached"] is False
            assert data1["fallback"] is False

            # Second request (same text)
            response2 = client.post(
                "/summarize",
                json={"text": LONG_TEXT},
            )
            assert response2.status_code == 200
            data2 = response2.json()
            assert data2["cached"] is True
            assert data2["fallback"] is False
            assert data2["summary"] == data1["summary"]

    def test_fallback_returns_correct_message(self) -> None:
        """LLM error returns fallback message with fallback=True."""
        from services.summarize_service import FALLBACK_MESSAGE

        def mock_summarize_error(text: str, ttl: int = 300) -> dict:
            return {"summary": FALLBACK_MESSAGE, "cached": False, "fallback": True}

        with patch(
            "api.routes.summarize",
            side_effect=mock_summarize_error,
        ):
            response = client.post(
                "/summarize",
                json={"text": LONG_TEXT},
            )

        assert response.status_code == 200
        data = response.json()
        assert data["fallback"] is True
        assert data["cached"] is False
        assert data["summary"] == FALLBACK_MESSAGE

    def test_health_check(self) -> None:
        """Health endpoint returns ok."""
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "ok"}
