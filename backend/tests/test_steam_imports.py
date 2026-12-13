import asyncio
import sqlite3
from contextlib import closing
from unittest.mock import AsyncMock

import pytest
from fastapi import HTTPException
from redis.exceptions import ConnectionError

from backend.app.matches import steam_imports


@pytest.fixture(autouse=True)
def isolate_import_store(monkeypatch, tmp_path):
    database = tmp_path / "steam_imports.sqlite3"
    monkeypatch.setattr(steam_imports, "IMPORTS_DATABASE", database)
    return database


@pytest.mark.parametrize("match_ids", [[], ["9007199254740993", "9007199254740995"]])
def test_imports_read_only_completed_matches_for_the_account(monkeypatch, match_ids):
    redis = AsyncMock()
    redis.zrange.return_value = match_ids
    monkeypatch.setattr(steam_imports, "redis", redis)
    monkeypatch.setattr(steam_imports, "PIPELINE_NAMESPACE", "test:history")

    assert asyncio.run(steam_imports.get_imported_match_ids("76561198000000001")) == frozenset(match_ids)
    redis.zrange.assert_awaited_once_with("test:history:user:76561198000000001:processed", 0, -1)


def test_imports_report_unavailable_index(monkeypatch):
    redis = AsyncMock()
    redis.zrange.side_effect = ConnectionError("unavailable")
    monkeypatch.setattr(steam_imports, "redis", redis)

    with pytest.raises(HTTPException) as error:
        asyncio.run(steam_imports.get_imported_match_ids("76561198000000001"))
    assert error.value.status_code == 503


def test_missing_store_is_never_created_on_read(monkeypatch, isolate_import_store):
    redis = AsyncMock()
    redis.zrange.return_value = []
    monkeypatch.setattr(steam_imports, "redis", redis)

    assert asyncio.run(steam_imports.get_imported_match_ids("76561198000000001")) == frozenset()
    assert not isolate_import_store.exists()


@pytest.mark.parametrize("redis_ids", [[], ["steam-a", "redis-only"]])
def test_confirmed_imports_include_only_the_current_namespace_and_account(
    monkeypatch, isolate_import_store, redis_ids,
):
    owner = "76561198000000001"
    with closing(sqlite3.connect(isolate_import_store)) as db:
        db.execute("CREATE TABLE steam_imports (namespace TEXT, steam_id TEXT, match_id TEXT, match_date TEXT)")
        db.executemany("INSERT INTO steam_imports(namespace, steam_id, match_id) VALUES (?, ?, ?)", [
            ("active", owner, "steam-a"),
            ("active", "76561198000000002", "another-user"),
            ("other", owner, "another-namespace"),
        ])
        db.commit()
    redis = AsyncMock()
    redis.zrange.return_value = redis_ids
    monkeypatch.setattr(steam_imports, "redis", redis)
    monkeypatch.setattr(steam_imports, "PIPELINE_NAMESPACE", "active")

    assert asyncio.run(steam_imports.get_imported_match_ids(owner)) == {"steam-a", *redis_ids}


def test_unreadable_store_reports_unavailable_instead_of_partial_results(monkeypatch, isolate_import_store):
    isolate_import_store.write_bytes(b"invalid sqlite file")
    redis = AsyncMock()
    redis.zrange.return_value = ["redis-only"]
    monkeypatch.setattr(steam_imports, "redis", redis)

    with pytest.raises(HTTPException) as error:
        asyncio.run(steam_imports.get_imported_match_ids("76561198000000001"))
    assert error.value.status_code == 503


def test_import_dates_are_private_and_conflicting_or_invalid_dates_stay_unknown(monkeypatch, isolate_import_store):
    with closing(sqlite3.connect(isolate_import_store)) as db:
        db.execute("CREATE TABLE steam_imports (namespace TEXT, steam_id TEXT, match_id TEXT, match_date TEXT)")
        db.executemany("INSERT INTO steam_imports VALUES (?, ?, ?, ?)", [
            ("active", "own", "dated", "2026-07-14T20:01:02.000Z"),
            ("active", "other", "dated", "2020-01-01T10:00:00Z"),
            ("other", "own", "dated", "2021-01-01T10:00:00Z"),
            ("active", "own", "conflict", "2020-01-01T10:00:00Z"),
            ("active", "own", "conflict", "2021-01-01T10:00:00Z"),
            ("active", "own", "invalid", "not a match date"),
        ])
        db.commit()
    redis = AsyncMock()
    redis.zrange.return_value = ["redis-only"]
    monkeypatch.setattr(steam_imports, "redis", redis)
    monkeypatch.setattr(steam_imports, "PIPELINE_NAMESPACE", "active")
    assert asyncio.run(steam_imports.get_imported_matches("own")) == {
        "dated": "2026-07-14T20:01:02.000Z", "conflict": "", "invalid": "", "redis-only": "",
    }
