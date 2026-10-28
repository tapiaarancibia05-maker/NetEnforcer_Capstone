"""Tests del historial auxiliar de promotes (db-sot)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.config.settings import Settings
from netenforcer.diff_engine.compare import DiffResult
from netenforcer.sot.history_db import list_promote_events, record_promote_event
from netenforcer.sot.promote import PromoteResult


def _result(tmp_path: Path) -> PromoteResult:
    extract = tmp_path / "r1_20260101T000000Z.txt"
    extract.write_text("hostname r1\n", encoding="utf-8")
    sot = tmp_path / "frr" / "r1.conf"
    sot.parent.mkdir(parents=True, exist_ok=True)
    sot.write_text("hostname r1\n", encoding="utf-8")
    return PromoteResult(
        host_id="r1",
        kind="frr",
        ticket="CHG-TEST",
        extract_path=extract,
        sot_path=sot,
        dry_run=False,
        wrote=True,
        diff_before=DiffResult(host="r1", has_drift=False, equal_count=1, changes=[]),
        new_body="hostname r1\n",
        commit_hint="sot: CHG-TEST promover r1",
    )


def test_record_skipped_without_dsn(tmp_path: Path) -> None:
    settings = Settings(sot_history_dsn="", sot_root=tmp_path)
    assert record_promote_event(_result(tmp_path), settings=settings) is False


def test_record_inserts_when_dsn_ok(tmp_path: Path) -> None:
    settings = Settings(
        sot_history_dsn="postgresql://u:p@127.0.0.1:5432/sot_history",
        sot_root=tmp_path,
        netenforcer_ambiente="qa",
    )
    cur = MagicMock()
    conn = MagicMock()
    conn.cursor.return_value.__enter__.return_value = cur
    conn.__enter__.return_value = conn

    fake_psycopg = SimpleNamespace(connect=MagicMock(return_value=conn))
    with patch.dict("sys.modules", {"psycopg": fake_psycopg}):
        ok = record_promote_event(_result(tmp_path), settings=settings, actor="tester")

    assert ok is True
    fake_psycopg.connect.assert_called_once()
    cur.execute.assert_called_once()
    conn.commit.assert_called_once()


def test_record_db_error_is_best_effort(tmp_path: Path) -> None:
    settings = Settings(sot_history_dsn="postgresql://u:p@127.0.0.1:5432/x", sot_root=tmp_path)
    fake_psycopg = SimpleNamespace(connect=MagicMock(side_effect=OSError("down")))
    with patch.dict("sys.modules", {"psycopg": fake_psycopg}):
        assert record_promote_event(_result(tmp_path), settings=settings) is False


def test_list_requires_valid_limit() -> None:
    with pytest.raises(ValueError):
        list_promote_events(limit=0)


def test_list_empty_without_dsn() -> None:
    settings = Settings(sot_history_dsn="")
    assert list_promote_events(settings=settings) == []
