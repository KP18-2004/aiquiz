from __future__ import annotations

from dataclasses import dataclass
from urllib.parse import quote

import requests


@dataclass(frozen=True)
class RetrievalResult:
    source_title: str
    source_url: str
    summary: str
    retrieval_status: str


class WikipediaRetriever:
    def __init__(self, timeout_seconds: float = 6.0) -> None:
        self.timeout_seconds = timeout_seconds

    def retrieve(self, topic: str) -> RetrievalResult:
        try:
            search = requests.get(
                "https://en.wikipedia.org/w/api.php",
                params={
                    "action": "opensearch",
                    "search": topic,
                    "limit": 1,
                    "namespace": 0,
                    "format": "json",
                },
                timeout=self.timeout_seconds,
            )
            search.raise_for_status()
            payload = search.json()
            titles = payload[1] if len(payload) > 1 else []
            if not titles:
                return RetrievalResult("", "", "", "unavailable")

            title = titles[0]
            summary = requests.get(
                f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}",
                timeout=self.timeout_seconds,
            )
            summary.raise_for_status()
            data = summary.json()
            extract = (data.get("extract") or "").strip()
            source_url = (
                data.get("content_urls", {})
                .get("desktop", {})
                .get("page", "")
            )
            if not extract:
                return RetrievalResult(title, source_url, "", "unavailable")
            return RetrievalResult(title, source_url, extract, "grounded")
        except Exception:
            return RetrievalResult("", "", "", "failed")
