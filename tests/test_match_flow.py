import pytest
from core import database
from core.models import Match
from core.team_balancer import balance_teams, improve_teams_with_swaps


def test_full_match_updates_database(tmp_path, monkeypatch):
    # Підміняємо шлях до БД на тимчасовий файл для тесту
    test_db = tmp_path / "test_fairset.db"
    monkeypatch.setattr(database, "DB_PATH", test_db)

    database.create_database()

    # Додаємо 4 гравців
    p1 = database.add_player("Аня", "SETTER", 8)
    p2 = database.add_player("Оля", "OUTSIDE", 6, "MIDDLE")
    p3 = database.add_player("Іра", "SETTER", 7)
    p4 = database.add_player("Катя", "OUTSIDE", 5)

    players = database.get_players()
    teams = improve_teams_with_swaps(balance_teams(players, team_size=2))

    # Створюємо і завершуємо матч
    match = Match(teams=teams)
    match.finish("A")
    match_id = database.record_completed_match(match)

    assert match_id == 1

    # Перевіряємо оновлення статистики та рейтингів гравців
    updated_players = {p["id"]: p for p in database.get_players()}
    winner_ids = {m["player"]["id"] for m in teams["A"]}
    loser_ids = {m["player"]["id"] for m in teams["B"]}

    for pid in winner_ids:
        assert updated_players[pid]["games"] == 1
        assert updated_players[pid]["wins"] == 1
        assert updated_players[pid]["losses"] == 0
        assert updated_players[pid]["sigma"] == pytest.approx(7.6)
        assert updated_players[pid]["mu"] > updated_players[pid]["declared_level"] * 10

    for pid in loser_ids:
        assert updated_players[pid]["games"] == 1
        assert updated_players[pid]["wins"] == 0
        assert updated_players[pid]["losses"] == 1
        assert updated_players[pid]["sigma"] == pytest.approx(7.6)
        assert updated_players[pid]["mu"] < updated_players[pid]["declared_level"] * 10

    # Перевіряємо збереження в історію
    history = database.get_matches()
    assert len(history) == 1
    assert history[0]["winner"] == "A"
    assert len(history[0]["teams"]["A"]) == 2
    assert len(history[0]["teams"]["B"]) == 2