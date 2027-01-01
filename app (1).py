from __future__ import annotations

__version__ = "2.0.0"
APP_BUILD_ID = "MODEL-V2-DC-MLE-20270101"

import os

ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
FDUK_BASE = "https://www.football-data.co.uk"
MACKOLIK_BASE = "https://arsiv.mackolik.com/Program/Program.aspx?st=1"
MACKOLIK_LIVE_DATA = "https://goapi.mackolik.com/livedata"
MACKOLIK_MATCH_URL = "https://arsiv.mackolik.com/Match/Default.aspx?id={}"
SOCCERSTATS_BASE = "https://www.soccerstats.com"
SOFASCORE_BASE = "https://www.sofascore.com/api/v1"
TRANSFERMARKT_BASE = "https://www.transfermarkt.com"
FOOTYFERRET_API = "https://footyferret.com/api/v1"

FOOTYFERRET_BETTING_LICENSE = (
    os.getenv("FOOTYFERRET_BETTING_LICENSE", "").strip().lower()
    in ("1", "true", "yes", "licensed")
)

SEASONS = ["2627", "2526", "2425", "2324", "2223"]
# Older seasons are used strictly for extended H2H lookup, never silently mixed
# into training unless the user explicitly loads them.
H2H_ARCHIVE_SEASONS = ["2122", "2021", "1920", "1819", "1718"]

# Format: "Display Name": ("espn_slug", "fduk_code_or_None", "source_type", "soccerstats_code_or_None")
LEAGUES = {
    "England - Premier League": ("eng.1", "E0", "euro", "england"),
    "England - Championship": ("eng.2", "E1", "euro", "england2"),
    "England - League One": ("eng.3", "E2", "euro", "england3"),
    "England - League Two": ("eng.4", "E3", "euro", "england4"),
    "England - National League": ("eng.5", "EC", "euro", "england5"),
    "Scotland - Premiership": ("sco.1", "SC0", "euro", "scotland"),
    "Scotland - Championship": ("sco.2", "SC1", "euro", "scotland2"),
    "Scotland - League One": ("sco.3", "SC2", "euro", "scotland3"),
    "Scotland - League Two": ("sco.4", "SC3", "euro", "scotland4"),
    "Spain - La Liga": ("esp.1", "SP1", "euro", "spain"),
    "Spain - Segunda Division": ("esp.2", "SP2", "euro", "spain2"),
    "Italy - Serie A": ("ita.1", "I1", "euro", "italy"),
    "Italy - Serie B": ("ita.2", "I2", "euro", "italy2"),
    "Germany - Bundesliga": ("ger.1", "D1", "euro", "germany"),
    "Germany - 2. Bundesliga": ("ger.2", "D2", "euro", "germany2"),
    "France - Ligue 1": ("fra.1", "F1", "euro", "france"),
    "France - Ligue 2": ("fra.2", "F2", "euro", "france2"),
    "Netherlands - Eredivisie": ("ned.1", "N1", "euro", "netherlands"),
    "Netherlands - Eerste Divisie": ("ned.2", None, "espn", "netherlands2"),
    "Portugal - Primeira Liga": ("por.1", "P1", "euro", "portugal"),
    "Portugal - Liga Portugal 2": ("por.2", None, "espn", "portugal2"),
    "Belgium - Pro League": ("bel.1", "B1", "euro", "belgium"),
    "Belgium - Challenger Pro League": ("bel.2", None, "espn", "belgium2"),
    "Turkey - Super Lig": ("tur.1", "T1", "euro", "turkey"),
    "Turkey - 1. Lig": ("tur.2", None, "espn", "turkey2"),
    "Greece - Super League": ("gre.1", "G1", "euro", "greece"),
    "Greece - Super League 2": ("gre.2", None, "espn", None),
    "Austria - Bundesliga": ("aut.1", "AUT", "extra", "austria"),
    "Austria - 2. Liga": ("aut.2", None, "espn", "austria2"),
    "Switzerland - Super League": ("sui.1", "SWZ", "extra", "switzerland"),
    "Switzerland - Challenge League": ("sui.2", None, "espn", "switzerland2"),
    "Denmark - Superliga": ("den.1", "DNK", "extra", "denmark"),
    "Denmark - 1st Division": ("den.2", None, "espn", "denmark2"),
    "Norway - Eliteserien": ("nor.1", "NOR", "extra", "norway"),
    "Norway - 1. Divisjon": ("nor.2", None, "espn", "norway2"),
    "Sweden - Allsvenskan": ("swe.1", "SWE", "extra", "sweden"),
    "Sweden - Superettan": ("swe.2", None, "espn", "sweden2"),
    "Poland - Ekstraklasa": ("pol.1", "POL", "extra", "poland"),
    "Poland - I Liga": ("pol.2", None, "espn", "poland2"),
    "Romania - Liga 1": ("rou.1", "ROU", "extra", "romania"),
    "Romania - Liga 2": ("rou.2", None, "espn", None),
    "Russia - Premier League": ("rus.1", "RUS", "extra", "russia"),
    "Russia - First League": ("rus.2", None, "espn", None),
    "Japan - J1 League": ("jpn.1", "JPN", "extra", "japan"),
    "Japan - J2 League": ("jpn.2", None, "espn", "japan2"),
    "South Korea - K League 1": ("kor.1", None, "espn", "southkorea"),
    "South Korea - K League 2": ("kor.2", None, "espn", "southkorea2"),
    "China - Super League": ("chn.1", "CHN", "extra", "china"),
    "China - League One": ("chn.2", None, "espn", None),
    "Saudi Arabia - Pro League": ("ksa.1", None, "espn", "saudiarabia"),
    "Saudi Arabia - First Division": ("ksa.2", None, "espn", "saudiarabia2"),
    "Australia - A-League Men": ("aus.1", None, "espn", "australia"),
    "USA - MLS": ("usa.1", "USA", "extra", "usa"),
    "USA - USL Championship": ("usa.2", None, "espn", "usa2"),
    "Mexico - Liga MX": ("mex.1", "MEX", "extra", "mexico"),
    "Mexico - Liga de Expansion MX": ("mex.2", None, "espn", None),
    "Brazil - Serie A": ("bra.1", "BRA", "extra", "brazil"),
    "Brazil - Serie B": ("bra.2", None, "espn", "brazil2"),
    "Argentina - Liga Profesional": ("arg.1", "ARG", "extra", "argentina"),
    "Argentina - Primera Nacional": ("arg.2", None, "espn", "argentina2"),
    "Colombia - Primera A": ("col.1", None, "espn", "colombia"),
    "Colombia - Primera B": ("col.2", None, "espn", None),
    "Chile - Primera Division": ("chi.1", None, "espn", "chile"),
    "Chile - Primera B": ("chi.2", None, "espn", None),
}

# Approximate season size fallback for non-euro feeds lacking clean season labels.
DEFAULT_EXTRA_SEASON_GAMES = {
    "Austria - Bundesliga": 192,
    "Switzerland - Super League": 228,
    "Denmark - Superliga": 192,
    "Norway - Eliteserien": 240,
    "Sweden - Allsvenskan": 240,
    "Poland - Ekstraklasa": 306,
    "Romania - Liga 1": 306,
    "Russia - Premier League": 240,
    "Japan - J1 League": 380,
    "China - Super League": 240,
    "USA - MLS": 493,
    "Mexico - Liga MX": 306,
    "Brazil - Serie A": 380,
    "Argentina - Liga Profesional": 378,
}

TEAM_ALIASES = {
    "man united": "manchester united", "man utd": "manchester united", "manchester utd": "manchester united",
    "man city": "manchester city", "nottm forest": "nottingham forest",
    "sheff utd": "sheffield united", "sheffield utd": "sheffield united",
    "sheff wed": "sheffield wednesday", "sheffield wed": "sheffield wednesday", "wolves": "wolverhampton wanderers",
    "spurs": "tottenham hotspur", "newcastle": "newcastle united", "west ham": "west ham united",
    "brighton": "brighton and hove albion", "leicester": "leicester city", "leeds": "leeds united",
    "qpr": "queens park rangers", "west brom": "west bromwich albion", "preston": "preston north end",
    "newcastle utd": "newcastle united", "norwich": "norwich city", "ipswich": "ipswich town",
    "cardiff": "cardiff city", "stoke": "stoke city", "swansea": "swansea city",
    "blackburn": "blackburn rovers", "bolton": "bolton wanderers", "peterboro": "peterborough united",
    "derby": "derby county", "luton": "luton town", "hull": "hull city",
    "coventry": "coventry city", "charlton": "charlton athletic", "wycombe": "wycombe wanderers",
    "burton": "burton albion", "wigan": "wigan athletic", "crewe": "crewe alexandra",
    "shrewsbury": "shrewsbury town", "doncaster": "doncaster rovers", "exeter": "exeter city",
    "fleetwood": "fleetwood town", "carlisle": "carlisle united", "bristol city": "bristol city",
    "mk dons": "milton keynes dons", "afc wimbledon": "wimbledon", "bristol rvs": "bristol rovers",
    "hearts": "heart of midlothian", "hibs": "hibernian", "dundee utd": "dundee united",
    "ath madrid": "atletico madrid", "atletico de madrid": "atletico madrid",
    "ath bilbao": "athletic club", "athletic bilbao": "athletic club", "betis": "real betis",
    "sociedad": "real sociedad", "espanol": "espanyol", "vallecano": "rayo vallecano",
    "inter": "internazionale", "inter milan": "internazionale", "milan": "ac milan", "verona": "hellas verona",
    "bayern munich": "bayern munchen", "dortmund": "borussia dortmund", "mgladbach": "borussia monchengladbach",
    "leverkusen": "bayer leverkusen", "ein frankfurt": "eintracht frankfurt", "rb leipzig": "leipzig",
    "paris sg": "paris saint germain", "psg": "paris saint germain", "st etienne": "saint etienne",
    "sp lisbon": "sporting cp", "sporting lisbon": "sporting cp", "sporting": "sporting cp",
    "porto": "fc porto", "benfica": "sl benfica",
    "guimaraes": "vitoria guimaraes", "az alkmaar": "az", "psv eindhoven": "psv",
    "st gillis": "union saint gilloise", "union sg": "union saint gilloise",
    "bodo glimt": "bodoglimt", "fc copenhagen": "kobenhavn", "copenhagen": "kobenhavn",
    "malmo ff": "malmo", "djurgarden": "djurgardens", "atletico mg": "atletico mineiro",
    "athletico pr": "athletico paranaense", "vasco": "vasco da gama", "rb bragantino": "red bull bragantino",
}

# Default hyperparameters (all exposed for tuning/ablation, never hidden magic).
DEFAULT_MODEL_CONFIG = {
    "dc_xi": 0.0019,           # Exponential time decay (~365-day half-life)
    "dc_l2_strength": 0.40,    # Stronger L2 ridge (empirically stops M2/M3 overfitting in League Two!)
    "dc_l2_venue_split": 1.50, # Stronger shrinkage tying venue deltas toward shared strength
    "dc_max_goals": 10,        # Poisson scoreline truncation ceiling
    "dc_use_venue_splits": False, # Shared attack/defence beat venue-split by 0.0107 LL on real data!
    "dc_promoted_prior": 0.0, # Neutral prior until team-specific evidence exists
    "dc_sot_blend": 0.35,      # Blend weight on Shots-on-Target xG proxy (used by M8_dc_sot / M10)
    "dc_diagonal_inflation": True, # Fit Karlis-Ntzoufras excess diagonal p_d strictly from data
    "draw_model_min_samples": 120, # Min prior out-of-sample matches before fitting draw layer
    "draw_residual_shrink": 30.0,  # Empirical-Bayes shrinkage games for team draw propensity
    "draw_ht_shrink": 20.0,        # Shrinkage games for team 0-0 half-time tempo rate
    "prior_xi": 0.0019,        # Exponential time decay for league scoring/1X2 baselines
    "elo_k": 20.0,             # Base Elo update step
    "elo_season_revert": 0.75, # Carryover fraction toward 1500 between seasons
    "elo_promoted_rating": 1500.0, # Neutral starting Elo; avoid assuming all promoted clubs are weak
    "elo_default_ha": 55.0,    # Initial prior only; updated per league from history
    "elo_default_nu": 0.35,    # Davidson draw prior; updated per league from history
    "ensemble_dc_weight": 0.60,    # Balanced DC-SoT + Elo across both high-parity & top-heavy leagues
    "ensemble_elo_weight": 0.35,   # Cross-season Davidson Elo (strong in high-turnover leagues)
    "ensemble_prior_weight": 0.05,
    "ensemble_mode": "log_pool",  # "log_pool" or "linear_pool"
    "calibration_method": "bias_temperature",  # none | temperature | bias_temperature | ovr_platt
    "calibration_min_samples": 120,
    "calibration_refit_every": 25,
    "calibration_xi": 0.0010,  # Recency decay on calibration examples (~693d half-life)
    "calibration_burn_in": 40, # Drop earliest noisy forecasts once sufficient history exists
}



import logging
import math
import re
import unicodedata
from datetime import date, datetime, timezone
from functools import lru_cache
from typing import Iterable, List, Optional, Sequence, Tuple


logger = logging.getLogger("analysis_room")


def _clean_name(name: str) -> str:
    low = str(name or "").lower()
    for k, v in {"ø": "o", "ı": "i", "ß": "ss"}.items():
        low = low.replace(k, v)
    low = unicodedata.normalize("NFKD", low).encode("ascii", "ignore").decode()
    low = re.sub(r"[-/&]", " ", low)
    clean = re.sub(r"[^a-z0-9\s]", "", low)
    clean = re.sub(
        r"\b(and|fc|cf|sc|ac|afc|fk|sk|sv|vfb|vfl|tsg|fsv|rc|rcd|cd|ud|sd|ca|ec|bk|if|ik|club)\b",
        "",
        clean,
    )
    return re.sub(r"\s+", " ", clean).strip()


_CLEAN_ALIASES = {_clean_name(k): _clean_name(v) for k, v in TEAM_ALIASES.items()}


@lru_cache(maxsize=25000)
def norm_name(name: str) -> str:
    if not name:
        return ""
    clean = _clean_name(name)
    return _CLEAN_ALIASES.get(clean, clean)


def teams_equal(a: str, b: str) -> bool:
    """Exact normalized identity comparison; avoids merging reserves/women's teams."""
    na, nb = norm_name(a), norm_name(b)
    return bool(na and nb and na == nb)


def ml_to_decimal(ml) -> Optional[float]:
    try:
        val = float(str(ml).replace("+", "").strip())
        if val == 0 or not math.isfinite(val):
            return None
        decimal = 1.0 + (val / 100.0) if val > 0 else 1.0 + (100.0 / abs(val))
        return round(decimal, 2) if math.isfinite(decimal) and 1.01 <= decimal <= 100.0 else None
    except Exception:
        return None


def parse_score(value) -> Optional[int]:
    try:
        if isinstance(value, dict):
            value = value.get("displayValue", value.get("value"))
        if value is None or str(value).strip() == "":
            return None
        num = float(value)
        if not math.isfinite(num) or num < 0:
            return None
        return int(num)
    except (TypeError, ValueError):
        return None


def parse_ft(ft_value) -> Optional[Tuple[int, int]]:
    """Parse 'HG-AG' string safely into non-negative integers."""
    if ft_value is None:
        return None
    text = str(ft_value).strip()
    if "-" not in text:
        return None
    parts = text.split("-", 1)
    try:
        hg = int(float(parts[0].strip()))
        ag = int(float(parts[1].strip()))
        if hg < 0 or ag < 0:
            return None
        return hg, ag
    except (TypeError, ValueError):
        return None


def parse_match_date(raw) -> Optional[date]:
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw.astimezone(timezone.utc).date() if raw.tzinfo is not None else raw.date()
    if isinstance(raw, date):
        return raw
    text = str(raw).strip()
    if not text:
        return None
    iso_text = text.replace("Z", "+00:00")
    try:
        parsed = datetime.fromisoformat(iso_text)
        if parsed.tzinfo is not None:
            parsed = parsed.astimezone(timezone.utc)
        return parsed.date()
    except ValueError:
        pass
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y%m%d", "%m/%d/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def match_is_completed(status_value) -> bool:
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return True
        status_value = " ".join(
            str(status_value.get(k, "")) for k in ("state", "type", "name", "description", "detail")
        )
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(p in status_text for p in ("not finished", "not complete", "incomplete", "not final", "postponed", "cancelled", "abandoned")):
        return False
    return bool(re.search(r"(?:^| )(?:finished|complete|final|ft|full time|aet|after extra time|after penalties)(?:$| )", status_text))


def match_is_in_progress(status_value) -> bool:
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return False
        status_value = " ".join(
            str(status_value.get(k, ""))
            for k in ("state", "type", "name", "description", "detail", "shortDetail")
        )
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(t in status_text for t in ("postponed", "cancelled", "abandoned", "suspended")):
        return False
    live_terms = (
        "in progress", "inprogress", "live", "half time", "halftime",
        "1st half", "first half", "2nd half", "second half", "extra time",
        "penalty shootout", "shootout", "break time",
    )
    return any(term in status_text for term in live_terms)


def actual_match_summary(home_goals: int, away_goals: int) -> Tuple[str, str, int]:
    if home_goals > away_goals:
        result = "HOME WIN"
    elif home_goals < away_goals:
        result = "AWAY WIN"
    else:
        result = "DRAW"
    total = home_goals + away_goals
    goal_result = "OVER 2.5 GOALS" if total >= 3 else "UNDER 2.5 GOALS"
    return result, goal_result, total


def outcome_index(home_goals: int, away_goals: int) -> int:
    """0 = Home Win (1), 1 = Draw (X), 2 = Away Win (2)."""
    if home_goals > away_goals:
        return 0
    if home_goals == away_goals:
        return 1
    return 2


def normalize_probs(probs: Sequence[float], eps: float = 1e-12) -> Tuple[float, float, float]:
    """Normalize a 3-vector to a valid probability simplex summing to 1.0."""
    raw = []
    for i in range(3):
        try:
            v = float(probs[i])
            raw.append(max(eps, v) if math.isfinite(v) and v >= 0.0 else eps)
        except (TypeError, ValueError, IndexError):
            raw.append(eps)
    tot = sum(raw)
    if tot <= 0.0 or not math.isfinite(tot):
        return (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    return (raw[0] / tot, raw[1] / tot, raw[2] / tot)


def fair_round_100(p1: float, px: float, p2: float) -> Tuple[int, int, int]:
    """Largest-remainder integer rounding summing strictly to 100. DISPLAY ONLY."""
    raw = []
    for value in (p1, px, p2):
        try:
            number = float(value)
            raw.append(max(0.0, number) if math.isfinite(number) else 0.0)
        except (TypeError, ValueError):
            raw.append(0.0)
    tot = sum(raw)
    if tot <= 0.0:
        raw = [1.0, 1.0, 1.0]
        tot = 3.0
    scaled = [(x / tot) * 100.0 for x in raw]
    floors = [int(math.floor(x)) for x in scaled]
    order = sorted(range(3), key=lambda i: scaled[i] - floors[i], reverse=True)
    for idx_i in range(100 - sum(floors)):
        floors[order[idx_i]] += 1
    return floors[0], floors[1], floors[2]


def logit(value: float, eps: float = 1e-6) -> float:
    try:
        p = float(value)
        if not math.isfinite(p):
            p = 1.0 / 3.0
    except (TypeError, ValueError):
        p = 1.0 / 3.0
    p = max(eps, min(1.0 - eps, p))
    return math.log(p / (1.0 - p))


def sigmoid(value: float) -> float:
    z = max(-35.0, min(35.0, float(value)))
    if z >= 0.0:
        ez = math.exp(-z)
        return 1.0 / (1.0 + ez)
    ez = math.exp(z)
    return ez / (1.0 + ez)


def softmax(logits: Sequence[float]) -> Tuple[float, ...]:
    vals = [float(x) for x in logits]
    m = max(vals)
    exps = [math.exp(max(-50.0, min(50.0, x - m))) for x in vals]
    s = sum(exps) or 1.0
    return tuple(x / s for x in exps)


def poisson_pmf(k: int, rate: float) -> float:
    if k < 0:
        return 0.0
    rate = max(1e-6, min(float(rate), 12.0))
    return math.exp(k * math.log(rate) - rate - math.lgamma(k + 1))


def pool_probabilities(
    prob_list: Sequence[Tuple[float, float, float]],
    weights: Sequence[float],
    mode: str = "log_pool",
    eps: float = 1e-9,
) -> Tuple[float, float, float]:
    """Combine valid 1X2 probability distributions without double-rounding."""
    active = [
        (normalize_probs(p, eps=eps), max(0.0, float(w)))
        for p, w in zip(prob_list, weights)
        if w is not None and math.isfinite(float(w)) and float(w) > 0.0
    ]
    if not active:
        return (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    tw = sum(w for _, w in active)
    if tw <= 0.0:
        return (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
    if mode == "linear_pool":
        out = [sum((w / tw) * p[i] for p, w in active) for i in range(3)]
        return normalize_probs(out, eps=eps)
    # Logarithmic opinion pool (preserves Bayes/product structure cleanly)
    log_out = [sum((w / tw) * math.log(max(eps, p[i])) for p, w in active) for i in range(3)]
    return normalize_probs(softmax(log_out), eps=eps)


def sanitize_match_rows(matches: Iterable[dict]) -> List[Tuple[date, dict, int, int]]:
    """Return strictly valid, deterministically sorted (date, row, hg, ag) tuples."""
    valid = []
    for row in matches or []:
        if not isinstance(row, dict):
            continue
        parsed_date = parse_match_date(row.get("date"))
        score = parse_ft(row.get("ft"))
        home = str(row.get("home") or "").strip()
        away = str(row.get("away") or "").strip()
        if not (parsed_date and score and home and away):
            continue
        if teams_equal(home, away):
            continue
        hg, ag = score
        valid.append((parsed_date, row, hg, ag))
    # Deterministic tie-break order across dates, leagues, and teams.
    valid.sort(
        key=lambda item: (
            item[0],
            str(item[1].get("league") or ""),
            norm_name(item[1].get("home") or ""),
            norm_name(item[1].get("away") or ""),
        )
    )
    return valid


def recent_h2h_matches(
    rows: Iterable[dict],
    home_team: str,
    away_team: str,
    before_date: Optional[date] = None,
    limit: Optional[int] = None,
) -> List[dict]:
    selected = []
    cutoff = parse_match_date(before_date) if before_date is not None else None
    for row in rows or []:
        match_date = parse_match_date(row.get("date"))
        if match_date is None or (cutoff is not None and match_date >= cutoff):
            continue
        direct = teams_equal(home_team, row.get("home", "")) and teams_equal(away_team, row.get("away", ""))
        reverse = teams_equal(away_team, row.get("home", "")) and teams_equal(home_team, row.get("away", ""))
        if direct or reverse:
            selected.append((match_date, row))
    selected.sort(key=lambda item: item[0])
    result = [row for _, row in selected]
    return result[-int(limit):] if limit is not None and int(limit) > 0 else result



def parse_h2h_csv(text: str, default_league: str = "H2H upload") -> List[dict]:
    """Parse a compact H2H CSV with date, home, away and full-time score columns."""
    if not text:
        return []
    out: List[dict] = []
    for row in csv.DictReader(io.StringIO(text)):
        low = {str(k).strip().casefold(): v for k, v in row.items() if k is not None}
        dt = low.get("date") or low.get("match date")
        home = low.get("home") or low.get("hometeam") or low.get("home team")
        away = low.get("away") or low.get("awayteam") or low.get("away team")
        score = low.get("ft") or low.get("score") or low.get("full time") or low.get("ftr score")
        parsed = parse_match_date(dt)
        score_text = str(score or "").strip()
        if not parsed or not home or not away or not re.fullmatch(r"\s*\d+\s*[-:]\s*\d+\s*", score_text):
            continue
        hg, ag = [int(x) for x in re.split(r"\s*[-:]\s*", score_text)]
        if teams_equal(home, away):
            continue
        out.append({
            "date": parsed.isoformat(),
            "league": str(low.get("league") or default_league),
            "home": str(home).strip(),
            "away": str(away).strip(),
            "ft": f"{hg}-{ag}",
            "source": "uploaded H2H",
        })
    return merge_h2h_history(out)


def apply_h2h_adjustment(
    base_probs: Sequence[float],
    h2h_rows: Iterable[dict],
    home_team: str,
    away_team: str,
    as_of_date: date,
    half_life_days: float = 730.0,
    prior_strength: float = 30.0,
    max_blend: float = 0.10,
) -> Tuple[Tuple[float, float, float], dict]:
    """Small, recency-weighted H2H update, shrunk strongly toward the base model.

    Only matches before as_of_date are eligible. H2H is not treated as an
    independent full-strength model; the effective sample size controls its
    maximum contribution to avoid overreacting to a handful of meetings.
    """
    base = normalize_probs(base_probs)
    cutoff = parse_match_date(as_of_date)
    weighted = [0.0, 0.0, 0.0]
    weights: List[float] = []
    used = 0
    for row in h2h_rows or []:
        d = parse_match_date(row.get("date"))
        if d is None or cutoff is None or d >= cutoff:
            continue
        direct = teams_equal(home_team, row.get("home", "")) and teams_equal(away_team, row.get("away", ""))
        reverse = teams_equal(away_team, row.get("home", "")) and teams_equal(home_team, row.get("away", ""))
        if not (direct or reverse):
            continue
        score = re.fullmatch(r"\s*(\d+)\s*-\s*(\d+)\s*", str(row.get("ft", "")))
        if not score:
            continue
        hg, ag = int(score.group(1)), int(score.group(2))
        if reverse:
            hg, ag = ag, hg
        outcome = 0 if hg > ag else (1 if hg == ag else 2)
        age = max(0, (cutoff - d).days)
        w = math.exp(-math.log(2.0) * age / max(1.0, half_life_days))
        weighted[outcome] += w
        weights.append(w)
        used += 1
    eff_n = sum(weights)
    if eff_n <= 0:
        return base, {"matches": 0, "effective_n": 0.0, "blend": 0.0, "h2h_probs": None}
    h2h_p = normalize_probs(weighted)
    blend = min(max_blend, eff_n / (eff_n + max(1.0, prior_strength)) * max_blend)
    adjusted = normalize_probs(tuple((1.0 - blend) * base[i] + blend * h2h_p[i] for i in range(3)))
    return adjusted, {
        "matches": used, "effective_n": round(eff_n, 2), "blend": round(blend, 4),
        "h2h_probs": h2h_p,
    }

def optional_float(value) -> Optional[float]:
    try:
        if value is None or not str(value).strip():
            return None
        number = float(value)
        return number if math.isfinite(number) else None
    except (TypeError, ValueError):
        return None



import csv
import gzip
import io
import json
import logging
import math
import re
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple
from urllib.parse import urlencode


logger = logging.getLogger("analysis_room")


def fetch_url_content(url: str, timeout: int = 6) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36",
        "Accept": "application/json,text/plain,text/html,*/*",
        "Accept-Language": "en-US,en;q=0.9",
        "Accept-Encoding": "gzip, identity",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
        if str(resp.headers.get("Content-Encoding", "")).lower() == "gzip":
            raw = gzip.decompress(raw)
    for enc in ("utf-8-sig", "utf-8", "windows-1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


def parse_fduk_csv(text: str, league_name: str, season_tag: str = "uploaded") -> List[dict]:
    """Parse Football-Data.co.uk CSV (or matching custom upload).

    Odds are optional metadata; missing prices never exclude completed matches
    from model training or backtesting. Now includes Pinnacle (PSH/PH) fallbacks
    ahead of B365 for cleaner market-benchmarking comparisons.
    """
    rows: List[dict] = []
    if not text:
        return rows

    def parse_price(raw) -> Optional[float]:
        try:
            if raw in (None, ""):
                return None
            val = float(str(raw).replace(",", ".").strip())
            return val if math.isfinite(val) and 1.01 <= val <= 100.0 else None
        except (TypeError, ValueError):
            return None

    for r in csv.DictReader(io.StringIO(text)):
        try:
            h = r.get("HomeTeam") or r.get("Home")
            a = r.get("AwayTeam") or r.get("Away")
            hg_raw = r.get("FTHG") if r.get("FTHG") not in (None, "") else r.get("HG")
            ag_raw = r.get("FTAG") if r.get("FTAG") not in (None, "") else r.get("AG")
            if not (h and a and hg_raw not in (None, "") and ag_raw not in (None, "")):
                continue
            hg_num, ag_num = float(hg_raw), float(ag_raw)
            if (
                not math.isfinite(hg_num)
                or not math.isfinite(ag_num)
                or hg_num < 0
                or ag_num < 0
                or not hg_num.is_integer()
                or not ag_num.is_integer()
            ):
                continue

            def first_valid_triple(candidates):
                for label, cols in candidates:
                    p1, px, p2 = parse_price(r.get(cols[0])), parse_price(r.get(cols[1])), parse_price(r.get(cols[2]))
                    if p1 and px and p2:
                        return (p1, px, p2, label)
                return (None, None, None, None)

            ms1, ms0, ms2, odds_book = first_valid_triple([
                ("Pinnacle", ("PSH", "PSD", "PSA")),
                ("Pinnacle", ("PH", "PD", "PA")),
                ("Bet365", ("B365H", "B365D", "B365A")),
                ("Market Avg", ("AvgH", "AvgD", "AvgA")),
                ("Market Max", ("MaxH", "MaxD", "MaxA")),
                ("Bet365 Close", ("B365CH", "B365CD", "B365CA")),
                ("Avg Close", ("AvgCH", "AvgCD", "AvgCA")),
                ("Pinnacle Close", ("PSCH", "PSCD", "PSCA")),
            ])

            # Read-only closing line for sharp market benchmarking (NEVER enters 1X2 model)
            c1, cx, c2, closing_book = first_valid_triple([
                ("Pinnacle Close", ("PSCH", "PSCD", "PSCA")),
                ("Avg Close", ("AvgCH", "AvgCD", "AvgCA")),
                ("Bet365 Close", ("B365CH", "B365CD", "B365CA")),
                ("Pinnacle", ("PSH", "PSD", "PSA")),
                ("Market Avg", ("AvgH", "AvgD", "AvgA")),
            ])

            def parse_stat(raw) -> Optional[float]:
                try:
                    if raw in (None, ""):
                        return None
                    v = float(str(raw).strip())
                    return v if math.isfinite(v) and v >= 0.0 else None
                except (TypeError, ValueError):
                    return None

            ht_h, ht_a = r.get("HTHG"), r.get("HTAG")
            try:
                ht_str = f"{int(float(ht_h))}-{int(float(ht_a))}" if ht_h not in (None, "") and ht_a not in (None, "") else "-"
            except (TypeError, ValueError, OverflowError):
                ht_str = "-"

            rows.append({
                "date": r.get("Date", "-"),
                "season": str(r.get("Season") or season_tag).strip(),
                "league": str(r.get("League") or league_name).strip(),
                "home": str(h).strip(),
                "away": str(a).strip(),
                "ms1": ms1,
                "ms0": ms0,
                "ms2": ms2,
                "odds_book": odds_book or "-",
                "close_1": c1,
                "close_x": cx,
                "close_2": c2,
                "closing_book": closing_book or "-",
                "hs": parse_stat(r.get("HS")),
                "as_": parse_stat(r.get("AS")),
                "hst": parse_stat(r.get("HST")),
                "ast": parse_stat(r.get("AST")),
                "u25": parse_price(r.get("B365<2.5") or r.get("Avg<2.5") or r.get("P<2.5")),
                "o25": parse_price(r.get("B365>2.5") or r.get("Avg>2.5") or r.get("P>2.5")),
                "ht": ht_str,
                "ft": f"{int(hg_num)}-{int(ag_num)}",
            })
        except (TypeError, ValueError, AttributeError, OverflowError):
            continue
    return rows


def fetch_historical_odds_for_league_with_status(
    league_name: str,
    seasons: Optional[List[str]] = None,
) -> Tuple[List[dict], List[str]]:
    """Return (rows, failed_seasons) so the UI can warn transparently on fetch gaps."""
    if league_name not in LEAGUES:
        return [], []
    _, code, kind, _ = LEAGUES[league_name]
    if not code:
        return [], []
    target_seasons = seasons or SEASONS
    rows: List[dict] = []
    failed: List[str] = []
    if kind == "euro":
        urls = [(s, f"{FDUK_BASE}/mmz4281/{s}/{code}.csv") for s in target_seasons]
        with ThreadPoolExecutor(max_workers=5) as ex:
            futs = {ex.submit(fetch_url_content, u, 6): s for s, u in urls}
            by_season: Dict[str, List[dict]] = {}
            for fut in as_completed(futs):
                s = futs[fut]
                try:
                    by_season[s] = parse_fduk_csv(fut.result(), league_name, s)
                    if not by_season[s]:
                        failed.append(s)
                except Exception:
                    logger.warning("Failed to fetch %s season %s", league_name, s, exc_info=True)
                    by_season[s] = []
                    failed.append(s)
            for s in target_seasons:
                rows.extend(by_season.get(s, []))
    elif kind == "extra":
        try:
            parsed = parse_fduk_csv(fetch_url_content(f"{FDUK_BASE}/new/{code}.csv", 8), league_name, "latest")
            rows.extend(parsed)
            if not parsed:
                failed.append("latest")
        except Exception:
            logger.warning("Failed to fetch extra league %s", league_name, exc_info=True)
            failed.append("latest")
    return rows, sorted(failed)


def fetch_historical_odds_for_league(league_name: str, seasons: Optional[List[str]] = None) -> List[dict]:
    rows, _ = fetch_historical_odds_for_league_with_status(league_name, seasons=seasons)
    return rows


def fetch_global_historical_pool(league_names: Optional[List[str]] = None) -> List[dict]:
    coded = league_names or [lg for lg, (_, code, _, _) in LEAGUES.items() if code]
    pool: List[dict] = []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = [ex.submit(fetch_historical_odds_for_league, lg) for lg in coded]
        for fut in as_completed(futs):
            try:
                pool.extend(fut.result())
            except Exception:
                continue
    return pool


def merge_h2h_history(*row_sets) -> List[dict]:
    merged: Dict[Tuple, dict] = {}
    for rows in row_sets:
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            match_date = parse_match_date(row.get("date"))
            home = str(row.get("home") or "").strip()
            away = str(row.get("away") or "").strip()
            score = str(row.get("ft") or "").strip()
            if not match_date or not home or not away or not re.fullmatch(r"\d+\s*-\s*\d+", score):
                continue
            key = (match_date.isoformat(), norm_name(home), norm_name(away), re.sub(r"\s+", "", score))
            if key not in merged:
                cleaned = dict(row)
                cleaned["date"] = match_date.isoformat()
                merged[key] = cleaned
    return sorted(merged.values(), key=lambda r: parse_match_date(r.get("date")))


def fetch_h2h_archive_for_country(country: str) -> List[dict]:
    country_key = str(country or "").strip().casefold()
    competitions = [
        (name, details[1], details[2])
        for name, details in LEAGUES.items()
        if name.split(" - ", 1)[0].strip().casefold() == country_key
        and details[1] and details[2] == "euro"
    ]
    if not competitions:
        return []
    rows: List[dict] = []
    for league_name, _, _ in competitions:
        try:
            rows.extend(fetch_historical_odds_for_league(league_name))
        except Exception:
            continue
    jobs = [
        (league_name, season, f"{FDUK_BASE}/mmz4281/{season}/{code}.csv")
        for league_name, code, _ in competitions
        for season in H2H_ARCHIVE_SEASONS
    ]
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(fetch_url_content, url, 6): (lg, s) for lg, s, url in jobs}
        for fut in as_completed(futs):
            lg, s = futs[fut]
            try:
                rows.extend(parse_fduk_csv(fut.result(), lg, s))
            except Exception:
                continue
    return merge_h2h_history(rows)


def check_primary_sources() -> Dict[str, bool]:
    status = {"Sofascore": False}
    try:
        today_iso = datetime.now(timezone.utc).date().strftime("%Y-%m-%d")
        payload = json.loads(fetch_url_content(f"{SOFASCORE_BASE}/sport/football/scheduled-events/{today_iso}", timeout=3))
        status["Sofascore"] = isinstance(payload, dict) and isinstance(payload.get("events"), list)
    except Exception:
        status["Sofascore"] = False
    return status


def fetch_sofascore_events(date_iso: str) -> dict:
    events_map = {}
    try:
        data = json.loads(fetch_url_content(f"{SOFASCORE_BASE}/sport/football/scheduled-events/{date_iso}", timeout=5))
        for ev in data.get("events", []):
            h = ev.get("homeTeam", {}).get("name", "")
            a = ev.get("awayTeam", {}).get("name", "")
            if not (h and a):
                continue
            tournament = ev.get("tournament", {}).get("name", "")
            category = ev.get("tournament", {}).get("category", {}).get("name", "")
            unique = ev.get("tournament", {}).get("uniqueTournament", {}).get("name", "")
            raw_ts = ev.get("startTimestamp")
            kickoff = datetime.fromtimestamp(raw_ts, tz=timezone.utc).strftime("%H:%M UTC") if raw_ts else "Scheduled"
            status_obj = ev.get("status", {}) or {}
            events_map[(norm_name(h), norm_name(a))] = {
                "id": ev.get("id"),
                "home": h,
                "away": a,
                "tournament": unique or tournament,
                "category": category,
                "kickoff": kickoff,
                "status": status_obj.get("description", status_obj.get("type", "")),
                "completed": match_is_completed(status_obj),
                "in_progress": match_is_in_progress(status_obj),
                "home_score": parse_score((ev.get("homeScore") or {}).get("current")),
                "away_score": parse_score((ev.get("awayScore") or {}).get("current")),
            }
    except Exception:
        logger.warning("SofaScore fetch failed for %s", date_iso, exc_info=True)
    return events_map


def _sofascore_odds_for_event(event_id) -> Optional[dict]:
    if not event_id:
        return None
    for url in (
        f"{SOFASCORE_BASE}/event/{event_id}/odds/1",
        f"{SOFASCORE_BASE}/event/{event_id}/odds/1/all",
    ):
        try:
            data = json.loads(fetch_url_content(url, timeout=4))
            markets = data.get("markets", [])
            for market in markets:
                market_name = str(market.get("marketName", market.get("name", ""))).lower()
                choices = market.get("choices", [])
                vals = {}
                for choice in choices:
                    name = str(choice.get("name", "")).strip().lower()
                    raw = choice.get("decimalValue") or choice.get("odds") or choice.get("fractionalValue")
                    try:
                        if isinstance(raw, str) and "/" in raw:
                            num, den = raw.split("/", 1)
                            value = round(1.0 + float(num) / float(den), 2)
                        else:
                            value = float(raw)
                        if value > 1.0:
                            vals[name] = value
                    except (TypeError, ValueError, ZeroDivisionError):
                        continue
                if any(k in market_name for k in ("full time", "1x2", "match winner", "winner")):
                    one = vals.get("1") or vals.get("home")
                    draw = vals.get("x") or vals.get("draw")
                    two = vals.get("2") or vals.get("away")
                    if one and draw and two:
                        res = {"ms1": one, "ms0": draw, "ms2": two, "u25": None, "o25": None, "provider": "SofaScore"}
                        for m2 in markets:
                            nm = str(m2.get("marketName", m2.get("name", ""))).lower()
                            if "over/under" in nm or "total goals" in nm:
                                for c in m2.get("choices", []):
                                    cn = str(c.get("name", "")).lower()
                                    try:
                                        v = float(c.get("decimalValue") or c.get("odds"))
                                    except (TypeError, ValueError):
                                        continue
                                    if v > 1.0 and "2.5" in cn:
                                        if "over" in cn:
                                            res["o25"] = v
                                        if "under" in cn:
                                            res["u25"] = v
                        return res
        except Exception:
            continue
    return None


def _sofa_event_matches_league(event: dict, league_name: str) -> bool:
    country, _, competition = league_name.partition(" - ")
    category = re.sub(r"[^a-z0-9]+", " ", str(event.get("category", "")).lower()).strip()
    tournament = re.sub(r"[^a-z0-9]+", " ", str(event.get("tournament", "")).lower()).strip()
    country_norm = re.sub(r"[^a-z0-9]+", " ", country.lower()).strip()
    aliases = {
        "usa": ("usa", "united states", "united states of america"),
        "south korea": ("south korea", "korea republic", "korea"),
        "netherlands": ("netherlands", "holland"),
    }
    country_ok = any(term and (term in category or term in tournament) for term in aliases.get(country.lower(), (country_norm,)))

    def tokens(text: str):
        text = unicodedata.normalize("NFKD", str(text).lower()).encode("ascii", "ignore").decode()
        return set(re.findall(r"[a-z0-9]+", text.replace("laliga", "la liga")))

    stop = {"league", "division", "football", "the", "of", "cup", "men"}
    wanted = tokens(competition) - stop
    found = tokens(event.get("tournament", ""))
    extra = (found - wanted) & {"2", "b", "ii", "women", "u19", "u21", "u23", "youth", "reserve", "reserves"}
    return country_ok and bool(wanted) and wanted <= found and not extra


def _valid_decimal_odds(values) -> Optional[List[float]]:
    out = []
    for v in values:
        try:
            num = float(str(v).replace(",", ".").strip())
            if 1.01 <= num <= 100.0:
                out.append(num)
        except (TypeError, ValueError):
            continue
    return out[:3] if len(out) >= 3 else None


def _mackolik_match_odds(match_id: str) -> Optional[dict]:
    try:
        html = fetch_url_content(MACKOLIK_MATCH_URL.format(match_id), timeout=5)
        tables = re.findall(r'<table[^>]*class=["\'][^"\']*iddaa-ms-h[^"\']*["\'][^>]*>(.*?)</table>', html, re.S | re.I)
        for table in tables:
            for attrs, row_html in re.findall(r'<tr(.*?)>(.*?)</tr>', table, re.S | re.I):
                if "iddaa-tab-alt" in attrs.lower():
                    continue
                cells = [re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row_html, re.S | re.I)]
                prices = _valid_decimal_odds(cells)
                if prices:
                    return {"ms1": prices[0], "ms0": prices[1], "ms2": prices[2], "u25": None, "o25": None, "provider": "Mackolik archive"}
    except Exception:
        pass
    return None


def fetch_fallback_odds_sources(date_iso: str, fixture_pairs: tuple = ()) -> dict:
    odds_map = {}
    target_pairs = list(fixture_pairs or ())
    try:
        date_arg = datetime.strptime(date_iso, "%Y-%m-%d").strftime("%d/%m/%Y")
        payload = json.loads(fetch_url_content(f"{MACKOLIK_LIVE_DATA}?{urlencode({'date': date_arg})}", timeout=5))
        for row in payload.get("m", []) if isinstance(payload, dict) else []:
            try:
                if len(row) <= 23 or row[23] != 1 or not row[0] or not row[2] or not row[4]:
                    continue
                home, away, match_id = str(row[2]), str(row[4]), str(row[0])
                if target_pairs and not any(teams_equal(home, p[0]) and teams_equal(away, p[1]) for p in target_pairs):
                    continue
                prices = _mackolik_match_odds(match_id)
                if prices:
                    odds_map[(norm_name(home), norm_name(away))] = prices
            except Exception:
                continue
    except Exception:
        pass
    return odds_map


def fetch_soccerstats_standings(ss_code: Optional[str]) -> List[dict]:
    if not ss_code:
        return []
    standings = []
    try:
        html = fetch_url_content(f"{SOCCERSTATS_BASE}/latest.asp?league={ss_code}", timeout=4)
        rows = re.findall(r"<tr[^>]*class=['\"][^'\"]*\b(?:odd|even)\b[^'\"]*['\"][^>]*>(.*?)</tr>", html, re.S | re.I)
        for pos, row in enumerate(rows, 1):
            cells = [re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S | re.I)]
            if len(cells) >= 10 and cells[1]:
                try:
                    gp = int(cells[2])
                    w, d, l = int(cells[3]), int(cells[4]), int(cells[5])
                    gf, ga, pts = int(cells[6]), int(cells[7]), int(cells[9])
                    ppg, gfg, gag = pts / max(gp, 1), gf / max(gp, 1), ga / max(gp, 1)
                    standings.append({
                        "Pos": pos, "Team": cells[1], "P": gp, "W": w, "D": d, "L": l,
                        "GF:GA": f"{gf}:{ga}", "GD": f"{gf - ga:+d}", "Pts": pts,
                        "PPG": f"{ppg:.2f}",
                        "Overall GF/G": f"{gfg:.2f}", "Overall GA/G": f"{gag:.2f}",
                        "Last 5": "-",
                        # Do not fabricate home/away splits from overall rates.
                        "Venue Split Source": "Unavailable; overall rates only",
                    })
                except ValueError:
                    continue
    except Exception:
        pass
    return standings


def fetch_fixtures_for_league(league_name: str, date_yyyymmdd: str, date_iso: str) -> List[dict]:
    slug, _, _, _ = LEAGUES[league_name]
    sofa_events = fetch_sofascore_events(date_iso)
    fixtures_by_pair: Dict[tuple, dict] = {}

    try:
        data = json.loads(fetch_url_content(f"{ESPN_BASE}/{slug}/scoreboard?dates={date_yyyymmdd}", timeout=5))
        for ev in data.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            comps = comp.get("competitors", [])
            if len(comps) < 2:
                continue
            h_obj = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
            a_obj = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
            home = h_obj.get("team", {}).get("displayName", "Home")
            away = a_obj.get("team", {}).get("displayName", "Away")
            try:
                dt = datetime.fromisoformat(str(ev.get("date", "")).replace("Z", "+00:00"))
                dt = dt.replace(tzinfo=timezone.utc) if dt.tzinfo is None else dt.astimezone(timezone.utc)
                kickoff = dt.strftime("%H:%M UTC")
            except (TypeError, ValueError):
                kickoff = "Scheduled"
            status_type = (ev.get("status", {}) or {}).get("type", {}) or {}
            odds = None
            odds_arr = comp.get("odds", [])
            if odds_arr:
                o = odds_arr[0]
                h_ml = ml_to_decimal(o.get("homeTeamOdds", {}).get("moneyLine"))
                a_ml = ml_to_decimal(o.get("awayTeamOdds", {}).get("moneyLine"))
                d_ml = ml_to_decimal(o.get("drawOdds", {}).get("moneyLine"))
                if h_ml and a_ml and d_ml:
                    odds = {
                        "ms1": h_ml, "ms0": d_ml, "ms2": a_ml,
                        "u25": ml_to_decimal(o.get("underOdds")),
                        "o25": ml_to_decimal(o.get("overOdds")),
                        "provider": o.get("provider", {}).get("name", "ESPN Odds"),
                    }
            fixtures_by_pair[(norm_name(home), norm_name(away))] = {
                "home": home, "away": away, "kickoff": kickoff, "odds": odds,
                "status": status_type.get("detail") or status_type.get("description") or status_type.get("name", ""),
                "completed": match_is_completed(status_type),
                "in_progress": match_is_in_progress(status_type),
                "home_score": parse_score(h_obj.get("score")),
                "away_score": parse_score(a_obj.get("score")),
            }
    except Exception:
        logger.warning("ESPN scoreboard fetch failed for %s", league_name, exc_info=True)

    for pair, sofa in sofa_events.items():
        if not _sofa_event_matches_league(sofa, league_name):
            continue
        existing = next(
            (k for k, v in fixtures_by_pair.items() if teams_equal(v["home"], sofa["home"]) and teams_equal(v["away"], sofa["away"])),
            None,
        )
        if existing is None:
            fixtures_by_pair[pair] = {
                "home": sofa["home"], "away": sofa["away"],
                "kickoff": sofa.get("kickoff", "Scheduled"), "odds": None,
                "status": sofa.get("status", ""), "completed": sofa.get("completed", False),
                "in_progress": sofa.get("in_progress", False),
                "home_score": sofa.get("home_score"), "away_score": sofa.get("away_score"),
            }

    fallback_odds = fetch_fallback_odds_sources(date_iso, tuple((v["home"], v["away"]) for v in fixtures_by_pair.values()))
    fixtures = []
    for item in fixtures_by_pair.values():
        home, away = item["home"], item["away"]
        sofa = next(
            (c for c in sofa_events.values() if _sofa_event_matches_league(c, league_name) and teams_equal(c["home"], home) and teams_equal(c["away"], away)),
            None,
        )
        if sofa and sofa.get("completed") and sofa.get("home_score") is not None and sofa.get("away_score") is not None:
            item["completed"] = True
            item["in_progress"] = False
            item["home_score"] = sofa["home_score"]
            item["away_score"] = sofa["away_score"]
            item["status"] = sofa.get("status", "Finished")
        elif sofa and sofa.get("in_progress"):
            item["in_progress"] = True
            item["status"] = sofa.get("status", "In progress")
        sources = ["ESPN"] if item.get("odds") else []
        if sofa:
            sources.append("SofaScore fixture")
        odds = item.get("odds")
        if not odds and sofa and sofa.get("id"):
            odds = _sofascore_odds_for_event(sofa["id"])
        if not odds:
            mk = next((k for k in fallback_odds if teams_equal(k[0], home) and teams_equal(k[1], away)), None)
            if mk:
                odds = fallback_odds[mk]
        if odds:
            sources.append(odds.get("provider", "External odds"))
            ms1, ms0, ms2, u25, o25 = odds["ms1"], odds["ms0"], odds["ms2"], odds.get("u25"), odds.get("o25")
            has_live = True
            odds_source = odds.get("provider", "External odds")
        else:
            ms1, ms0, ms2, u25, o25 = 2.60, 3.25, 2.60, None, None
            has_live = False
            odds_source = "Unavailable — model estimate"
        completed = bool(item.get("completed")) and item.get("home_score") is not None and item.get("away_score") is not None
        in_progress = bool(item.get("in_progress")) and not completed
        label = (
            f"{home} vs {away} ({item['kickoff']} • FT {item['home_score']}-{item['away_score']})"
            if completed
            else (
                f"{home} vs {away} (LIVE • {item.get('status') or 'In progress'})"
                if in_progress
                else (
                    f"{home} vs {away} ({item['kickoff']} • 1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f})"
                    if has_live
                    else f"{home} vs {away} ({item['kickoff']} • market odds unavailable)"
                )
            )
        )
        fixtures.append({
            "home": home, "away": away, "kickoff": item["kickoff"],
            "ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25,
            "has_live": has_live, "has_live_ou": bool(u25 and o25), "odds_source": odds_source,
            "status": item.get("status", ""), "completed": completed, "in_progress": in_progress,
            "home_score": item.get("home_score"), "away_score": item.get("away_score"),
            "provider": " + ".join(dict.fromkeys(sources)) or "Fixture source only",
            "label": label,
        })
    return sorted(fixtures, key=lambda x: x["kickoff"])


def fetch_all_teams_in_league(league_name: str) -> List[str]:
    slug, _, _, _ = LEAGUES[league_name]
    teams = set()
    try:
        data = json.loads(fetch_url_content(f"{ESPN_BASE}/{slug}/teams", timeout=5))
        for sp in data.get("sports", []):
            for lg in sp.get("leagues", []):
                for tw in lg.get("teams", []):
                    name = tw.get("team", {}).get("displayName")
                    if name:
                        teams.add(name)
    except Exception:
        pass
    return sorted(teams)


def _footyferret_json(path: str) -> dict:
    try:
        payload = json.loads(fetch_url_content(f"{FOOTYFERRET_API}/{path.lstrip('/')}", timeout=6))
        if isinstance(payload, dict) and payload.get("error"):
            return {}
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def fetch_automated_team_intelligence(match_date_iso: str, home_team: str, away_team: str) -> dict:
    result = {
        "available": False, "provider": "Footy Ferret", "updated_utc": None,
        "match_url": None,
        "home": {"predicted": [], "confirmed": [], "news": [], "missing": []},
        "away": {"predicted": [], "confirmed": [], "news": [], "missing": []},
        "status": "Feed disabled: provider licence excludes betting analysis on free tier",
        "licence_required": True, "lineups_confirmed": False,
    }
    if not FOOTYFERRET_BETTING_LICENSE:
        return result
    result["licence_required"] = False
    result["status"] = "No matching team-news record found"
    day_data = _footyferret_json(f"days/{match_date_iso}.json").get("data", {})
    match_row = None
    for group in day_data.get("groups", []):
        for cand in group.get("matches", []):
            hn = cand.get("home", {}).get("name", "") if isinstance(cand.get("home"), dict) else str(cand.get("home", ""))
            an = cand.get("away", {}).get("name", "") if isinstance(cand.get("away"), dict) else str(cand.get("away", ""))
            if teams_equal(hn, home_team) and teams_equal(an, away_team):
                match_row = cand
                break
        if match_row:
            break
    if not match_row or not match_row.get("slug"):
        return result
    payload = _footyferret_json(f"matches/{match_row['slug']}.json")
    data = payload.get("data", {})
    if not data:
        return result
    result["available"] = True
    result["match_url"] = payload.get("url") or f"https://footyferret.com/matches/{match_row['slug']}"
    result["updated_utc"] = payload.get("updated_utc")
    result["status"] = str((data.get("match") or {}).get("state", "Fixture found"))
    return result



import math
from datetime import date
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


try:
    import numpy as np  # type: ignore
    _HAS_NUMPY = True
except Exception:
    np = None
    _HAS_NUMPY = False


def current_season_matches(dated_rows: Sequence[dict], league_name: str = "", kind: str = "euro") -> List[dict]:
    """Select current-season matches using league-appropriate window sizes."""
    if not dated_rows:
        return []
    if kind == "euro":
        season = dated_rows[-1].get("season", "")
        if season:
            return [r for r in dated_rows if r.get("season") == season]
    # Non-euro feeds sometimes omit clean season tags: use calendar year gap or
    # league-specific game counts instead of hardcoding 306.
    last_season = dated_rows[-1].get("season", "")
    if last_season and last_season != "latest":
        season_rows = [r for r in dated_rows if r.get("season") == last_season]
        if len(season_rows) >= 10:
            return season_rows
    window = DEFAULT_EXTRA_SEASON_GAMES.get(league_name, 306)
    return list(dated_rows[-window:])


def compute_league_priors(
    matches: Iterable[dict],
    as_of_date: Optional[date] = None,
    xi: float = 0.0,
) -> dict:
    """Compute strictly past league-specific scoring rates and Dirichlet-smoothed 1X2 rates.

    When `xi > 0`, applies exponential time decay exp(-xi * days_ago) so league
    home advantage and draw rates adapt smoothly across seasons.
    """
    rows = []
    max_d = None
    for m in matches or []:
        score = parse_ft(m.get("ft"))
        if score is None:
            continue
        md = parse_match_date(m.get("date"))
        if md is not None and (max_d is None or md > max_d):
            max_d = md
        rows.append((md, score[0], score[1]))

    if not rows:
        return {
            "n": 0,
            "home_goals": 1.35,
            "away_goals": 1.15,
            "total_goals": 2.50,
            "home_ppg": 1.50,
            "away_ppg": 1.20,
            "outcome_counts": [1.0, 1.0, 1.0],
            "outcome_probs": (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0),
        }

    ref_d = as_of_date if as_of_date is not None else max_d
    decay = max(0.0, float(xi))
    w_sum = 0.0
    hg_sum = ag_sum = 0.0
    counts = [1.0, 1.0, 1.0]  # symmetric Dirichlet(1,1,1) smoothing
    hppg_sum = appg_sum = 0.0

    for md, hg, ag in rows:
        if decay > 0.0 and ref_d is not None and md is not None:
            w = math.exp(-decay * max(0.0, float((ref_d - md).days)))
        else:
            w = 1.0
        w_sum += w
        hg_sum += w * hg
        ag_sum += w * ag
        if hg > ag:
            counts[0] += w
            hppg_sum += 3.0 * w
        elif hg == ag:
            counts[1] += w
            hppg_sum += w
            appg_sum += w
        else:
            counts[2] += w
            appg_sum += 3.0 * w

    denom = max(w_sum, 1e-9)
    total_c = sum(counts)
    return {
        "n": len(rows),
        "effective_n": round(w_sum, 1),
        "home_goals": hg_sum / denom,
        "away_goals": ag_sum / denom,
        "total_goals": (hg_sum + ag_sum) / denom,
        "home_ppg": hppg_sum / denom,
        "away_ppg": appg_sum / denom,
        "outcome_counts": counts,
        "outcome_probs": (counts[0] / total_c, counts[1] / total_c, counts[2] / total_c),
    }


def davidson_1x2_probs(
    rating_home: float,
    rating_away: float,
    home_advantage: float = 55.0,
    nu: float = 0.35,
) -> Tuple[float, float, float]:
    """Davidson (1970) 3-way Elo probability model.

    With r = 10^((R_H + HA - R_A) / 400) and draw parameter nu >= 0:
        P(1) = r / (r + 1 + 2*nu*sqrt(r))
        P(X) = 2*nu*sqrt(r) / (r + 1 + 2*nu*sqrt(r))
        P(2) = 1 / (r + 1 + 2*nu*sqrt(r))

    Properties:
      - Sums identically to 1.0.
      - Uses exact Elo base-10 scaling (no arbitrary compression constant).
      - Naturally decays P(X) -> 0 as strength gap grows.
      - Symmetric when home_advantage == 0 and rating_home == rating_away.
    """
    # Fix: clamp in Elo-ratio units (+/-4.0 => +/-1600 Elo points), not +/-1600 after dividing!
    diff = max(-4.0, min(4.0, (float(rating_home) + float(home_advantage) - float(rating_away)) / 400.0))
    # Work in log space for full numerical stability
    log_r = diff * math.log(10.0)
    nu_safe = max(0.01, min(2.0, float(nu)))
    log_h = log_r
    log_d = math.log(2.0 * nu_safe) + 0.5 * log_r
    log_a = 0.0
    m = max(log_h, log_d, log_a)
    eh, ed, ea = math.exp(log_h - m), math.exp(log_d - m), math.exp(log_a - m)
    z = eh + ed + ea
    return (eh / z, ed / z, ea / z)


def fit_davidson_params(
    elo_history: Sequence[Tuple[float, float, int]],
    default_ha: float = 55.0,
    default_nu: float = 0.35,
    prior_strength: float = 8.0,
) -> Tuple[float, float]:
    """Fit league-specific (home_advantage, nu) by minimizing regularized NLL.

    Uses only strictly past (rating_home, rating_away, actual_outcome) triples.
    """
    if len(elo_history) < 25:
        return float(default_ha), float(default_nu)

    ha = float(default_ha)
    nu = float(default_nu)
    log_nu = math.log(max(0.05, nu))
    n = float(len(elo_history))
    ln10 = math.log(10.0)
    default_lnu = math.log(max(0.05, default_nu))

    if _HAS_NUMPY and np is not None:
        rd_arr = np.asarray([rh - ra for rh, ra, _ in elo_history], dtype=np.float64)
        y_arr = np.asarray([y for _, _, y in elo_history], dtype=np.intp)
        idx_arr = np.arange(len(elo_history), dtype=np.intp)

        def loss(ha_val: float, log_nu_val: float) -> float:
            diff_v = np.clip((rd_arr + ha_val) / 400.0, -4.0, 4.0)
            log_r = diff_v * ln10
            nu_val = math.exp(max(-3.0, min(0.7, log_nu_val)))
            lh = log_r
            ld = math.log(2.0 * max(0.01, min(2.0, nu_val))) + 0.5 * log_r
            la = np.zeros_like(log_r)
            logits = np.stack((lh, ld, la), axis=1)
            logits -= np.max(logits, axis=1, keepdims=True)
            exps = np.exp(logits)
            probs = exps / np.sum(exps, axis=1, keepdims=True)
            nll = -float(np.sum(np.log(np.maximum(1e-12, probs[idx_arr, y_arr]))))
            reg = (
                prior_strength * ((ha_val - default_ha) / 100.0) ** 2
                + prior_strength * (log_nu_val - default_lnu) ** 2
            )
            return (nll + reg) / n
    else:
        def loss(ha_val: float, log_nu_val: float) -> float:
            nu_val = math.exp(max(-3.0, min(0.7, log_nu_val)))
            total = 0.0
            for rh, ra, y in elo_history:
                p = davidson_1x2_probs(rh, ra, home_advantage=ha_val, nu=nu_val)
                total -= math.log(max(1e-12, p[y]))
            reg = (
                prior_strength * ((ha_val - default_ha) / 100.0) ** 2
                + prior_strength * (log_nu_val - default_lnu) ** 2
            )
            return (total + reg) / n

    # Fast deterministic coordinate grid refinement (globally reliable, 2D only)
    ha_step, lnu_step = 20.0, 0.25
    best_loss = loss(ha, log_nu)
    for _ in range(5):
        improved = True
        while improved:
            improved = False
            for d_ha, d_lnu in ((ha_step, 0), (-ha_step, 0), (0, lnu_step), (0, -lnu_step)):
                cand_ha = max(-40.0, min(180.0, ha + d_ha))
                cand_lnu = max(-2.2, min(0.5, log_nu + d_lnu))
                c_loss = loss(cand_ha, cand_lnu)
                if c_loss < best_loss - 1e-7:
                    ha, log_nu, best_loss = cand_ha, cand_lnu, c_loss
                    improved = True
        ha_step *= 0.5
        lnu_step *= 0.5

    return round(ha, 2), round(math.exp(log_nu), 4)


class CrossSeasonElo:
    """League-isolated, venue-neutral Elo tracker with season mean reversion
    and league-specific Davidson (HA, nu) calibration."""

    def __init__(
        self,
        k_factor: float = DEFAULT_MODEL_CONFIG["elo_k"],
        season_revert: float = DEFAULT_MODEL_CONFIG["elo_season_revert"],
        default_ha: float = DEFAULT_MODEL_CONFIG["elo_default_ha"],
        default_nu: float = DEFAULT_MODEL_CONFIG["elo_default_nu"],
        promoted_rating: float = DEFAULT_MODEL_CONFIG.get("elo_promoted_rating", 1500.0),
    ):
        self.k_factor = float(k_factor)
        self.season_revert = max(0.0, min(1.0, float(season_revert)))
        self.default_ha = float(default_ha)
        self.default_nu = float(default_nu)
        self.promoted_rating = float(promoted_rating)
        self.ratings: Dict[str, float] = {}
        self.team_last_season_idx: Dict[str, int] = {}
        self.last_season: Optional[str] = None
        self.season_idx: int = 0
        self.ha: float = self.default_ha
        self.nu: float = self.default_nu
        self.history_for_fit: List[Tuple[float, float, int]] = []
        self._matches_since_fit: int = 0
        self.matches_seen: int = 0

    def _new_team_rating(self) -> float:
        # In the opening season (season_idx == 0), start all clubs evenly at 1500.0.
        # In subsequent seasons (season_idx >= 1), brand-new clubs entering the division
        # are promoted teams and start at promoted_rating (default 1440.0), avoiding
        # giving a rookie team a free 1500.0 advantage over established/returning clubs.
        return self.promoted_rating if self.season_idx >= 1 else 1500.0

    def _maybe_revert_season(self, season_tag: Optional[str]) -> None:
        if season_tag and self.last_season and season_tag != self.last_season:
            self.season_idx += 1
            for team in list(self.ratings.keys()):
                self.ratings[team] = 1500.0 + self.season_revert * (self.ratings[team] - 1500.0)
        if season_tag:
            self.last_season = season_tag

    def get_rating(self, team: str) -> float:
        tk = norm_name(team)
        if tk not in self.ratings:
            return self._new_team_rating()
        # Smoothly decay stale ratings for clubs returning after missing 1+ seasons
        last_idx = self.team_last_season_idx.get(tk, self.season_idx)
        missed = self.season_idx - last_idx
        if missed >= 2:
            return self.promoted_rating + (0.50 ** (missed - 1)) * (self.ratings[tk] - self.promoted_rating)
        return self.ratings[tk]

    def predict(self, home_team: str, away_team: str) -> Tuple[float, float, float]:
        rh = self.get_rating(home_team)
        ra = self.get_rating(away_team)
        return davidson_1x2_probs(rh, ra, home_advantage=self.ha, nu=self.nu)

    def update(self, home_team: str, away_team: str, hg: int, ag: int, season: Optional[str] = None) -> None:
        self._maybe_revert_season(season)
        hk = norm_name(home_team)
        ak = norm_name(away_team)
        if not hk or not ak or hk == ak:
            return
        rh = self.get_rating(hk)
        ra = self.get_rating(ak)
        actual = 0 if hg > ag else (1 if hg == ag else 2)
        # Record pre-match snapshot for online fitting of (HA, nu)
        self.history_for_fit.append((rh, ra, actual))
        probs = davidson_1x2_probs(rh, ra, home_advantage=self.ha, nu=self.nu)
        # Expected score (W + 0.5*D) matches Elo conservation exactly
        expected_h = probs[0] + 0.5 * probs[1]
        score_h = 1.0 if hg > ag else (0.5 if hg == ag else 0.0)
        # World Football Elo log-margin adjustment (bounded, smooth)
        gd = abs(hg - ag)
        if gd <= 1:
            margin_mult = 1.0
        elif gd == 2:
            margin_mult = 1.5
        else:
            margin_mult = (11.0 + gd) / 8.0
        margin_mult = min(2.25, margin_mult)
        delta = self.k_factor * margin_mult * (score_h - expected_h)
        self.ratings[hk] = rh + delta
        self.ratings[ak] = ra - delta
        self.team_last_season_idx[hk] = self.season_idx
        self.team_last_season_idx[ak] = self.season_idx
        self.matches_seen += 1
        self._matches_since_fit += 1

    def maybe_refit_params(self, refit_every: int = 120, force: bool = False) -> None:
        if force or (self._matches_since_fit >= refit_every and len(self.history_for_fit) >= 25):
            # Cap window to recent 800 matches for speed & modern-era adaptation
            recent = self.history_for_fit[-800:]
            self.ha, self.nu = fit_davidson_params(
                recent, default_ha=self.default_ha, default_nu=self.default_nu
            )
            self._matches_since_fit = 0


def build_standings_from_matches(
    season_matches: Iterable[dict],
    prior_venue_games: float = 6.0,
    elo_ratings: Optional[Dict[str, float]] = None,
    all_history_for_elo: Optional[Iterable[dict]] = None,
) -> List[dict]:
    """Build current-season league table with Bayesian-shrunk venue GF/G, GA/G, and PPG.

    Unlike R8:
      - Venue goal rates (GF/G, GA/G) are shrunk toward the league venue average
        just like PPG, preventing 1-game 3.00 / 0.00 spikes.
      - Elo ratings can be supplied from a CrossSeasonElo tracker built over
        multi-season history instead of resetting to 1500 every August.
      - Self-matches are rejected using normalized team identity (`teams_equal`).
    """
    table: Dict[str, dict] = {}
    league_n = 0
    league_hg = league_ag = league_hpts = league_apts = 0.0

    for m in season_matches or []:
        score = parse_ft(m.get("ft"))
        h = str(m.get("home") or "").strip()
        a = str(m.get("away") or "").strip()
        if score is None or not h or not a or teams_equal(h, a):
            continue
        hg, ag = score
        for team in (h, a):
            if team not in table:
                table[team] = {
                    "Team": team, "P": 0, "W": 0, "D": 0, "L": 0,
                    "GF": 0, "GA": 0, "Pts": 0,
                    "HP": 0, "HPts": 0, "HGF": 0, "HGA": 0,
                    "AP": 0, "APts": 0, "AGF": 0, "AGA": 0,
                    "form": [],
                }
        league_n += 1
        league_hg += hg
        league_ag += ag
        table[h]["P"] += 1
        table[a]["P"] += 1
        table[h]["HP"] += 1
        table[a]["AP"] += 1
        table[h]["GF"] += hg
        table[h]["GA"] += ag
        table[h]["HGF"] += hg
        table[h]["HGA"] += ag
        table[a]["GF"] += ag
        table[a]["GA"] += hg
        table[a]["AGF"] += ag
        table[a]["AGA"] += hg
        if hg > ag:
            league_hpts += 3.0
            table[h]["W"] += 1
            table[h]["Pts"] += 3
            table[h]["HPts"] += 3
            table[a]["L"] += 1
            table[h]["form"].append("W")
            table[a]["form"].append("L")
        elif hg < ag:
            league_apts += 3.0
            table[a]["W"] += 1
            table[a]["Pts"] += 3
            table[a]["APts"] += 3
            table[h]["L"] += 1
            table[a]["form"].append("W")
            table[h]["form"].append("L")
        else:
            league_hpts += 1.0
            league_apts += 1.0
            table[h]["D"] += 1
            table[a]["D"] += 1
            table[h]["Pts"] += 1
            table[a]["Pts"] += 1
            table[h]["HPts"] += 1
            table[a]["APts"] += 1
            table[h]["form"].append("D")
            table[a]["form"].append("D")

    if not league_n:
        return []

    if elo_ratings is None:
        elo_tracker = CrossSeasonElo()
        elo_source = all_history_for_elo if all_history_for_elo is not None else season_matches
        for _, m, hg, ag in sanitize_match_rows(elo_source):
            elo_tracker.update(m["home"], m["away"], hg, ag, season=m.get("season"))
            elo_tracker.maybe_refit_params(refit_every=100)
        elo_tracker.maybe_refit_params(force=True)
        elo_ratings = elo_tracker.ratings

    lg_hgpg = league_hg / league_n
    lg_agpg = league_ag / league_n
    lg_hppg = league_hpts / league_n
    lg_appg = league_apts / league_n
    k = max(0.0, float(prior_venue_games))

    ranked = sorted(table.values(), key=lambda x: (x["Pts"], x["GF"] - x["GA"], x["GF"]), reverse=True)
    out = []
    for pos, r in enumerate(ranked, 1):
        p = max(r["P"], 1)
        hp, ap = r["HP"], r["AP"]
        # Bayesian empirical-Bayes shrinkage on ALL venue stats (fixes R8 unshrunk GF/GA)
        home_gf = (r["HGF"] + k * lg_hgpg) / (hp + k)
        home_ga = (r["HGA"] + k * lg_agpg) / (hp + k)
        away_gf = (r["AGF"] + k * lg_agpg) / (ap + k)
        away_ga = (r["AGA"] + k * lg_hgpg) / (ap + k)
        home_ppg = (r["HPts"] + k * lg_hppg) / (hp + k)
        away_ppg = (r["APts"] + k * lg_appg) / (ap + k)
        elo_val = elo_ratings.get(norm_name(r["Team"]), 1500.0)
        out.append({
            "Pos": pos,
            "Team": r["Team"],
            "P": r["P"],
            "HP": hp,
            "AP": ap,
            "W": r["W"],
            "D": r["D"],
            "L": r["L"],
            "GF:GA": f"{r['GF']}:{r['GA']}",
            "GD": f"{r['GF'] - r['GA']:+d}",
            "Pts": r["Pts"],
            "PPG": f"{r['Pts'] / p:.2f}",
            "Home PPG": f"{home_ppg:.2f}",
            "Home GF/G": f"{home_gf:.2f}",
            "Home GA/G": f"{home_ga:.2f}",
            "Home GF/G (raw)": f"{(r['HGF'] / hp) if hp else lg_hgpg:.2f}",
            "Home GA/G (raw)": f"{(r['HGA'] / hp) if hp else lg_agpg:.2f}",
            "Away PPG": f"{away_ppg:.2f}",
            "Away GF/G": f"{away_gf:.2f}",
            "Away GA/G": f"{away_ga:.2f}",
            "Away GF/G (raw)": f"{(r['AGF'] / ap) if ap else lg_agpg:.2f}",
            "Away GA/G (raw)": f"{(r['AGA'] / ap) if ap else lg_hgpg:.2f}",
            "Last 5": " ".join(r["form"][-5:]),
            "Elo": round(elo_val, 1),
        })
    return out



import math
from typing import Dict, List, Optional, Tuple


R8_ELO_HOME_ADVANTAGE_POINTS = 65.0


def _r8_current_season_matches(dated_rows: List[dict], kind: str) -> List[dict]:
    if not dated_rows:
        return []
    if kind == "euro":
        season = dated_rows[-1].get("season", "")
        return [r for r in dated_rows if r.get("season") == season]
    return dated_rows[-306:]


def _r8_build_standings(season_matches: List[dict]) -> List[dict]:
    table: Dict[str, dict] = {}
    elo: Dict[str, float] = {}
    league_n = 0
    league_hg = league_ag = league_hpts = league_apts = 0.0
    for m in season_matches:
        try:
            hg, ag = map(int, str(m["ft"]).split("-"))
            h, a = str(m["home"]).strip(), str(m["away"]).strip()
            if not h or not a or hg < 0 or ag < 0 or h == a:
                continue
        except (KeyError, TypeError, ValueError):
            continue
        for team in (h, a):
            if team not in table:
                table[team] = {
                    "Team": team, "P": 0, "W": 0, "D": 0, "L": 0,
                    "GF": 0, "GA": 0, "Pts": 0, "HP": 0, "HPts": 0,
                    "HGF": 0, "HGA": 0, "AP": 0, "APts": 0,
                    "AGF": 0, "AGA": 0, "form": [],
                }
                elo[team] = 1500.0
        rh, ra = elo[h], elo[a]
        expected_h = 1.0 / (1.0 + 10.0 ** ((ra - (rh + R8_ELO_HOME_ADVANTAGE_POINTS)) / 400.0))
        expected_a = 1.0 - expected_h
        if hg > ag:
            score_h, score_a, home_pts, away_pts = 1.0, 0.0, 3, 0
        elif hg < ag:
            score_h, score_a, home_pts, away_pts = 0.0, 1.0, 0, 3
        else:
            score_h = score_a = 0.5
            home_pts = away_pts = 1
        margin_mult = min(1.5, 1.0 + 0.15 * max(0, abs(hg - ag) - 1))
        elo[h] += 20.0 * margin_mult * (score_h - expected_h)
        elo[a] += 20.0 * margin_mult * (score_a - expected_a)

        league_n += 1
        league_hg += hg
        league_ag += ag
        league_hpts += home_pts
        league_apts += away_pts
        table[h]["P"] += 1
        table[a]["P"] += 1
        table[h]["HP"] += 1
        table[a]["AP"] += 1
        table[h]["GF"] += hg
        table[h]["GA"] += ag
        table[h]["HGF"] += hg
        table[h]["HGA"] += ag
        table[a]["GF"] += ag
        table[a]["GA"] += hg
        table[a]["AGF"] += ag
        table[a]["AGA"] += hg
        if hg > ag:
            table[h]["W"] += 1; table[h]["Pts"] += 3; table[h]["HPts"] += 3; table[a]["L"] += 1
            table[h]["form"].append("W"); table[a]["form"].append("L")
        elif hg < ag:
            table[a]["W"] += 1; table[a]["Pts"] += 3; table[a]["APts"] += 3; table[h]["L"] += 1
            table[a]["form"].append("W"); table[h]["form"].append("L")
        else:
            table[h]["D"] += 1; table[a]["D"] += 1
            table[h]["Pts"] += 1; table[a]["Pts"] += 1
            table[h]["HPts"] += 1; table[a]["APts"] += 1
            table[h]["form"].append("D"); table[a]["form"].append("D")
    if not league_n:
        return []
    lg_hg, lg_ag = league_hg / league_n, league_ag / league_n
    lg_hp, lg_ap = league_hpts / league_n, league_apts / league_n
    out = []
    for r in table.values():
        p, hp, ap = max(r["P"], 1), r["HP"], r["AP"]
        out.append({
            "Team": r["Team"], "P": r["P"], "HP": hp, "AP": ap,
            "PPG": f"{r['Pts'] / p:.2f}",
            "Home PPG": f"{(r['HPts'] + 4.0 * lg_hp) / (hp + 4.0):.2f}",
            "Home GF/G": f"{r['HGF'] / hp if hp else lg_hg:.2f}",
            "Home GA/G": f"{r['HGA'] / hp if hp else lg_ag:.2f}",
            "Away PPG": f"{(r['APts'] + 4.0 * lg_ap) / (ap + 4.0):.2f}",
            "Away GF/G": f"{r['AGF'] / ap if ap else lg_ag:.2f}",
            "Away GA/G": f"{r['AGA'] / ap if ap else lg_hg:.2f}",
            "Last 5": " ".join(r["form"][-5:]),
            "Elo": round(elo[r["Team"]], 1),
        })
    return out


def _r8_symmetric_curve(diff: float, scale: float = 1.65, base_draw: float = 0.30) -> Tuple[float, float, float]:
    diff = float(diff) if math.isfinite(diff) else 0.0
    draw_p = max(0.16, min(0.42, base_draw * math.exp(-0.30 * min(diff * diff, 100.0))))
    rem = 1.0 - draw_p
    z = max(-50.0, min(50.0, -scale * diff))
    home_share = 1.0 / (1.0 + math.exp(z))
    return rem * home_share * 100.0, draw_p * 100.0, rem * (1.0 - home_share) * 100.0


def _r8_dixon_coles(h_row: Optional[dict], a_row: Optional[dict], league_home_avg: float, league_away_avg: float):
    if not h_row or not a_row:
        return None
    h_att, a_def = float(h_row.get("Home GF/G", 0.0)), float(a_row.get("Away GA/G", 0.0))
    a_att, h_def = float(a_row.get("Away GF/G", 0.0)), float(h_row.get("Home GA/G", 0.0))
    h_n, a_n = float(h_row.get("HP", 0)), float(a_row.get("AP", 0))
    # Original R8 bug preserved: sqrt geometric mean!
    raw_home = math.sqrt(max(0.05, h_att) * max(0.05, a_def))
    raw_away = math.sqrt(max(0.05, a_att) * max(0.05, h_def))
    h_rel, a_rel = h_n / (h_n + 8.0), a_n / (a_n + 8.0)
    lam_h = max(0.25, min(3.5, h_rel * raw_home + (1.0 - h_rel) * league_home_avg))
    lam_a = max(0.25, min(3.5, a_rel * raw_away + (1.0 - a_rel) * league_away_avg))
    rho = -0.08
    max_goals = 8
    matrix = []
    for hg in range(max_goals + 1):
        row = []
        for ag in range(max_goals + 1):
            tau = 1.0
            if hg == 0 and ag == 0:
                tau = 1.0 - lam_h * lam_a * rho
            elif hg == 0 and ag == 1:
                tau = 1.0 + lam_h * rho
            elif hg == 1 and ag == 0:
                tau = 1.0 + lam_a * rho
            elif hg == 1 and ag == 1:
                tau = 1.0 - rho
            row.append(poisson_pmf(hg, lam_h) * poisson_pmf(ag, lam_a) * max(0.05, tau))
        matrix.append(row)
    tot = sum(sum(r) for r in matrix) or 1.0
    p1 = sum(matrix[i][j] for i in range(max_goals + 1) for j in range(max_goals + 1) if i > j) / tot
    px = sum(matrix[i][i] for i in range(max_goals + 1)) / tot
    p2 = sum(matrix[i][j] for i in range(max_goals + 1) for j in range(max_goals + 1) if i < j) / tot
    return {"p1": p1 * 100.0, "px": px * 100.0, "p2": p2 * 100.0}


def r8_predict_raw(
    h_row: Optional[dict],
    a_row: Optional[dict],
    h2h_list: List[dict],
    baselines: dict,
    outcome_counts: List[float],
) -> Tuple[float, float, float]:
    """Exact reproduction of R8's raw pre-Platt 1X2 prediction (including rounding)."""
    base_hg = max(0.5, min(3.5, float(baselines.get("home_goals", 1.25))))
    base_ag = max(0.5, min(3.5, float(baselines.get("away_goals", 1.25))))
    base_hppg = max(0.5, min(3.5, float(baselines.get("home_ppg", 1.35))))
    base_appg = max(0.5, min(3.5, float(baselines.get("away_ppg", 1.35))))

    draw_model = _r8_dixon_coles(h_row, a_row, base_hg, base_ag)
    match_draw_base = max(0.16, min(0.42, float(draw_model["px"]) / 100.0)) if draw_model else 0.30

    factors = []
    if h_row and a_row:
        attack_diff = (float(h_row["Home GF/G"]) / base_hg) - (float(a_row["Away GF/G"]) / base_ag)
        defence_diff = (float(a_row["Away GA/G"]) / base_hg) - (float(h_row["Home GA/G"]) / base_ag)
        venue_diff = (float(h_row["Home PPG"]) / base_hppg) - (float(a_row["Away PPG"]) / base_appg)
        overall_diff = (float(h_row["PPG"]) - float(a_row["PPG"])) / 2.0
        # Original R8 bug preserved: NO Elo HA added in live prediction!
        elo_diff = (float(h_row.get("Elo", 1500.0)) - float(a_row.get("Elo", 1500.0))) / 400.0
        for w, diff, scale in (
            (0.18, attack_diff, 1.25),
            (0.18, defence_diff, 1.25),
            (0.12, venue_diff, 1.45),
            (0.20, elo_diff, 1.35),
            (0.10, overall_diff, 1.25),
        ):
            factors.append((w, _r8_symmetric_curve(diff, scale=scale, base_draw=match_draw_base)))
        hf = h_row.get("Last 5", "-").split()
        af = a_row.get("Last 5", "-").split()
        if hf and af and hf != ["-"] and af != ["-"]:
            pts = {"W": 3, "D": 1, "L": 0}
            h_form = sum(pts.get(x, 0) for x in hf) / len(hf)
            a_form = sum(pts.get(x, 0) for x in af) / len(af)
            factors.append((0.12, _r8_symmetric_curve((h_form - a_form) / 2.0, scale=1.25, base_draw=match_draw_base)))

    if h2h_list and h_row and a_row:
        hw = dr = aw = 0
        for m in h2h_list[-5:]:
            try:
                hg, ag = map(int, str(m.get("ft", "0-0")).split("-"))
                mh, ma = m.get("home", ""), m.get("away", "")
                if hg == ag:
                    dr += 1
                elif (teams_equal(h_row["Team"], mh) and hg > ag) or (teams_equal(h_row["Team"], ma) and ag > hg):
                    hw += 1
                elif (teams_equal(a_row["Team"], mh) and hg > ag) or (teams_equal(a_row["Team"], ma) and ag > hg):
                    aw += 1
            except (TypeError, ValueError):
                continue
        meetings = hw + dr + aw
        if meetings:
            denom = meetings + 3.0
            factors.append((0.02, ((hw + 1) / denom * 100, (dr + 1) / denom * 100, (aw + 1) / denom * 100)))

    if draw_model:
        factors.append((0.20, (draw_model["p1"], draw_model["px"], draw_model["p2"])))

    if factors:
        tw = sum(w for w, _ in factors)
        p_raw = [sum((w / tw) * p[i] for w, p in factors) for i in range(3)]
        p1, px, p2 = fair_round_100(*p_raw)
    else:
        p1, px, p2 = 34, 33, 33

    # Original R8 league prior blend + integer rounding
    counts = [max(1.0, float(outcome_counts[i])) for i in range(3)]
    ctot = sum(counts)
    prior = [c / ctot for c in counts]
    strength = min(0.10, 0.10 * ctot / (ctot + 120.0))
    base_probs = [p1 / 100.0, px / 100.0, p2 / 100.0]
    blended = [(1.0 - strength) * base_probs[i] + strength * prior[i] for i in range(3)]
    p1, px, p2 = fair_round_100(*blended)
    return (p1 / 100.0, px / 100.0, p2 / 100.0)


def fit_r8_ovr_platt(examples, min_samples: int = 120, ridge: float = 0.05, max_iter: int = 25) -> dict:
    """Original R8 one-vs-rest Platt scaling (for honest A/B testing)."""
    clean = []
    for probs, actual in examples or []:
        try:
            a = int(actual)
            vals = [float(probs[i]) for i in range(3)]
            s = sum(vals)
            if a in (0, 1, 2) and s > 0 and all(math.isfinite(v) and v >= 0 for v in vals):
                clean.append(([max(1e-6, min(1.0 - 1e-6, v / s)) for v in vals], a))
        except Exception:
            continue
    n = len(clean)
    if n < min_samples:
        return {"method": "ovr_platt", "calibrated": False, "intercepts": [0.0] * 3, "slopes": [1.0] * 3, "n": n}

    intercepts, slopes = [], []
    for c in range(3):
        xs = [logit(p[c]) for p, _ in clean]
        ys = [1.0 if y == c else 0.0 for _, y in clean]
        a, b = 0.0, 1.0
        for _ in range(max_iter):
            g_a = g_b = h_aa = h_ab = h_bb = 0.0
            for x, y in zip(xs, ys):
                q = sigmoid(a + b * x)
                w = max(1e-7, q * (1.0 - q))
                err = q - y
                g_a += err
                g_b += err * x
                h_aa += w
                h_ab += w * x
                h_bb += w * x * x
            g_a = g_a / n + 2.0 * ridge * a
            g_b = g_b / n + 2.0 * ridge * (b - 1.0)
            h_aa = h_aa / n + 2.0 * ridge
            h_ab = h_ab / n
            h_bb = h_bb / n + 2.0 * ridge
            det = h_aa * h_bb - h_ab * h_ab
            if det <= 1e-12:
                break
            sa = (g_a * h_bb - g_b * h_ab) / det
            sb = (g_b * h_aa - g_a * h_ab) / det
            a = max(-2.0, min(2.0, a - max(-0.25, min(0.25, sa))))
            b = max(0.35, min(2.5, b - max(-0.25, min(0.25, sb))))
            if abs(sa) + abs(sb) < 1e-6:
                break
        intercepts.append(a)
        slopes.append(b)
    return {"method": "ovr_platt", "calibrated": True, "intercepts": intercepts, "slopes": slopes, "n": n}


def apply_r8_ovr_platt(probs: Tuple[float, float, float], cal: Optional[dict]) -> Tuple[float, float, float]:
    s = sum(probs) or 1.0
    norm = [max(1e-6, min(1.0 - 1e-6, float(v) / s)) for v in probs]
    if not cal or not cal.get("calibrated"):
        return (norm[0], norm[1], norm[2])
    trans = [
        sigmoid(cal["intercepts"][i] + cal["slopes"][i] * logit(norm[i]))
        for i in range(3)
    ]
    z = sum(trans) or 1.0
    return (trans[0] / z, trans[1] / z, trans[2] / z)



import math
from dataclasses import dataclass, field
from datetime import date
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


try:
    import numpy as np  # type: ignore
    HAS_NUMPY = True
except Exception:
    np = None
    HAS_NUMPY = False

try:
    from scipy.optimize import minimize as _scipy_minimize  # type: ignore
    HAS_SCIPY = True
except Exception:
    _scipy_minimize = None
    HAS_SCIPY = False


def _dot(a: Sequence[float], b: Sequence[float]) -> float:
    return sum(x * y for x, y in zip(a, b))


def _lbfgs_minimize(
    obj_grad,
    x0: List[float],
    bounds: Optional[Sequence[Tuple[Optional[float], Optional[float]]]] = None,
    max_iter: int = 120,
    tol: float = 1e-6,
    m: int = 8,
) -> List[float]:
    """Compact pure-Python L-BFGS optimizer with backtracking Armijo line search."""
    n = len(x0)

    def project(vec: List[float]) -> List[float]:
        if not bounds:
            return vec
        out = []
        for v, (lo, hi) in zip(vec, bounds):
            if lo is not None and v < lo:
                v = lo
            if hi is not None and v > hi:
                v = hi
            out.append(v)
        return out

    x = project(list(x0))
    f, g = obj_grad(x)
    s_hist: List[List[float]] = []
    y_hist: List[List[float]] = []
    rho_hist: List[float] = []

    for _ in range(max_iter):
        gnorm = math.sqrt(sum(gi * gi for gi in g))
        if gnorm < tol:
            break

        # Two-loop recursion for H_k * g_k
        q = list(g)
        k_len = len(s_hist)
        alphas = [0.0] * k_len
        for i in range(k_len - 1, -1, -1):
            ai = rho_hist[i] * _dot(s_hist[i], q)
            alphas[i] = ai
            yi = y_hist[i]
            q = [q[j] - ai * yi[j] for j in range(n)]

        if k_len > 0:
            yy = _dot(y_hist[-1], y_hist[-1])
            sy = _dot(s_hist[-1], y_hist[-1])
            gamma = (sy / yy) if yy > 1e-16 else 1.0
        else:
            gamma = 1.0
        r = [gamma * q[j] for j in range(n)]

        for i in range(k_len):
            bi = rho_hist[i] * _dot(y_hist[i], r)
            si = s_hist[i]
            r = [r[j] + si[j] * (alphas[i] - bi) for j in range(n)]

        d = [-rj for rj in r]
        gd = _dot(g, d)
        if gd >= 0.0 or not math.isfinite(gd):
            # Restart with steepest descent
            s_hist.clear()
            y_hist.clear()
            rho_hist.clear()
            d = [-gi for gi in g]
            gd = _dot(g, d)
            if gd >= 0.0:
                break

        # Projected Armijo backtracking
        step = 1.0
        accepted = False
        f_new, g_new, x_new = f, g, x
        for _ in range(25):
            cand = project([x[j] + step * d[j] for j in range(n)])
            diff_vec = [cand[j] - x[j] for j in range(n)]
            actual_gd = _dot(g, diff_vec)
            if actual_gd >= 0.0:
                step *= 0.5
                continue
            f_cand, g_cand = obj_grad(cand)
            if math.isfinite(f_cand) and f_cand <= f + 1e-4 * actual_gd:
                x_new, f_new, g_new = cand, f_cand, g_cand
                accepted = True
                break
            step *= 0.5
        if not accepted:
            break

        s = [x_new[j] - x[j] for j in range(n)]
        y = [g_new[j] - g[j] for j in range(n)]
        sy = _dot(s, y)
        ss = _dot(s, s)
        if sy > 1e-10 * ss and math.isfinite(sy):
            if len(s_hist) >= m:
                s_hist.pop(0)
                y_hist.pop(0)
                rho_hist.pop(0)
            s_hist.append(s)
            y_hist.append(y)
            rho_hist.append(1.0 / sy)

        x, f, g = x_new, f_new, g_new
        if max(abs(si) for si in s) < 1e-9:
            break
    return x


def _dc_tau(lam: float, eta: float, hg: int, ag: int, rho: float) -> float:
    if hg == 0 and ag == 0:
        return 1.0 - lam * eta * rho
    if hg == 0 and ag == 1:
        return 1.0 + lam * rho
    if hg == 1 and ag == 0:
        return 1.0 + eta * rho
    if hg == 1 and ag == 1:
        return 1.0 - rho
    return 1.0


def scoreline_matrix_to_outputs(
    lam_home: float,
    lam_away: float,
    rho: float,
    max_goals: int = 10,
    diagonal_inflation: float = 0.0,
) -> dict:
    """Compute exact 1X2, O/U, BTTS, and top scorelines from bivariate DC distribution.

    When `diagonal_inflation > 0`, applies Karlis & Ntzoufras (2003) diagonal
    inflation `p_d` across draw scorelines proportionally to the DC diagonal,
    preserving the exact P(Home) / P(Away) ratio and total probability 1.0.
    """
    lam_h = max(0.05, min(6.0, float(lam_home)))
    lam_a = max(0.05, min(6.0, float(lam_away)))
    # Enforce exact theoretical feasibility of tau >= 0 for low scores
    rho_lo = max(-0.30, -0.95 / max(lam_h, lam_a, 1.0))
    rho_hi = min(0.30, 0.95 / max(lam_h * lam_a, 1.0))
    rho_safe = max(rho_lo, min(rho_hi, float(rho)))
    pd = max(0.0, min(0.15, float(diagonal_inflation)))

    ph = [poisson_pmf(i, lam_h) for i in range(max_goals + 1)]
    pa = [poisson_pmf(j, lam_a) for j in range(max_goals + 1)]

    # First compute exact DC matrix total and diagonal total
    raw_mat = []
    total = 0.0
    diag_total = 0.0
    for hg in range(max_goals + 1):
        row = []
        for ag in range(max_goals + 1):
            tau = _dc_tau(lam_h, lam_a, hg, ag, rho_safe)
            prob = ph[hg] * pa[ag] * max(0.0, tau)
            row.append(prob)
            total += prob
            if hg == ag:
                diag_total += prob
        raw_mat.append(row)

    if total <= 0.0:
        total = 1.0

    p_home = p_draw = p_away = 0.0
    p_o25 = p_o35 = p_o45 = p_btts = 0.0
    all_scores: List[Tuple[float, int, int]] = []
    draw_scores: List[Tuple[float, int, int]] = []

    for hg in range(max_goals + 1):
        for ag in range(max_goals + 1):
            base_p = raw_mat[hg][ag] / total
            if pd > 0.0 and diag_total > 1e-12:
                if hg == ag:
                    prob = (1.0 - pd) * base_p + pd * (raw_mat[hg][ag] / diag_total)
                else:
                    prob = (1.0 - pd) * base_p
            else:
                prob = base_p

            if hg > ag:
                p_home += prob
            elif hg == ag:
                p_draw += prob
                if hg <= 4:
                    draw_scores.append((prob, hg, ag))
            else:
                p_away += prob
            if hg + ag >= 3:
                p_o25 += prob
            if hg + ag >= 4:
                p_o35 += prob
            if hg + ag >= 5:
                p_o45 += prob
            if hg > 0 and ag > 0:
                p_btts += prob
            if hg <= 5 and ag <= 5:
                all_scores.append((prob, hg, ag))

    probs = normalize_probs((p_home, p_draw, p_away))
    all_scores.sort(reverse=True)
    draw_scores.sort(reverse=True)

    return {
        "probs": probs,
        "p1": probs[0] * 100.0,
        "px": probs[1] * 100.0,
        "p2": probs[2] * 100.0,
        "lambda_home": lam_h,
        "lambda_away": lam_a,
        "rho": rho_safe,
        "diagonal_inflation": pd,
        "tail_mass_captured": min(1.0, total),
        "p_o25": p_o25,
        "p_o35": p_o35,
        "p_o45": p_o45,
        "p_btts": p_btts,
        "top_scores": [(f"{h}-{a}", round(p * 100.0, 1)) for p, h, a in all_scores[:5]],
        "draw_scorelines": [(f"{h}-{a}", round(p * 100.0, 1)) for p, h, a in draw_scores[:3]],
    }


@dataclass
class DixonColesMLE:
    """Bivariate Dixon-Coles (1997) MLE with optional hierarchically shrunk venue splits.

    Model equations:
        log(lambda_home) = mu + gamma + (alpha_h + d_alpha_h) - (beta_a - d_beta_a)
        log(lambda_away) = mu         + (alpha_a - d_alpha_a) - (beta_h + d_beta_h)

    Sign convention:
      - alpha_i > 0: team i attacks stronger than average (scores MORE).
      - beta_i  > 0: team i defends stronger than average (concedes FEWER).
      - gamma   > 0: league-wide home advantage in log-goals.
      - rho     < 0: positive correlation between low scores (boosts 0-0 & 1-1).
      - d_alpha, d_beta: venue-specific deviations shrunk toward 0 by l2_venue_split.
    """

    xi: float = DEFAULT_MODEL_CONFIG["dc_xi"]
    l2_strength: float = DEFAULT_MODEL_CONFIG["dc_l2_strength"]
    l2_venue_split: float = DEFAULT_MODEL_CONFIG["dc_l2_venue_split"]
    use_venue_splits: bool = True
    max_goals: int = DEFAULT_MODEL_CONFIG["dc_max_goals"]
    promoted_prior: float = DEFAULT_MODEL_CONFIG["dc_promoted_prior"]
    sot_blend: float = 0.0
    use_diagonal_inflation: bool = DEFAULT_MODEL_CONFIG["dc_diagonal_inflation"]

    teams: List[str] = field(default_factory=list)
    team_idx: Dict[str, int] = field(default_factory=dict)
    mu: float = 0.14  # ~1.15 away goals default
    gamma: float = 0.22  # ~1.25x home/away goal ratio default
    rho: float = 0.0
    diagonal_inflation: float = 0.0
    alpha: List[float] = field(default_factory=list)
    beta: List[float] = field(default_factory=list)
    d_alpha: List[float] = field(default_factory=list)
    d_beta: List[float] = field(default_factory=list)
    n_matches: int = 0
    sot_matches_used: int = 0
    fitted: bool = False
    solver_used: str = "unfitted"

    def fit(
        self,
        matches: Iterable[dict],
        as_of_date: Optional[date] = None,
        warm_start: Optional["DixonColesMLE"] = None,
    ) -> "DixonColesMLE":
        rows = sanitize_match_rows(matches)
        if not rows:
            self.fitted = False
            self.n_matches = 0
            return self

        ref_date = as_of_date if as_of_date is not None else rows[-1][0]
        team_set = sorted({norm_name(r["home"]) for _, r, _, _ in rows} | {norm_name(r["away"]) for _, r, _, _ in rows})
        k = len(team_set)
        if k < 2 or len(rows) < 20:
            self.fitted = False
            self.n_matches = len(rows)
            return self

        t_idx = {t: i for i, t in enumerate(team_set)}
        h_ids: List[int] = []
        a_ids: List[int] = []
        hgs: List[int] = []
        ags: List[int] = []
        weights: List[float] = []
        sot_pairs: List[Tuple[Optional[float], Optional[float]]] = []

        xi = max(0.0, float(self.xi))
        sum_w = 0.0
        sum_wh = 0.0
        sum_wa = 0.0
        w_goals_sot = 0.0
        w_sot_total = 0.0
        sot_count = 0
        for d, r, hg, ag in rows:
            days = max(0.0, float((ref_date - d).days))
            w = math.exp(-xi * days)
            h_ids.append(t_idx[norm_name(r["home"])])
            a_ids.append(t_idx[norm_name(r["away"])])
            hgs.append(hg)
            ags.append(ag)
            weights.append(w)
            sum_w += w
            sum_wh += w * hg
            sum_wa += w * ag
            hst = r.get("hst")
            ast = r.get("ast")
            if hst is not None and ast is not None and hst >= 0 and ast >= 0:
                sot_pairs.append((float(hst), float(ast)))
                w_goals_sot += w * (hg + ag)
                w_sot_total += w * (float(hst) + float(ast))
                sot_count += 1
            else:
                sot_pairs.append((None, None))

        if sum_w <= 0.0:
            self.fitted = False
            return self

        # Leakage-safe Shots-on-Target xG proxy blended into Poisson rate targets
        sb = max(0.0, min(0.75, float(self.sot_blend)))
        gps = (w_goals_sot / w_sot_total) if (sb > 0.0 and w_sot_total > 10.0) else 0.0
        y_hs: List[float] = []
        y_as: List[float] = []
        used_sot = 0
        for hg, ag, (hst, ast) in zip(hgs, ags, sot_pairs):
            if sb > 0.0 and gps > 0.0 and hst is not None and ast is not None:
                y_hs.append((1.0 - sb) * hg + sb * (hst * gps))
                y_as.append((1.0 - sb) * ag + sb * (ast * gps))
                used_sot += 1
            else:
                y_hs.append(float(hg))
                y_as.append(float(ag))
        self.sot_matches_used = used_sot

        # Normalize effective weight scale so ridge regularization is invariant to decay/sample size
        # Wait: keeping raw effective sample weight makes ridge naturally stronger when data is scarce!
        mu0 = math.log(max(0.4, sum_wa / sum_w))
        ha_ratio = max(0.5, sum_wh / max(sum_wa, 1e-6))
        gamma0 = max(-0.5, min(1.0, math.log(ha_ratio)))
        # Unbiased zero prior: lets each league's real historical low-score data decide rho!
        rho0 = 0.0

        use_vs = bool(self.use_venue_splits)
        # Parameter layout:
        # [mu, gamma, rho, alpha_0..k-1, beta_0..k-1, (optional d_alpha_0..k-1, d_beta_0..k-1)]
        n_params = 3 + (4 * k if use_vs else 2 * k)
        x0 = [mu0, gamma0, rho0] + [0.0] * (n_params - 3)
        if warm_start is not None and warm_start.fitted:
            x0[0] = max(-1.5, min(1.5, float(warm_start.mu)))
            x0[1] = max(-0.8, min(1.2, float(warm_start.gamma)))
            x0[2] = max(-0.30, min(0.30, float(warm_start.rho)))
            for i, tname in enumerate(team_set):
                prev_i = warm_start.team_idx.get(tname)
                if prev_i is not None:
                    x0[3 + i] = max(-2.5, min(2.5, float(warm_start.alpha[prev_i])))
                    x0[3 + k + i] = max(-2.5, min(2.5, float(warm_start.beta[prev_i])))
                    if use_vs and warm_start.use_venue_splits and prev_i < len(warm_start.d_alpha):
                        x0[3 + 2 * k + i] = max(-2.5, min(2.5, float(warm_start.d_alpha[prev_i])))
                        x0[3 + 3 * k + i] = max(-2.5, min(2.5, float(warm_start.d_beta[prev_i])))

        bounds: List[Tuple[Optional[float], Optional[float]]] = [
            (-1.5, 1.5),   # mu
            (-0.8, 1.2),   # gamma (home advantage in log-goals)
            (-0.30, 0.30), # rho (low-score dependence, matches grid bounds)
        ] + [(-2.5, 2.5)] * (n_params - 3)

        l2_s = max(1e-4, float(self.l2_strength)) * 10.0  # scaled for sum-of-log-lik magnitude
        l2_d = max(1e-4, float(self.l2_venue_split)) * 10.0
        l2_rho = 1.5  # gentle zero-centered prior so data dominates on full leagues
        l2_gamma = 0.2

        def obj_and_grad(params):
            mu = params[0]
            gamma = params[1]
            rho = params[2]
            o_a = 3
            o_b = 3 + k
            o_da = 3 + 2 * k
            o_db = 3 + 3 * k

            nll = 0.0
            grad = [0.0] * n_params
            infeasible = False

            for m in range(len(h_ids)):
                hi = h_ids[m]
                ai = a_ids[m]
                hg = hgs[m]
                ag = ags[m]
                w = weights[m]

                if use_vs:
                    eta_h = mu + gamma + (params[o_a + hi] + params[o_da + hi]) - (params[o_b + ai] - params[o_db + ai])
                    eta_a = mu + (params[o_a + ai] - params[o_da + ai]) - (params[o_b + hi] + params[o_db + hi])
                else:
                    eta_h = mu + gamma + params[o_a + hi] - params[o_b + ai]
                    eta_a = mu + params[o_a + ai] - params[o_b + hi]

                eta_h = max(-3.5, min(2.5, eta_h))
                eta_a = max(-3.5, min(2.5, eta_a))
                lam = math.exp(eta_h)
                eta = math.exp(eta_a)

                # Core Poisson negative log-likelihood (uses SoT-blended target when enabled)
                yh = y_hs[m]
                ya = y_as[m]
                nll += w * ((lam - yh * eta_h) + (eta - ya * eta_a))
                g_lam = w * (lam - yh)
                g_eta = w * (eta - ya)

                # Exact Dixon-Coles low-score tau adjustment + exact derivatives
                if hg == 0 and ag == 0:
                    tau = 1.0 - lam * eta * rho
                    if tau <= 1e-4:
                        infeasible = True
                        tau_c = 1e-4
                        nll += 50.0 * w * (1e-4 - tau) ** 2 + 10.0 * w
                    else:
                        tau_c = tau
                    nll -= w * math.log(tau_c)
                    inv_t = w / tau_c
                    g_lam += lam * eta * rho * inv_t
                    g_eta += lam * eta * rho * inv_t
                    grad[2] += lam * eta * inv_t
                elif hg == 0 and ag == 1:
                    tau = 1.0 + lam * rho
                    if tau <= 1e-4:
                        infeasible = True
                        tau_c = 1e-4
                        nll += 50.0 * w * (1e-4 - tau) ** 2 + 10.0 * w
                    else:
                        tau_c = tau
                    nll -= w * math.log(tau_c)
                    inv_t = w / tau_c
                    g_lam -= lam * rho * inv_t
                    grad[2] -= lam * inv_t
                elif hg == 1 and ag == 0:
                    tau = 1.0 + eta * rho
                    if tau <= 1e-4:
                        infeasible = True
                        tau_c = 1e-4
                        nll += 50.0 * w * (1e-4 - tau) ** 2 + 10.0 * w
                    else:
                        tau_c = tau
                    nll -= w * math.log(tau_c)
                    inv_t = w / tau_c
                    g_eta -= eta * rho * inv_t
                    grad[2] -= eta * inv_t
                elif hg == 1 and ag == 1:
                    tau = 1.0 - rho
                    if tau <= 1e-4:
                        infeasible = True
                        tau_c = 1e-4
                        nll += 50.0 * w * (1e-4 - tau) ** 2 + 10.0 * w
                    else:
                        tau_c = tau
                    nll -= w * math.log(tau_c)
                    grad[2] += w / tau_c

                grad[0] += g_lam + g_eta
                grad[1] += g_lam
                grad[o_a + hi] += g_lam
                grad[o_b + ai] -= g_lam
                grad[o_a + ai] += g_eta
                grad[o_b + hi] -= g_eta
                if use_vs:
                    grad[o_da + hi] += g_lam
                    grad[o_db + ai] += g_lam
                    grad[o_da + ai] -= g_eta
                    grad[o_db + hi] -= g_eta

            # Ridge regularization (enforces smooth identifiability without hard constraint singularity)
            nll += 0.5 * l2_gamma * (gamma - gamma0) ** 2
            grad[1] += l2_gamma * (gamma - gamma0)
            nll += 0.5 * l2_rho * (rho - rho0) ** 2
            grad[2] += l2_rho * (rho - rho0)

            for i in range(k):
                ai_v = params[o_a + i]
                bi_v = params[o_b + i]
                nll += 0.5 * l2_s * (ai_v * ai_v + bi_v * bi_v)
                grad[o_a + i] += l2_s * ai_v
                grad[o_b + i] += l2_s * bi_v
                if use_vs:
                    dai_v = params[o_da + i]
                    dbi_v = params[o_db + i]
                    nll += 0.5 * l2_d * (dai_v * dai_v + dbi_v * dbi_v)
                    grad[o_da + i] += l2_d * dai_v
                    grad[o_db + i] += l2_d * dbi_v

            if infeasible:
                nll += 1e3
            return nll, grad

        sol = None
        if HAS_SCIPY and _scipy_minimize is not None and HAS_NUMPY and np is not None:
            try:
                hi_arr = np.asarray(h_ids, dtype=np.intp)
                ai_arr = np.asarray(a_ids, dtype=np.intp)
                hg_arr = np.asarray(hgs, dtype=np.float64)
                ag_arr = np.asarray(ags, dtype=np.float64)
                yh_arr = np.asarray(y_hs, dtype=np.float64)
                ya_arr = np.asarray(y_as, dtype=np.float64)
                w_arr = np.asarray(weights, dtype=np.float64)
                m00 = (hg_arr == 0) & (ag_arr == 0)
                m01 = (hg_arr == 0) & (ag_arr == 1)
                m10 = (hg_arr == 1) & (ag_arr == 0)
                m11 = (hg_arr == 1) & (ag_arr == 1)
                has_m00 = bool(np.any(m00))
                has_m01 = bool(np.any(m01))
                has_m10 = bool(np.any(m10))
                has_m11 = bool(np.any(m11))
                w_m00 = w_arr[m00] if has_m00 else None
                w_m01 = w_arr[m01] if has_m01 else None
                w_m10 = w_arr[m10] if has_m10 else None
                w_m11 = w_arr[m11] if has_m11 else None

                def scipy_vec_fn(arr):
                    mu_v = float(arr[0])
                    gamma_v = float(arr[1])
                    rho_v = float(arr[2])
                    a_v = arr[3 : 3 + k]
                    b_v = arr[3 + k : 3 + 2 * k]
                    if use_vs:
                        da_v = arr[3 + 2 * k : 3 + 3 * k]
                        db_v = arr[3 + 3 * k : 3 + 4 * k]
                        eta_h = mu_v + gamma_v + (a_v[hi_arr] + da_v[hi_arr]) - (b_v[ai_arr] - db_v[ai_arr])
                        eta_a = mu_v + (a_v[ai_arr] - da_v[ai_arr]) - (b_v[hi_arr] + db_v[hi_arr])
                    else:
                        eta_h = mu_v + gamma_v + a_v[hi_arr] - b_v[ai_arr]
                        eta_a = mu_v + a_v[ai_arr] - b_v[hi_arr]
                    eta_h = np.clip(eta_h, -3.5, 2.5)
                    eta_a = np.clip(eta_a, -3.5, 2.5)
                    lam_v = np.exp(eta_h)
                    eta_v = np.exp(eta_a)

                    nll_v = float(np.sum(w_arr * ((lam_v - yh_arr * eta_h) + (eta_v - ya_arr * eta_a))))
                    gl = w_arr * (lam_v - yh_arr)
                    ge = w_arr * (eta_v - ya_arr)
                    grho = 0.0
                    infeas = False

                    if has_m00:
                        lm = lam_v[m00]
                        em = eta_v[m00]
                        tau = 1.0 - lm * em * rho_v
                        bad = tau <= 1e-4
                        if np.any(bad):
                            infeas = True
                            nll_v += float(np.sum(50.0 * w_m00[bad] * (1e-4 - tau[bad]) ** 2 + 10.0 * w_m00[bad]))
                        tau_c = np.maximum(tau, 1e-4)
                        nll_v -= float(np.sum(w_m00 * np.log(tau_c)))
                        inv_t = w_m00 / tau_c
                        gl[m00] += lm * em * rho_v * inv_t
                        ge[m00] += lm * em * rho_v * inv_t
                        grho += float(np.sum(lm * em * inv_t))

                    if has_m01:
                        lm = lam_v[m01]
                        tau = 1.0 + lm * rho_v
                        bad = tau <= 1e-4
                        if np.any(bad):
                            infeas = True
                            nll_v += float(np.sum(50.0 * w_m01[bad] * (1e-4 - tau[bad]) ** 2 + 10.0 * w_m01[bad]))
                        tau_c = np.maximum(tau, 1e-4)
                        nll_v -= float(np.sum(w_m01 * np.log(tau_c)))
                        inv_t = w_m01 / tau_c
                        gl[m01] -= lm * rho_v * inv_t
                        grho -= float(np.sum(lm * inv_t))

                    if has_m10:
                        em = eta_v[m10]
                        tau = 1.0 + em * rho_v
                        bad = tau <= 1e-4
                        if np.any(bad):
                            infeas = True
                            nll_v += float(np.sum(50.0 * w_m10[bad] * (1e-4 - tau[bad]) ** 2 + 10.0 * w_m10[bad]))
                        tau_c = np.maximum(tau, 1e-4)
                        nll_v -= float(np.sum(w_m10 * np.log(tau_c)))
                        inv_t = w_m10 / tau_c
                        ge[m10] -= em * rho_v * inv_t
                        grho -= float(np.sum(em * inv_t))

                    if has_m11:
                        tau = 1.0 - rho_v
                        if tau <= 1e-4:
                            infeas = True
                            nll_v += float(np.sum(50.0 * w_m11 * (1e-4 - tau) ** 2 + 10.0 * w_m11))
                            tau_c = 1e-4
                        else:
                            tau_c = tau
                        nll_v -= float(np.sum(w_m11 * math.log(tau_c)))
                        grho += float(np.sum(w_m11 / tau_c))

                    grad_v = np.empty(n_params, dtype=np.float64)
                    grad_v[0] = float(np.sum(gl + ge))
                    grad_v[1] = float(np.sum(gl)) + l2_gamma * (gamma_v - gamma0)
                    grad_v[2] = grho + l2_rho * (rho_v - rho0)
                    grad_v[3 : 3 + k] = (
                        np.bincount(hi_arr, weights=gl, minlength=k)
                        + np.bincount(ai_arr, weights=ge, minlength=k)
                        + l2_s * a_v
                    )
                    grad_v[3 + k : 3 + 2 * k] = (
                        -np.bincount(ai_arr, weights=gl, minlength=k)
                        - np.bincount(hi_arr, weights=ge, minlength=k)
                        + l2_s * b_v
                    )
                    nll_v += (
                        0.5 * l2_gamma * (gamma_v - gamma0) ** 2
                        + 0.5 * l2_rho * (rho_v - rho0) ** 2
                        + 0.5 * l2_s * float(np.sum(a_v * a_v + b_v * b_v))
                    )
                    if use_vs:
                        grad_v[3 + 2 * k : 3 + 3 * k] = (
                            np.bincount(hi_arr, weights=gl, minlength=k)
                            - np.bincount(ai_arr, weights=ge, minlength=k)
                            + l2_d * da_v
                        )
                        grad_v[3 + 3 * k : 3 + 4 * k] = (
                            np.bincount(ai_arr, weights=gl, minlength=k)
                            - np.bincount(hi_arr, weights=ge, minlength=k)
                            + l2_d * db_v
                        )
                        nll_v += 0.5 * l2_d * float(np.sum(da_v * da_v + db_v * db_v))

                    if infeas:
                        nll_v += 1e3
                    return nll_v, grad_v

                res = _scipy_minimize(
                    scipy_vec_fn,
                    np.asarray(x0, dtype=np.float64),
                    method="L-BFGS-B",
                    jac=True,
                    bounds=bounds,
                    options={"maxiter": 100, "ftol": 1e-7},
                )
                sol = res.x.tolist()
                self.solver_used = "scipy_numpy_lbfgsb"
            except Exception:
                sol = None

        if sol is None:
            sol = _lbfgs_minimize(obj_and_grad, x0, bounds=bounds, max_iter=120, tol=1e-5)
            self.solver_used = "python_lbfgs"

        mu = sol[0]
        gamma = sol[1]
        rho = sol[2]
        alpha = sol[3 : 3 + k]
        beta = sol[3 + k : 3 + 2 * k]
        if use_vs:
            d_alpha = sol[3 + 2 * k : 3 + 3 * k]
            d_beta = sol[3 + 3 * k : 3 + 4 * k]
        else:
            d_alpha = [0.0] * k
            d_beta = [0.0] * k

        # Exact sum-to-zero re-centering (leaves every lambda_home and lambda_away invariant!)
        mean_a = sum(alpha) / k
        mean_b = sum(beta) / k
        alpha = [a - mean_a for a in alpha]
        beta = [b - mean_b for b in beta]
        mu = mu + mean_a - mean_b

        self.teams = team_set
        self.team_idx = t_idx
        self.mu = mu
        self.gamma = gamma
        self.rho = rho
        self.alpha = alpha
        self.beta = beta
        self.d_alpha = d_alpha
        self.d_beta = d_beta
        self.n_matches = len(rows)
        self.fitted = True

        # Optional Karlis-Ntzoufras (2003) diagonal inflation p_d in [0, 0.12]
        # Estimated strictly by MLE on training matches; defaults cleanly to 0.0
        # whenever the data shows NO excess draws beyond Dixon-Coles.
        self.diagonal_inflation = 0.0
        if self.use_diagonal_inflation and len(rows) >= 60:
            draw_terms: List[Tuple[float, float, float]] = []
            non_draw_w = 0.0
            for m in range(len(h_ids)):
                hi_m, ai_m = h_ids[m], a_ids[m]
                hg_m, ag_m = hgs[m], ags[m]
                w_m = weights[m]
                if hg_m != ag_m:
                    non_draw_w += w_m
                    continue
                ah_m = alpha[hi_m] + d_alpha[hi_m]
                aa_m = alpha[ai_m] - d_alpha[ai_m]
                bh_m = beta[hi_m] + d_beta[hi_m]
                ba_m = beta[ai_m] - d_beta[ai_m]
                lam_m = math.exp(max(-2.5, min(2.0, mu + gamma + ah_m - ba_m)))
                eta_m = math.exp(max(-2.5, min(2.0, mu + aa_m - bh_m)))
                rho_lo = max(-0.30, -0.95 / max(lam_m, eta_m, 1.0))
                rho_hi = min(0.30, 0.95 / max(lam_m * eta_m, 1.0))
                rs = max(rho_lo, min(rho_hi, rho))
                # Compute P_DC(draw) using compact diagonal up to 6-6
                p_diag = 0.0
                for g_k in range(7):
                    p_diag += poisson_pmf(g_k, lam_m) * poisson_pmf(g_k, eta_m) * max(0.0, _dc_tau(lam_m, eta_m, g_k, g_k, rs))
                p_diag = max(1e-6, min(0.95, p_diag))
                draw_terms.append((w_m, p_diag, 1.0))

            if draw_terms:
                def di_nll(pd_val: float) -> float:
                    # Exact binary draw-vs-non-draw log-likelihood under diagonal inflation:
                    # P_new(draw) = (1 - pd) * p_diag + pd; P_new(non-draw) = (1 - pd) * (1 - p_diag)
                    total_l = -non_draw_w * math.log(max(1e-9, 1.0 - pd_val))
                    for w_m, p_diag, _ in draw_terms:
                        p_d_new = (1.0 - pd_val) * p_diag + pd_val
                        total_l -= w_m * math.log(max(1e-9, p_d_new))
                    # Gentle prior toward 0.0 so noise never inflates draws artificially
                    return total_l + 60.0 * (pd_val * pd_val)

                lo, hi = 0.0, 0.12
                phi = (math.sqrt(5.0) - 1.0) / 2.0
                c = hi - phi * (hi - lo)
                d = lo + phi * (hi - lo)
                fc, fd = di_nll(c), di_nll(d)
                for _ in range(22):
                    if fc < fd:
                        hi, d, fd = d, c, fc
                        c = hi - phi * (hi - lo)
                        fc = di_nll(c)
                    else:
                        lo, c, fc = c, d, fd
                        d = lo + phi * (hi - lo)
                        fd = di_nll(d)
                best_pd = 0.5 * (lo + hi)
                # Keep 0.0 if improvement is negligible (< 0.25 log-lik points)
                if di_nll(0.0) - di_nll(best_pd) > 0.25:
                    self.diagonal_inflation = round(best_pd, 5)
        return self

    def team_strength_table(self) -> List[dict]:
        """Return interpretable attack/defence ratings for each team."""
        if not self.fitted:
            return []
        rows = []
        for i, t in enumerate(self.teams):
            ah = self.alpha[i] + self.d_alpha[i]
            aa = self.alpha[i] - self.d_alpha[i]
            bh = self.beta[i] + self.d_beta[i]
            ba = self.beta[i] - self.d_beta[i]
            rows.append({
                "Team_key": t,
                "Attack": round(self.alpha[i], 3),
                "Defence": round(self.beta[i], 3),
                "Home Attack": round(ah, 3),
                "Away Attack": round(aa, 3),
                "Home Defence": round(bh, 3),
                "Away Defence": round(ba, 3),
                "Attack Multiplier": round(math.exp(self.alpha[i]), 2),
                "Concede Multiplier": round(math.exp(-self.beta[i]), 2),
            })
        rows.sort(key=lambda r: r["Attack"] + r["Defence"], reverse=True)
        return rows

    def predict(self, home_team: str, away_team: str) -> dict:
        hk = norm_name(home_team)
        ak = norm_name(away_team)
        hi = self.team_idx.get(hk)
        ai = self.team_idx.get(ak)

        # Unseen / newly promoted team receives a configurable negative prior
        # instead of 0.0 (mid-table average), reducing systematic over-rating.
        pp = float(self.promoted_prior)
        ah = (self.alpha[hi] + self.d_alpha[hi]) if hi is not None else pp
        aa = (self.alpha[ai] - self.d_alpha[ai]) if ai is not None else pp
        bh = (self.beta[hi] + self.d_beta[hi]) if hi is not None else pp
        ba = (self.beta[ai] - self.d_beta[ai]) if ai is not None else pp

        lam_h = math.exp(max(-2.5, min(2.0, self.mu + self.gamma + ah - ba)))
        lam_a = math.exp(max(-2.5, min(2.0, self.mu + aa - bh)))
        out = scoreline_matrix_to_outputs(
            lam_h,
            lam_a,
            self.rho,
            max_goals=self.max_goals,
            diagonal_inflation=self.diagonal_inflation,
        )
        out["model_name"] = "Dixon-Coles MLE (venue splits)" if self.use_venue_splits else "Dixon-Coles MLE (shared)"
        out["home_advantage_log_goals"] = round(self.gamma, 4)
        out["home_goal_ratio"] = round(math.exp(self.gamma), 3)
        out["home_team_known"] = hi is not None
        out["away_team_known"] = ai is not None
        return out


def multiplicative_dixon_coles_fallback(
    h_row: Optional[dict],
    a_row: Optional[dict],
    league_home_avg: float = 1.35,
    league_away_avg: float = 1.15,
    rho: float = -0.05,
    max_goals: int = 10,
) -> dict:
    """Proper multiplicative Poisson/DC formula (fixes R8's sqrt distortion).

        lambda_home = (Home_GF/G * Away_GA/G) / league_home_avg
        lambda_away = (Away_GF/G * Home_GA/G) / league_away_avg
    """
    mu_h = max(0.5, min(3.0, float(league_home_avg)))
    mu_a = max(0.5, min(3.0, float(league_away_avg)))
    if not h_row or not a_row:
        return scoreline_matrix_to_outputs(mu_h, mu_a, rho, max_goals=max_goals)

    def val(row: dict, key: str, default: float) -> float:
        try:
            v = float(row.get(key, default))
            return max(0.05, v) if math.isfinite(v) else default
        except (TypeError, ValueError):
            return default

    h_gf = val(h_row, "Home GF/G", mu_h)
    a_ga = val(a_row, "Away GA/G", mu_h)
    a_gf = val(a_row, "Away GF/G", mu_a)
    h_ga = val(h_row, "Home GA/G", mu_a)
    # Note: home team scores against away team's away defense (benchmark = mu_h).
    lam_h = (h_gf * a_ga) / mu_h
    lam_a = (a_gf * h_ga) / mu_a
    out = scoreline_matrix_to_outputs(lam_h, lam_a, rho, max_goals=max_goals)
    out["model_name"] = "Multiplicative Dixon-Coles (shrunk splits)"
    return out


def predict_ensemble_1x2(
    dc_result: dict,
    elo_probs: Tuple[float, float, float],
    league_prior_probs: Tuple[float, float, float],
    dc_weight: float = DEFAULT_MODEL_CONFIG["ensemble_dc_weight"],
    elo_weight: float = DEFAULT_MODEL_CONFIG["ensemble_elo_weight"],
    prior_weight: float = DEFAULT_MODEL_CONFIG["ensemble_prior_weight"],
    mode: str = DEFAULT_MODEL_CONFIG["ensemble_mode"],
) -> dict:
    """Clean, non-redundant ensemble combining DC-MLE, Davidson Elo, and league prior.

    No feature is counted twice:
      - DC-MLE captures attack/defence, home advantage, venue splits, and low-score correlation.
      - Davidson Elo captures long-horizon, opponent-adjusted match outcomes across seasons.
      - League prior provides gentle Dirichlet regularization on the 1X2 base rate.
    All math runs in full floating-point precision on the simplex (no integer rounding).
    """
    dc_probs = normalize_probs(dc_result["probs"])
    elo_p = normalize_probs(elo_probs)
    prior_p = normalize_probs(league_prior_probs)

    weights = [max(0.0, float(dc_weight)), max(0.0, float(elo_weight)), max(0.0, float(prior_weight))]
    tw = sum(weights) or 1.0
    norm_w = [w / tw for w in weights]

    raw_probs = pool_probabilities([dc_probs, elo_p, prior_p], norm_w, mode=mode)
    breakdown = [
        {
            "Component": dc_result.get("model_name", "Dixon-Coles MLE"),
            "Weight": f"{norm_w[0] * 100:.1f}%",
            "1": f"{dc_probs[0] * 100:.1f}%",
            "X": f"{dc_probs[1] * 100:.1f}%",
            "2": f"{dc_probs[2] * 100:.1f}%",
        },
        {
            "Component": "Cross-season Davidson Elo",
            "Weight": f"{norm_w[1] * 100:.1f}%",
            "1": f"{elo_p[0] * 100:.1f}%",
            "X": f"{elo_p[1] * 100:.1f}%",
            "2": f"{elo_p[2] * 100:.1f}%",
        },
        {
            "Component": "League outcome prior (past only)",
            "Weight": f"{norm_w[2] * 100:.1f}%",
            "1": f"{prior_p[0] * 100:.1f}%",
            "X": f"{prior_p[1] * 100:.1f}%",
            "2": f"{prior_p[2] * 100:.1f}%",
        },
    ]
    return {
        "raw_probs": raw_probs,
        "dc_result": dc_result,
        "elo_probs": elo_p,
        "league_prior_probs": prior_p,
        "breakdown": breakdown,
        "weights": {"dc": norm_w[0], "elo": norm_w[1], "prior": norm_w[2]},
        "mode": mode,
    }


def _solve_linear_system(A: List[List[float]], b: List[float]) -> Optional[List[float]]:
    """Small dense Gaussian elimination with partial pivoting (pure Python)."""
    n = len(b)
    aug = [list(A[i]) + [b[i]] for i in range(n)]
    for col in range(n):
        piv = max(range(col, n), key=lambda r: abs(aug[r][col]))
        if abs(aug[piv][col]) < 1e-12:
            return None
        aug[col], aug[piv] = aug[piv], aug[col]
        pv = aug[col][col]
        for j in range(col, n + 1):
            aug[col][j] /= pv
        for r in range(n):
            if r == col:
                continue
            fac = aug[r][col]
            for j in range(col, n + 1):
                aug[r][j] -= fac * aug[col][j]
    return [aug[i][n] for i in range(n)]


class DrawPropensityModel:
    """Strictly unbiased, data-driven draw-probability refinement layer.

    Uses ONLY zero-centered signals derived from strictly prior matches:
      x[0] = 1.0                               (intercept, prior = 0.0)
      x[1] = logit(base_draw_prob)             (slope, prior = 1.0 -> identity!)
      x[2] = home_res + away_res               (shrunk actual - expected draw residuals)
      x[3] = (lam_h + lam_a) - lg_total_xg     (centered match tempo)
      x[4] = |lam_h - lam_a| - lg_abs_diff_xg  (centered strength gap)
      x[5] = home_ht00_dev + away_ht00_dev     (shrunk 0-0 half-time tempo deviation)

    When historical data exhibits no extra signal beyond the base model,
    L2 regularization pulls weights directly to [0, 1, 0, 0, 0, 0] — exact
    identity with ZERO artificial draw boost or bias.

    When applied to 1X2 probabilities, P(Home) and P(Away) are rescaled
    proportionally so P(Home) / P(Away) is strictly preserved and sum == 1.0.
    """

    def __init__(
        self,
        residual_shrink: float = DEFAULT_MODEL_CONFIG["draw_residual_shrink"],
        ht_shrink: float = DEFAULT_MODEL_CONFIG["draw_ht_shrink"],
        min_samples: int = DEFAULT_MODEL_CONFIG["draw_model_min_samples"],
        ridge_intercept: float = 0.05,
        ridge_slope: float = 0.08,
        ridge_features: float = 0.25,
    ):
        self.residual_shrink = max(5.0, float(residual_shrink))
        self.ht_shrink = max(5.0, float(ht_shrink))
        self.min_samples = max(40, int(min_samples))
        self.ridge_intercept = float(ridge_intercept)
        self.ridge_slope = float(ridge_slope)
        self.ridge_features = float(ridge_features)

        # Online per-team zero-mean trackers
        self.res_sum: Dict[str, float] = {}
        self.res_n: Dict[str, float] = {}
        self.ht00_sum: Dict[str, float] = {}
        self.ht_n: Dict[str, float] = {}
        self.lg_ht00_sum: float = 0.0
        self.lg_ht_n: float = 0.0
        self.lg_tot_xg_sum: float = 0.0
        self.lg_diff_xg_sum: float = 0.0
        self.lg_xg_n: float = 0.0

        # Chronological training snapshots (features, actual_is_draw)
        self.history: List[Tuple[List[float], int]] = []
        self._since_fit: int = 0
        self.weights: List[float] = [0.0, 1.0, 0.0, 0.0, 0.0, 0.0]
        self.fitted: bool = False

    def team_draw_residual(self, team: str) -> float:
        k = norm_name(team)
        n = self.res_n.get(k, 0.0)
        if n <= 0.0:
            return 0.0
        return self.res_sum.get(k, 0.0) / (n + self.residual_shrink)

    def team_ht00_deviation(self, team: str) -> float:
        if self.lg_ht_n < 10.0:
            return 0.0
        lg_rate = self.lg_ht00_sum / self.lg_ht_n
        k = norm_name(team)
        n = self.ht_n.get(k, 0.0)
        if n <= 0.0:
            return 0.0
        shrunk = (self.ht00_sum.get(k, 0.0) + self.ht_shrink * lg_rate) / (n + self.ht_shrink)
        return shrunk - lg_rate

    def build_features(
        self,
        home_team: str,
        away_team: str,
        base_draw_prob: float,
        lam_home: float,
        lam_away: float,
    ) -> List[float]:
        lg_tot = (self.lg_tot_xg_sum / self.lg_xg_n) if self.lg_xg_n > 0.0 else 2.50
        lg_diff = (self.lg_diff_xg_sum / self.lg_xg_n) if self.lg_xg_n > 0.0 else 0.45
        p_d = max(1e-4, min(1.0 - 1e-4, float(base_draw_prob)))
        f_res = self.team_draw_residual(home_team) + self.team_draw_residual(away_team)
        f_tot = max(-2.0, min(2.0, (float(lam_home) + float(lam_away)) - lg_tot))
        f_diff = max(-2.0, min(2.0, abs(float(lam_home) - float(lam_away)) - lg_diff))
        f_ht00 = self.team_ht00_deviation(home_team) + self.team_ht00_deviation(away_team)
        return [1.0, logit(p_d), f_res, f_tot, f_diff, f_ht00]

    def predict_draw_prob(
        self,
        home_team: str,
        away_team: str,
        base_draw_prob: float,
        lam_home: float,
        lam_away: float,
    ) -> float:
        p_base = max(1e-4, min(1.0 - 1e-4, float(base_draw_prob)))
        if not self.fitted:
            return p_base
        feats = self.build_features(home_team, away_team, p_base, lam_home, lam_away)
        z = sum(w * x for w, x in zip(self.weights, feats))
        return max(0.02, min(0.60, sigmoid(z)))

    def apply_to_1x2(
        self,
        base_probs: Sequence[float],
        home_team: str,
        away_team: str,
        lam_home: float,
        lam_away: float,
    ) -> Tuple[float, float, float]:
        """Update P(Draw) while strictly preserving P(Home) / P(Away) odds ratio."""
        p = normalize_probs(base_probs, eps=1e-6)
        if not self.fitted:
            return p
        new_dx = self.predict_draw_prob(home_team, away_team, p[1], lam_home, lam_away)
        non_draw_old = p[0] + p[2]
        if non_draw_old <= 1e-9:
            return normalize_probs((0.5 * (1.0 - new_dx), new_dx, 0.5 * (1.0 - new_dx)))
        scale = (1.0 - new_dx) / non_draw_old
        return normalize_probs((p[0] * scale, new_dx, p[2] * scale))

    def record_and_update(
        self,
        home_team: str,
        away_team: str,
        hg: int,
        ag: int,
        base_draw_prob: float,
        lam_home: float,
        lam_away: float,
        ht_str: Optional[str] = None,
    ) -> None:
        is_draw = 1 if hg == ag else 0
        # Build snapshot from strictly PRE-MATCH team trackers
        feats = self.build_features(home_team, away_team, base_draw_prob, lam_home, lam_away)
        self.history.append((feats, is_draw))
        self._since_fit += 1

        # Update team excess draw residuals (actual - expected)
        p_d = max(1e-4, min(1.0 - 1e-4, float(base_draw_prob)))
        resid = float(is_draw) - p_d
        for tm in (home_team, away_team):
            k = norm_name(tm)
            self.res_sum[k] = self.res_sum.get(k, 0.0) + resid
            self.res_n[k] = self.res_n.get(k, 0.0) + 1.0

        # Update league tempo expectations
        self.lg_tot_xg_sum += float(lam_home) + float(lam_away)
        self.lg_diff_xg_sum += abs(float(lam_home) - float(lam_away))
        self.lg_xg_n += 1.0

        # Update 0-0 half-time tempo rates when HT score exists
        if ht_str and "-" in str(ht_str):
            try:
                hh, ha = map(int, str(ht_str).strip().split("-", 1))
                is_00 = 1.0 if (hh == 0 and ha == 0) else 0.0
                self.lg_ht00_sum += is_00
                self.lg_ht_n += 1.0
                for tm in (home_team, away_team):
                    k = norm_name(tm)
                    self.ht00_sum[k] = self.ht00_sum.get(k, 0.0) + is_00
                    self.ht_n[k] = self.ht_n.get(k, 0.0) + 1.0
            except (TypeError, ValueError):
                pass

    def maybe_fit(self, refit_every: int = 30, force: bool = False) -> None:
        if len(self.history) < self.min_samples:
            return
        if not force and self._since_fit < refit_every:
            return
        self._since_fit = 0
        # Cap window to recent 1500 matches for modern-era draw calibration
        data = self.history[-1500:]
        n = float(len(data))
        d = 6
        prior = [0.0, 1.0, 0.0, 0.0, 0.0, 0.0]
        ridges = [self.ridge_intercept, self.ridge_slope] + [self.ridge_features] * (d - 2)
        w = list(self.weights)

        for _ in range(25):
            g = [0.0] * d
            H = [[0.0] * d for _ in range(d)]
            for x, y in data:
                q = sigmoid(sum(w[j] * x[j] for j in range(d)))
                err = q - float(y)
                wt = max(1e-6, q * (1.0 - q))
                for j in range(d):
                    g[j] += err * x[j]
                    xj_wt = wt * x[j]
                    for c in range(j, d):
                        val = xj_wt * x[c]
                        H[j][c] += val
                        if c != j:
                            H[c][j] += val
            for j in range(d):
                g[j] = g[j] / n + 2.0 * ridges[j] * (w[j] - prior[j])
                for c in range(d):
                    H[j][c] /= n
                H[j][j] += 2.0 * ridges[j]
            step = _solve_linear_system(H, g)
            if step is None:
                break
            max_move = 0.0
            for j in range(d):
                s_c = max(-0.25, min(0.25, step[j]))
                w[j] -= s_c
                max_move = max(max_move, abs(s_c))
            # Safe bounds preventing extreme extrapolation
            w[0] = max(-0.8, min(0.8, w[0]))
            w[1] = max(0.3, min(2.0, w[1]))
            for j in range(2, d):
                w[j] = max(-2.5, min(2.5, w[j]))
            if max_move < 1e-5:
                break
        self.weights = w
        self.fitted = True

    def diagnostics(self, home_team: str, away_team: str) -> dict:
        return {
            "fitted": self.fitted,
            "n_samples": len(self.history),
            "home_draw_residual_pp": round(self.team_draw_residual(home_team) * 100.0, 2),
            "away_draw_residual_pp": round(self.team_draw_residual(away_team) * 100.0, 2),
            "home_ht00_dev_pp": round(self.team_ht00_deviation(home_team) * 100.0, 2),
            "away_ht00_dev_pp": round(self.team_ht00_deviation(away_team) * 100.0, 2),
            "weights": {
                "intercept": round(self.weights[0], 4),
                "logit_base_draw_slope": round(self.weights[1], 4),
                "draw_residual_coef": round(self.weights[2], 4),
                "tempo_xg_coef": round(self.weights[3], 4),
                "mismatch_xg_coef": round(self.weights[4], 4),
                "ht00_coef": round(self.weights[5], 4),
            },
        }



import math
from typing import Iterable, List, Optional, Sequence, Tuple



def _clean_examples(
    examples: Iterable[Tuple[Sequence[float], int]],
    sample_weights: Optional[Sequence[float]] = None,
) -> List[Tuple[Tuple[float, float, float], int, float]]:
    clean = []
    for idx, item in enumerate(examples or []):
        try:
            probs, actual = item
            a = int(actual)
            if a not in (0, 1, 2):
                continue
            w = 1.0
            if sample_weights is not None and idx < len(sample_weights):
                w = max(0.0, float(sample_weights[idx]))
                if not math.isfinite(w) or w <= 0.0:
                    continue
            p = normalize_probs(probs, eps=1e-6)
            clean.append((p, a, w))
        except Exception:
            continue
    return clean


def fit_temperature_scaler(
    examples: Iterable[Tuple[Sequence[float], int]],
    min_samples: int = 120,
    ridge: float = 0.02,
    sample_weights: Optional[Sequence[float]] = None,
) -> dict:
    """Fit q = softmax(log(p) / T) minimizing weighted regularized multiclass NLL."""
    clean = _clean_examples(examples, sample_weights=sample_weights)
    n = len(clean)
    if n < min_samples:
        return {"method": "temperature", "calibrated": False, "temperature": 1.0, "n": n}

    log_ps = [[math.log(p[i]) for i in range(3)] for p, _, _ in clean]
    ys = [y for _, y, _ in clean]
    ws = [w for _, _, w in clean]
    w_sum = sum(ws) or float(n)

    def loss(inv_t: float) -> float:
        total = 0.0
        for lp, y, w in zip(log_ps, ys, ws):
            q = softmax([inv_t * x for x in lp])
            total -= w * math.log(max(1e-12, q[y]))
        reg = ridge * w_sum * (inv_t - 1.0) ** 2
        return (total + reg) / w_sum

    lo, hi = 0.35, 2.5
    phi = (math.sqrt(5.0) - 1.0) / 2.0
    c = hi - phi * (hi - lo)
    d = lo + phi * (hi - lo)
    fc, fd = loss(c), loss(d)
    for _ in range(35):
        if fc < fd:
            hi, d, fd = d, c, fc
            c = hi - phi * (hi - lo)
            fc = loss(c)
        else:
            lo, c, fc = c, d, fd
            d = lo + phi * (hi - lo)
            fd = loss(d)
    best_inv_t = 0.5 * (lo + hi)
    best_t = 1.0 / max(1e-4, best_inv_t)
    return {"method": "temperature", "calibrated": True, "temperature": round(best_t, 5), "inv_t": best_inv_t, "n": n}


def fit_bias_temperature_scaler(
    examples: Iterable[Tuple[Sequence[float], int]],
    min_samples: int = 120,
    ridge_bias: float = 0.03,
    ridge_inv_t: float = 0.04,
    max_iter: int = 40,
    sample_weights: Optional[Sequence[float]] = None,
) -> dict:
    """Fit q = softmax(inv_t * log(p) + b) with sum(b)=0 via weighted Newton updates.

    Directly minimizes regularized multiclass cross-entropy on the probability
    simplex, fixing both confidence miscalibration (inv_t) AND outcome-level
    Home/Draw/Away bias (b) coherently — unlike one-vs-rest Platt scaling.
    """
    clean = _clean_examples(examples, sample_weights=sample_weights)
    n = len(clean)
    if n < min_samples:
        return {
            "method": "bias_temperature",
            "calibrated": False,
            "inv_t": 1.0,
            "temperature": 1.0,
            "biases": [0.0, 0.0, 0.0],
            "n": n,
        }

    log_ps = [[math.log(p[i]) for i in range(3)] for p, _, _ in clean]
    ys = [y for _, y, _ in clean]
    ws = [w for _, _, w in clean]
    w_sum = sum(ws) or float(n)

    b0 = b1 = 0.0
    inv_t = 1.0

    for _ in range(max_iter):
        g = [0.0, 0.0, 0.0]
        H = [[0.0, 0.0, 0.0] for _ in range(3)]
        for lp, y, w in zip(log_ps, ys, ws):
            b2 = -(b0 + b1)
            q = softmax([inv_t * lp[0] + b0, inv_t * lp[1] + b1, inv_t * lp[2] + b2])
            e0 = w * (q[0] - (1.0 if y == 0 else 0.0))
            e1 = w * (q[1] - (1.0 if y == 1 else 0.0))
            e2 = w * (q[2] - (1.0 if y == 2 else 0.0))

            g[0] += e0 - e2
            g[1] += e1 - e2
            g[2] += e0 * lp[0] + e1 * lp[1] + e2 * lp[2]

            j_vecs = (
                (1.0, 0.0, -1.0),
                (0.0, 1.0, -1.0),
                (lp[0], lp[1], lp[2]),
            )
            j_means = [sum(q[k] * jv[k] for k in range(3)) for jv in j_vecs]
            for r in range(3):
                for c in range(r, 3):
                    val = w * sum(
                        q[k] * (j_vecs[r][k] - j_means[r]) * (j_vecs[c][k] - j_means[c])
                        for k in range(3)
                    )
                    H[r][c] += val
                    if r != c:
                        H[c][r] += val

        b2 = -(b0 + b1)
        g[0] = g[0] / w_sum + 2.0 * ridge_bias * (b0 - b2)
        g[1] = g[1] / w_sum + 2.0 * ridge_bias * (b1 - b2)
        g[2] = g[2] / w_sum + 2.0 * ridge_inv_t * (inv_t - 1.0)

        for r in range(3):
            for c in range(3):
                H[r][c] /= w_sum
        H[0][0] += 4.0 * ridge_bias
        H[1][1] += 4.0 * ridge_bias
        H[0][1] += 2.0 * ridge_bias
        H[1][0] += 2.0 * ridge_bias
        H[2][2] += 2.0 * ridge_inv_t

        # Solve 3x3 linear system H * step = g via Gaussian elimination
        aug = [H[i] + [g[i]] for i in range(3)]
        singular = False
        for col in range(3):
            piv = max(range(col, 3), key=lambda r: abs(aug[r][col]))
            if abs(aug[piv][col]) < 1e-12:
                singular = True
                break
            aug[col], aug[piv] = aug[piv], aug[col]
            pv = aug[col][col]
            for j in range(col, 4):
                aug[col][j] /= pv
            for r in range(3):
                if r == col:
                    continue
                fac = aug[r][col]
                for j in range(col, 4):
                    aug[r][j] -= fac * aug[col][j]
        if singular:
            break
        s0, s1, s2 = aug[0][3], aug[1][3], aug[2][3]
        b0 = max(-1.2, min(1.2, b0 - max(-0.25, min(0.25, s0))))
        b1 = max(-1.2, min(1.2, b1 - max(-0.25, min(0.25, s1))))
        inv_t = max(0.35, min(2.5, inv_t - max(-0.25, min(0.25, s2))))
        if abs(s0) + abs(s1) + abs(s2) < 1e-6:
            break

    biases = [b0, b1, -(b0 + b1)]
    return {
        "method": "bias_temperature",
        "calibrated": True,
        "inv_t": round(inv_t, 5),
        "temperature": round(1.0 / max(1e-4, inv_t), 5),
        "biases": [round(x, 5) for x in biases],
        "n": n,
    }


def fit_calibrator(
    examples: Iterable[Tuple[Sequence[float], int]],
    method: str = "bias_temperature",
    min_samples: int = 120,
    sample_weights: Optional[Sequence[float]] = None,
) -> dict:
    method = str(method or "none").lower().strip()
    if method == "none":
        return {"method": "none", "calibrated": False, "n": len(_clean_examples(examples, sample_weights=sample_weights))}
    if method == "temperature":
        return fit_temperature_scaler(examples, min_samples=min_samples, sample_weights=sample_weights)
    if method == "bias_temperature":
        return fit_bias_temperature_scaler(examples, min_samples=min_samples, sample_weights=sample_weights)
    if method == "ovr_platt":
        return fit_r8_ovr_platt(examples, min_samples=min_samples)
    raise ValueError(f"Unknown calibration method: {method!r}")


def apply_calibrator(probs: Sequence[float], cal: Optional[dict]) -> Tuple[float, float, float]:
    p = normalize_probs(probs, eps=1e-6)
    if not isinstance(cal, dict) or not cal.get("calibrated"):
        return p
    method = cal.get("method", "none")
    if method == "temperature":
        inv_t = float(cal.get("inv_t", 1.0 / max(1e-4, float(cal.get("temperature", 1.0)))))
        return normalize_probs(softmax([inv_t * math.log(p[i]) for i in range(3)]))
    if method == "bias_temperature":
        inv_t = float(cal.get("inv_t", 1.0))
        biases = cal.get("biases", [0.0, 0.0, 0.0])
        return normalize_probs(softmax([inv_t * math.log(p[i]) + float(biases[i]) for i in range(3)]))
    if method == "ovr_platt":
        return apply_r8_ovr_platt(p, cal)
    return p



import math
from typing import Iterable, List, Optional, Sequence, Tuple



def classify_prediction_confidence(probabilities_pct: Sequence[float]) -> dict:
    labels = ("HOME WIN (1)", "DRAW (X)", "AWAY WIN (2)")
    ordered = sorted(enumerate(probabilities_pct), key=lambda item: item[1], reverse=True)
    winner_idx, top = ordered[0]
    second = ordered[1][1]
    gap = top - second
    if gap < 5.0 or top < 40.0:
        level = "Highly competitive — no clear prediction"
        color = "warning"
    elif gap < 8.0 or top < 48.0:
        level = "Competitive — slight edge only"
        color = "warning"
    elif top >= 60.0:
        level = "Strong favourite"
        color = "success"
    elif top >= 50.0:
        level = "Moderate favourite"
        color = "info"
    else:
        level = "Slight favourite"
        color = "secondary"
    return {"label": labels[winner_idx], "probability": top, "gap": gap, "level": level, "color": color}


def apply_match_intelligence(
    probs_01: Sequence[float],
    context: dict,
    league_prior_probs: Optional[Sequence[float]] = None,
) -> dict:
    """Apply transparent, capped pre-match adjustments in full float precision.

    Key fix vs R8:
      - Operates on float probabilities (not integer-rounded percentages).
      - Managerial-change uncertainty shrinks toward the *league base rate*
        instead of uniform [1/3, 1/3, 1/3], avoiding artificial Draw/Away bias
        when a heavy favourite has a new manager.
    """
    eps = 1e-6
    probs = list(normalize_probs(probs_01, eps=eps))
    logits = [math.log(max(eps, x)) for x in probs]

    abs_home = max(0, min(5, int(context.get("home_key_absences", 0))))
    abs_away = max(0, min(5, int(context.get("away_key_absences", 0))))
    rest_home = max(0.0, min(14.0, float(context.get("home_rest_days", 5))))
    rest_away = max(0.0, min(14.0, float(context.get("away_rest_days", 5))))
    lineup_edge = max(-3.0, min(3.0, float(context.get("lineup_edge", 0.0))))
    xgf_h = context.get("home_xgf")
    xga_h = context.get("home_xga")
    xgf_a = context.get("away_xgf")
    xga_a = context.get("away_xga")

    shift = (abs_away - abs_home) * 0.075
    shift += (rest_home - rest_away) * 0.025
    shift += lineup_edge * 0.10
    xg_used = all(v is not None for v in (xgf_h, xga_h, xgf_a, xga_a))
    if xg_used:
        net_h = float(xgf_h) - float(xga_h)
        net_a = float(xgf_a) - float(xga_a)
        xg_edge = max(-1.5, min(1.5, net_h - net_a))
        shift += xg_edge * 0.12
        total_xg = float(xgf_h) + float(xgf_a)
        logits[1] += max(-0.12, min(0.12, (2.35 - total_xg) * 0.10))

    shift = max(-0.65, min(0.65, shift))
    logits[0] += shift
    logits[2] -= shift

    max_l = max(logits)
    exps = [math.exp(x - max_l) for x in logits]
    z = sum(exps) or 1.0
    adjusted = [x / z for x in exps]

    manager_change = bool(context.get("home_new_manager")) or bool(context.get("away_new_manager"))
    if manager_change:
        shrink = 0.12
        target_prior = (
            normalize_probs(league_prior_probs, eps=eps)
            if league_prior_probs is not None
            else (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0)
        )
        adjusted = [(1.0 - shrink) * adjusted[i] + shrink * target_prior[i] for i in range(3)]
        adjusted = list(normalize_probs(adjusted, eps=eps))

    display_pct = fair_round_100(*(x * 100.0 for x in adjusted))
    return {
        "probs": tuple(adjusted),
        "probabilities": display_pct,
        "home_away_logit_shift": round(shift, 3),
        "manager_uncertainty_applied": manager_change,
        "xg_context_used": xg_used,
        "context_summary": {
            "home_key_absences": abs_home,
            "away_key_absences": abs_away,
            "home_rest_days": rest_home,
            "away_rest_days": rest_away,
            "lineup_edge": lineup_edge,
        },
    }


def market_probability_comparison(decimal_odds: dict) -> Optional[Tuple[float, float, float]]:
    """Margin-removed 1X2 implied market probabilities (benchmark only)."""
    try:
        inv = [1.0 / max(float(decimal_odds[k]), 1.01) for k in ("ms1", "ms0", "ms2")]
        total = sum(inv)
        if total <= 0:
            return None
        return tuple(round(x / total * 100.0, 1) for x in inv)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def estimate_odds_from_probs(probs_01: Sequence[float], exp_goals: float = 2.55, margin: float = 1.05):
    """Estimate reference decimal odds directly from the v2 calibrated model."""
    p = normalize_probs(probs_01, eps=1e-4)
    est_1 = round(max(1.05, min(20.0, 1.0 / (p[0] * margin))), 2)
    est_x = round(max(2.10, min(10.0, 1.0 / (p[1] * margin))), 2)
    est_2 = round(max(1.05, min(20.0, 1.0 / (p[2] * margin))), 2)
    over_p = max(0.15, min(0.85, 0.50 + (float(exp_goals) - 2.55) * 0.22))
    est_o25 = round(max(1.20, min(5.00, 1.0 / (over_p * margin))), 2)
    est_u25 = round(max(1.20, min(5.00, 1.0 / ((1.0 - over_p) * margin))), 2)
    return est_1, est_x, est_2, est_u25, est_o25


def find_similar_matches(pool: Iterable[dict], target_odds: dict, limit: int = 50) -> List[Tuple[float, dict]]:
    """Return nearest same-league historical matches in margin-removed 1X2 space."""
    if not pool or not isinstance(target_odds, dict) or limit <= 0:
        return []

    def fair_1x2(row: dict) -> Optional[Tuple[float, float, float]]:
        try:
            inv = [1.0 / float(row[k]) for k in ("ms1", "ms0", "ms2")]
            if not all(math.isfinite(v) and v > 0 for v in inv):
                return None
            total = sum(inv)
            if total <= 0:
                return None
            return (inv[0] / total, inv[1] / total, inv[2] / total)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            return None

    target = fair_1x2(target_odds)
    if target is None:
        return []
    scored = []
    for row in pool:
        values = fair_1x2(row)
        if values is None:
            continue
        distance = math.sqrt(sum((x - y) ** 2 for x, y in zip(values, target)) / 3.0)
        scored.append((distance, 1.0 / (distance + 0.01), row))
    scored.sort(key=lambda item: item[0])
    return [(weight, row) for _, weight, row in scored[:int(limit)]]


def summarize_similar_matches(weighted_matches: Sequence[Tuple[float, dict]]) -> dict:
    """Compute goal-market summary statistics (O/U 2.5, 3.5, 4.5, BTTS) separate from 1X2."""
    o25_hits = o35_hits = o45_hits = btts_hits = total_goals = 0
    table_rows = []

    def disp(value):
        try:
            number = float(value)
            return f"{number:.2f}" if math.isfinite(number) and number > 1.0 else "-"
        except (TypeError, ValueError):
            return "-"

    for idx, (_, r) in enumerate(weighted_matches, start=1):
        try:
            hg, ag = map(int, str(r["ft"]).split("-"))
        except (KeyError, TypeError, ValueError):
            continue
        goals = hg + ag
        total_goals += goals
        is_o25, is_o35, is_o45 = goals >= 3, goals >= 4, goals >= 5
        o25_hits += int(is_o25)
        o35_hits += int(is_o35)
        o45_hits += int(is_o45)
        btts_hits += int(hg > 0 and ag > 0)
        table_rows.append({
            "#": idx,
            "Date": r.get("date", "-"),
            "Home": r.get("home", "-"),
            "Away": r.get("away", "-"),
            "1": disp(r.get("ms1")),
            "X": disp(r.get("ms0")),
            "2": disp(r.get("ms2")),
            "Book": r.get("odds_book", "-"),
            "U 2.5": disp(r.get("u25")),
            "O 2.5": disp(r.get("o25")),
            "HT": r.get("ht", "-"),
            "FT": r.get("ft", "-"),
            "2.5 O/U": "OVER" if is_o25 else "UNDER",
            "3.5 O/U": "OVER" if is_o35 else "UNDER",
            "4.5 O/U": "OVER" if is_o45 else "UNDER",
            "Odds Source": r.get("odds_book", "-"),
        })
    valid_n = len(table_rows)
    rate = lambda hits: (hits, round(hits / valid_n * 100)) if valid_n else (0, None)
    return {
        "total": valid_n,
        "o25": rate(o25_hits),
        "o35": rate(o35_hits),
        "o45": rate(o45_hits),
        "btts": rate(btts_hits),
        "goal_stats_available": valid_n > 0,
        "avg_goals": (total_goals / valid_n) if valid_n else None,
        "table_rows": table_rows,
    }



import math
import random
from typing import Dict, Iterable, List, Optional, Sequence, Tuple


OUTCOME_LABELS = ("Home win (1)", "Draw (X)", "Away win (2)")


def compute_brier(records: Sequence[Tuple[Tuple[float, float, float], int]]) -> float:
    if not records:
        return 0.0
    return sum(
        sum((p[i] - (1.0 if i == y else 0.0)) ** 2 for i in range(3))
        for p, y in records
    ) / len(records)


def compute_log_loss(records: Sequence[Tuple[Tuple[float, float, float], int]], eps: float = 1e-12) -> float:
    if not records:
        return 0.0
    return -sum(math.log(max(eps, p[y])) for p, y in records) / len(records)


def paired_bootstrap_diff(
    cand_records: Sequence[Tuple[Tuple[float, float, float], int]],
    base_records: Sequence[Tuple[Tuple[float, float, float], int]],
    metric: str = "log_loss",
    n_boot: int = 500,
    seed: int = 20270101,
) -> dict:
    """Paired bootstrap 95% CI for (candidate_score - baseline_score).

    Negative values indicate candidate is BETTER (lower Log Loss / Brier / RPS).
    """
    n = min(len(cand_records), len(base_records))
    if n < 20:
        return {"mean_diff": 0.0, "ci_low": 0.0, "ci_high": 0.0, "p_better": 0.5, "significant": False, "n": n}

    def per_match(p: Tuple[float, float, float], y: int) -> float:
        if metric == "brier":
            return sum((p[i] - (1.0 if i == y else 0.0)) ** 2 for i in range(3))
        if metric == "rps":
            cp0 = p[0]
            cp1 = p[0] + p[1]
            cy0 = 1.0 if y == 0 else 0.0
            cy1 = 1.0 if y <= 1 else 0.0
            return 0.5 * ((cp0 - cy0) ** 2 + (cp1 - cy1) ** 2)
        return -math.log(max(1e-12, p[y]))

    diffs = [per_match(cand_records[i][0], cand_records[i][1]) - per_match(base_records[i][0], base_records[i][1]) for i in range(n)]
    mean_d = sum(diffs) / n
    rng = random.Random(seed)
    boot_means = []
    for _ in range(max(100, int(n_boot))):
        s = 0.0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        boot_means.append(s / n)
    boot_means.sort()
    lo_idx = max(0, int(0.025 * len(boot_means)))
    hi_idx = min(len(boot_means) - 1, int(0.975 * len(boot_means)))
    ci_lo, ci_hi = boot_means[lo_idx], boot_means[hi_idx]
    p_better = sum(1 for bm in boot_means if bm < 0.0) / len(boot_means)
    return {
        "metric": metric,
        "mean_diff": round(mean_d, 5),
        "ci_low": round(ci_lo, 5),
        "ci_high": round(ci_hi, 5),
        "p_better": round(p_better, 3),
        "significant": (ci_hi < 0.0) or (ci_lo > 0.0),
        "significantly_better": ci_hi < 0.0,
        "n": n,
    }


def _closing_odds_probs(row: dict) -> Optional[Tuple[float, float, float]]:
    """De-vigged closing 1X2 probabilities for READ-ONLY market benchmarking."""
    try:
        vals = [row.get("close_1"), row.get("close_x"), row.get("close_2")]
        if any(v is None for v in vals):
            return None
        inv = [1.0 / float(v) for v in vals]
        if not all(math.isfinite(x) and x > 0.0 for x in inv):
            return None
        s = sum(inv)
        return (inv[0] / s, inv[1] / s, inv[2] / s) if s > 0 else None
    except (TypeError, ValueError, ZeroDivisionError):
        return None


def _fit_weighted_calibrator(
    dated_examples: Sequence[Tuple[object, Tuple[float, float, float], int]],
    as_of_date,
    method: str,
    min_samples: int,
    burn_in: int = 0,
    cal_xi: float = 0.0,
) -> dict:
    """Apply optional burn-in drop + exponential recency weights to prequential calibration."""
    if not dated_examples:
        return {"method": method, "calibrated": False, "n": 0}
    sliced = dated_examples
    if burn_in > 0 and len(dated_examples) >= min_samples + burn_in:
        sliced = dated_examples[burn_in:]
    examples = [(p, y) for _, p, y in sliced]
    weights = None
    if cal_xi > 0.0 and as_of_date is not None:
        weights = [
            math.exp(-cal_xi * max(0.0, float((as_of_date - d).days)))
            for d, _, _ in sliced
        ]
    return fit_calibrator(examples, method=method, min_samples=min_samples, sample_weights=weights)


def compute_draw_brier(records: Sequence[Tuple[Tuple[float, float, float], int]]) -> float:
    if not records:
        return 0.0
    return sum((p[1] - (1.0 if y == 1 else 0.0)) ** 2 for p, y in records) / len(records)


def compute_draw_log_loss(records: Sequence[Tuple[Tuple[float, float, float], int]], eps: float = 1e-12) -> float:
    if not records:
        return 0.0
    total = 0.0
    for p, y in records:
        pd = max(eps, min(1.0 - eps, p[1]))
        total -= math.log(pd) if y == 1 else math.log(1.0 - pd)
    return total / len(records)


def compute_rps(records: Sequence[Tuple[Tuple[float, float, float], int]]) -> float:
    """Ranked Probability Score for ordinal 1X2 (Home > Draw > Away). Lower is better."""
    if not records:
        return 0.0
    total = 0.0
    for p, y in records:
        cp0 = p[0]
        cp1 = p[0] + p[1]
        cy0 = 1.0 if y == 0 else 0.0
        cy1 = 1.0 if y <= 1 else 0.0
        total += 0.5 * ((cp0 - cy0) ** 2 + (cp1 - cy1) ** 2)
    return total / len(records)


def compute_multiclass_ece(
    records: Sequence[Tuple[Tuple[float, float, float], int]],
    n_bins: int = 10,
) -> float:
    """Class-averaged Expected Calibration Error across probability bins."""
    if not records:
        return 0.0
    n = len(records)
    class_eces = []
    for c in range(3):
        ece_c = 0.0
        for b in range(n_bins):
            lo = b / n_bins
            hi = (b + 1) / n_bins
            bucket = [
                (p[c], 1.0 if y == c else 0.0)
                for p, y in records
                if (lo <= p[c] < hi) or (b == n_bins - 1 and lo <= p[c] <= 1.0)
            ]
            if bucket:
                mp = sum(x for x, _ in bucket) / len(bucket)
                my = sum(y for _, y in bucket) / len(bucket)
                ece_c += (len(bucket) / n) * abs(mp - my)
        class_eces.append(ece_c)
    return sum(class_eces) / 3.0


def compute_class_calibration_bins(
    records: Sequence[Tuple[Tuple[float, float, float], int]],
    class_idx: int,
    edges: Sequence[float] = (0.0, 0.15, 0.25, 0.35, 0.45, 0.55, 0.70, 1.001),
) -> List[dict]:
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        bucket = [
            (p[class_idx], 1.0 if y == class_idx else 0.0)
            for p, y in records
            if lo <= p[class_idx] < hi
        ]
        if bucket:
            mp = sum(x for x, _ in bucket) / len(bucket)
            my = sum(y for _, y in bucket) / len(bucket)
            rows.append({
                "Probability band": f"{lo:.0%}–{min(hi, 1.0):.0%}",
                "Matches": len(bucket),
                "Mean predicted %": round(mp * 100.0, 1),
                "Actual %": round(my * 100.0, 1),
                "Gap (pp)": round((mp - my) * 100.0, 1),
            })
    return rows


def diagnose_bias(records: Sequence[Tuple[Tuple[float, float, float], int]]) -> dict:
    """Symmetric multiclass calibration diagnostics using paired residual uncertainty."""
    n = len(records)
    if n == 0:
        return {"flags": [], "outcomes": [], "n": 0}

    flags: List[dict] = []
    outcome_diag: List[dict] = []
    pred_classes = [max(range(3), key=lambda i: p[i]) for p, _ in records]

    for c, label in enumerate(OUTCOME_LABELS):
        residuals = [float(p[c]) - (1.0 if y == c else 0.0) for p, y in records]
        mean_pred = sum(float(p[c]) for p, _ in records) / n
        actual_rate = sum(1 for _, y in records if y == c) / n
        bias = mean_pred - actual_rate
        prob_bias_pp = bias * 100.0
        if n > 1:
            variance = sum((r - bias) ** 2 for r in residuals) / (n - 1)
            se = math.sqrt(max(0.0, variance) / n)
        else:
            se = 0.0
        z_score = bias / se if se > 1e-12 else 0.0

        pred_cnt = sum(1 for pc in pred_classes if pc == c)
        actual_cnt = sum(1 for _, y in records if y == c)
        pred_share_pp = pred_cnt / n * 100.0
        actual_share_pp = actual_cnt / n * 100.0
        sel_ratio = pred_cnt / max(1, actual_cnt)

        if abs(prob_bias_pp) >= 3.0 and abs(z_score) >= 2.0:
            severity = "SEVERE"
        elif abs(prob_bias_pp) >= 1.5 and abs(z_score) >= 1.5:
            severity = "MODERATE"
        elif abs(prob_bias_pp) >= 3.0:
            severity = "POTENTIAL (LOW POWER)"
        else:
            severity = "OK"

        outcome_diag.append({
            "Outcome": label, "Mean predicted %": round(mean_pred * 100.0, 2),
            "Actual %": round(actual_rate * 100.0, 2),
            "Prob bias (pp)": round(prob_bias_pp, 2), "z-score": round(z_score, 2),
            "Bias severity": severity, "Argmax picks": pred_cnt,
            "Argmax %": round(pred_share_pp, 1), "Selection ratio": round(sel_ratio, 2),
        })

        # Detect over- and under-prediction for every outcome, symmetrically.
        if abs(prob_bias_pp) >= 1.5:
            flags.append({
                "code": f"{label.upper().replace(' ', '_')}_PROBABILITY_BIAS",
                "severity": severity,
                "message": (
                    f"{label} probability bias {prob_bias_pp:+.2f} pp "
                    f"(paired-residual z={z_score:+.2f}); predicted argmax "
                    f"{pred_share_pp:.1f}% vs observed {actual_share_pp:.1f}%."
                ),
            })

    return {
        "flags": flags, "outcomes": outcome_diag, "n": n,
        "home_prob_bias_pp": outcome_diag[0]["Prob bias (pp)"],
        "draw_prob_bias_pp": outcome_diag[1]["Prob bias (pp)"],
        "away_prob_bias_pp": outcome_diag[2]["Prob bias (pp)"],
        "home_argmax_pct": outcome_diag[0]["Argmax %"],
        "draw_argmax_pct": outcome_diag[1]["Argmax %"],
        "away_argmax_pct": outcome_diag[2]["Argmax %"],
        "home_z": outcome_diag[0]["z-score"],
        "draw_z": outcome_diag[1]["z-score"],
        "away_z": outcome_diag[2]["z-score"],
    }



def diagnose_prediction_segments(
    scored: Sequence[Tuple[Tuple[float, float, float], int, str]],
) -> dict:
    """Out-of-sample diagnostics for close matches and home-underdog fixtures."""
    def summarize_subset(rows):
        if not rows:
            return {"matches": 0, "home_prob_pct": None, "home_actual_pct": None,
                    "home_bias_pp": None, "log_loss": None, "brier": None}
        pairs = [(p, y) for p, y, _ in rows]
        mean_home = sum(p[0] for p, _ in pairs) / len(pairs)
        actual_home = sum(y == 0 for _, y in pairs) / len(pairs)
        return {
            "matches": len(pairs),
            "home_prob_pct": round(mean_home * 100.0, 2),
            "home_actual_pct": round(actual_home * 100.0, 2),
            "home_bias_pp": round((mean_home - actual_home) * 100.0, 2),
            "log_loss": round(compute_log_loss(pairs), 4),
            "brier": round(compute_brier(pairs), 4),
        }

    home_underdogs = [
        item for item in scored
        if item[0][0] < item[0][2]
    ]
    close_matches = [
        item for item in scored
        if sorted(item[0], reverse=True)[0] - sorted(item[0], reverse=True)[1] <= 0.05
    ]
    close_home_underdogs = [
        item for item in close_matches if item[0][0] < item[0][2]
    ]
    return {
        "home_underdog_segment": summarize_subset(home_underdogs),
        "close_match_segment": summarize_subset(close_matches),
        "close_home_underdog_segment": summarize_subset(close_home_underdogs),
    }


def summarize_predictions(
    scored: Sequence[Tuple[Tuple[float, float, float], int, str]],
    raw_scored: Optional[Sequence[Tuple[Tuple[float, float, float], int, str]]] = None,
    rolling_prior_scored: Optional[Sequence[Tuple[Tuple[float, float, float], int, str]]] = None,
    model_name: str = "model",
    extra_meta: Optional[dict] = None,
) -> Optional[dict]:
    if not scored:
        return None
    n = len(scored)
    pairs = [(p, y) for p, y, _ in scored]
    pred_classes = [max(range(3), key=lambda i: p[i]) for p, _ in pairs]
    correct = sum(1 for pc, (_, y) in zip(pred_classes, pairs) if pc == y)

    confusion = [[0, 0, 0] for _ in range(3)]
    for (_, y), pc in zip(pairs, pred_classes):
        confusion[y][pc] += 1

    outcome_rows = []
    f1_vals = []
    for c, label in enumerate(OUTCOME_LABELS):
        actual_cnt = sum(confusion[c])
        pred_cnt = sum(confusion[r][c] for r in range(3))
        tp = confusion[c][c]
        prec = tp / pred_cnt * 100.0 if pred_cnt else 0.0
        rec = tp / actual_cnt * 100.0 if actual_cnt else 0.0
        f1 = (2 * prec * rec / (prec + rec)) if (prec + rec) > 0 else 0.0
        f1_vals.append(f1)
        outcome_rows.append({
            "Outcome": label,
            "Actual matches": actual_cnt,
            "Predicted as most likely": pred_cnt,
            "Actual %": round(actual_cnt / n * 100.0, 1),
            "Predicted %": round(pred_cnt / n * 100.0, 1),
            "Precision %": round(prec, 1),
            "Recall %": round(rec, 1),
            "F1 %": round(f1, 1),
        })

    confusion_rows = [
        {
            "Actual / Predicted": ("Actual Home (1)", "Actual Draw (X)", "Actual Away (2)")[r],
            "Home (1)": confusion[r][0],
            "Draw (X)": confusion[r][1],
            "Away (2)": confusion[r][2],
        }
        for r in range(3)
    ]

    # Confidence reliability bins
    conf_bins = []
    for lo, hi in ((0.0, 0.4), (0.4, 0.5), (0.5, 0.6), (0.6, 0.7), (0.7, 1.001)):
        bucket = [
            (max(p), 1 if y == max(range(3), key=lambda i: p[i]) else 0)
            for p, y in pairs
            if lo <= max(p) < hi
        ]
        if bucket:
            conf_bins.append({
                "Top probability band": f"{lo:.0%}–{min(hi, 1.0):.0%}",
                "Matches": len(bucket),
                "Mean top prob %": round(sum(x for x, _ in bucket) / len(bucket) * 100.0, 1),
                "Actual hit rate %": round(sum(y for _, y in bucket) / len(bucket) * 100.0, 1),
            })

    # Per-league metrics + bias
    league_rows = []
    for lg in sorted({l for _, _, l in scored}):
        sub = [(p, y) for p, y, l in scored if l == lg]
        if len(sub) < 20:
            continue
        sub_bias = diagnose_bias(sub)
        sub_acc = sum(max(range(3), key=lambda i: p[i]) == y for p, y in sub) / len(sub) * 100.0
        league_rows.append({
            "League": lg,
            "Matches": len(sub),
            "Accuracy %": round(sub_acc, 1),
            "Brier": round(compute_brier(sub), 4),
            "Log Loss": round(compute_log_loss(sub), 4),
            "RPS": round(compute_rps(sub), 4),
            "Home bias (pp)": sub_bias["home_prob_bias_pp"],
            "Draw bias (pp)": sub_bias["draw_prob_bias_pp"],
            "Away bias (pp)": sub_bias["away_prob_bias_pp"],
        })

    # Reference baselines
    actual_counts = [sum(y == i for _, y in pairs) for i in range(3)]
    actual_rates = [c / n for c in actual_counts]
    hindsight_maj_acc = max(actual_rates) * 100.0
    hindsight_maj_label = OUTCOME_LABELS[max(range(3), key=lambda i: actual_rates[i])]
    hindsight_clim_brier = 1.0 - sum(r * r for r in actual_rates)
    hindsight_clim_ll = -sum(r * math.log(max(r, 1e-12)) for r in actual_rates)

    # Deployable training-only rolling climatology baseline
    if rolling_prior_scored:
        rp_pairs = [(p, y) for p, y, _ in rolling_prior_scored]
        train_clim_brier = compute_brier(rp_pairs)
        train_clim_ll = compute_log_loss(rp_pairs)
        train_clim_rps = compute_rps(rp_pairs)
        train_clim_acc = sum(max(range(3), key=lambda i: p[i]) == y for p, y in rp_pairs) / len(rp_pairs) * 100.0
    else:
        train_clim_brier = hindsight_clim_brier
        train_clim_ll = hindsight_clim_ll
        train_clim_rps = 0.0
        train_clim_acc = hindsight_maj_acc

    rng = random.Random(20270101)
    rand_correct = sum(rng.randrange(3) == y for _, y in pairs)

    brier = compute_brier(pairs)
    log_loss = compute_log_loss(pairs)
    rps = compute_rps(pairs)
    ece = compute_multiclass_ece(pairs)
    bias = diagnose_bias(pairs)

    out = {
        "model_name": model_name,
        "matches": n,
        "accuracy": correct / n * 100.0,
        "macro_f1": sum(f1_vals) / 3.0,
        "brier": brier,
        "log_loss": log_loss,
        "draw_brier": compute_draw_brier(pairs),
        "draw_log_loss": compute_draw_log_loss(pairs),
        "rps": rps,
        "ece": ece,
        "bias": bias,
        "outcomes": outcome_rows,
        "confusion": confusion_rows,
        "confidence_bins": conf_bins,
        "class_bins": {
            "Home (1)": compute_class_calibration_bins(pairs, 0),
            "Draw (X)": compute_class_calibration_bins(pairs, 1),
            "Away (2)": compute_class_calibration_bins(pairs, 2),
        },
        "leagues": league_rows,
        "train_climatology": {
            "accuracy": train_clim_acc,
            "brier": train_clim_brier,
            "log_loss": train_clim_ll,
            "rps": train_clim_rps,
        },
        "hindsight_reference": {
            "majority_accuracy": hindsight_maj_acc,
            "majority_label": hindsight_maj_label,
            "climatology_brier": hindsight_clim_brier,
            "climatology_log_loss": hindsight_clim_ll,
        },
        "random_baseline": {
            "accuracy": rand_correct / n * 100.0,
            "expected_accuracy": 100.0 / 3.0,
            "brier": 2.0 / 3.0,
            "log_loss": math.log(3.0),
        },
        "draw_predicted_count": outcome_rows[1]["Predicted as most likely"],
        "actual_draw_count": outcome_rows[1]["Actual matches"],
        "draw_prediction_precision": outcome_rows[1]["Precision %"],
        "draw_prediction_recall": outcome_rows[1]["Recall %"],
    }

    out["segment_diagnostics"] = diagnose_prediction_segments(scored)

    if raw_scored:
        raw_pairs = [(p, y) for p, y, _ in raw_scored]
        out["raw_metrics"] = {
            "accuracy": sum(max(range(3), key=lambda i: p[i]) == y for p, y in raw_pairs) / len(raw_pairs) * 100.0,
            "brier": compute_brier(raw_pairs),
            "log_loss": compute_log_loss(raw_pairs),
            "rps": compute_rps(raw_pairs),
            "ece": compute_multiclass_ece(raw_pairs),
            "bias": diagnose_bias(raw_pairs),
        }
    if extra_meta:
        out.update(extra_meta)
    return out


def walk_forward_backtest(
    matches: Iterable[dict],
    model_id: str = "M6_ensemble_bias_cal",
    min_train: int = 80,
    dc_refit_days: int = 14,
    calibration_min_samples: int = 120,
    calibration_refit_every: int = 25,
    config: Optional[dict] = None,
) -> Optional[dict]:
    """Strict chronological walk-forward backtest (zero same-day leakage).

    Every fixture on a calendar date is predicted before ANY result from that
    date updates models, Elo, league outcome rates, or calibrators.
    Leagues are strictly isolated.

    Supported `model_id` values:
      - "M0_baseline_r8":       Exact original R8 model + OvR Platt
      - "M0_baseline_r8_raw":   Exact original R8 model BEFORE OvR Platt
      - "M1_davidson_elo":      Cross-season Elo w/ league-specific Davidson (HA, nu)
      - "M2_dc_mle_shared":     True Dixon-Coles MLE (shared team strengths + gamma, rho)
      - "M3_dc_mle_venue":      True Dixon-Coles MLE (shrunk home/away splits + gamma, rho)
      - "M4_ensemble_raw":      Clean DC-MLE(venue) + Davidson Elo + league prior (uncalibrated)
      - "M5_ensemble_temp_cal": M4 + prequential multiclass Temperature Scaling
      - "M6_ensemble_bias_cal": M4 + prequential multiclass Bias + Temperature Softmax
      - "M7_ensemble_ovr_platt":M4 + R8's One-vs-Rest Platt Scaling (A/B test)
    """
    cfg = dict(DEFAULT_MODEL_CONFIG)
    if config:
        cfg.update(config)

    valid = sanitize_match_rows(matches)
    if len(valid) <= min_train:
        return None

    # Per-league state
    played: Dict[str, List[dict]] = {}
    meetings: Dict[Tuple[str, frozenset], List[dict]] = {}
    outcome_counts: Dict[str, List[float]] = {}
    elo_trackers: Dict[str, CrossSeasonElo] = {}
    dc_models: Dict[str, DixonColesMLE] = {}
    dc_last_fit_date: Dict[str, object] = {}
    cal_history: Dict[str, List[Tuple[Tuple[float, float, float], int]]] = {}
    cal_models: Dict[str, dict] = {}
    cal_fit_sizes: Dict[str, int] = {}

    scored: List[Tuple[Tuple[float, float, float], int, str]] = []
    raw_scored: List[Tuple[Tuple[float, float, float], int, str]] = []
    rolling_prior_scored: List[Tuple[Tuple[float, float, float], int, str]] = []
    match_logs: List[dict] = []

    is_r8 = model_id in ("M0_baseline_r8", "M0_baseline_r8_raw")
    if model_id in ("M2_dc_mle_shared", "M8_dc_sot", "M10_elo_dc_sot_blend"):
        use_venue_splits = False
    elif model_id == "M3_dc_mle_venue":
        use_venue_splits = True
    else:
        use_venue_splits = bool(cfg.get("dc_use_venue_splits", False))
    cal_method = {
        "M0_baseline_r8": "ovr_platt",
        "M0_baseline_r8_raw": "none",
        "M1_davidson_elo": "none",
        "M2_dc_mle_shared": "none",
        "M3_dc_mle_venue": "none",
        "M4_ensemble_raw": "none",
        "M5_ensemble_temp_cal": "temperature",
        "M6_ensemble_bias_cal": "bias_temperature",
        "M7_ensemble_ovr_platt": "ovr_platt",
        "M8_dc_sot": "none",
        "M9_dc_draw_data": "none",
        "M10_elo_dc_sot_blend": "none",
    }.get(model_id, cfg["calibration_method"])

    idx = 0
    while idx < len(valid):
        day = valid[idx][0]
        batch = []
        while idx < len(valid) and valid[idx][0] == day:
            batch.append(valid[idx])
            idx += 1

        day_r8_tables: Dict[str, Dict[str, dict]] = {}
        day_priors: Dict[str, dict] = {}
        new_cal_examples: List[Tuple[str, Tuple[float, float, float], int]] = []

        # 1. PREDICT ALL MATCHES ON `day` STRICTLY BEFORE UPDATING ANY STATE
        for _, row, hg, ag in batch:
            league = str(row.get("league") or "Unknown league")
            prior_rows = played.get(league, [])
            if len(prior_rows) < min_train:
                continue

            if league not in day_priors:
                if is_r8:
                    day_priors[league] = compute_league_priors(prior_rows)
                else:
                    day_priors[league] = compute_league_priors(
                        prior_rows, as_of_date=day, xi=cfg.get("prior_xi", 0.0)
                    )
            lp = day_priors[league]
            actual = 0 if hg > ag else (1 if hg == ag else 2)
            home, away = row["home"], row["away"]

            if is_r8:
                if league not in day_r8_tables:
                    kind = LEAGUES.get(league, (None, None, "euro"))[2]
                    tbl = _r8_build_standings(_r8_current_season_matches(prior_rows, kind))
                    day_r8_tables[league] = {norm_name(r["Team"]): r for r in tbl}
                baselines = {
                    "home_goals": lp["home_goals"],
                    "away_goals": lp["away_goals"],
                    "home_ppg": lp["home_ppg"],
                    "away_ppg": lp["away_ppg"],
                }
                pair_key = (league, frozenset((norm_name(home), norm_name(away))))
                raw_p = r8_predict_raw(
                    day_r8_tables[league].get(norm_name(home)),
                    day_r8_tables[league].get(norm_name(away)),
                    meetings.get(pair_key, []),
                    baselines,
                    outcome_counts[league],
                )
            else:
                elo = elo_trackers.setdefault(
                    league,
                    CrossSeasonElo(
                        k_factor=cfg["elo_k"],
                        season_revert=cfg["elo_season_revert"],
                        default_ha=cfg["elo_default_ha"],
                        default_nu=cfg["elo_default_nu"],
                    ),
                )
                elo_p = elo.predict(home, away)

                if model_id == "M1_davidson_elo":
                    raw_p = elo_p
                else:
                    # Refit Dixon-Coles MLE periodically on strictly prior matches
                    last_fit = dc_last_fit_date.get(league)
                    if (
                        league not in dc_models
                        or last_fit is None
                        or (day - last_fit).days >= dc_refit_days
                    ):
                        dc = DixonColesMLE(
                            xi=cfg["dc_xi"],
                            l2_strength=cfg["dc_l2_strength"],
                            l2_venue_split=cfg["dc_l2_venue_split"],
                            use_venue_splits=use_venue_splits,
                            max_goals=cfg["dc_max_goals"],
                            promoted_prior=cfg.get("dc_promoted_prior", 0.0),
                            sot_blend=(
                                0.0
                                if model_id in ("M2_dc_mle_shared", "M3_dc_mle_venue")
                                else float(cfg.get("dc_sot_blend", 0.0))
                            ),
                            use_diagonal_inflation=cfg.get("dc_diagonal_inflation", True),
                        ).fit(prior_rows, as_of_date=day, warm_start=dc_models.get(league))
                        dc_models[league] = dc
                        dc_last_fit_date[league] = day
                    dc_res = dc_models[league].predict(home, away)

                    if model_id in ("M2_dc_mle_shared", "M3_dc_mle_venue", "M8_dc_sot"):
                        raw_p = dc_res["probs"]
                    elif model_id == "M10_elo_dc_sot_blend":
                        raw_p = predict_ensemble_1x2(
                            dc_result=dc_res,
                            elo_probs=elo_p,
                            league_prior_probs=lp["outcome_probs"],
                            dc_weight=0.25,
                            elo_weight=0.70,
                            prior_weight=0.05,
                            mode="log_pool",
                        )["raw_probs"]
                    else:
                        ens = predict_ensemble_1x2(
                            dc_result=dc_res,
                            elo_probs=elo_p,
                            league_prior_probs=lp["outcome_probs"],
                            dc_weight=cfg["ensemble_dc_weight"],
                            elo_weight=cfg["ensemble_elo_weight"],
                            prior_weight=cfg["ensemble_prior_weight"],
                            mode=cfg["ensemble_mode"],
                        )
                        raw_p = ens["raw_probs"]

            raw_p = normalize_probs(raw_p, eps=1e-6)

            # Prequential calibration (fitted strictly on earlier out-of-sample predictions)
            examples = cal_history.get(league, [])
            if (
                cal_method != "none"
                and len(examples) >= calibration_min_samples
                and len(examples) - cal_fit_sizes.get(league, 0) >= calibration_refit_every
            ):
                if is_r8:
                    cal_models[league] = fit_r8_ovr_platt(examples, min_samples=calibration_min_samples)
                else:
                    cal_models[league] = fit_calibrator(examples, method=cal_method, min_samples=calibration_min_samples)
                cal_fit_sizes[league] = len(examples)

            if cal_method == "none":
                final_p = raw_p
            elif is_r8:
                final_p = apply_r8_ovr_platt(raw_p, cal_models.get(league))
            else:
                final_p = apply_calibrator(raw_p, cal_models.get(league))

            final_p = normalize_probs(final_p, eps=1e-6)
            scored.append((final_p, actual, league))
            raw_scored.append((raw_p, actual, league))
            rolling_prior_scored.append((lp["outcome_probs"], actual, league))
            new_cal_examples.append((league, raw_p, actual))
            match_logs.append({
                "date": day.isoformat(),
                "league": league,
                "home": home,
                "away": away,
                "ft": f"{hg}-{ag}",
                "actual": actual,
                "p1": round(final_p[0], 4),
                "px": round(final_p[1], 4),
                "p2": round(final_p[2], 4),
            })

        # 2. UPDATE STATE ONLY AFTER ALL SAME-DAY PREDICTIONS ARE RECORDED
        for _, row, hg, ag in batch:
            league = str(row.get("league") or "Unknown league")
            played.setdefault(league, []).append(row)
            pair_key = (league, frozenset((norm_name(row["home"]), norm_name(row["away"]))))
            meetings.setdefault(pair_key, []).append(row)
            counts = outcome_counts.setdefault(league, [1.0, 1.0, 1.0])
            counts[0 if hg > ag else (1 if hg == ag else 2)] += 1.0
            elo = elo_trackers.setdefault(
                league,
                CrossSeasonElo(
                    k_factor=cfg["elo_k"],
                    season_revert=cfg["elo_season_revert"],
                    default_ha=cfg["elo_default_ha"],
                    default_nu=cfg["elo_default_nu"],
                ),
            )
            elo.update(row["home"], row["away"], hg, ag, season=row.get("season"))
            elo.maybe_refit_params(refit_every=120)

        for league, raw_p, actual in new_cal_examples:
            cal_history.setdefault(league, []).append((raw_p, actual))

    # Final calibrator snapshots (for live inference, using the exact same method)
    final_cal_models = {
        lg: (
            fit_r8_ovr_platt(ex, min_samples=calibration_min_samples)
            if is_r8
            else fit_calibrator(ex, method=cal_method, min_samples=calibration_min_samples)
        )
        for lg, ex in cal_history.items()
    }

    return summarize_predictions(
        scored=scored,
        raw_scored=raw_scored,
        rolling_prior_scored=rolling_prior_scored,
        model_name=model_id,
        extra_meta={
            "calibration_method": cal_method,
            "calibration_models": final_cal_models,
            "calibration_training_counts": {lg: len(ex) for lg, ex in cal_history.items()},
            "match_logs": match_logs,
        },
    )


DEFAULT_ABLATION_MODELS = [
    ("M0_baseline_r8_raw", "Original R8 (raw, pre-Platt)"),
    ("M0_baseline_r8", "Original R8 (with OvR Platt)"),
    ("M1_davidson_elo", "Cross-season Davidson Elo (fitted HA & nu)"),
    ("M2_dc_mle_shared", "Dixon-Coles MLE (shared attack/defence)"),
    ("M3_dc_mle_venue", "Dixon-Coles MLE (shrunk home/away splits)"),
    ("M4_ensemble_raw", "Ensemble: DC-MLE + Elo + prior (raw)"),
    ("M5_ensemble_temp_cal", "Ensemble + Temperature Scaling"),
    ("M6_ensemble_bias_cal", "Ensemble + Bias & Temperature Softmax"),
    ("M7_ensemble_ovr_platt", "Ensemble + R8 OvR Platt (A/B test)"),
    ("M8_dc_sot", "Dixon-Coles MLE (shared) + Shots-on-Target blend"),
    ("M9_dc_draw_data", "Ensemble + Data-driven Draw layer (DI-DC + residuals + HT 0-0)"),
    ("M10_elo_dc_sot_blend", "Elo (70%) + Shared DC-SoT (25%) + Prior (5%)"),
]


def run_ablation_suite(
    matches: Iterable[dict],
    min_train: int = 80,
    dc_refit_days: int = 28,
    calibration_min_samples: int = 120,
    calibration_refit_every: int = 25,
    models: Optional[Sequence[Tuple[str, str]]] = None,
    progress_callback=None,
    config: Optional[dict] = None,
) -> dict:
    """Single-pass chronological walk-forward comparison across all model variants.

    Shares one Dixon-Coles MLE (shared), one Dixon-Coles MLE (venue splits),
    one CrossSeasonElo, and one R8 table across M0..M10 so runtime is ~6x faster
    than running separate backtests — with identical leakage-safe predictions.
    """
    cfg = dict(DEFAULT_MODEL_CONFIG)
    if config:
        cfg.update(config)

    model_list = list(models or DEFAULT_ABLATION_MODELS)
    requested_ids = {mid for mid, _ in model_list}

    valid = sanitize_match_rows(matches)
    if len(valid) <= min_train:
        return {
            "table": [],
            "results": {},
            "verdict": {
                "has_baseline": False,
                "best_model": None,
                "beats_baseline_brier_and_ll": False,
                "beats_train_climatology": False,
                "summary": "Insufficient historical matches to run ablation.",
            },
        }

    # Pre-group by calendar day for clean progress reporting & batching
    total_matches = len(valid)
    need_r8 = bool(requested_ids & {"M0_baseline_r8_raw", "M0_baseline_r8"})
    need_elo = bool(requested_ids & {"M1_davidson_elo", "M4_ensemble_raw", "M5_ensemble_temp_cal", "M6_ensemble_bias_cal", "M7_ensemble_ovr_platt", "M9_dc_draw_data", "M10_elo_dc_sot_blend"})
    need_dc_shared = bool(requested_ids & {"M2_dc_mle_shared", "M4_ensemble_raw", "M5_ensemble_temp_cal", "M6_ensemble_bias_cal", "M7_ensemble_ovr_platt", "M9_dc_draw_data", "M10_elo_dc_sot_blend"})
    need_dc_venue = "M3_dc_mle_venue" in requested_ids
    has_sot_data = any(r.get("hst") is not None and r.get("ast") is not None for _, r, _, _ in valid)
    need_dc_sot = bool(requested_ids & {"M8_dc_sot", "M10_elo_dc_sot_blend"}) and has_sot_data
    need_ens = bool(requested_ids & {"M4_ensemble_raw", "M5_ensemble_temp_cal", "M6_ensemble_bias_cal", "M7_ensemble_ovr_platt", "M9_dc_draw_data"})
    need_draw_layer = "M9_dc_draw_data" in requested_ids
    need_m10 = "M10_elo_dc_sot_blend" in requested_ids

    played: Dict[str, List[dict]] = {}
    meetings: Dict[Tuple[str, frozenset], List[dict]] = {}
    outcome_counts: Dict[str, List[float]] = {}
    elo_trackers: Dict[str, CrossSeasonElo] = {}
    draw_models: Dict[str, DrawPropensityModel] = {}
    dc_shared_models: Dict[str, DixonColesMLE] = {}
    dc_shared_last_fit: Dict[str, object] = {}
    dc_venue_models: Dict[str, DixonColesMLE] = {}
    dc_venue_last_fit: Dict[str, object] = {}
    dc_sot_models: Dict[str, DixonColesMLE] = {}
    dc_sot_last_fit: Dict[str, object] = {}

    cal_history: Dict[str, Dict[str, List[Tuple[object, Tuple[float, float, float], int]]]] = {mid: {} for mid in requested_ids}
    cal_models: Dict[str, Dict[str, dict]] = {mid: {} for mid in requested_ids}
    cal_fit_sizes: Dict[str, Dict[str, int]] = {mid: {} for mid in requested_ids}
    scored_by_model: Dict[str, List[Tuple[Tuple[float, float, float], int, str]]] = {mid: [] for mid in requested_ids}
    raw_by_model: Dict[str, List[Tuple[Tuple[float, float, float], int, str]]] = {mid: [] for mid in requested_ids}
    rolling_prior_scored: List[Tuple[Tuple[float, float, float], int, str]] = []
    closing_market_scored: List[Tuple[Tuple[float, float, float], int, str]] = []
    closing_market_indices: List[int] = []
    eval_counter = 0

    cal_method_map = {
        "M0_baseline_r8": "ovr_platt",
        "M0_baseline_r8_raw": "none",
        "M1_davidson_elo": "none",
        "M2_dc_mle_shared": "none",
        "M3_dc_mle_venue": "none",
        "M4_ensemble_raw": "none",
        "M5_ensemble_temp_cal": "temperature",
        "M6_ensemble_bias_cal": "bias_temperature",
        "M7_ensemble_ovr_platt": "ovr_platt",
        "M8_dc_sot": "none",
        "M9_dc_draw_data": "none",
        "M10_elo_dc_sot_blend": "none",
    }

    idx = 0
    last_reported = -1
    while idx < total_matches:
        day = valid[idx][0]
        batch = []
        while idx < total_matches and valid[idx][0] == day:
            batch.append(valid[idx])
            idx += 1

        day_r8_tables: Dict[str, Dict[str, dict]] = {}
        day_priors: Dict[str, dict] = {}
        day_r8_priors: Dict[str, dict] = {}
        pending_cal: List[Tuple[str, str, Tuple[float, float, float], int]] = []
        pending_draw: List[Tuple[str, str, str, int, int, float, float, float, Optional[str]]] = []

        # 1. PREDICT ALL MATCHES ON `day` FOR ALL REQUESTED MODELS
        for _, row, hg, ag in batch:
            league = str(row.get("league") or "Unknown league")
            prior_rows = played.get(league, [])
            if len(prior_rows) < min_train:
                continue

            if league not in day_priors:
                day_priors[league] = compute_league_priors(
                    prior_rows, as_of_date=day, xi=cfg.get("prior_xi", 0.0)
                )
            if need_r8 and league not in day_r8_priors:
                day_r8_priors[league] = compute_league_priors(prior_rows)
            lp = day_priors[league]
            lp_r8 = day_r8_priors.get(league, lp)
            actual = 0 if hg > ag else (1 if hg == ag else 2)
            home, away = row["home"], row["away"]
            rolling_prior_scored.append((lp["outcome_probs"], actual, league))

            # Read-only closing market benchmark (NEVER enters any model)
            mkt_p = _closing_odds_probs(row)
            if mkt_p is not None:
                closing_market_scored.append((normalize_probs(mkt_p, eps=1e-6), actual, league))
                closing_market_indices.append(eval_counter)
            eval_counter += 1

            # Shared raw computations (each model family runs at most ONCE per match)
            r8_raw = None
            if need_r8:
                if league not in day_r8_tables:
                    kind = LEAGUES.get(league, (None, None, "euro"))[2]
                    tbl = _r8_build_standings(_r8_current_season_matches(prior_rows, kind))
                    day_r8_tables[league] = {norm_name(r["Team"]): r for r in tbl}
                baselines = {
                    "home_goals": lp_r8["home_goals"],
                    "away_goals": lp_r8["away_goals"],
                    "home_ppg": lp_r8["home_ppg"],
                    "away_ppg": lp_r8["away_ppg"],
                }
                pair_key = (league, frozenset((norm_name(home), norm_name(away))))
                r8_raw = normalize_probs(
                    r8_predict_raw(
                        day_r8_tables[league].get(norm_name(home)),
                        day_r8_tables[league].get(norm_name(away)),
                        meetings.get(pair_key, []),
                        baselines,
                        outcome_counts[league],
                    ),
                    eps=1e-6,
                )

            elo_p = None
            if need_elo:
                elo = elo_trackers.setdefault(
                    league,
                    CrossSeasonElo(
                        k_factor=cfg["elo_k"],
                        season_revert=cfg["elo_season_revert"],
                        default_ha=cfg["elo_default_ha"],
                        default_nu=cfg["elo_default_nu"],
                    ),
                )
                elo_p = normalize_probs(elo.predict(home, away), eps=1e-6)

            dc_shared_res = None
            if need_dc_shared:
                lf = dc_shared_last_fit.get(league)
                if league not in dc_shared_models or lf is None or (day - lf).days >= dc_refit_days:
                    dc_shared_models[league] = DixonColesMLE(
                        xi=cfg["dc_xi"],
                        l2_strength=cfg["dc_l2_strength"],
                        l2_venue_split=cfg["dc_l2_venue_split"],
                        use_venue_splits=False,
                        max_goals=cfg["dc_max_goals"],
                        promoted_prior=cfg.get("dc_promoted_prior", 0.0),
                    ).fit(prior_rows, as_of_date=day, warm_start=dc_shared_models.get(league))
                    dc_shared_last_fit[league] = day
                dc_shared_res = dc_shared_models[league].predict(home, away)

            dc_venue_res = None
            if need_dc_venue:
                lf = dc_venue_last_fit.get(league)
                if league not in dc_venue_models or lf is None or (day - lf).days >= dc_refit_days:
                    dc_venue_models[league] = DixonColesMLE(
                        xi=cfg["dc_xi"],
                        l2_strength=cfg["dc_l2_strength"],
                        l2_venue_split=cfg["dc_l2_venue_split"],
                        use_venue_splits=True,
                        max_goals=cfg["dc_max_goals"],
                        promoted_prior=cfg.get("dc_promoted_prior", 0.0),
                    ).fit(prior_rows, as_of_date=day, warm_start=dc_venue_models.get(league))
                    dc_venue_last_fit[league] = day
                dc_venue_res = dc_venue_models[league].predict(home, away)

            dc_sot_res = None
            if need_dc_sot:
                lf = dc_sot_last_fit.get(league)
                if league not in dc_sot_models or lf is None or (day - lf).days >= dc_refit_days:
                    dc_sot_models[league] = DixonColesMLE(
                        xi=cfg["dc_xi"],
                        l2_strength=cfg["dc_l2_strength"],
                        l2_venue_split=cfg["dc_l2_venue_split"],
                        use_venue_splits=False,
                        max_goals=cfg["dc_max_goals"],
                        promoted_prior=cfg.get("dc_promoted_prior", 0.0),
                        sot_blend=cfg.get("dc_sot_blend", 0.35),
                    ).fit(prior_rows, as_of_date=day, warm_start=dc_sot_models.get(league))
                    dc_sot_last_fit[league] = day
                dc_sot_res = dc_sot_models[league].predict(home, away)

            ens_dc_source = dc_shared_res if not cfg.get("dc_use_venue_splits", False) else (dc_venue_res or dc_shared_res)
            ens_raw = None
            if need_ens and ens_dc_source is not None and elo_p is not None:
                ens_raw = normalize_probs(
                    predict_ensemble_1x2(
                        dc_result=ens_dc_source,
                        elo_probs=elo_p,
                        league_prior_probs=lp["outcome_probs"],
                        dc_weight=cfg["ensemble_dc_weight"],
                        elo_weight=cfg["ensemble_elo_weight"],
                        prior_weight=cfg["ensemble_prior_weight"],
                        mode=cfg["ensemble_mode"],
                    )["raw_probs"],
                    eps=1e-6,
                )

            m10_p = None
            m10_dc_src = dc_sot_res if dc_sot_res is not None else dc_shared_res
            if need_m10 and m10_dc_src is not None and elo_p is not None:
                m10_p = normalize_probs(
                    predict_ensemble_1x2(
                        dc_result=m10_dc_src,
                        elo_probs=elo_p,
                        league_prior_probs=lp["outcome_probs"],
                        dc_weight=0.25,
                        elo_weight=0.70,
                        prior_weight=0.05,
                        mode="log_pool",
                    )["raw_probs"],
                    eps=1e-6,
                )

            m9_p = None
            if need_draw_layer and ens_raw is not None and ens_dc_source is not None:
                dm = draw_models.setdefault(
                    league,
                    DrawPropensityModel(
                        residual_shrink=cfg.get("draw_residual_shrink", 30.0),
                        ht_shrink=cfg.get("draw_ht_shrink", 20.0),
                        min_samples=cfg.get("draw_model_min_samples", 120),
                    ),
                )
                m9_p = normalize_probs(
                    dm.apply_to_1x2(
                        ens_raw,
                        home_team=home,
                        away_team=away,
                        lam_home=ens_dc_source["lambda_home"],
                        lam_away=ens_dc_source["lambda_away"],
                    ),
                    eps=1e-6,
                )
                pending_draw.append((
                    league, home, away, hg, ag,
                    ens_raw[1], ens_dc_source["lambda_home"], ens_dc_source["lambda_away"],
                    row.get("ht"),
                ))

            raw_lookup = {
                "M0_baseline_r8_raw": r8_raw,
                "M0_baseline_r8": r8_raw,
                "M1_davidson_elo": elo_p,
                "M2_dc_mle_shared": normalize_probs(dc_shared_res["probs"], eps=1e-6) if dc_shared_res else None,
                "M3_dc_mle_venue": normalize_probs(dc_venue_res["probs"], eps=1e-6) if dc_venue_res else None,
                "M4_ensemble_raw": ens_raw,
                "M5_ensemble_temp_cal": ens_raw,
                "M6_ensemble_bias_cal": ens_raw,
                "M7_ensemble_ovr_platt": ens_raw,
                "M8_dc_sot": normalize_probs(dc_sot_res["probs"], eps=1e-6) if dc_sot_res else None,
                "M9_dc_draw_data": m9_p,
                "M10_elo_dc_sot_blend": m10_p,
            }

            for mid, _ in model_list:
                raw_p = raw_lookup.get(mid)
                if raw_p is None:
                    continue
                cmethod = cal_method_map.get(mid, "none")
                dated_ex = cal_history[mid].get(league, [])
                if (
                    cmethod != "none"
                    and len(dated_ex) >= calibration_min_samples
                    and len(dated_ex) - cal_fit_sizes[mid].get(league, 0) >= calibration_refit_every
                ):
                    if mid == "M0_baseline_r8":
                        cal_models[mid][league] = fit_r8_ovr_platt(
                            [(p, y) for _, p, y in dated_ex], min_samples=calibration_min_samples
                        )
                    elif mid == "M7_ensemble_ovr_platt":
                        cal_models[mid][league] = fit_calibrator(
                            [(p, y) for _, p, y in dated_ex], method=cmethod, min_samples=calibration_min_samples
                        )
                    else:
                        cal_models[mid][league] = _fit_weighted_calibrator(
                            dated_ex,
                            as_of_date=day,
                            method=cmethod,
                            min_samples=calibration_min_samples,
                            burn_in=int(cfg.get("calibration_burn_in", 40)),
                            cal_xi=float(cfg.get("calibration_xi", 0.0010)),
                        )
                    cal_fit_sizes[mid][league] = len(dated_ex)

                if cmethod == "none":
                    final_p = raw_p
                elif mid == "M0_baseline_r8":
                    final_p = apply_r8_ovr_platt(raw_p, cal_models[mid].get(league))
                else:
                    final_p = apply_calibrator(raw_p, cal_models[mid].get(league))
                final_p = normalize_probs(final_p, eps=1e-6)
                scored_by_model[mid].append((final_p, actual, league))
                raw_by_model[mid].append((raw_p, actual, league))
                pending_cal.append((mid, league, raw_p, actual))

        # 2. UPDATE STATE STRICTLY AFTER ALL SAME-DAY PREDICTIONS
        for _, row, hg, ag in batch:
            league = str(row.get("league") or "Unknown league")
            played.setdefault(league, []).append(row)
            pair_key = (league, frozenset((norm_name(row["home"]), norm_name(row["away"]))))
            meetings.setdefault(pair_key, []).append(row)
            counts = outcome_counts.setdefault(league, [1.0, 1.0, 1.0])
            counts[0 if hg > ag else (1 if hg == ag else 2)] += 1.0
            if need_elo:
                elo = elo_trackers.setdefault(
                    league,
                    CrossSeasonElo(
                        k_factor=cfg["elo_k"],
                        season_revert=cfg["elo_season_revert"],
                        default_ha=cfg["elo_default_ha"],
                        default_nu=cfg["elo_default_nu"],
                    ),
                )
                elo.update(row["home"], row["away"], hg, ag, season=row.get("season"))
                elo.maybe_refit_params(refit_every=120)

        for mid, league, raw_p, actual in pending_cal:
            cal_history[mid].setdefault(league, []).append((day, raw_p, actual))

        touched_draw_leagues = set()
        for lg_d, hm_d, aw_d, hg_d, ag_d, pd_base, lh_d, la_d, ht_d in pending_draw:
            draw_models[lg_d].record_and_update(hm_d, aw_d, hg_d, ag_d, pd_base, lh_d, la_d, ht_str=ht_d)
            touched_draw_leagues.add(lg_d)
        for lg_d in touched_draw_leagues:
            draw_models[lg_d].maybe_fit(refit_every=30)

        if progress_callback is not None:
            pct = int(idx * 100 / max(1, total_matches))
            if pct >= last_reported + 2 or idx >= total_matches:
                last_reported = pct
                progress_callback(min(1.0, idx / max(1, total_matches)), f"Evaluating {day.isoformat()} ({idx}/{total_matches} matches)")

    results = {}
    table = []
    for mid, label in model_list:
        bt = summarize_predictions(
            scored=scored_by_model[mid],
            raw_scored=raw_by_model[mid],
            rolling_prior_scored=rolling_prior_scored,
            model_name=mid,
            extra_meta={"calibration_method": cal_method_map.get(mid, "none")},
        )
        if not bt:
            continue
        results[mid] = bt
        b = bt["bias"]
        table.append({
            "Model": mid,
            "Description": label,
            "Matches": bt["matches"],
            "Accuracy %": round(bt["accuracy"], 2),
            "Macro F1 %": round(bt["macro_f1"], 2),
            "Brier": round(bt["brier"], 5),
            "Log Loss": round(bt["log_loss"], 5),
            "Draw Brier": round(bt["draw_brier"], 5),
            "Draw LL": round(bt["draw_log_loss"], 5),
            "RPS": round(bt["rps"], 5),
            "ECE": round(bt["ece"], 5),
            "Home Bias (pp)": b["home_prob_bias_pp"],
            "Draw Bias (pp)": b["draw_prob_bias_pp"],
            "Away Bias (pp)": b["away_prob_bias_pp"],
            "Home Argmax %": b["home_argmax_pct"],
            "Draw Argmax %": b["draw_argmax_pct"],
            "Draw Recall %": bt["draw_prediction_recall"],
        })

    # Read-only market closing odds benchmark (evaluated on exact subset with closing odds)
    market_benchmark = None
    if closing_market_scored:
        mkt_bt = summarize_predictions(
            scored=closing_market_scored,
            model_name="MARKET_CLOSING_BENCHMARK",
            extra_meta={"calibration_method": "de-vigged market closing"},
        )
        if mkt_bt:
            market_benchmark = mkt_bt
            mb = mkt_bt["bias"]
            table.append({
                "Model": "MARKET_CLOSING_BENCHMARK",
                "Description": "Read-only sharp closing odds (de-vigged)",
                "Matches": mkt_bt["matches"],
                "Accuracy %": round(mkt_bt["accuracy"], 2),
                "Macro F1 %": round(mkt_bt["macro_f1"], 2),
                "Brier": round(mkt_bt["brier"], 5),
                "Log Loss": round(mkt_bt["log_loss"], 5),
                "Draw Brier": round(mkt_bt["draw_brier"], 5),
                "Draw LL": round(mkt_bt["draw_log_loss"], 5),
                "RPS": round(mkt_bt["rps"], 5),
                "ECE": round(mkt_bt["ece"], 5),
                "Home Bias (pp)": mb["home_prob_bias_pp"],
                "Draw Bias (pp)": mb["draw_prob_bias_pp"],
                "Away Bias (pp)": mb["away_prob_bias_pp"],
                "Home Argmax %": mb["home_argmax_pct"],
                "Draw Argmax %": mb["draw_argmax_pct"],
                "Draw Recall %": mkt_bt["draw_prediction_recall"],
            })

    baseline = results.get("M0_baseline_r8")
    verdict = {
        "has_baseline": baseline is not None,
        "best_model": None,
        "beats_baseline_brier_and_ll": False,
        "beats_train_climatology": False,
        "sot_available": has_sot_data,
        "summary": "Insufficient historical matches to run ablation.",
    }
    league_comparison = []
    if results:
        best_id = min(results.keys(), key=lambda mid: results[mid]["log_loss"])
        best = results[best_id]
        verdict["best_model"] = best_id
        verdict["best_log_loss"] = round(best["log_loss"], 5)
        verdict["best_brier"] = round(best["brier"], 5)
        clim = best["train_climatology"]
        verdict["beats_train_climatology"] = (
            best["log_loss"] < clim["log_loss"] and best["brier"] < clim["brier"]
        )
        # Subset comparison vs closing odds when available
        if market_benchmark and closing_market_indices and len(scored_by_model[best_id]) >= max(closing_market_indices) + 1:
            sub_best = [(scored_by_model[best_id][i][0], scored_by_model[best_id][i][1]) for i in closing_market_indices]
            verdict["best_on_market_subset"] = {
                "matches": len(sub_best),
                "model_log_loss": round(compute_log_loss(sub_best), 5),
                "market_log_loss": round(market_benchmark["log_loss"], 5),
                "model_brier": round(compute_brier(sub_best), 5),
                "market_brier": round(market_benchmark["brier"], 5),
            }

        if baseline and best_id not in ("M0_baseline_r8", "M0_baseline_r8_raw"):
            d_brier = best["brier"] - baseline["brier"]
            d_ll = best["log_loss"] - baseline["log_loss"]
            d_rps = best["rps"] - baseline["rps"]
            d_hbias = abs(best["bias"]["home_prob_bias_pp"]) - abs(baseline["bias"]["home_prob_bias_pp"])
            passed = d_brier < 0.0 and d_ll < 0.0

            # Paired bootstrap 95% CI on identical matches
            best_pairs = [(p, y) for p, y, _ in scored_by_model[best_id]]
            base_pairs = [(p, y) for p, y, _ in scored_by_model["M0_baseline_r8"]]
            boot_ll = paired_bootstrap_diff(best_pairs, base_pairs, metric="log_loss", n_boot=400)
            boot_brier = paired_bootstrap_diff(best_pairs, base_pairs, metric="brier", n_boot=400)

            # Per-league PASS / FAIL summary
            base_by_lg = {r["League"]: r for r in baseline["leagues"]}
            best_by_lg = {r["League"]: r for r in best["leagues"]}
            beat_cnt = lose_cnt = 0
            for lg in sorted(set(base_by_lg) & set(best_by_lg)):
                lg_d_ll = best_by_lg[lg]["Log Loss"] - base_by_lg[lg]["Log Loss"]
                lg_d_br = best_by_lg[lg]["Brier"] - base_by_lg[lg]["Brier"]
                ok = lg_d_ll < 0.0 and lg_d_br < 0.0
                if ok:
                    beat_cnt += 1
                else:
                    lose_cnt += 1
                league_comparison.append({
                    "League": lg,
                    "Matches": best_by_lg[lg]["Matches"],
                    "M0 Log Loss": base_by_lg[lg]["Log Loss"],
                    f"{best_id} Log Loss": best_by_lg[lg]["Log Loss"],
                    "Delta Log Loss": round(lg_d_ll, 4),
                    "Delta Brier": round(lg_d_br, 4),
                    "Result": "PASS" if ok else "FAIL",
                })

            sig_tag = "95% CI < 0 (SIGNIFICANT)" if boot_ll["significantly_better"] else "95% CI overlaps 0 (NOT SIGNIFICANT)"
            verdict.update({
                "beats_baseline_brier_and_ll": passed,
                "delta_brier_vs_m0": round(d_brier, 5),
                "delta_log_loss_vs_m0": round(d_ll, 5),
                "delta_rps_vs_m0": round(d_rps, 5),
                "delta_abs_home_bias_pp": round(d_hbias, 2),
                "bootstrap_log_loss": boot_ll,
                "bootstrap_brier": boot_brier,
                "leagues_beating_m0": beat_cnt,
                "leagues_losing_to_m0": lose_cnt,
                "summary": (
                    f"PASS: {best_id} outperforms M0_baseline_r8 on unseen matches "
                    f"(Brier {d_brier:+.5f}, Log Loss {d_ll:+.5f}, RPS {d_rps:+.5f}, "
                    f"|Home Bias| {d_hbias:+.2f} pp; {sig_tag}; leagues {beat_cnt}/{beat_cnt + lose_cnt} PASS)."
                    if passed
                    else f"NOT PROVEN: {best_id} did not beat M0_baseline_r8 on BOTH Brier and Log Loss "
                    f"(Brier {d_brier:+.5f}, Log Loss {d_ll:+.5f}). Do not claim bias is fixed yet."
                ),
            })
        elif baseline:
            verdict["summary"] = (
                f"NOT PROVEN: {best_id} achieved the lowest log loss on this sample "
                f"(Brier {best['brier']:.5f}, Log Loss {best['log_loss']:.5f}). "
                "Inspect per-league bias diagnostics and tune regularization/weights on a separate validation split."
            )

    return {
        "table": table,
        "results": results,
        "verdict": verdict,
        "market_benchmark": market_benchmark,
        "league_comparison": league_comparison,
    }


def tune_dc_hyperparams(
    matches: Iterable[dict],
    min_train: int = 80,
    dc_refit_days: int = 28,
    xi_grid: Sequence[float] = (0.0012, 0.0019, 0.0032),
    l2_grid: Sequence[float] = (0.15, 0.40, 0.80, 1.50),
) -> dict:
    """Chronological grid search over (dc_xi, dc_l2_strength) on shared DC-MLE."""
    best = None
    rows = []
    for xi in xi_grid:
        for l2 in l2_grid:
            bt = walk_forward_backtest(
                matches,
                model_id="M2_dc_mle_shared",
                min_train=min_train,
                dc_refit_days=dc_refit_days,
                config={"dc_xi": xi, "dc_l2_strength": l2},
            )
            if not bt:
                continue
            entry = {
                "dc_xi": xi,
                "dc_l2_strength": l2,
                "matches": bt["matches"],
                "log_loss": round(bt["log_loss"], 5),
                "brier": round(bt["brier"], 5),
                "rps": round(bt["rps"], 5),
            }
            rows.append(entry)
            if best is None or entry["log_loss"] < best["log_loss"]:
                best = entry
    return {"best": best, "grid": sorted(rows, key=lambda r: r["log_loss"])}



import csv
import io
import logging
import os
from typing import Iterable, List, Optional
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.pdfmetrics import registerFontFamily
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

logger = logging.getLogger("analysis_room")


def convert_to_csv(rows: Iterable[dict]) -> str:
    """Export rows with potentially heterogeneous schemas without dropping columns."""
    rows_list = list(rows or [])
    if not rows_list:
        return ""
    fieldnames: List[str] = []
    seen = set()
    for row in rows_list:
        for key in row.keys():
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=fieldnames, extrasaction="ignore", restval="-")
    writer.writeheader()
    writer.writerows(rows_list)
    return buf.getvalue()


def _pdf_fonts():
    here = os.path.dirname(os.path.abspath(__file__))
    for folder in (here, "/usr/share/fonts/truetype/dejavu"):
        regular = os.path.join(folder, "DejaVuSans.ttf")
        bold = os.path.join(folder, "DejaVuSans-Bold.ttf")
        if os.path.isfile(regular) and os.path.isfile(bold):
            try:
                pdfmetrics.registerFont(TTFont("DejaVu", regular))
                pdfmetrics.registerFont(TTFont("DejaVu-Bold", bold))
                registerFontFamily("DejaVu", normal="DejaVu", bold="DejaVu-Bold", italic="DejaVu", boldItalic="DejaVu-Bold")
                return "DejaVu", "DejaVu-Bold"
            except Exception:
                pass
    return "Helvetica", "Helvetica-Bold"


def generate_match_pdf(
    home_team: str,
    away_team: str,
    league_name: str,
    match_date_str: str,
    display_rows: List[dict],
    summary: dict,
    primary_pick: str,
    secondary_note: str,
    breakdown: Optional[List[dict]] = None,
) -> bytes:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=landscape(A4), leftMargin=24, rightMargin=24, topMargin=24, bottomMargin=24)
    styles = getSampleStyleSheet()
    font, font_bold = _pdf_fonts()
    styles["Normal"].fontName = font
    styles["Title"].fontName = styles["Heading3"].fontName = font_bold

    safe_home = xml_escape(str(home_team).upper())
    safe_away = xml_escape(str(away_team).upper())
    story = [
        Paragraph(f"<b>Analysis Room v2 | {safe_home} vs {safe_away}</b>", styles["Title"]),
        Paragraph(f"Competition: {xml_escape(str(league_name))} &nbsp;|&nbsp; Date: {xml_escape(str(match_date_str))}", styles["Normal"]),
        Spacer(1, 10),
    ]

    if display_rows:
        headers = list(dict.fromkeys(k for r in display_rows for k in r.keys()))
        small = styles["Normal"].clone("cell", fontSize=6, leading=7, alignment=1)
        head = small.clone("head", textColor=colors.white, fontName=font_bold)
        table_data = [[Paragraph(xml_escape(str(h)), head) for h in headers]]
        for r in display_rows:
            table_data.append([Paragraph(xml_escape(str(r.get(h, "-"))), small) for h in headers])
        tbl = Table(table_data, colWidths=[doc.width / len(headers)] * len(headers), repeatRows=1)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f2937")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -2), [colors.white, colors.HexColor("#f8fafc")]),
            ("BACKGROUND", (0, -1), (-1, -1), colors.HexColor("#fef3c7")),
            ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ]))
        story.extend([tbl, Spacer(1, 12)])

    o25_cnt, o25_pct = summary["o25"]
    o35_cnt, o35_pct = summary["o35"]
    o45_cnt, o45_pct = summary["o45"]
    tot = summary["total"]

    lines = [f"<b>MATCH SUMMARY: {safe_home} - {safe_away}</b>"]
    if tot:
        lines.extend([
            f"• <b>OVER 2.5 GOALS:</b> {o25_cnt}/{tot} ({o25_pct}%)",
            f"• <b>OVER 3.5 GOALS:</b> {o35_cnt}/{tot} ({o35_pct}%)",
            f"• <b>OVER 4.5 GOALS:</b> {o45_cnt}/{tot} ({o45_pct}%)",
            f"• <b>SIMILAR-MATCH GOAL AVG:</b> {summary['avg_goals']:.2f}",
        ])
    else:
        lines.append("• <b>SIMILAR-ODDS GOALS:</b> Unavailable (no valid same-league history matched).")

    if not str(primary_pick).startswith("LIVE MATCH"):
        lines.append(
            f"• <b>1X2 PROBABILITIES:</b> 1: {summary['p1']}% &nbsp;|&nbsp; X: {summary['px']}% &nbsp;|&nbsp; 2: {summary['p2']}%"
        )
    if summary.get("lambda_home") is not None:
        lines.append(
            f"• <b>DIXON–COLES MLE xG:</b> {summary['lambda_home']:.2f} – {summary['lambda_away']:.2f} "
            f"(rho={summary.get('rho', 0.0):+.3f})"
        )
    lines.append(f"• <b>PRIMARY EXPECTATION:</b> {xml_escape(str(primary_pick))} — {xml_escape(str(secondary_note))}")
    for line in lines:
        story.extend([Paragraph(line, styles["Normal"]), Spacer(1, 4)])

    if breakdown:
        story.extend([Spacer(1, 8), Paragraph("<b>1X2 Model Component Breakdown</b>", styles["Heading3"])])
        bh = list(breakdown[0].keys())
        bdata = [bh] + [[str(r.get(h, "-")) for h in bh] for r in breakdown]
        btbl = Table(bdata, repeatRows=1)
        btbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#334155")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), font_bold),
            ("FONTNAME", (0, 1), (-1, -1), font),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("ALIGN", (1, 0), (-1, -1), "CENTER"),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ]))
        story.append(btbl)

    doc.build(story)
    return buf.getvalue()



import math
import re
from datetime import datetime, timedelta, timezone

import streamlit as st


st.set_page_config(
    page_title="Analysis Room v2 | Calibrated 1X2 Analytics",
    page_icon="⚽",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Cached wrappers (keeps core src/ modules framework-agnostic and testable)
# ---------------------------------------------------------------------------
@st.cache_data(ttl=900, show_spinner=False)
def _cached_source_check():
    return check_primary_sources()


@st.cache_data(ttl=900, show_spinner=False)
def _cached_fixtures(league_name: str, date_yyyymmdd: str, date_iso: str):
    return fetch_fixtures_for_league(league_name, date_yyyymmdd, date_iso)


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_league_history_with_status(league_name: str):
    return fetch_historical_odds_for_league_with_status(league_name)


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_parse_uploaded_csv(raw_bytes: bytes, league_name: str):
    return parse_fduk_csv(raw_bytes.decode("utf-8-sig", errors="replace"), league_name, "uploaded")


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_global_history():
    return fetch_global_historical_pool()


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_teams(league_name: str):
    return fetch_all_teams_in_league(league_name)


@st.cache_data(ttl=3600, show_spinner=False)
def _cached_soccerstats(ss_code):
    return fetch_soccerstats_standings(ss_code)


@st.cache_data(ttl=86400, show_spinner=False)
def _cached_h2h_country(country: str):
    return fetch_h2h_archive_for_country(country)


@st.cache_data(ttl=300, show_spinner=False)
def _cached_team_news(date_iso: str, home_team: str, away_team: str):
    return fetch_automated_team_intelligence(date_iso, home_team, away_team)


@st.cache_data(ttl=3600, show_spinner=False, max_entries=16)
def _cached_calibration_snapshot(
    league_name: str,
    rows_key: tuple,
    model_id: str,
    dc_weight: float,
    elo_weight: float,
    prior_weight: float,
    ensemble_mode: str,
    dc_xi: float,
    sot_blend: float,
    use_venue_splits: bool,
):
    """Fit prequential calibration strictly on rows strictly before selected_date."""
    rows = [
        {
            "date": d,
            "season": s,
            "league": league_name,
            "home": h,
            "away": a,
            "ft": ft,
            "hst": hst,
            "ast": ast,
        }
        for d, s, h, a, ft, hst, ast in rows_key
    ]
    cfg = dict(DEFAULT_MODEL_CONFIG)
    cfg.update({
        "ensemble_dc_weight": dc_weight,
        "ensemble_elo_weight": elo_weight,
        "ensemble_prior_weight": prior_weight,
        "ensemble_mode": ensemble_mode,
        "dc_xi": dc_xi,
        "dc_sot_blend": sot_blend,
        "dc_use_venue_splits": use_venue_splits,
    })
    return walk_forward_backtest(
        rows,
        model_id=model_id,
        min_train=80,
        dc_refit_days=28,
        calibration_min_samples=120,
        calibration_refit_every=25,
        config=cfg,
    )


def _rows_to_cache_key(rows: list) -> tuple:
    return tuple(
        (
            str(r.get("date", "")),
            str(r.get("season", "")),
            str(r.get("home", "")),
            str(r.get("away", "")),
            str(r.get("ft", "")),
            r.get("hst"),
            r.get("ast"),
        )
        for r in rows
    )


# ---------------------------------------------------------------------------
# Header & Controls
# ---------------------------------------------------------------------------
st.title("⚽ Analysis Room v2")
st.caption(
    f"Build: `{APP_BUILD_ID}` · Bivariate Dixon–Coles MLE · Cross-Season Davidson Elo · "
    "Proper Multiclass Calibration · Automated Home/Draw/Away Bias Diagnostics"
)

hdr_c1, hdr_c2 = st.columns([1, 5])
if hdr_c1.button("↻ Refresh provider data", key="refresh_data"):
    st.cache_data.clear()
    st.rerun()

pending_date = st.session_state.pop("_pending_match_date_picker", None)
if pending_date is not None:
    st.session_state["match_date_picker"] = pending_date

hdr_c2.caption("Sources: Football-Data.co.uk (history), ESPN/SofaScore/Mackolik (fixtures & live odds), or local CSV upload.")

# Sidebar: Model Configuration & CSV Import
with st.sidebar:
    st.header("⚙️ Model Configuration")
    calibration_choice = st.selectbox(
        "Multiclass Calibration",
        options=["bias_temperature", "temperature", "none", "ovr_platt"],
        format_func=lambda k: {
            "bias_temperature": "Bias + Temperature Softmax (Recommended)",
            "temperature": "Temperature Scaling (1-param)",
            "none": "None (Raw probabilities)",
            "ovr_platt": "R8 One-vs-Rest Platt (Legacy A/B)",
        }[k],
        index=0,
    )
    use_venue_splits = st.checkbox(
        "Separate home/away DC strength splits",
        value=bool(DEFAULT_MODEL_CONFIG["dc_use_venue_splits"]),
        help="Off by default: shared attack/defence beat venue-split by -0.0107 Log Loss on League Two.",
    )
    ensemble_mode = st.selectbox("Pooling Method", ["log_pool", "linear_pool"], index=0)
    dc_xi = st.slider("Time-decay rate (ξ per day)", 0.0, 0.006, float(DEFAULT_MODEL_CONFIG["dc_xi"]), 0.0005, help="0.0019 ≈ 365-day half-life; 0.0038 ≈ 180-day half-life.")
    sot_blend = st.slider(
        "Shots-on-Target xG blend (M8_dc_sot)",
        0.0,
        0.65,
        float(DEFAULT_MODEL_CONFIG["dc_sot_blend"]),
        0.05,
        help="Uses HST/AST when present in Football-Data CSVs (gracefully 0.0 when absent). M8_dc_sot won Scottish Premiership at 0.95815 LL.",
    )
    dc_w = st.slider("Dixon–Coles MLE weight", 0.0, 1.0, float(DEFAULT_MODEL_CONFIG["ensemble_dc_weight"]), 0.05)
    elo_w = st.slider("Cross-season Davidson Elo weight", 0.0, 1.0, float(DEFAULT_MODEL_CONFIG["ensemble_elo_weight"]), 0.05)
    prior_w = st.slider("League outcome prior weight", 0.0, 0.30, float(DEFAULT_MODEL_CONFIG["ensemble_prior_weight"]), 0.01)
    apply_live_cal = st.checkbox(
        "Apply prequential calibration to live match",
        value=True,
        help="Applies cached chronological calibration when enough strictly prior matches are available; disable only for raw-model comparisons.",
    )

    st.divider()
    if st.button("Check SofaScore connectivity", key="check_sofa_btn"):
        ok = _cached_source_check().get("Sofascore", False)
        if ok:
            st.success("SofaScore endpoint reachable.")
        else:
            st.warning("SofaScore unreachable (offline or blocked). Football-Data / CSV upload still work.")

    st.divider()
    st.header("📂 Local CSV Import")
    st.caption("Optionally upload a Football-Data.co.uk style CSV (columns: Date, HomeTeam, AwayTeam, FTHG, FTAG, optional odds/shots) to augment or replace live downloads.")
    uploaded_csv = st.file_uploader("Upload League Historical CSV", type=["csv"], key="custom_csv_upload")
    h2h_uploaded_csv = st.file_uploader("Upload separate H2H CSV (date, league, home, ft, away)", type=["csv"], key="custom_h2h_upload")
    use_uploaded_only = st.checkbox("Use uploaded league CSV instead of web download", value=False)

# ---------------------------------------------------------------------------
# Date, League & Fixture Selection
# ---------------------------------------------------------------------------
with st.container(border=True):
    col_date, col_league = st.columns([1, 2])
    st.session_state.setdefault("match_date_picker", datetime.now(timezone.utc).date())
    selected_date = col_date.date_input("Match Date", key="match_date_picker")
    selected_league = col_league.selectbox("Select League (64 Global Competitions)", list(LEAGUES.keys()), index=0)

    next_col, hint_col = st.columns([1, 2])
    if next_col.button("➡️ Review next match", use_container_width=True):
        found_date = None
        found_fx = []
        with st.spinner("Searching upcoming fixtures..."):
            for offset in range(1, 31):
                cand = selected_date + timedelta(days=offset)
                fx_list = _cached_fixtures(selected_league, cand.strftime("%Y%m%d"), cand.strftime("%Y-%m-%d"))
                if fx_list:
                    found_date, found_fx = cand, fx_list
                    break
        if found_date is not None:
            st.session_state["_pending_match_date_picker"] = found_date
            st.session_state["next_match_notice"] = (
                f"Next fixture: {found_fx[0]['home']} vs {found_fx[0]['away']} on {found_date:%d %b %Y}."
            )
            st.rerun()
        else:
            st.session_state["next_match_notice"] = "No fixtures found in the next 30 days. Select teams manually below."
    if st.session_state.get("next_match_notice"):
        hint_col.caption(st.session_state.pop("next_match_notice"))

    date_yyyymmdd = selected_date.strftime("%Y%m%d")
    date_iso = selected_date.strftime("%Y-%m-%d")

    uploaded_rows = []
    if uploaded_csv is not None:
        uploaded_rows = _cached_parse_uploaded_csv(uploaded_csv.getvalue(), selected_league)
        st.info(f"Parsed **{len(uploaded_rows)}** valid league match rows from `{uploaded_csv.name}`.")

    h2h_uploaded_rows = []
    if h2h_uploaded_csv is not None:
        try:
            h2h_uploaded_rows = parse_h2h_csv(h2h_uploaded_csv.getvalue().decode("utf-8-sig", errors="replace"), selected_league)
            st.info(f"Parsed **{len(h2h_uploaded_rows)}** valid H2H rows from `{h2h_uploaded_csv.name}`. These are excluded from league-strength training.")
        except Exception as exc:
            st.warning(f"Could not parse H2H upload: {exc}")

    failed_seasons = []
    if use_uploaded_only and uploaded_rows:
        league_rows = uploaded_rows
        day_fixtures = []
    else:
        day_fixtures = _cached_fixtures(selected_league, date_yyyymmdd, date_iso)
        league_rows, failed_seasons = _cached_league_history_with_status(selected_league)
        if failed_seasons:
            st.warning(f"Failed or empty Football-Data seasons for **{selected_league}**: `{', '.join(failed_seasons)}`. Predictions use the remaining loaded seasons.")
        if uploaded_rows:
            league_rows = merge_h2h_history(league_rows, uploaded_rows)

    _, _, kind, ss_code = LEAGUES[selected_league]

    # Strict as-of-date cutoff: zero same-day or future data allowed!
    dated_prior_rows = [
        r for r in league_rows
        if parse_match_date(r.get("date")) is not None and parse_match_date(r.get("date")) < selected_date
    ]
    dated_prior_rows.sort(key=lambda r: (parse_match_date(r.get("date")), norm_name(r.get("home", "")), norm_name(r.get("away", ""))))

    # Cross-season Elo trained strictly on prior matches
    elo_tracker = CrossSeasonElo(
        k_factor=DEFAULT_MODEL_CONFIG["elo_k"],
        season_revert=DEFAULT_MODEL_CONFIG["elo_season_revert"],
        default_ha=DEFAULT_MODEL_CONFIG["elo_default_ha"],
        default_nu=DEFAULT_MODEL_CONFIG["elo_default_nu"],
    )
    for _, m, hg, ag in sanitize_match_rows(dated_prior_rows):
        elo_tracker.update(m["home"], m["away"], hg, ag, season=m.get("season"))
        elo_tracker.maybe_refit_params(refit_every=100)
    elo_tracker.maybe_refit_params(force=True)

    if dated_prior_rows:
        cur_matches = current_season_matches(dated_prior_rows, league_name=selected_league, kind=kind)
        standings = build_standings_from_matches(cur_matches, prior_venue_games=6.0, elo_ratings=elo_tracker.ratings)
    elif selected_date > datetime.now(timezone.utc).date():
        standings = _cached_soccerstats(ss_code)
    else:
        standings = []

    team_names = {}
    extra_teams = [] if (use_uploaded_only and uploaded_rows) else _cached_teams(selected_league)
    for name in (
        [t for fx in day_fixtures for t in (fx["home"], fx["away"])]
        + extra_teams
        + [r["Team"] for r in standings]
        + [t for r in dated_prior_rows[-200:] for t in (r.get("home", ""), r.get("away", ""))]
    ):
        if name:
            team_names.setdefault(norm_name(name), name)
    all_league_teams = sorted(team_names.values()) or ["Home Team", "Away Team"]

    fx_options = [fx["label"] for fx in day_fixtures] + ["✍️ Search / Select Any Teams in League"]
    chosen_label = st.selectbox(
        f"Available Matches on {selected_date:%d %b %Y} ({len(day_fixtures)} scheduled)",
        fx_options,
        index=0,
    )
    selected_fx = None if chosen_label == "✍️ Search / Select Any Teams in League" else day_fixtures[fx_options.index(chosen_label)]

    tc1, tc2 = st.columns(2)
    def_h = all_league_teams.index(selected_fx["home"]) if (selected_fx and selected_fx["home"] in all_league_teams) else 0
    def_a = all_league_teams.index(selected_fx["away"]) if (selected_fx and selected_fx["away"] in all_league_teams) else min(1, len(all_league_teams) - 1)
    home_team = tc1.selectbox("Home Team", all_league_teams, index=def_h)
    away_team = tc2.selectbox("Away Team", all_league_teams, index=def_a)

    if teams_equal(home_team, away_team):
        st.error("Choose two different teams before generating a prediction.")
        st.stop()

    if selected_fx and not (teams_equal(home_team, selected_fx["home"]) and teams_equal(away_team, selected_fx["away"])):
        selected_fx = None

# ---------------------------------------------------------------------------
# Fit v2 Models on Strictly Prior History
# ---------------------------------------------------------------------------
league_priors = compute_league_priors(
    dated_prior_rows,
    as_of_date=selected_date,
    xi=DEFAULT_MODEL_CONFIG["prior_xi"],
)
h_row = next((s for s in standings if teams_equal(home_team, s["Team"])), None)
a_row = next((s for s in standings if teams_equal(away_team, s["Team"])), None)

dc_mle = DixonColesMLE(
    xi=dc_xi,
    l2_strength=DEFAULT_MODEL_CONFIG["dc_l2_strength"],
    l2_venue_split=DEFAULT_MODEL_CONFIG["dc_l2_venue_split"],
    use_venue_splits=use_venue_splits,
    max_goals=DEFAULT_MODEL_CONFIG["dc_max_goals"],
    promoted_prior=DEFAULT_MODEL_CONFIG["dc_promoted_prior"],
    sot_blend=sot_blend,
    use_diagonal_inflation=DEFAULT_MODEL_CONFIG["dc_diagonal_inflation"],
).fit(dated_prior_rows, as_of_date=selected_date)

if dc_mle.fitted:
    dc_res = dc_mle.predict(home_team, away_team)
else:
    dc_res = multiplicative_dixon_coles_fallback(
        h_row,
        a_row,
        league_home_avg=league_priors["home_goals"],
        league_away_avg=league_priors["away_goals"],
        rho=0.0,
        max_goals=DEFAULT_MODEL_CONFIG["dc_max_goals"],
    )

elo_probs = elo_tracker.predict(home_team, away_team)
ensemble = predict_ensemble_1x2(
    dc_result=dc_res,
    elo_probs=elo_probs,
    league_prior_probs=league_priors["outcome_probs"],
    dc_weight=dc_w,
    elo_weight=elo_w,
    prior_weight=prior_w,
    mode=ensemble_mode,
)
raw_probs = ensemble["raw_probs"]

cal_obj = None
cal_applied = False
if apply_live_cal and calibration_choice != "none" and len(dated_prior_rows) >= DEFAULT_MODEL_CONFIG["calibration_min_samples"]:
    model_id_for_cal = {
        "bias_temperature": "M6_ensemble_bias_cal",
        "temperature": "M5_ensemble_temp_cal",
        "ovr_platt": "M7_ensemble_ovr_platt",
    }.get(calibration_choice, "M4_ensemble_raw")
    with st.spinner("Fitting prequential multiclass calibration from earlier matches..."):
        cal_bt = _cached_calibration_snapshot(
            selected_league,
            _rows_to_cache_key(dated_prior_rows),
            model_id_for_cal,
            dc_w,
            elo_w,
            prior_w,
            ensemble_mode,
            dc_xi,
            sot_blend,
            use_venue_splits,
        )
    if cal_bt:
        cal_obj = cal_bt.get("calibration_models", {}).get(selected_league)
        cal_applied = bool(cal_obj and cal_obj.get("calibrated"))

calibrated_probs = apply_calibrator(raw_probs, cal_obj) if cal_applied else raw_probs

# H2H is a separate, strictly pre-match feature with strong shrinkage.
h2h_all_rows = merge_h2h_history(league_rows, h2h_uploaded_rows)
h2h_adjusted_probs, h2h_info = apply_h2h_adjustment(
    calibrated_probs, h2h_all_rows, home_team, away_team, selected_date
)

# Odds inputs (strictly for market comparison & similar-odds goal table; NEVER 1X2 model inputs)
exp_total_goals = dc_res["lambda_home"] + dc_res["lambda_away"]
est_prices = estimate_odds_from_probs(h2h_adjusted_probs, exp_goals=exp_total_goals)
if selected_fx and selected_fx.get("has_live"):
    def_1, def_x, def_2 = selected_fx["ms1"], selected_fx["ms0"], selected_fx["ms2"]
    def_u25 = selected_fx.get("u25") or est_prices[3]
    def_o25 = selected_fx.get("o25") or est_prices[4]
else:
    def_1, def_x, def_2, def_u25, def_o25 = est_prices

with st.container(border=True):
    st.caption("Odds below are used for market comparison and similar-odds summaries only; they do not enter the 1X2 model probabilities.")
    oc1, oc2, oc3, oc4, oc5 = st.columns(5)
    ms1 = oc1.number_input("1", min_value=1.01, value=float(def_1), step=0.05)
    ms0 = oc2.number_input("X", min_value=1.01, value=float(def_x), step=0.05)
    ms2 = oc3.number_input("2", min_value=1.01, value=float(def_2), step=0.05)
    u25 = oc4.number_input("2.5 UNDER", min_value=1.01, value=float(def_u25), step=0.05)
    o25 = oc5.number_input("2.5 OVER", min_value=1.01, value=float(def_o25), step=0.05)
    sample_n = st.slider("Historical Similar-Odds Matches (Goal Summary)", 5, 50, 50, 5)

has_live = False
if selected_fx and selected_fx.get("has_live"):
    has_live = all(
        v is not None and math.isclose(float(a), float(v), abs_tol=0.001)
        for a, v in zip((ms1, ms0, ms2), (selected_fx["ms1"], selected_fx["ms0"], selected_fx["ms2"]))
    )

# Optional Match Intelligence & Team News
now_utc = datetime.now(timezone.utc)
historical_or_started = selected_date < now_utc.date() or bool(
    selected_fx and (selected_fx.get("completed") or selected_fx.get("in_progress"))
)
with st.expander("🧠 Match Intelligence & Team News (optional)", expanded=False):
    mi1, mi2 = st.columns(2)
    home_new_mgr = mi1.checkbox(f"{home_team}: new manager recently appointed")
    away_new_mgr = mi2.checkbox(f"{away_team}: new manager recently appointed")
    mi3, mi4 = st.columns(2)
    home_abs = mi3.number_input(f"{home_team}: key players unavailable", 0, 5, 0, 1)
    away_abs = mi4.number_input(f"{away_team}: key players unavailable", 0, 5, 0, 1)
    mi5, mi6 = st.columns(2)
    home_rest = mi5.number_input(f"{home_team}: days since last match", 0, 14, 5, 1)
    away_rest = mi6.number_input(f"{away_team}: days since last match", 0, 14, 5, 1)
    lineup_edge = st.slider("Confirmed line-up strength advantage (home − away)", -3.0, 3.0, 0.0, 0.5)
    xg1, xg2, xg3, xg4 = st.columns(4)
    hx_f = xg1.text_input(f"{home_team} xG for", placeholder="e.g. 1.45")
    hx_a = xg2.text_input(f"{home_team} xG against", placeholder="e.g. 1.10")
    ax_f = xg3.text_input(f"{away_team} xG for", placeholder="e.g. 1.30")
    ax_a = xg4.text_input(f"{away_team} xG against", placeholder="e.g. 1.35")
    if not historical_or_started:
        team_news = _cached_team_news(date_iso, home_team, away_team)
        if team_news.get("licence_required"):
            st.caption("Footy Ferret feed disabled (free licence excludes betting analysis; set `FOOTYFERRET_BETTING_LICENSE=1` if licensed).")
        elif team_news.get("available"):
            st.success(f"Team news available: {team_news.get('status')}")

match_context = {
    "home_new_manager": home_new_mgr,
    "away_new_manager": away_new_mgr,
    "home_key_absences": home_abs,
    "away_key_absences": away_abs,
    "home_rest_days": home_rest,
    "away_rest_days": away_rest,
    "lineup_edge": lineup_edge,
    "home_xgf": optional_float(hx_f),
    "home_xga": optional_float(hx_a),
    "away_xgf": optional_float(ax_f),
    "away_xga": optional_float(ax_a),
}

ctx_result = apply_match_intelligence(
    h2h_adjusted_probs,
    match_context,
    league_prior_probs=league_priors["outcome_probs"],
)
final_p1, final_px, final_p2 = ctx_result["probabilities"]

# Similar-odds goal summary (separate from 1X2 model)
target_odds = {"ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25}
similar = find_similar_matches(dated_prior_rows, target_odds, limit=sample_n)
sim_summary = summarize_similar_matches(similar)
sim_summary.update({
    "p1": final_p1,
    "px": final_px,
    "p2": final_p2,
    "lambda_home": dc_res["lambda_home"],
    "lambda_away": dc_res["lambda_away"],
    "rho": dc_res["rho"],
})

breakdown = list(ensemble["breakdown"])
if cal_applied:
    cp1, cpx, cp2 = fair_round_100(*(x * 100.0 for x in calibrated_probs))
    breakdown.append({
        "Component": f"Calibration ({calibration_choice})",
        "Weight": f"n={cal_obj.get('n', 0)}",
        "1": f"{cp1}%", "X": f"{cpx}%", "2": f"{cp2}%",
    })
if ctx_result["home_away_logit_shift"] != 0 or ctx_result["manager_uncertainty_applied"] or ctx_result["xg_context_used"]:
    breakdown.append({
        "Component": "Verified match-context adjustment",
        "Weight": "Post-process",
        "1": f"{final_p1}%", "X": f"{final_px}%", "2": f"{final_p2}%",
    })

# ---------------------------------------------------------------------------
# Prediction Card
# ---------------------------------------------------------------------------
with st.container(border=True):
    st.markdown(f"### ⚽ {home_team.upper()} – {away_team.upper()}")
    is_completed = bool(selected_fx and selected_fx.get("completed"))
    is_live = bool(selected_fx and selected_fx.get("in_progress") and not is_completed)

    if is_completed:
        hg, ag = int(selected_fx["home_score"]), int(selected_fx["away_score"])
        res_lbl, goal_lbl, tot_g = actual_match_summary(hg, ag)
        st.markdown(f"## {home_team} **{hg} – {ag}** {away_team}")
        c1, c2 = st.columns(2)
        c1.metric("Actual 1X2 result", res_lbl)
        c2.metric("Actual goals result", goal_lbl)
        primary_pick = f"ACTUAL RESULT: {res_lbl}; {goal_lbl}"
        secondary_note = f"Final score {hg}-{ag} ({tot_g} total goals)"
    elif is_live:
        st.warning("Match is in progress. Pre-match probabilities withheld because no in-play model is configured.")
        primary_pick = "LIVE MATCH — NO IN-PLAY MODEL"
        secondary_note = "Pre-match probabilities withheld."
    else:
        cal_badge = (
            f"🟢 CALIBRATED (`{calibration_choice}`, n={cal_obj.get('n', 0)})"
            if cal_applied
            else "🟡 RAW PROBABILITIES (insufficient calibration history or calibration disabled)"
        )
        st.caption(cal_badge)
        pc1, pc2, pc3 = st.columns(3)
        lg_p = league_priors["outcome_probs"]
        d1_pp = (ctx_result["probs"][0] - lg_p[0]) * 100.0
        dx_pp = (ctx_result["probs"][1] - lg_p[1]) * 100.0
        d2_pp = (ctx_result["probs"][2] - lg_p[2]) * 100.0
        pc1.metric(f"{home_team} win (1)", f"{final_p1}%", f"{d1_pp:+.1f} pp vs lg avg (exact {ctx_result['probs'][0]*100:.1f}%)")
        pc1.progress(final_p1 / 100.0)
        pc2.metric("Draw (X)", f"{final_px}%", f"{dx_pp:+.1f} pp vs lg avg (exact {ctx_result['probs'][1]*100:.1f}%)")
        pc2.progress(final_px / 100.0)
        pc3.metric(f"{away_team} win (2)", f"{final_p2}%", f"{d2_pp:+.1f} pp vs lg avg (exact {ctx_result['probs'][2]*100:.1f}%)")
        pc3.progress(final_p2 / 100.0)

        st.caption(
            f"**Dixon–Coles scoreline model:** xG **{dc_res['lambda_home']:.2f} – {dc_res['lambda_away']:.2f}** · "
            f"ρ = `{dc_res['rho']:+.3f}` · "
            f"diag. inflation `p_d` = `{dc_res.get('diagonal_inflation', 0.0):.3f}` · "
            f"Model O2.5: **{dc_res['p_o25']*100:.1f}%** · BTTS: **{dc_res['p_btts']*100:.1f}%** · "
            f"Top scores: {', '.join(f'{s} ({p}%)' for s, p in dc_res['top_scores'][:4])} · "
            f"Draw scores: {', '.join(f'{s} ({p}%)' for s, p in dc_res['draw_scorelines'])}"
        )
        if dc_mle.fitted:
            rh_disp = elo_tracker.get_rating(home_team)
            ra_disp = elo_tracker.get_rating(away_team)
            st.caption(
                f"**Model components:** DC-MLE `{dc_res['probs'][0]*100:.1f} / {dc_res['probs'][1]*100:.1f} / {dc_res['probs'][2]*100:.1f}%` · "
                f"Davidson Elo `{elo_probs[0]*100:.1f} / {elo_probs[1]*100:.1f} / {elo_probs[2]*100:.1f}%` "
                f"(`R_H={rh_disp:.0f}` vs `R_A={ra_disp:.0f}`) · "
                f"League prior `{lg_p[0]*100:.1f} / {lg_p[1]*100:.1f} / {lg_p[2]*100:.1f}%`"
            )
            st.caption(
                f"League history: **{len(dated_prior_rows)}** prior matches · "
                f"SoT used: **{dc_mle.sot_matches_used}** (`blend={sot_blend:.2f}`) · "
                f"Home goal ratio `exp(γ)` = **{math.exp(dc_mle.gamma):.3f}** · "
                f"Elo fitted HA = **{elo_tracker.ha:.1f} pts**, Davidson ν = **{elo_tracker.nu:.3f}** · "
                f"Solver: `{dc_mle.solver_used}`"
            )
        else:
            st.warning("Fewer than 20 prior matches in this league — using shrunk multiplicative Dixon–Coles fallback.")

        if has_live:
            mp = market_probability_comparison(target_odds)
            if mp:
                mc1, mc2, mc3 = st.columns(3)
                mc1.metric("Market Home (no vig)", f"{mp[0]:.1f}%", f"{ctx_result['probs'][0]*100 - mp[0]:+.1f} pp model")
                mc2.metric("Market Draw (no vig)", f"{mp[1]:.1f}%", f"{ctx_result['probs'][1]*100 - mp[1]:+.1f} pp model")
                mc3.metric("Market Away (no vig)", f"{mp[2]:.1f}%", f"{ctx_result['probs'][2]*100 - mp[2]:+.1f} pp model")

        outcomes_1x2 = [(f"{home_team} Win (1)", final_p1), ("Draw (X)", final_px), (f"{away_team} Win (2)", final_p2)]
        conf = classify_prediction_confidence([final_p1, final_px, final_p2])
        top_lbl, top_pct = max(outcomes_1x2, key=lambda x: x[1])
        primary_pick = top_lbl.upper()
        o25_pct = sim_summary["o25"][1]
        btts_pct = sim_summary["btts"][1]
        secondary_note = (
            f"Most likely: {top_lbl} ({top_pct}%) · {conf['level']} · "
            f"Similar-odds O2.5: {f'{o25_pct}%' if o25_pct is not None else 'N/A'} · "
            f"BTTS: {f'{btts_pct}%' if btts_pct is not None else 'N/A'}"
        )
        if conf["level"].startswith("Highly competitive"):
            st.warning(f"⚠️ {conf['level']} — {top_lbl} leads at {top_pct}% (gap {conf['gap']:.0f} pp).")
        else:
            st.info(f"**{conf['level']}**: {top_lbl} ({top_pct}%, lead {conf['gap']:.0f} pp).")
        # Transparent informational caution when recent form diverges from model leader (never alters probs)
        if h_row and a_row:
            _pts_map = {"W": 3, "D": 1, "L": 0}
            _hf = [_pts_map.get(ch, 0) for ch in str(h_row.get("Last 5", "")).split()]
            _af = [_pts_map.get(ch, 0) for ch in str(a_row.get("Last 5", "")).split()]
            if len(_hf) >= 3 and len(_af) >= 3:
                _h_pts, _a_pts = sum(_hf), sum(_af)
                if final_p1 > final_p2 and (_a_pts - _h_pts) >= 4:
                    st.caption(
                        f"ℹ️ Recent-form note (not weighted in 1X2): **{away_team}** has stronger Last 5 form "
                        f"({_a_pts} pts vs {_h_pts} pts for {home_team})."
                    )
                elif final_p2 > final_p1 and (_h_pts - _a_pts) >= 4:
                    st.caption(
                        f"ℹ️ Recent-form note (not weighted in 1X2): **{home_team}** has stronger Last 5 form "
                        f"({_h_pts} pts vs {_a_pts} pts for {away_team})."
                    )

# Build display rows for similar-odds goal table & exports
display_rows = list(sim_summary["table_rows"])
display_rows.append({
    "#": len(display_rows) + 1, "Date": date_iso, "Home": home_team, "Away": away_team,
    "1": f"{ms1:.2f}", "X": f"{ms0:.2f}", "2": f"{ms2:.2f}",
    "Book": selected_fx.get("odds_source", "Live") if has_live else "Estimate / Manual",
    "U 2.5": f"{u25:.2f}", "O 2.5": f"{o25:.2f}", "HT": "-",
    "FT": f"{selected_fx['home_score']}-{selected_fx['away_score']}" if is_completed else "-",
    "2.5 O/U": "-", "3.5 O/U": "-", "4.5 O/U": "-",
    "Odds Source": selected_fx.get("odds_source", "Live") if has_live else "Model estimate / manual",
})

# ---------------------------------------------------------------------------
# Tabs
# ---------------------------------------------------------------------------
tab_diag, tab_model, tab_table, tab_sim, tab_h2h, tab_export = st.tabs([
    "🧪 Backtest & Bias Diagnostics",
    "🎯 Model Breakdown",
    "🏆 Standings & Elo",
    "📊 Similar-Odds Goals",
    "⚔️ Head-to-Head",
    "⬇️ Export CSV / PDF",
])

with tab_diag:
    st.markdown("### Chronological Walk-Forward Validation & Bias Diagnostics")
    st.caption(
        "Every fixture on a calendar date is predicted strictly before any result from that date updates "
        "models, Elo, league priors, or calibrators. Zero same-day or future leakage."
    )
    bt_col1, bt_col2, bt_col3 = st.columns([1, 1, 1])
    bt_scope = bt_col1.radio("Evaluation scope", ["Selected league", "All coded leagues"], horizontal=True)
    dc_refit_days = bt_col2.number_input("DC-MLE refit cadence (days)", 7, 60, 28, 7)
    min_train = bt_col3.number_input("Warm-up matches per league", 40, 200, 80, 20)
    if bt_scope == "All coded leagues":
        st.caption("⚠️ All coded leagues evaluates ~30+ leagues (~50,000+ matches) and can take 1–2 minutes even with single-pass vectorized MLE. Start with **Selected league** for ~2–5 second results.")

    run_single = st.button("▶ Run Selected Model Backtest", type="primary")
    run_ablation = st.button("⚖️ Run Full Ablation (M0 Baseline R8 vs M1..M10)")

    if run_single or run_ablation:
        bt_pool = (
            league_rows
            if (bt_scope == "Selected league" or (use_uploaded_only and uploaded_rows))
            else _cached_global_history()
        )
        if not bt_pool:
            st.error("No historical match data available. Check network connectivity or upload a Football-Data CSV in the sidebar.")
        elif run_single:
            target_id = {
                "bias_temperature": "M6_ensemble_bias_cal",
                "temperature": "M5_ensemble_temp_cal",
                "none": "M4_ensemble_raw",
                "ovr_platt": "M7_ensemble_ovr_platt",
            }[calibration_choice]
            with st.spinner(f"Running walk-forward backtest for {target_id}..."):
                bt = walk_forward_backtest(
                    bt_pool,
                    model_id=target_id,
                    min_train=int(min_train),
                    dc_refit_days=int(dc_refit_days),
                    config={
                        "ensemble_dc_weight": dc_w,
                        "ensemble_elo_weight": elo_w,
                        "ensemble_prior_weight": prior_w,
                        "ensemble_mode": ensemble_mode,
                        "dc_xi": dc_xi,
                        "dc_sot_blend": sot_blend,
                        "dc_use_venue_splits": use_venue_splits,
                    },
                )
            if not bt:
                st.warning("Not enough valid dated matches for this warm-up threshold.")
            else:
                m1, m2, m3, m4, m5 = st.columns(5)
                m1.metric("Matches", bt["matches"])
                m2.metric("Accuracy", f"{bt['accuracy']:.2f}%", f"Macro F1 {bt['macro_f1']:.1f}%")
                m3.metric("Brier Score", f"{bt['brier']:.4f}", f"{bt['brier'] - bt['train_climatology']['brier']:+.4f} vs clim")
                m4.metric("Log Loss", f"{bt['log_loss']:.4f}", f"{bt['log_loss'] - bt['train_climatology']['log_loss']:+.4f} vs clim")
                m5.metric("RPS / ECE", f"{bt['rps']:.4f}", f"ECE {bt['ece']:.4f}")
                seg = bt.get("segment_diagnostics", {})
                if seg:
                    st.markdown("#### Home-underdog and close-match diagnostics")
                    st.caption(
                        "These segments test whether the model systematically undervalues home teams "
                        "when the away side has the higher predicted probability. They are diagnostics, "
                        "not automatic probability boosts."
                    )
                    st.dataframe(
                        [
                            {"Segment": "All home underdogs", **seg.get("home_underdog_segment", {})},
                            {"Segment": "Close matches (top-two gap ≤ 5 pp)", **seg.get("close_match_segment", {})},
                            {"Segment": "Close home underdogs", **seg.get("close_home_underdog_segment", {})},
                        ],
                        use_container_width=True,
                        hide_index=True,
                    )

                if bt.get("raw_metrics"):
                    rm = bt["raw_metrics"]
                    st.caption(
                        f"**Raw (pre-calibration):** Acc {rm['accuracy']:.2f}%, Brier {rm['brier']:.4f}, "
                        f"Log Loss {rm['log_loss']:.4f}, RPS {rm['rps']:.4f}, ECE {rm['ece']:.4f} · "
                        f"**Training-only climatology baseline:** Brier {bt['train_climatology']['brier']:.4f}, "
                        f"Log Loss {bt['train_climatology']['log_loss']:.4f}"
                    )

                st.markdown("#### Automated Home / Draw / Away Bias Diagnostics")
                flags = bt["bias"]["flags"]
                if not flags:
                    st.success("No moderate/severe probability or selection bias flags triggered on this evaluation sample.")
                else:
                    for fl in flags:
                        if fl["severity"] == "SEVERE":
                            st.error(f"[{fl['code']}] {fl['message']}")
                        elif fl["severity"] == "INFO":
                            st.info(f"[{fl['code']}] {fl['message']}")
                        else:
                            st.warning(f"[{fl['code']}] {fl['message']}")
                st.dataframe(bt["bias"]["outcomes"], use_container_width=True, hide_index=True)

                cc1, cc2 = st.columns(2)
                with cc1:
                    st.markdown("#### Precision / Recall / F1")
                    st.dataframe(bt["outcomes"], use_container_width=True, hide_index=True)
                with cc2:
                    st.markdown("#### 3×3 Confusion Matrix")
                    st.dataframe(bt["confusion"], use_container_width=True, hide_index=True)

                st.markdown("#### Per-Class Calibration Reliability Bins")
                for lbl in ("Home (1)", "Draw (X)", "Away (2)"):
                    st.markdown(f"**{lbl}**")
                    st.dataframe(bt["class_bins"][lbl], use_container_width=True, hide_index=True)

                if bt["leagues"]:
                    st.markdown("#### Per-League Breakdown")
                    st.dataframe(bt["leagues"], use_container_width=True, hide_index=True)

        elif run_ablation:
            ab_key = (
                bt_scope,
                selected_league if bt_scope == "Selected league" else "ALL",
                len(bt_pool),
                int(min_train),
                int(dc_refit_days),
                round(float(dc_xi), 5),
                round(float(sot_blend), 3),
                round(float(dc_w), 3),
                round(float(elo_w), 3),
                round(float(prior_w), 3),
                ensemble_mode,
                bool(use_venue_splits),
            )
            cached_ab = st.session_state.get("_last_ablation_cache")
            if cached_ab and cached_ab[0] == ab_key:
                ab = cached_ab[1]
            else:
                prog_bar = st.progress(0.0, text="Starting single-pass walk-forward ablation (M0..M10)...")
                def _on_prog(frac: float, msg: str):
                    prog_bar.progress(max(0.0, min(1.0, float(frac))), text=msg)
                ab = run_ablation_suite(
                    bt_pool,
                    min_train=int(min_train),
                    dc_refit_days=int(dc_refit_days),
                    progress_callback=_on_prog,
                    config={
                        "ensemble_dc_weight": dc_w,
                        "ensemble_elo_weight": elo_w,
                        "ensemble_prior_weight": prior_w,
                        "ensemble_mode": ensemble_mode,
                        "dc_xi": dc_xi,
                        "dc_sot_blend": sot_blend,
                        "dc_use_venue_splits": use_venue_splits,
                    },
                )
                prog_bar.empty()
                st.session_state["_last_ablation_cache"] = (ab_key, ab)
            v = ab["verdict"]
            if v.get("beats_baseline_brier_and_ll"):
                st.success(v["summary"])
            else:
                st.error(v["summary"])
            if v.get("sot_available"):
                st.caption("Shots-on-Target data detected (`HST/AST`): **`M8_dc_sot`** included in ablation.")
            else:
                st.caption("No Shots-on-Target columns (`HST/AST`) in loaded data: **`M8_dc_sot`** skipped.")
            if v.get("bootstrap_log_loss"):
                b_ll = v["bootstrap_log_loss"]
                b_br = v["bootstrap_brier"]
                st.caption(
                    f"**Paired bootstrap 95% CI vs M0_baseline_r8 (n={b_ll['n']}):** "
                    f"Δ Log Loss `{b_ll['mean_diff']:+.5f}` [`{b_ll['ci_low']:+.5f}`, `{b_ll['ci_high']:+.5f}`] · "
                    f"Δ Brier `{b_br['mean_diff']:+.5f}` [`{b_br['ci_low']:+.5f}`, `{b_br['ci_high']:+.5f}`]"
                )
            if v.get("best_on_market_subset"):
                ms = v["best_on_market_subset"]
                st.info(
                    f"**Sharp Closing Market Subset ({ms['matches']} matches):** "
                    f"`{v['best_model']}` Log Loss `{ms['model_log_loss']:.5f}` vs Market `{ms['market_log_loss']:.5f}` · "
                    f"Brier `{ms['model_brier']:.5f}` vs Market `{ms['market_brier']:.5f}`"
                )
            st.dataframe(ab["table"], use_container_width=True, hide_index=True)
            if ab.get("league_comparison"):
                st.markdown(
                    f"#### Per-League PASS / FAIL vs `M0_baseline_r8` "
                    f"({v.get('leagues_beating_m0', 0)} PASS / {v.get('leagues_losing_to_m0', 0)} FAIL)"
                )
                st.dataframe(ab["league_comparison"], use_container_width=True, hide_index=True)
            best_id = v.get("best_model")
            if best_id and best_id in ab["results"]:
                st.markdown(f"#### Detailed Bias & Confusion Matrix — Best by Log Loss: `{best_id}`")
                best_bt = ab["results"][best_id]
                st.dataframe(best_bt["bias"]["outcomes"], use_container_width=True, hide_index=True)
                st.dataframe(best_bt["confusion"], use_container_width=True, hide_index=True)

    with st.expander("🔬 Hyperparameter Grid Search (DC-MLE `ξ` & `L2`, Selected League Only)", expanded=False):
        st.caption("Evaluates chronological Log Loss across a 3×3 grid. Run only on a dedicated validation split to avoid overfitting.")
        if st.button("Run DC-MLE Grid Search", key="run_dc_tune"):
            if not league_rows:
                st.error("No league matches loaded.")
            else:
                with st.spinner("Running 3×3 chronological grid search..."):
                    tuned = tune_dc_hyperparams(league_rows, min_train=int(min_train), dc_refit_days=int(dc_refit_days))
                if tuned["best"]:
                    st.success(
                        f"Best: `dc_xi={tuned['best']['dc_xi']}`, `dc_l2_strength={tuned['best']['dc_l2_strength']}` "
                        f"(Log Loss `{tuned['best']['log_loss']:.5f}`, Brier `{tuned['best']['brier']:.5f}`)"
                    )
                    st.dataframe(tuned["grid"], use_container_width=True, hide_index=True)
                else:
                    st.warning("Not enough matches for tuning.")

with tab_model:
    st.markdown("#### 1X2 Model Component Breakdown (Zero Feature Double-Counting)")
    st.dataframe(breakdown, use_container_width=True, hide_index=True)
    if dc_mle.fitted:
        st.markdown("#### Fitted Dixon–Coles MLE Attack & Defence Ratings")
        st.caption("Attack > 0 means team scores above league average. Defence > 0 means team concedes below league average. Home/Away splits are hierarchically shrunk toward shared strength.")
        st.dataframe(dc_mle.team_strength_table(), use_container_width=True, hide_index=True)

with tab_table:
    if standings:
        if any("Overall stats proxy" in str(r.get("Venue Split Source", "")) for r in standings):
            st.warning("Venue-specific statistics unavailable from fallback source.")
        st.dataframe(standings, use_container_width=True, hide_index=True)
    else:
        st.info("No standings table available.")

with tab_sim:
    if sim_summary["total"]:
        st.write(
            f"Over 2.5 goals: **{sim_summary['o25'][0]}/{sim_summary['total']} ({sim_summary['o25'][1]}%)** · "
            f"Over 3.5: **{sim_summary['o35'][1]}%** · Over 4.5: **{sim_summary['o45'][1]}%** · "
            f"BTTS: **{sim_summary['btts'][1]}%** · Avg goals: **{sim_summary['avg_goals']:.2f}**"
        )
    else:
        st.info("No same-league historical matches with verified odds matched for similar-odds goal summaries.")
    st.dataframe(display_rows, use_container_width=True, hide_index=True)

with tab_h2h:
    h2h_base_rows = recent_h2h_matches(
        h2h_all_rows, home_team, away_team, before_date=selected_date
    )
    h2h_scope = "Loaded league history + separate H2H upload"
    ext = []
    country = selected_league.split(" - ", 1)[0].strip() if " - " in selected_league else ""
    if country and not (use_uploaded_only and uploaded_rows):
        refresh_h2h = st.button("↻ Refresh cross-division H2H archive", key="refresh_h2h_archive")
        if refresh_h2h:
            try:
                _cached_h2h_country.clear()
            except Exception:
                pass
        try:
            # Always attempt the archive lookup, not only when fewer than five
            # meetings exist in the selected league. Cross-division history can
            # contain useful older meetings even when current-league rows exist.
            ext = _cached_h2h_country(country) or []
            h2h_scope = f"{country} multi-division archive + uploaded H2H (up to 10 seasons)"
        except Exception as exc:
            st.warning(f"Automatic H2H archive lookup failed for {country}: {exc}")
            ext = []

    all_h2h_sources = merge_h2h_history(h2h_all_rows, ext)
    h2h_rows = recent_h2h_matches(
        all_h2h_sources, home_team, away_team, before_date=selected_date
    )[-20:]
    st.caption(
        f"Scope: {h2h_scope} (strictly before {selected_date:%d %b %Y}). "
        f"Loaded {len(h2h_base_rows)} selected-league/upload meetings; "
        f"archive returned {len(ext)} rows; {len(h2h_rows)} matching meetings shown. "
        "H2H enters 1X2 only through a capped, recency-weighted adjustment shrunk toward the calibrated model."
    )
    if h2h_rows:
        cols = [c for c in ("date", "league", "home", "ft", "away") if any(c in r for r in h2h_rows)]
        st.dataframe(
            [{c: r.get(c, "-") for c in cols} for r in reversed(h2h_rows)],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info(
            "No matching prior meetings were found. Check the team-name mapping, selected date, "
            "archive connectivity, or upload an H2H CSV using date, home, away and ft columns."
        )

with tab_export:
    ec1, ec2 = st.columns(2)
    ec1.download_button(
        "⬇️ Download Comparison Table (CSV)",
        data=convert_to_csv(display_rows),
        file_name=f"{home_team}_vs_{away_team}_{date_yyyymmdd}.csv",
        mime="text/csv",
        use_container_width=True,
    )
    pdf_bytes = generate_match_pdf(
        home_team=home_team,
        away_team=away_team,
        league_name=selected_league,
        match_date_str=selected_date.strftime("%d %b %Y"),
        display_rows=display_rows,
        summary=sim_summary,
        primary_pick=primary_pick,
        secondary_note=re.sub(r"\*+", "", secondary_note),
        breakdown=breakdown,
    )
    ec2.download_button(
        "📄 Download Match Report (PDF)",
        data=pdf_bytes,
        file_name=f"{home_team}_vs_{away_team}_{date_yyyymmdd}.pdf",
        mime="application/pdf",
        use_container_width=True,
    )


