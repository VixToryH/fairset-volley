from core.team_balancer import (
    balance_teams,
    calculate_team_mu,
    group_players_by_primary_position,
    get_eligible_positions,
    improve_teams_with_swaps,
    team_mu_difference,
)


def sample_players():
    return [
        {"id": 1, "primary_position": "SETTER", "secondary_position": None, "mu": 80},
        {"id": 2, "primary_position": "LIBERO", "secondary_position": None, "mu": 50},
        {"id": 3, "primary_position": "OUTSIDE", "secondary_position": "MIDDLE", "mu": 70},
        {"id": 4, "primary_position": "OUTSIDE", "secondary_position": "MIDDLE", "mu": 60},
    ]


def test_groups_players_by_primary_position():
    groups = group_players_by_primary_position(sample_players())

    assert [player["id"] for player in groups["SETTER"]] == [1]
    assert [player["id"] for player in groups["OUTSIDE"]] == [3, 4]


def test_gets_primary_and_secondary_positions():
    player = sample_players()[2]

    assert get_eligible_positions(player) == ["OUTSIDE", "MIDDLE"]


def test_balances_teams_and_calculates_total_mu():
    teams = balance_teams(sample_players(), 2)

    assert len(teams["A"]) == 2
    assert len(teams["B"]) == 2

    assignments = {
        entry["player"]["id"]: entry["position"]
        for team in teams.values()
        for entry in team
    }

    assert assignments[1] == "SETTER"
    assert assignments[2] == "LIBERO"
    assert assignments[3] in {"OUTSIDE", "MIDDLE"}
    assert assignments[4] in {"OUTSIDE", "MIDDLE"}

    assert sorted([
        calculate_team_mu(teams["A"]),
        calculate_team_mu(teams["B"]),
    ]) == [120, 140]

    assert team_mu_difference(teams) == 20


def make_swap_teams():
    def member(player_id, position, mu):
        return {
            "player": {
                "id": player_id,
                "primary_position": position,
                "secondary_position": None,
                "mu": mu,
                "sigma": 8,
            },
            "position": position,
        }

    return {
        "A": [
            member(1, "SETTER", 90),
            member(2, "OUTSIDE", 80),
        ],
        "B": [
            member(3, "SETTER", 60),
            member(4, "OUTSIDE", 50),
        ],
    }


def test_swap_improves_team_balance():
    teams = make_swap_teams()
    balanced = improve_teams_with_swaps(teams)

    assert team_mu_difference(teams) == 60
    assert team_mu_difference(balanced) == 0


def test_zero_attempt_limit_keeps_teams_unchanged():
    teams = make_swap_teams()

    result = improve_teams_with_swaps(teams, max_attempts=0)

    assert result == teams


def test_keeps_best_nonzero_balance_when_no_swap_improves_it():
    def member(player_id, position, mu):
        return {
            "player": {
                "id": player_id,
                "primary_position": position,
                "secondary_position": None,
                "mu": mu,
                "sigma": 8,
            },
            "position": position,
        }

    teams = {
        "A": [
            member(1, "SETTER", 90),
            member(2, "LIBERO", 50),
        ],
        "B": [
            member(3, "SETTER", 60),
            member(4, "LIBERO", 30),
        ],
    }

    balanced = improve_teams_with_swaps(teams)

    assert team_mu_difference(teams) == 50
    assert team_mu_difference(balanced) == 10
    assert improve_teams_with_swaps(balanced) == balanced