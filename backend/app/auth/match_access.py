from pathlib import Path

from fastapi import HTTPException

from .dependencies import SteamUser
from ..matches.canonical_repository import CanonicalMatch, find_canonical_match
from ..matches.match_web_projection import project_player_summary
from ..matches.steam_imports import get_imported_match_ids


async def require_match_access(
    match_id: str, user: SteamUser, exports_directory: Path | str,
) -> CanonicalMatch:
    """Authorize the resource before reading replay frames or private annotations."""
    match = find_canonical_match(exports_directory, match_id)
    if match is None:
        raise HTTPException(status_code=404, detail="Partida no encontrada.")
    imported_match_ids = await get_imported_match_ids(user.steam_id)
    canonical_id = match_id.removeprefix("match_")
    if canonical_id not in imported_match_ids or match.match_id != canonical_id:
        raise HTTPException(status_code=403, detail="No tienes acceso a esta partida.")
    players = project_player_summary(match).get("players", [])
    if not any(str(player.get("steam_id", "")) == user.steam_id for player in players):
        raise HTTPException(status_code=403, detail="No tienes acceso a esta partida.")
    return match
