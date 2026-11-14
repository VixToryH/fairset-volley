import pytest

from core.rating import (
    update_sigma,
    team_strength,
    win_probability,
    update_mu,
    update_match_stats,
)


def test_sigma_decreases_but_not_below_minimum():
    assert update_sigma(8) == pytest.approx(7.6)
    assert update_sigma(2) == 2


def test_team_strength_sums_player_ratings():
    assert team_strength([60, 60]) == 120


def test_win_probability_for_stronger_team():
    probability = win_probability(120, 100, team_size=2)
    assert probability == pytest.approx(0.64, abs=0.001)


def test_mu_increases_after_expected_win():
    probability = win_probability(120, 100, team_size=2)
    assert update_mu(50, 8, 1, probability) == pytest.approx(61.5179, abs=0.001)


def test_stats_increment_for_win_and_loss():
    assert update_match_stats(0, 0, 0, True) == (1, 1, 0)
    assert update_match_stats(3, 2, 1, False) == (4, 2, 2)


def test_stats_reject_inconsistent_counts():
    with pytest.raises(ValueError):
        update_match_stats(3, 1, 1, True)