from __future__ import annotations

from pathlib import Path


def test_readme_contains_required_reviewer_sections():
    readme = Path("README.md").read_text(encoding="utf-8")

    for heading in [
        "Architecture",
        "Setup",
        "AI and retrieval",
        "Persistence",
        "Tradeoffs",
        "secret_key.txt",
    ]:
        assert heading in readme
