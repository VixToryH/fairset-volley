import math

def group_players_by_primary_position(players):
    grouped = {}

    for player in players:
        position = player.get("primary_position")

        if not position:
            raise ValueError("У гравця не вказана основна позиція.")

        grouped.setdefault(position, []).append(player)

    return grouped


VALID_POSITIONS = {"SETTER", "OUTSIDE", "MIDDLE", "OPPOSITE", "LIBERO"}


def get_eligible_positions(player):
    primary = player.get("primary_position")
    secondary = player.get("secondary_position")

    if primary not in VALID_POSITIONS:
        raise ValueError("У гравця вказана невідома основна позиція.")

    if secondary is None:
        return [primary]

    if secondary not in VALID_POSITIONS:
        raise ValueError("У гравця вказана невідома додаткова позиція.")

    if secondary == primary:
        raise ValueError("Додаткова позиція має відрізнятися від основної.")

    return [primary, secondary]


def balance_teams(players, team_size):
    if type(team_size) is not int or team_size < 1:
        raise ValueError("Розмір команди має бути додатним цілим числом.")

    if len(players) != team_size * 2:
        raise ValueError("Для двох команд треба рівно вдвічі більше гравців.")

    player_ids = [player.get("id") for player in players]
    if any(type(player_id) is not int or player_id < 1 for player_id in player_ids):
        raise ValueError("У кожного гравця має бути коректний id.")
    if len(set(player_ids)) != len(player_ids):
        raise ValueError("Один гравець не може бути доданий двічі.")

    for player in players:
        mu = player.get("mu")
        if (
            isinstance(mu, bool)
            or not isinstance(mu, (int, float))
            or not math.isfinite(mu)
        ):
            raise ValueError("У кожного гравця має бути коректний рейтинг μ.")
        get_eligible_positions(player)

    teams = {"A": [], "B": []}
    strengths = {"A": 0.0, "B": 0.0}
    position_counts = {"A": {}, "B": {}}

    def add_player(team, player, position):
        teams[team].append({"player": player, "position": position})
        strengths[team] += player["mu"]
        position_counts[team][position] = (
            position_counts[team].get(position, 0) + 1
        )

    def team_with_less_strength():
        available = [
            team for team in ("A", "B")
            if len(teams[team]) < team_size
        ]
        return min(
            available,
            key=lambda team: (strengths[team], len(teams[team]), team),
        )

    fixed = [
        player for player in players
        if len(get_eligible_positions(player)) == 1
    ]
    flexible = [
        player for player in players
        if len(get_eligible_positions(player)) > 1
    ]


    for player in sorted(fixed, key=lambda p: p["mu"], reverse=True):
        team = team_with_less_strength()
        add_player(team, player, player["primary_position"])

    
    for player in sorted(flexible, key=lambda p: p["mu"], reverse=True):
        team = team_with_less_strength()
        other_team = "B" if team == "A" else "A"

        position = min(
            get_eligible_positions(player),
            key=lambda pos: (
                position_counts[team].get(pos, 0)
                - position_counts[other_team].get(pos, 0),
                pos != player["primary_position"],
            ),
        )
        add_player(team, player, position)

    return teams


def calculate_team_mu(team):
    return sum(member["player"]["mu"] for member in team)


def team_mu_difference(teams):
    mu_a = calculate_team_mu(teams["A"])
    mu_b = calculate_team_mu(teams["B"])
    return abs(mu_a - mu_b)


def calculate_team_sigma(team):
    sigmas = []

    for member in team:
        sigma = member["player"].get("sigma")

        if (
            isinstance(sigma, bool)
            or not isinstance(sigma, (int, float))
            or not math.isfinite(sigma)
            or sigma < 2
        ):
            raise ValueError("У кожного гравця має бути коректне σ не менше 2.")

        sigmas.append(sigma)

    return sum(sigmas)


def team_sigma_difference(teams):
    sigma_a = calculate_team_sigma(teams["A"])
    sigma_b = calculate_team_sigma(teams["B"])
    return abs(sigma_a - sigma_b)


def _balance_score(teams):
    mu_total = calculate_team_mu(teams["A"]) + calculate_team_mu(teams["B"])
    sigma_total = (
        calculate_team_sigma(teams["A"])
        + calculate_team_sigma(teams["B"])
    )

    relative_mu_gap = team_mu_difference(teams) / max(mu_total, 1.0)
    relative_sigma_gap = team_sigma_difference(teams) / max(sigma_total, 1.0)

    return relative_mu_gap + relative_sigma_gap


def improve_teams_with_swaps(teams, max_attempts=100):
    if type(max_attempts) is not int or max_attempts < 0:
        raise ValueError("Ліміт спроб має бути невід'ємним цілим числом.")

    if set(teams) != {"A", "B"}:
        raise ValueError("Потрібні команди A і B.")

    improved = {
        "A": [dict(member) for member in teams["A"]],
        "B": [dict(member) for member in teams["B"]],
    }

    for _ in range(max_attempts):
        current_score = _balance_score(improved)
        best_score = current_score
        best_swap = None

        for i, member_a in enumerate(improved["A"]):
            for j, member_b in enumerate(improved["B"]):
                player_a = member_a["player"]
                player_b = member_b["player"]
                position_a = member_a["position"]
                position_b = member_b["position"]

            
                if position_b not in get_eligible_positions(player_a):
                    continue
                if position_a not in get_eligible_positions(player_b):
                    continue

                candidate_a = improved["A"].copy()
                candidate_b = improved["B"].copy()

                candidate_a[i] = {
                    "player": player_b,
                    "position": position_a,
                }
                candidate_b[j] = {
                    "player": player_a,
                    "position": position_b,
                }

                candidate = {"A": candidate_a, "B": candidate_b}
                score = _balance_score(candidate)

                if score < best_score - 1e-12:
                    best_score = score
                    best_swap = (i, j, candidate_a[i], candidate_b[j])

        if best_swap is None:
            break

        i, j, new_a, new_b = best_swap
        improved["A"][i] = new_a
        improved["B"][j] = new_b

    return improved