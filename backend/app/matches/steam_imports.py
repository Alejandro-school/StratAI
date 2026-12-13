import asyncio
import sqlite3
from contextlib import closing

import redis.asyncio as aioredis
from fastapi import HTTPException
from redis.exceptions import RedisError

from ..config import DATA_DIR, PIPELINE_NAMESPACE, REDIS_URL
from .match_dates import utc_match_date


redis = aioredis.from_url(REDIS_URL, decode_responses=True)
IMPORTS_DATABASE = DATA_DIR / "steam_imports.sqlite3"


def _confirmed_dates(namespace: str, steam_id: str, match_id: str | None = None) -> dict[str, str]:
    try:
        IMPORTS_DATABASE.stat()
    except FileNotFoundError:
        return {}
    uri = f"{IMPORTS_DATABASE.as_uri()}?mode=ro"
    with closing(sqlite3.connect(uri, uri=True, timeout=1.5)) as db:
        query = "SELECT match_id, match_date FROM steam_imports WHERE namespace = ? AND steam_id = ?"
        params = (namespace, steam_id)
        if match_id is not None:
            query += " AND match_id = ?"
            params += (match_id,)
        dates: dict[str, set[str]] = {}
        for key, raw_date in db.execute(query, params):
            known = dates.setdefault(key, set())
            if date := utc_match_date(raw_date):
                known.add(date)
        return {key: next(iter(known)) if len(known) == 1 else "" for key, known in dates.items()}


async def get_imported_matches(steam_id: str) -> dict[str, str]:
    """Map owned import IDs to known play dates. Redis-only imports have no confirmed date."""
    try:
        match_ids = await redis.zrange(f"{PIPELINE_NAMESPACE}:user:{steam_id}:processed", 0, -1)
        confirmed = await asyncio.to_thread(_confirmed_dates, PIPELINE_NAMESPACE, steam_id)
    except (RedisError, sqlite3.Error, OSError) as exc:
        raise HTTPException(status_code=503, detail="Historial de partidas no disponible.") from exc
    return dict.fromkeys(match_ids, "") | confirmed


async def get_imported_match_ids(steam_id: str) -> frozenset[str]:
    return frozenset(await get_imported_matches(steam_id))


async def get_confirmed_match_date(steam_id: str, match_id: str) -> str:
    try:
        dates = await asyncio.to_thread(_confirmed_dates, PIPELINE_NAMESPACE, steam_id, match_id)
    except (sqlite3.Error, OSError) as exc:
        raise HTTPException(status_code=503, detail="Historial de partidas no disponible.") from exc
    return dates.get(match_id, "")
