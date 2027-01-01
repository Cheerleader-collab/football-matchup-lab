"""Focused regression tests for football_analytics.py.

The app is a Streamlit script. To keep these tests runnable without starting
Streamlit or calling live providers, this file loads the pure model/export
functions directly from the app's syntax tree.
Run: python -m unittest -v test_football_analytics.py
"""
import ast
import csv
import io
import math
import random
import re
import unittest
from datetime import date, datetime
from pathlib import Path
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from xml.sax.saxutils import escape as xml_escape

SOURCE = Path(__file__).with_name("football_analytics.py")
TREE = ast.parse(SOURCE.read_text(encoding="utf-8"), filename=str(SOURCE))
NEEDED = {
    "_norm_name", "_teams_equal", "_parse_match_date", "_match_is_in_progress", "_fair_round_100",
    "_symmetric_1x2_curve", "_poisson_pmf", "dixon_coles_1x2",
    "walk_forward_elo_backtest", "walk_forward_draw_backtest",
    "walk_forward_full_model_backtest", "find_similar_matches",
    "compute_match_metrics", "convert_to_csv", "generate_match_pdf",
}
NODES = []
for node in TREE.body:
    if isinstance(node, ast.FunctionDef) and node.name in NEEDED:
        # Model helpers have no decorators; strip any if added in the future.
        node.decorator_list = []
        NODES.append(node)
    elif isinstance(node, ast.Assign):
        if any(isinstance(target, ast.Name) and target.id == "TEAM_ALIASES" for target in node.targets):
            NODES.append(node)
MODULE = ast.fix_missing_locations(ast.Module(body=NODES, type_ignores=[]))
NS = {
    "csv": csv, "io": io, "math": math, "random": random, "re": re,
    "date": date, "datetime": datetime,
    "colors": colors, "A4": A4, "landscape": landscape,
    "getSampleStyleSheet": getSampleStyleSheet, "Paragraph": Paragraph,
    "SimpleDocTemplate": SimpleDocTemplate, "Spacer": Spacer,
    "Table": Table, "TableStyle": TableStyle, "xml_escape": xml_escape,
}
exec(compile(MODULE, str(SOURCE), "exec"), NS)


class ModelRegressionTests(unittest.TestCase):
    def setUp(self):
        self.home = {
            "Team": "Alpha FC", "Home GF/G": 1.65, "Home GA/G": 0.95,
            "Home PPG": 1.90, "PPG": 1.75, "Elo": 1535,
            "Last 5": "W D W L W",
        }
        self.away = {
            "Team": "Beta FC", "Away GF/G": 1.10, "Away GA/G": 1.45,
            "Away PPG": 1.15, "PPG": 1.25, "Elo": 1480,
            "Last 5": "L D W L D",
        }
        self.odds = {"ms1": 1.85, "ms0": 3.40, "ms2": 4.20, "u25": 1.90, "o25": 1.95}

    def test_empty_historical_pool_never_fabricates_matches(self):
        self.assertEqual(NS["find_similar_matches"]([], self.odds), [])
        self.assertEqual(NS["find_similar_matches"](None, self.odds), [])

    def test_odds_do_not_change_1x2_prediction(self):
        fn = NS["compute_match_metrics"]
        prior_counts = [55, 27, 18]
        first = fn([], self.odds, h_row=self.home, a_row=self.away,
                   league_outcome_counts=prior_counts)
        extreme_odds = {"ms1": 12.0, "ms0": 1.01, "ms2": 1.02, "u25": 8.0, "o25": 1.01}
        second = fn([], extreme_odds, h_row=self.home, a_row=self.away,
                    league_outcome_counts=prior_counts)
        self.assertEqual((first["p1"], first["px"], first["p2"]),
                         (second["p1"], second["px"], second["p2"]))

    def test_probabilities_sum_to_100(self):
        result = NS["compute_match_metrics"]([], self.odds, h_row=self.home, a_row=self.away)
        self.assertEqual(result["p1"] + result["px"] + result["p2"], 100)

    def test_past_league_outcome_prior_is_transparent_and_normalized(self):
        result = NS["compute_match_metrics"](
            [], self.odds, h_row=self.home, a_row=self.away,
            league_outcome_counts=[100, 30, 20],
        )
        self.assertGreater(result["outcome_prior_strength"], 0.0)
        self.assertLessEqual(result["outcome_prior_strength"], 0.22)
        self.assertAlmostEqual(sum(float(row["Weight"].rstrip("%"))
                                   for row in result["breakdown"]), 100.0, places=1)
        self.assertEqual(result["p1"] + result["px"] + result["p2"], 100)

    def test_symmetric_fixture_has_symmetric_home_away_probabilities(self):
        team_home = {
            "Team": "A", "Home GF/G": 1.3, "Home GA/G": 1.1,
            "Home PPG": 1.5, "PPG": 1.5, "Elo": 1500, "Last 5": "W D L W D",
        }
        team_away = {
            "Team": "B", "Away GF/G": 1.3, "Away GA/G": 1.1,
            "Away PPG": 1.5, "PPG": 1.5, "Elo": 1500, "Last 5": "W D L W D",
        }
        result = NS["compute_match_metrics"]([], self.odds, h_row=team_home, a_row=team_away)
        self.assertLessEqual(abs(result["p1"] - result["p2"]), 1)

    def test_swapping_sides_reverses_home_and_away(self):
        forward = NS["compute_match_metrics"]([], self.odds, h_row=self.home, a_row=self.away)
        swapped_home = {
            "Team": self.away["Team"], "Home GF/G": self.away["Away GF/G"],
            "Home GA/G": self.away["Away GA/G"], "Home PPG": self.away["Away PPG"],
            "PPG": self.away["PPG"], "Elo": self.away["Elo"], "Last 5": self.away["Last 5"],
        }
        swapped_away = {
            "Team": self.home["Team"], "Away GF/G": self.home["Home GF/G"],
            "Away GA/G": self.home["Home GA/G"], "Away PPG": self.home["Home PPG"],
            "PPG": self.home["PPG"], "Elo": self.home["Elo"], "Last 5": self.home["Last 5"],
        }
        reverse = NS["compute_match_metrics"]([], self.odds, h_row=swapped_home, a_row=swapped_away)
        self.assertLessEqual(abs(forward["p1"] - reverse["p2"]), 1)
        self.assertLessEqual(abs(forward["p2"] - reverse["p1"]), 1)
        self.assertLessEqual(abs(forward["px"] - reverse["px"]), 1)

    def test_draw_can_be_the_largest_outcome_for_even_match(self):
        p_home, p_draw, p_away = NS["_symmetric_1x2_curve"](0.0, base_draw=0.42)
        self.assertGreater(p_draw, p_home)
        self.assertAlmostEqual(p_home, p_away)

    def test_elo_backtest_is_league_isolated_and_has_no_fixed_home_bonus(self):
        rows = []
        for league in ("League A", "League B"):
            for i in range(1, 9):
                rows.append({
                    "date": f"2025-08-{i:02d}", "league": league,
                    "home": "Shared FC", "away": f"Visitor {i}",
                    "ft": "1-0" if i % 2 else "0-0",
                })
        out = NS["walk_forward_elo_backtest"](rows, min_train=2)
        self.assertIsNotNone(out)
        self.assertTrue(out["league_isolated"])
        self.assertEqual(out["home_advantage_points"], 0.0)
        self.assertEqual(out["matches"], 12)

    def test_date_parser_supports_provider_formats(self):
        parser = NS["_parse_match_date"]
        self.assertEqual(parser("31/12/25"), date(2025, 12, 31))
        self.assertEqual(parser("2025-12-31T19:45:00Z"), date(2025, 12, 31))
        self.assertEqual(parser(date(2025, 12, 31)), date(2025, 12, 31))
        self.assertIsNone(parser("not-a-date"))

    def test_live_status_is_not_treated_as_a_pre_match_fixture(self):
        is_live = NS["_match_is_in_progress"]
        self.assertTrue(is_live({"type": "inprogress", "description": "1st half"}))
        self.assertTrue(is_live("Halftime"))
        self.assertFalse(is_live({"completed": True, "description": "Finished"}))
        self.assertFalse(is_live("Postponed"))

    def test_dixon_coles_probabilities_are_normalized_and_symmetric(self):
        row_h = {"Home GF/G": 1.25, "Home GA/G": 1.20, "HP": 10}
        row_a = {"Away GF/G": 1.25, "Away GA/G": 1.20, "AP": 10}
        result = NS["dixon_coles_1x2"](row_h, row_a)
        self.assertIsNotNone(result)
        self.assertAlmostEqual(result["p1"] + result["px"] + result["p2"], 100.0, places=6)
        self.assertAlmostEqual(result["p1"], result["p2"], places=6)

    def test_csv_supports_heterogeneous_rows(self):
        text = NS["convert_to_csv"]([{"A": 1, "B": 2}, {"A": 3, "C": 4}])
        rows = list(csv.DictReader(io.StringIO(text)))
        self.assertEqual(rows[0]["B"], "2")
        self.assertEqual(rows[0]["C"], "-")
        self.assertEqual(rows[1]["C"], "4")

    def test_no_historical_matches_is_unavailable_not_zero_percent(self):
        result = NS["compute_match_metrics"]([], self.odds, h_row=self.home, a_row=self.away)
        self.assertFalse(result["goal_stats_available"])
        self.assertEqual(result["o25"], (0, None))
        self.assertEqual(result["btts"], (0, None))
        self.assertIsNone(result["avg_goals"])

    def test_full_and_draw_walk_forward_backtests_run_on_iso_history(self):
        from datetime import timedelta
        rows = []
        first_day = date(2025, 1, 1)
        for i in range(60):
            rows.append({
                "date": (first_day + timedelta(days=i)).isoformat() + "T15:00:00Z",
                "league": "Regression League", "home": f"Team {i % 8}",
                "away": f"Team {(i + 1) % 8}",
                "ft": "1-0" if i % 3 == 0 else ("1-1" if i % 3 == 1 else "0-2"),
            })
        full = NS["walk_forward_full_model_backtest"](rows, min_train=10)
        draw = NS["walk_forward_draw_backtest"](rows, min_train=10)
        self.assertIsNotNone(full)
        self.assertIsNotNone(draw)
        self.assertEqual(full["matches"], 50)
        self.assertEqual(draw["matches"], 50)
        self.assertTrue(math.isfinite(full["brier"]))
        self.assertTrue(math.isfinite(draw["brier"]))

    def test_pdf_export_handles_ampersands_and_missing_goal_sample(self):
        result = NS["compute_match_metrics"]([], self.odds, h_row=self.home, a_row=self.away)
        pdf = NS["generate_match_pdf"](
            "A&B FC", "C&D United", "League & Cup", "01 Jan 2026", [],
            result, "DRAW (X)", "Historical goal sample not available",
        )
        self.assertTrue(pdf.startswith(b"%PDF"))
        self.assertGreater(len(pdf), 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
