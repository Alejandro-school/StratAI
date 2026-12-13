import asyncio

import pytest

from backend.app.auth.dependencies import SteamUser
from backend.app.routes import dashboard, performance
from backend.app.utils import performance_aggregator, user_aggregates
from backend.tests.test_user_aggregates_freshness import (
    MAP_NAME, STEAM_ID, configure_storage, create_match,
)


TEAMMATE = "76561198000000002"
OTHER_PLAYER = "76561198000000003"


@pytest.fixture
def imported_games(tmp_path, monkeypatch):
    root, _ = configure_storage(tmp_path, monkeypatch)
    for module in (dashboard, performance, performance_aggregator):
        monkeypatch.setattr(module, "EXPORTS_PATH", root)
    for match_id, players in (
        ("steam-game", (STEAM_ID, TEAMMATE)),
        ("offline-demo", (STEAM_ID, TEAMMATE, OTHER_PLAYER)),
        ("other-game", (OTHER_PLAYER, TEAMMATE)),
    ):
        create_match(root, f"match_{match_id}", match_id, steam_ids=players)

    async def get_imported_ids(steam_id):
        assert steam_id == STEAM_ID
        return frozenset({"steam-game", "other-game"})

    for module in (dashboard, performance):
        monkeypatch.setattr(module, "get_imported_matches", get_imported_ids)
    return SteamUser(steam_id=STEAM_ID)


def test_tactical_views_exclude_offline_matches_and_old_aggregate(imported_games):
    aggregate = {"matches_analyzed": 2, "callout_stats": {"offline": 1}, "movement": {}, "grenades": {}}
    assert user_aggregates.save_user_map_data(STEAM_ID, MAP_NAME, aggregate)
    for route in (
        dashboard.get_map_zone_stats, dashboard.get_callout_stats,
        dashboard.get_aggregate_grenades, dashboard.get_movement_stats,
    ):
        result = asyncio.run(route(None, map_name=MAP_NAME, user=imported_games))
        assert result["matches_analyzed"] == 1, route.__name__


def test_comparison_search_and_stats_use_only_the_viewers_games(imported_games):
    roster = asyncio.run(performance.player_search(q="", user=imported_games))
    assert {player["steam_id"] for player in roster["players"]} == {STEAM_ID, TEAMMATE}
    stats = asyncio.run(performance.get_player_stats(TEAMMATE, map_name=None, limit=None, user=imported_games))
    assert [match["match_id"] for match in stats["match_history"]] == ["steam-game"]
    missing = asyncio.run(performance.get_player_stats(OTHER_PLAYER, map_name=None, limit=None, user=imported_games))
    assert "error" in missing
