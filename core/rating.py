import math

MIN_SIGMA = 2.0
SIGMA_DECAY = 0.95
ELO_D = 40.0
K_FACTOR = 4.0

def update_sigma(sigma):
    if isinstance(sigma, bool) or not isinstance(sigma, (int, float)):
        raise ValueError("σ має бути числом.")
    if not math.isfinite(sigma) or sigma < MIN_SIGMA:
        raise ValueError("σ має бути скінченним числом не менше 2.")

    return max(sigma * SIGMA_DECAY, MIN_SIGMA)


def team_strength(mu_values):
    values = list(mu_values)

    if not values:
        raise ValueError("У команді має бути хоча б один гравець.")

    for mu in values:
        if (
            isinstance(mu, bool)
            or not isinstance(mu, (int, float))
            or not math.isfinite(mu)
        ):
            raise ValueError("Рейтинг μ має бути скінченним числом.")

    return sum(values)


def win_probability(strength_a, strength_b, team_size=1):
    if type(team_size) is not int or team_size < 1:
        raise ValueError("Кількість гравців у команді має бути цілим числом від 1.")

    for value in (strength_a, strength_b, ELO_D):
        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not math.isfinite(value)
        ):
            raise ValueError("Сили команд і ELO_D мають бути скінченними числами.")

    effective_d = ELO_D * team_size
    return 1 / (1 + 10 ** ((strength_b - strength_a) / effective_d))


def update_mu(mu, sigma, result, expected_probability):
    values = (mu, sigma, expected_probability)

    if any(
        isinstance(value, bool)
        or not isinstance(value, (int, float))
        or not math.isfinite(value)
        for value in values
    ):
        raise ValueError("μ, σ і ймовірність мають бути скінченними числами.")

    if sigma < MIN_SIGMA:
        raise ValueError("σ не може бути менше мінімального значення.")
    if isinstance(result, bool) or result not in (0, 1):
        raise ValueError("Результат має бути 1 для перемоги або 0 для поразки.")
    if not 0 <= expected_probability <= 1:
        raise ValueError("Ймовірність має бути в межах від 0 до 1.")

    return mu + K_FACTOR * sigma * (result - expected_probability)


def update_match_stats(games, wins, losses, won):
    if any(type(value) is not int or value < 0 for value in (games, wins, losses)):
        raise ValueError("Кількість ігор, перемог і поразок має бути невід'ємними цілими числами.")

    if wins + losses != games:
        raise ValueError("Перемоги та поразки мають у сумі дорівнювати кількості ігор.")

    if type(won) is not bool:
        raise ValueError("Результат має бути True для перемоги або False для поразки.")

    return (
        games + 1,
        wins + int(won),
        losses + int(not won),
    )