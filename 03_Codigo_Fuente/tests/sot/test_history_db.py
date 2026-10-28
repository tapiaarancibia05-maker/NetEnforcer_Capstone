"""Tests del historial auxiliar de control de cambios (db-sot)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

from netenforcer.config.settings import Settings
from netenforcer.diff_engine.compare import DiffResult
from netenforcer.sot.history_db import (
    diff_summary_from_reviewed,
    list_change_control_events,
    list_promote_events,
    record_promote_event,
    record_rollback_event,
)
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
        ok = record_promote_event(
            _result(tmp_path),
            settings=settings,
            actor="tester",
            audit_id="SOT-r1-test",
        )

    assert ok is True
    assert fake_psycopg.connect.call_count >= 1
    assert cur.execute.call_count >= 1
    conn.commit.assert_called()


def test_record_db_error_is_best_effort(tmp_path: Path) -> None:
    settings = Settings(sot_history_dsn="postgresql://u:p@127.0.0.1:5432/x", sot_root=tmp_path)
    fake_psycopg = SimpleNamespace(connect=MagicMock(side_effect=OSError("down")))
    with patch.dict("sys.modules", {"psycopg": fake_psycopg}):
        assert record_promote_event(_result(tmp_path), settings=settings) is False


def test_list_requires_valid_limit() -> None:
    with pytest.raises(ValueError):
        list_promote_events(limit=0)
    with pytest.raises(ValueError):
        list_change_control_events(limit=0)


def test_list_empty_without_dsn() -> None:
    settings = Settings(sot_history_dsn="")
    assert list_promote_events(settings=settings) == []
    assert list_change_control_events(settings=settings) == []


def test_diff_summary_from_reviewed() -> None:
    count, text = diff_summary_from_reviewed(
        {"remove": [" shutdown"], "restore": [" no shutdown"]}
    )
    assert count == 2
    assert "removed: shutdown" in text
    assert "added: no shutdown" in text


def test_record_rollback_event(tmp_path: Path) -> None:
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
        ok = record_rollback_event(
            audit_id="RB-r4-20261028T000000Z",
            host_id="r4",
            operator="cristian",
            reason="CHG-051 · shutdown no autorizado en eth2",
            status="applied",
            sot_commit="abc1234",
            verification_status="sync",
            kind="frr",
            sot_relpath="frr/r4.conf",
            reviewed={"remove": [" shutdown"], "restore": []},
            settings=settings,
        )

    assert ok is True
    sql = cur.execute.call_args[0][0]
    assert "change_control_events" in sql
    params = cur.execute.call_args[0][1]
    assert params[0] == "RB-r4-20261028T000000Z"
    assert params[1] == "rollback"
    assert params[2] == "r4"
    assert "cristian" in params
