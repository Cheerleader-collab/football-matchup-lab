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
from datetime import date, datetime, timezone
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
    "_symmetric_1x2_curve", "_match_specific_draw_base", "_poisson_pmf", "dixon_coles_1x2",
    "walk_forward_elo_backtest", "walk_forward_draw_backtest",
    "walk_forward_full_model_backtest", "find_similar_matches",
    "compute_match_metrics", "convert_to_csv", "generate_match_pdf",
    "build_standings_from_matches", "_recent_h2h_matches", "_parse_fduk_csv",
    "_is_complete_starting_xi", "_is_pre_kickoff_timestamp", "_ff_player_names", "_optional_float",
    "_sofa_event_matches_league",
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
    "date": date, "datetime": datetime, "timezone": timezone,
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

    def test_app_exposes_build_fingerprint_and_zero_draw_warning(self):
        source_text = SOURCE.read_text(encoding="utf-8")
        self.assertIn('APP_BUILD_ID = "AUDIT-FIX-20270101-R5"', source_text)
        self.assertIn("Model build: {APP_BUILD_ID}", source_text)
        self.assertIn("Draw-model diagnostic failed:", source_text)
        self.assertIn("capped at 10%", source_text)
        self.assertIn("Refresh provider data", source_text)
        self.assertIn("The provider's 1X2 prices were edited", source_text)
        self.assertIn("estimated/manual 1X2 price profile", source_text)
        self.assertIn("Oddstake and The Odds API are not currently wired", source_text)
        self.assertIn("Automatic team news and confirmed XIs are withheld", source_text)

    def test_team_match_does_not_confuse_first_team_with_reserve_or_womens_team(self):
        same = NS["_teams_equal"]
        self.assertFalse(same("Arsenal", "Arsenal U21"))
        self.assertFalse(same("Manchester United", "Manchester United Women"))
        self.assertTrue(same("Man United", "Manchester United"))

    def test_invalid_xg_and_model_inputs_do_not_propagate_nan(self):
        source_text = SOURCE.read_text(encoding="utf-8")
        self.assertIn("number if math.isfinite(number) else None", source_text)
        rounded = NS["_fair_round_100"](float("nan"), float("inf"), -1.0)
        self.assertEqual(sum(rounded), 100)
        curve = NS["_symmetric_1x2_curve"](float("nan"), base_draw=float("nan"))
        self.assertTrue(all(math.isfinite(x) for x in curve))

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
        self.assertLessEqual(result["outcome_prior_strength"], 0.10)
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

    def test_dc_draw_prior_is_not_forced_up_to_30_percent(self):
        home = {"Home GF/G": 1.35, "Home GA/G": 1.16, "HP": 20}
        away = {"Away GF/G": 1.16, "Away GA/G": 1.35, "AP": 20}
        dc = NS["dixon_coles_1x2"](home, away, league_home_avg=1.25, league_away_avg=1.25)
        expected = dc["px"] / 100.0
        self.assertAlmostEqual(NS["_match_specific_draw_base"](dc), expected, places=9)
        self.assertLess(expected, 0.30)

    def test_missing_total_odds_are_not_replaced_with_dummy_prices(self):
        csv_text = (
            "Date,HomeTeam,AwayTeam,FTHG,FTAG,B365H,B365D,B365A\n"
            "01/08/25,Alpha,Beta,1,0,2.0,3.2,4.0\n"
        )
        rows = NS["_parse_fduk_csv"](csv_text, "Test League", "2526")
        self.assertEqual(len(rows), 1)
        self.assertIsNone(rows[0]["u25"])
        self.assertIsNone(rows[0]["o25"])

    def test_similar_odds_matching_works_without_over_under_prices(self):
        pool = [{"ms1": 2.0, "ms0": 3.2, "ms2": 4.0, "ft": "1-1"}]
        result = NS["find_similar_matches"](pool, {"ms1": 2.0, "ms0": 3.2, "ms2": 4.0}, limit=10)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0][1]["ft"], "1-1")

    def test_missing_historical_ou_prices_do_not_crash_match_summary(self):
        row = {"home": "Alpha", "away": "Beta", "ms1": 2.0, "ms0": 3.2,
               "ms2": 4.0, "u25": None, "o25": None, "ft": "1-1"}
        result = NS["compute_match_metrics"]([(1.0, row)], self.odds)
        self.assertEqual(result["table_rows"][0]["U 2.5"], "-")
        self.assertEqual(result["table_rows"][0]["O 2.5"], "-")

    def test_similar_odds_distance_uses_fair_probabilities_not_raw_prices(self):
        pool = [
            {"ms1": 2.0, "ms0": 3.0, "ms2": 4.0, "id": "same"},
            {"ms1": 2.2, "ms0": 3.3, "ms2": 4.4, "id": "same-probability"},
            {"ms1": 1.5, "ms0": 4.0, "ms2": 6.0, "id": "different"},
        ]
        result = NS["find_similar_matches"](pool, {"ms1": 2.0, "ms0": 3.0, "ms2": 4.0}, limit=3)
        self.assertEqual(result[0][1]["id"], "same")
        self.assertEqual(result[1][1]["id"], "same-probability")

    def test_h2h_uses_the_five_most_recent_prior_meetings(self):
        rows = [
            {"date": "2020-01-01", "home": "Alpha FC", "away": "Beta FC", "ft": "1-0"},
            {"date": "2024-01-01", "home": "Alpha FC", "away": "Beta FC", "ft": "1-1"},
            {"date": "2021-01-01", "home": "Beta FC", "away": "Alpha FC", "ft": "0-2"},
            {"date": "2025-01-01", "home": "Beta FC", "away": "Alpha FC", "ft": "2-2"},
            {"date": "2023-01-01", "home": "Alpha FC", "away": "Beta FC", "ft": "0-0"},
            {"date": "2026-01-01", "home": "Alpha FC", "away": "Beta FC", "ft": "3-1"},
        ]
        latest = NS["_recent_h2h_matches"](rows, "Alpha FC", "Beta FC", before_date="2026-06-01", limit=5)
        dates = [r["date"] for r in latest]
        self.assertEqual(dates, ["2021-01-01", "2023-01-01", "2024-01-01", "2025-01-01", "2026-01-01"])
        self.assertNotIn("2020-01-01", dates)

    def test_zero_venue_appearances_get_neutral_rates_and_real_sample_counts(self):
        rows = [
            {"home": "Beta", "away": "Alpha", "ft": "1-0"},
            {"home": "Gamma", "away": "Alpha", "ft": "2-1"},
            {"home": "Delta", "away": "Beta", "ft": "0-0"},
        ]
        table = NS["build_standings_from_matches"](rows)
        alpha = next(r for r in table if r["Team"] == "Alpha")
        self.assertEqual(alpha["HP"], 0)
        self.assertEqual(alpha["AP"], 2)
        self.assertGreater(float(alpha["Home PPG"]), 0.0)
        self.assertGreater(float(alpha["Home GF/G"]), 0.0)
        self.assertAlmostEqual(float(alpha["Home PPG"]), 7.0 / 3.0, places=2)

    def test_retro_fixtures_do_not_load_automatic_current_team_news(self):
        source_text = SOURCE.read_text(encoding="utf-8")
        self.assertIn("selected_date < now_utc.date()", source_text)
        self.assertIn('selected_fx.get("completed") or selected_fx.get("in_progress")', source_text)
        self.assertIn("Automatic team news and confirmed XIs are withheld", source_text)

    def test_live_model_propagates_low_score_draw_signal(self):
        low_home = {
            "Team": "Low A", "Home GF/G": 0.80, "Home GA/G": 0.80,
            "Home PPG": 1.30, "PPG": 1.30, "Elo": 1500,
            "Last 5": "D W D L D", "HP": 20,
        }
        low_away = {
            "Team": "Low B", "Away GF/G": 0.80, "Away GA/G": 0.80,
            "Away PPG": 1.30, "PPG": 1.30, "Elo": 1500,
            "Last 5": "D W D L D", "AP": 20,
        }
        high_home = dict(low_home, **{"Home GF/G": 1.80, "Home GA/G": 1.80})
        high_away = dict(low_away, **{"Away GF/G": 1.80, "Away GA/G": 1.80})
        low = NS["compute_match_metrics"]([], self.odds, h_row=low_home, a_row=low_away)
        high = NS["compute_match_metrics"]([], self.odds, h_row=high_home, a_row=high_away)
        self.assertGreater(low["px"], low["p1"])
        self.assertGreater(low["px"], low["p2"])
        self.assertLess(high["px"], low["px"])

    def test_full_backtest_can_select_draws_in_repeated_low_score_competition(self):
        from datetime import timedelta
        rows = []
        first_day = date(2025, 1, 1)
        for i in range(90):
            rows.append({
                "date": (first_day + timedelta(days=i)).isoformat(),
                "league": "Low Scoring League", "home": "Same FC",
                "away": "Balanced FC", "ft": "0-0" if i % 2 == 0 else "1-1",
            })
        result = NS["walk_forward_full_model_backtest"](rows, min_train=10)
        self.assertIsNotNone(result)
        self.assertGreater(result["draw_predicted_count"], 0)
        self.assertGreater(result["draw_prediction_recall"], 0)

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



    def test_completed_results_without_odds_are_kept_for_model_history(self):
        csv_text = (
            "Date,HomeTeam,AwayTeam,FTHG,FTAG,B365H,B365D,B365A\n"
            "01/08/25,Alpha,Beta,0,0,,,,\n"
            "02/08/25,Gamma,Delta,2,1,2.0,3.2,4.0\n"
        )
        rows = NS["_parse_fduk_csv"](csv_text, "Test League", "2526")
        self.assertEqual(len(rows), 2)
        self.assertIsNone(rows[0]["ms1"])
        self.assertEqual(rows[0]["ft"], "0-0")
        similar = NS["find_similar_matches"](rows, self.odds, limit=10)
        self.assertEqual(len(similar), 1)
        self.assertEqual(similar[0][1]["home"], "Gamma")

    def test_iso_timestamps_are_compared_in_utc_calendar_date(self):
        parsed = NS["_parse_match_date"]("2025-08-01T00:30:00+03:00")
        self.assertEqual(parsed, date(2025, 7, 31))
        aware_object = datetime.fromisoformat("2025-08-01T00:30:00+03:00")
        self.assertEqual(NS["_parse_match_date"](aware_object), date(2025, 7, 31))

    def test_provider_lineup_requires_eleven_unique_players(self):
        checker = NS["_is_complete_starting_xi"]
        xi = [f"Player {i}" for i in range(11)]
        self.assertTrue(checker(xi))
        self.assertFalse(checker(xi[:10]))
        self.assertFalse(checker(xi[:10] + [xi[0]]))
        self.assertFalse(checker(xi[:10] + [""]))

    def test_malformed_lineup_rows_are_ignored(self):
        extract = NS["_ff_player_names"]
        lineup = {"players": [None, "bad", {"role": "starter", "name": "Player One"},
                              {"role": "substitute", "name": "Player Two"}]}
        self.assertEqual(extract(lineup), ["Player One"])

    def test_optional_float_rejects_infinite_and_nan(self):
        self.assertIsNone(NS["_optional_float"]("nan"))
        self.assertIsNone(NS["_optional_float"]("inf"))
        self.assertEqual(NS["_optional_float"]("1.45"), 1.45)

    def test_dixon_coles_sanitizes_non_finite_rates(self):
        result = NS["dixon_coles_1x2"](
            {"Home GF/G": float("nan"), "Home GA/G": float("inf"), "HP": 10},
            {"Away GF/G": 1.2, "Away GA/G": 1.1, "AP": 10},
            league_home_avg=float("nan"), league_away_avg=float("inf"), rho=float("nan"),
        )
        self.assertIsNotNone(result)
        self.assertTrue(all(math.isfinite(result[k]) for k in ("p1", "px", "p2", "lambda_home", "lambda_away")))
        self.assertAlmostEqual(result["p1"] + result["px"] + result["p2"], 100.0, places=6)



    def test_sofascore_competition_filter_does_not_match_generic_league_word(self):
        fn = NS["_sofa_event_matches_league"]
        wrong = {"category": "England", "tournament": "EFL Championship"}
        right = {"category": "England", "tournament": "Premier League"}
        self.assertFalse(fn(wrong, "England - Premier League"))
        self.assertTrue(fn(right, "England - Premier League"))
        self.assertTrue(fn({"category": "England", "tournament": "League One"}, "England - League One"))

    def test_confirmed_lineup_requires_timestamp_before_kickoff(self):
        fn = NS["_is_pre_kickoff_timestamp"]
        self.assertTrue(fn("2027-01-01T16:00:00Z", "2027-01-01T17:00:00Z"))
        self.assertFalse(fn("2027-01-01T17:00:00Z", "2027-01-01T17:00:00Z"))
        self.assertFalse(fn("2027-01-01T18:00:00Z", "2027-01-01T17:00:00Z"))
        self.assertFalse(fn(None, "2027-01-01T17:00:00Z"))
        self.assertFalse(fn("2027-01-01T16:00:00", "2027-01-01T17:00:00Z"))

    def test_full_backtest_reads_h2h_with_same_normalized_keys_it_writes(self):
        source_text = SOURCE.read_text(encoding="utf-8")
        self.assertIn('hkey = (league, _norm_name(home), _norm_name(away))', source_text)
        self.assertIn('h2h.get(hkey, []) + h2h.get(akey, [])', source_text)


if __name__ == "__main__":
    unittest.main(verbosity=2)
