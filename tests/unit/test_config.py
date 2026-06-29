from __future__ import annotations

from pathlib import Path

import pytest

from aiquiz.config import ConfigurationError, load_ai_secret


def test_load_ai_secret_reads_trimmed_value(tmp_path: Path):
    path = tmp_path / "secret_key.txt"
    path.write_text("  sk-test\n", encoding="utf-8")

    assert load_ai_secret(path) == "sk-test"


def test_load_ai_secret_rejects_missing_file(tmp_path: Path):
    with pytest.raises(ConfigurationError) as error:
        load_ai_secret(tmp_path / "secret_key.txt")

    assert "missing" in str(error.value)
    assert "sk-" not in str(error.value)


def test_load_ai_secret_rejects_empty_file(tmp_path: Path):
    path = tmp_path / "secret_key.txt"
    path.write_text(" \n", encoding="utf-8")

    with pytest.raises(ConfigurationError) as error:
        load_ai_secret(path)

    assert "empty" in str(error.value)
