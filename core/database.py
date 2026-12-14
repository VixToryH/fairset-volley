from pathlib import Path
import sqlite3
import math

from core.rating import (
    team_strength,
    win_probability,
    update_mu,
    update_sigma,
    update_match_stats,
)

DB_PATH = Path(__file__).resolve().parent.parent / "fairset.db"


def create_database():
    with sqlite3.connect(DB_PATH) as connection:
        connection.execute("PRAGMA foreign_keys = ON")

        connection.execute("""
            CREATE TABLE IF NOT EXISTS players (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL CHECK (length(trim(name)) > 0),

                primary_position TEXT NOT NULL
                    CHECK (primary_position IN (
                        'SETTER', 'OUTSIDE', 'MIDDLE', 'OPPOSITE', 'LIBERO'
                    )),

                secondary_position TEXT
                    CHECK (
                        secondary_position IS NULL
                        OR secondary_position IN (
                            'SETTER', 'OUTSIDE', 'MIDDLE', 'OPPOSITE', 'LIBERO'
                        )
                    ),

                declared_level INTEGER NOT NULL
                    CHECK (declared_level BETWEEN 1 AND 10),

                mu REAL NOT NULL,
                sigma REAL NOT NULL DEFAULT 8
                    CHECK (sigma >= 2),

                games INTEGER NOT NULL DEFAULT 0 CHECK (games >= 0),
                wins INTEGER NOT NULL DEFAULT 0 CHECK (wins >= 0),
                losses INTEGER NOT NULL DEFAULT 0 CHECK (losses >= 0),

                CHECK (
                    secondary_position IS NULL
                    OR secondary_position != primary_position
                ),
                CHECK (wins + losses = games)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS matches (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                played_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

                winner TEXT
                    CHECK (winner IS NULL OR winner IN ('A', 'B')),

                p_a REAL
                    CHECK (p_a IS NULL OR p_a BETWEEN 0 AND 1)
            )
        """)

        connection.execute("""
            CREATE TABLE IF NOT EXISTS match_players (
                match_id INTEGER NOT NULL,
                player_id INTEGER NOT NULL,

                team TEXT NOT NULL
                    CHECK (team IN ('A', 'B')),

                position TEXT NOT NULL
                    CHECK (position IN (
                        'SETTER', 'OUTSIDE', 'MIDDLE', 'OPPOSITE', 'LIBERO'
                    )),

                mu_before REAL NOT NULL,
                mu_after REAL,
                sigma_before REAL NOT NULL,
                sigma_after REAL,

                PRIMARY KEY (match_id, player_id),

                FOREIGN KEY (match_id)
                    REFERENCES matches(id) ON DELETE CASCADE,

                FOREIGN KEY (player_id)
                    REFERENCES players(id)
            )
        """)


POSITIONS = {"SETTER", "OUTSIDE", "MIDDLE", "OPPOSITE", "LIBERO"}

def add_player(name, primary_position, declared_level, secondary_position=None):
    name = name.strip()

    if not name:
        raise ValueError("Ім'я не може бути порожнім.")

    if primary_position not in POSITIONS:
        raise ValueError("Невідома основна позиція.")

    if secondary_position is not None and secondary_position not in POSITIONS:
        raise ValueError("Невідома додаткова позиція.")

    if secondary_position == primary_position:
        raise ValueError("Додаткова позиція має відрізнятися від основної.")

    if type(declared_level) is not int or not 1 <= declared_level <= 10:
        raise ValueError("Рівень має бути цілим числом від 1 до 10.")

    connection = sqlite3.connect(DB_PATH)
    try:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO players (
                    name,
                    primary_position,
                    secondary_position,
                    declared_level,
                    mu,
                    sigma
                )
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    name,
                    primary_position,
                    secondary_position,
                    declared_level,
                    declared_level * 10,
                    8,
                ),
            )
            return cursor.lastrowid
    finally:
        connection.close()


def get_players():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        rows = connection.execute("""
            SELECT
                id,
                name,
                primary_position,
                secondary_position,
                declared_level,
                mu,
                sigma,
                games,
                wins,
                losses
            FROM players
            ORDER BY id
        """).fetchall()

        return [dict(row) for row in rows]
    finally:
        connection.close()


def delete_player(player_id: int) -> None:
    """Видаляє гравця з бази даних, якщо він ще не брав участі у матчах."""
    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        with connection:
            match_count = connection.execute(
                "SELECT COUNT(*) FROM match_players WHERE player_id = ?",
                (player_id,),
            ).fetchone()[0]

            if match_count > 0:
                raise ValueError(
                    "Неможливо видалити гравця, який уже брав участь у зіграних матчах."
                )

            cursor = connection.execute(
                "DELETE FROM players WHERE id = ?",
                (player_id,),
            )
            if cursor.rowcount != 1:
                raise LookupError(f"Гравця з id {player_id} не знайдено.")
    finally:
        connection.close()


def update_player_stats(player_id, mu, sigma, games, wins, losses):
    if type(player_id) is not int or player_id < 1:
        raise ValueError("Некоректний id гравця.")

    if isinstance(mu, bool) or not isinstance(mu, (int, float)) or not math.isfinite(mu):
        raise ValueError("μ має бути скінченним числом.")

    if (
        isinstance(sigma, bool)
        or not isinstance(sigma, (int, float))
        or not math.isfinite(sigma)
        or sigma < 2
    ):
        raise ValueError("σ має бути числом не менше 2.")

    if any(type(value) is not int or value < 0 for value in (games, wins, losses)):
        raise ValueError("Статистика має містити невід'ємні цілі числа.")

    if wins + losses != games:
        raise ValueError("Кількість перемог і поразок має дорівнювати кількості ігор.")

    connection = sqlite3.connect(DB_PATH)

    try:
        with connection:
            cursor = connection.execute(
                """
                UPDATE players
                SET mu = ?, sigma = ?, games = ?, wins = ?, losses = ?
                WHERE id = ?
                """,
                (mu, sigma, games, wins, losses, player_id),
            )

            if cursor.rowcount != 1:
                raise LookupError(f"Гравця з id {player_id} не знайдено.")

        return True
    finally:
        connection.close()


def save_match(winner, p_a, participants, played_at=None):
    if winner not in {"A", "B"}:
        raise ValueError("Переможець має бути 'A' або 'B'.")

    if (
        isinstance(p_a, bool)
        or not isinstance(p_a, (int, float))
        or not math.isfinite(p_a)
        or not 0 <= p_a <= 1
    ):
        raise ValueError("Ймовірність p_a має бути числом від 0 до 1.")

    if not isinstance(participants, list) or not participants:
        raise ValueError("Передай список учасників матчу.")

    required = {
        "player_id", "team", "position",
        "mu_before", "mu_after", "sigma_before", "sigma_after",
    }
    player_ids = set()
    team_counts = {"A": 0, "B": 0}

    for player in participants:
        if not isinstance(player, dict) or not required.issubset(player):
            raise ValueError("В одного з учасників бракує потрібних даних.")

        player_id = player["player_id"]
        team = player["team"]
        position = player["position"]

        if type(player_id) is not int or player_id < 1:
            raise ValueError("Некоректний id гравця.")
        if player_id in player_ids:
            raise ValueError("Гравець не може двічі брати участь в одному матчі.")
        if team not in {"A", "B"}:
            raise ValueError("Команда має бути 'A' або 'B'.")
        if position not in POSITIONS:
            raise ValueError("Невідома позиція гравця.")

        player_ids.add(player_id)
        team_counts[team] += 1

        for field in ("mu_before", "mu_after", "sigma_before", "sigma_after"):
            value = player[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
            ):
                raise ValueError(f"{field} має бути скінченним числом.")

        if player["sigma_before"] < 2 or player["sigma_after"] < 2:
            raise ValueError("σ не може бути менше 2.")

    if team_counts["A"] == 0 or team_counts["B"] == 0:
        raise ValueError("У матчі мають бути гравці обох команд.")
    if team_counts["A"] != team_counts["B"]:
        raise ValueError("У командах має бути однакова кількість гравців.")

    connection = sqlite3.connect(DB_PATH)

    try:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            if played_at is None:
                cursor = connection.execute(
                    "INSERT INTO matches (winner, p_a) VALUES (?, ?)",
                    (winner, p_a),
                )
            else:
                cursor = connection.execute(
                    """
                    INSERT INTO matches (played_at, winner, p_a)
                    VALUES (?, ?, ?)
                    """,
                    (played_at, winner, p_a),
                )

            match_id = cursor.lastrowid

            connection.executemany(
                """
                INSERT INTO match_players (
                    match_id, player_id, team, position,
                    mu_before, mu_after, sigma_before, sigma_after
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        match_id,
                        player["player_id"],
                        player["team"],
                        player["position"],
                        player["mu_before"],
                        player["mu_after"],
                        player["sigma_before"],
                        player["sigma_after"],
                    )
                    for player in participants
                ],
            )

        return match_id
    finally:
        connection.close()


def record_completed_match(match):
    if not match.is_completed or match.winner not in {"A", "B"}:
        raise ValueError("Спочатку потрібно завершити матч і вказати переможця.")

    team_a = match.teams.get("A", [])
    team_b = match.teams.get("B", [])

    if not team_a or not team_b or len(team_a) != len(team_b):
        raise ValueError("Обидві команди мають бути сформовані та мати однаковий розмір.")

    team_size = len(team_a)
    strength_a = team_strength(member["player"]["mu"] for member in team_a)
    strength_b = team_strength(member["player"]["mu"] for member in team_b)

    p_a = (
        match.p_a
        if match.p_a is not None
        else win_probability(strength_a, strength_b, team_size=team_size)
    )
    match.p_a = p_a

    played_at_str = (
        match.played_at.strftime("%Y-%m-%d %H:%M:%S")
        if hasattr(match.played_at, "strftime")
        else str(match.played_at)
    )

    participants_records = []
    updated_players = []

    for team_key, expected_prob in (("A", p_a), ("B", 1.0 - p_a)):
        won = match.winner == team_key
        result_numeric = 1 if won else 0

        for member in match.teams[team_key]:
            player = member["player"]
            position = member["position"]

            mu_before = float(player["mu"])
            sigma_before = float(player["sigma"])

            mu_after = update_mu(mu_before, sigma_before, result_numeric, expected_prob)
            sigma_after = update_sigma(sigma_before)

            new_games, new_wins, new_losses = update_match_stats(
                player["games"],
                player["wins"],
                player["losses"],
                won,
            )

            participants_records.append({
                "player_id": player["id"],
                "team": team_key,
                "position": position,
                "mu_before": mu_before,
                "mu_after": mu_after,
                "sigma_before": sigma_before,
                "sigma_after": sigma_after,
            })

            updated_players.append({
                "id": player["id"],
                "mu": mu_after,
                "sigma": sigma_after,
                "games": new_games,
                "wins": new_wins,
                "losses": new_losses,
            })

    connection = sqlite3.connect(DB_PATH)
    try:
        connection.execute("PRAGMA foreign_keys = ON")

        with connection:
            cursor = connection.execute(
                """
                INSERT INTO matches (played_at, winner, p_a)
                VALUES (?, ?, ?)
                """,
                (played_at_str, match.winner, p_a),
            )
            match_id = cursor.lastrowid

            connection.executemany(
                """
                INSERT INTO match_players (
                    match_id, player_id, team, position,
                    mu_before, mu_after, sigma_before, sigma_after
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                [
                    (
                        match_id,
                        p["player_id"],
                        p["team"],
                        p["position"],
                        p["mu_before"],
                        p["mu_after"],
                        p["sigma_before"],
                        p["sigma_after"],
                    )
                    for p in participants_records
                ],
            )

            for upd in updated_players:
                cursor = connection.execute(
                    """
                    UPDATE players
                    SET mu = ?, sigma = ?, games = ?, wins = ?, losses = ?
                    WHERE id = ?
                    """,
                    (
                        upd["mu"],
                        upd["sigma"],
                        upd["games"],
                        upd["wins"],
                        upd["losses"],
                        upd["id"],
                    ),
                )
                if cursor.rowcount != 1:
                    raise LookupError(f"Гравця з id {upd['id']} не знайдено.")

        match.id = match_id
        return match_id
    finally:
        connection.close()


def get_matches():
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row

    try:
        match_rows = connection.execute(
            """
            SELECT id, played_at, winner, p_a
            FROM matches
            ORDER BY id DESC
            """
        ).fetchall()

        matches = []
        for row in match_rows:
            match_dict = dict(row)
            players_rows = connection.execute(
                """
                SELECT
                    mp.player_id,
                    p.name,
                    mp.team,
                    mp.position,
                    mp.mu_before,
                    mp.mu_after,
                    mp.sigma_before,
                    mp.sigma_after
                FROM match_players mp
                JOIN players p ON p.id = mp.player_id
                WHERE mp.match_id = ?
                ORDER BY mp.team, mp.player_id
                """,
                (match_dict["id"],),
            ).fetchall()

            match_dict["teams"] = {"A": [], "B": []}
            for p_row in players_rows:
                p_data = dict(p_row)
                match_dict["teams"][p_data["team"]].append(p_data)

            matches.append(match_dict)

        return matches
    finally:
        connection.close()
