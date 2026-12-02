import random
import tempfile
import unittest
from pathlib import Path

import core.database as db
from core.models import Match
from core.rating import (
    MIN_SIGMA,
    SIGMA_DECAY,
    team_strength,
    update_match_stats,
    update_mu,
    update_sigma,
    win_probability,
)
from core.team_balancer import (
    _balance_score,
    balance_teams,
    get_eligible_positions,
    improve_teams_with_swaps,
)


class TestFairSetSystem(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.original_db_path = db.DB_PATH
        db.DB_PATH = Path(self.temp_dir.name) / "test_fairset.db"
        db.create_database()

    def tearDown(self):
        db.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_player_creation_and_initial_rating(self):
        player_id = db.add_player(
            name="Олена",
            primary_position="SETTER",
            declared_level=7,
            secondary_position="OUTSIDE",
        )
        players = db.get_players()
        self.assertEqual(len(players), 1)

        player = players[0]
        self.assertEqual(player["id"], player_id)
        self.assertEqual(player["name"], "Олена")
        self.assertEqual(player["primary_position"], "SETTER")
        self.assertEqual(player["secondary_position"], "OUTSIDE")
        self.assertEqual(player["declared_level"], 7)

        self.assertAlmostEqual(player["mu"], 70.0)
        self.assertAlmostEqual(player["sigma"], 8.0)
        self.assertEqual(player["games"], 0)
        self.assertEqual(player["wins"], 0)
        self.assertEqual(player["losses"], 0)

    def test_rating_updates_on_win_loss_and_sigma_decay(self):
        mu_start = 50.0
        sigma_start = 8.0
        expected_prob = 0.5

        mu_win = update_mu(mu_start, sigma_start, result=1, expected_probability=expected_prob)
        mu_loss = update_mu(mu_start, sigma_start, result=0, expected_probability=expected_prob)
        sigma_next = update_sigma(sigma_start)

        self.assertGreater(mu_win, mu_start)
        self.assertLess(mu_loss, mu_start)
        self.assertAlmostEqual(mu_win - mu_start, mu_start - mu_loss)

        self.assertAlmostEqual(sigma_next, sigma_start * SIGMA_DECAY)
        self.assertLess(sigma_next, sigma_start)

        sigma_floor = update_sigma(MIN_SIGMA)
        self.assertEqual(sigma_floor, MIN_SIGMA)

    def test_team_formation_and_positions(self):
        players_specs = [
            ("Гравець 1", "SETTER", 8, None),
            ("Гравець 2", "SETTER", 7, None),
            ("Гравець 3", "MIDDLE", 6, "OPPOSITE"),
            ("Гравець 4", "MIDDLE", 6, "OUTSIDE"),
            ("Гравець 5", "OUTSIDE", 5, "LIBERO"),
            ("Гравець 6", "LIBERO", 5, "OUTSIDE"),
        ]
        for name, prim, lvl, sec in players_specs:
            db.add_player(name, prim, lvl, sec)

        players = db.get_players()
        teams = balance_teams(players, team_size=3)

        self.assertEqual(set(teams.keys()), {"A", "B"})
        self.assertEqual(len(teams["A"]), 3)
        self.assertEqual(len(teams["B"]), 3)

        assigned_ids = set()
        for team_key in ("A", "B"):
            for member in teams[team_key]:
                player = member["player"]
                pos = member["position"]
                assigned_ids.add(player["id"])
                self.assertIn(pos, get_eligible_positions(player))

        self.assertEqual(len(assigned_ids), 6)

        setters_a = [m for m in teams["A"] if m["position"] == "SETTER"]
        setters_b = [m for m in teams["B"] if m["position"] == "SETTER"]
        self.assertEqual(len(setters_a), 1)
        self.assertEqual(len(setters_b), 1)

    def test_improve_teams_with_swaps(self):
        p1 = {"id": 1, "name": "A1", "primary_position": "OUTSIDE", "secondary_position": None, "mu": 90.0, "sigma": 8.0}
        p2 = {"id": 2, "name": "A2", "primary_position": "MIDDLE", "secondary_position": None, "mu": 80.0, "sigma": 8.0}
        p3 = {"id": 3, "name": "B1", "primary_position": "OUTSIDE", "secondary_position": None, "mu": 40.0, "sigma": 8.0}
        p4 = {"id": 4, "name": "B2", "primary_position": "MIDDLE", "secondary_position": None, "mu": 50.0, "sigma": 8.0}

        unbalanced_teams = {
            "A": [{"player": p1, "position": "OUTSIDE"}, {"player": p2, "position": "MIDDLE"}],
            "B": [{"player": p3, "position": "OUTSIDE"}, {"player": p4, "position": "MIDDLE"}],
        }

        score_before = _balance_score(unbalanced_teams)
        improved_teams = improve_teams_with_swaps(unbalanced_teams)
        score_after = _balance_score(improved_teams)

        self.assertLess(score_after, score_before)
        for team_key in ("A", "B"):
            for member in improved_teams[team_key]:
                self.assertIn(member["position"], get_eligible_positions(member["player"]))

    def test_record_completed_match_and_stats_update(self):
        specs = [
            ("Аліна", "SETTER", 6, None),
            ("Богдан", "OUTSIDE", 6, None),
            ("Віктор", "SETTER", 6, None),
            ("Ганна", "OUTSIDE", 6, None),
        ]
        for name, prim, lvl, sec in specs:
            db.add_player(name, prim, lvl, sec)

        players_before = db.get_players()
        teams = improve_teams_with_swaps(balance_teams(players_before, team_size=2))

        match = Match(teams=teams).finish("A")
        match_id = db.record_completed_match(match)
        self.assertIsNotNone(match_id)

        saved_matches = db.get_matches()
        self.assertEqual(len(saved_matches), 1)
        self.assertEqual(saved_matches[0]["winner"], "A")
        self.assertAlmostEqual(saved_matches[0]["p_a"], 0.5)

        players_after = {p["id"]: p for p in db.get_players()}
        winner_ids = {m["player"]["id"] for m in teams["A"]}
        loser_ids = {m["player"]["id"] for m in teams["B"]}

        for pid in winner_ids:
            p = players_after[pid]
            self.assertEqual(p["games"], 1)
            self.assertEqual(p["wins"], 1)
            self.assertEqual(p["losses"], 0)
            self.assertGreater(p["mu"], 60.0)
            self.assertLess(p["sigma"], 8.0)

        for pid in loser_ids:
            p = players_after[pid]
            self.assertEqual(p["games"], 1)
            self.assertEqual(p["wins"], 0)
            self.assertEqual(p["losses"], 1)
            self.assertLess(p["mu"], 60.0)
            self.assertLess(p["sigma"], 8.0)

    def test_rating_convergence_simulation(self):
        rng = random.Random(10)

        true_skills = {
            1: 90.0,
            2: 75.0,
            3: 60.0,
            4: 45.0,
            5: 30.0,
            6: 15.0,
        }

        simulated_players = [
            {
                "id": pid,
                "name": f"SimPlayer_{pid}",
                "primary_position": "OUTSIDE",
                "secondary_position": "MIDDLE",
                "mu": 50.0,
                "sigma": 8.0,
                "games": 0,
                "wins": 0,
                "losses": 0,
            }
            for pid in true_skills
        ]

        for _ in range(250):
            pair = rng.sample(simulated_players, 2)
            p_a, p_b = pair[0], pair[1]

            real_a = team_strength([true_skills[p_a["id"]]])
            real_b = team_strength([true_skills[p_b["id"]]])
            real_prob_a = win_probability(real_a, real_b, team_size=1)
            a_won = rng.random() < real_prob_a

            est_a = team_strength([p_a["mu"]])
            est_b = team_strength([p_b["mu"]])
            est_prob_a = win_probability(est_a, est_b, team_size=1)

            p_a["mu"] = update_mu(p_a["mu"], p_a["sigma"], int(a_won), est_prob_a)
            p_a["sigma"] = update_sigma(p_a["sigma"])
            p_a["games"], p_a["wins"], p_a["losses"] = update_match_stats(
                p_a["games"], p_a["wins"], p_a["losses"], a_won
            )

            p_b["mu"] = update_mu(p_b["mu"], p_b["sigma"], int(not a_won), 1.0 - est_prob_a)
            p_b["sigma"] = update_sigma(p_b["sigma"])
            p_b["games"], p_b["wins"], p_b["losses"] = update_match_stats(
                p_b["games"], p_b["wins"], p_b["losses"], not a_won
            )

        ranked_by_estimated_mu = [
            p["id"] for p in sorted(simulated_players, key=lambda x: x["mu"], reverse=True)
        ]
        ranked_by_true_skill = sorted(true_skills.keys(), key=lambda pid: true_skills[pid], reverse=True)

        self.assertEqual(ranked_by_estimated_mu, ranked_by_true_skill)

        for p in simulated_players:
            self.assertAlmostEqual(p["sigma"], MIN_SIGMA)


if __name__ == "__main__":
    unittest.main(verbosity=2)