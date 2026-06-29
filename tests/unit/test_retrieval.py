from __future__ import annotations

from aiquiz.services.retrieval import WikipediaRetriever


class Response:
    def __init__(self, payload, status_error=False):
        self.payload = payload
        self.status_error = status_error

    def raise_for_status(self):
        if self.status_error:
            raise RuntimeError("network")

    def json(self):
        return self.payload


def test_retrieval_success(monkeypatch):
    calls = []

    def fake_get(url, **kwargs):
        calls.append(url)
        if "w/api.php" in url:
            return Response(["Photosynthesis", ["Photosynthesis"]])
        return Response(
            {
                "extract": "Photosynthesis turns light into chemical energy.",
                "content_urls": {"desktop": {"page": "https://example.test/photosynthesis"}},
            }
        )

    monkeypatch.setattr("aiquiz.services.retrieval.requests.get", fake_get)

    result = WikipediaRetriever().retrieve("Photosynthesis")

    assert result.retrieval_status == "grounded"
    assert result.source_title == "Photosynthesis"
    assert "chemical energy" in result.summary


def test_retrieval_no_result(monkeypatch):
    monkeypatch.setattr(
        "aiquiz.services.retrieval.requests.get",
        lambda *args, **kwargs: Response(["Unknown", []]),
    )

    result = WikipediaRetriever().retrieve("zzzz")

    assert result.retrieval_status == "unavailable"


def test_retrieval_failure(monkeypatch):
    monkeypatch.setattr(
        "aiquiz.services.retrieval.requests.get",
        lambda *args, **kwargs: Response({}, status_error=True),
    )

    result = WikipediaRetriever().retrieve("Photosynthesis")

    assert result.retrieval_status == "failed"
