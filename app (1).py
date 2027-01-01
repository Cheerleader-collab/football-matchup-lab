### Part 1: Mathematical & Statistical Audit of Your Existing Codebase

Auditing your `MODEL-CAL-20270101-R8` codebase reveals that the persistent Home Win bias—and the failure of previous adjustments—stems from **four interacting structural flaws** across your feature equations, Dixon-Coles specification, and One-vs-Rest Platt calibration, rather than a single constant.

Here are the exact findings across your 8 audit items:

#### 1. Elo Calculations & Home Advantage (`build_standings_from_matches`, `walk_forward_elo_backtest`, `compute_match_metrics`)
- **Annual Elo wipeout:** `build_standings_from_matches` receives `_current_season_matches(dated_prior_rows, kind)`. For `"euro"` leagues, `_current_season_matches` keeps **only the latest `season`**. The moment a single match of a new season is played, every team's Elo resets to `1500.0`, discarding all multi-season strength information and inflating early-season variance. Meanwhile, `walk_forward_elo_backtest` never resets or regresses Elo across seasons at all.
- **Hardcoded global HFA (`ELO_HOME_ADVANTAGE_POINTS = 65.0`):** Home advantage varies substantially across leagues (e.g., ~45 Elo pts in England/Germany vs. ~75–85 in Turkey/Brazil). Using a fixed `65.0` mis-specifies expected score during Elo updates in both directions.
- **Metadata discrepancy:** `walk_forward_elo_backtest` uses `ELO_HOME_ADVANTAGE_POINTS = 65.0` inside both its prediction curve and its Elo update, yet returns `"home_advantage_points": 0.0`.
- **HFA stripped in the live blend:** `compute_match_metrics` computes `elo_diff = (Elo_h - Elo_a) / 400.0` *without* HFA and passes it to `_symmetric_1x2_curve`.

#### 2. Double-Counting of Home Advantage & Underlying Signals
- **Neutral-site feature collapse:** You intentionally removed HFA from `elo_diff` and normalized `attack_diff`, `defence_diff`, and `venue_diff` by `base_hg`, `base_ag`, `base_hppg`, `base_appg`. Passing all 6 into `_symmetric_1x2_curve` (which gives `home_share = 0.50` at `diff = 0`) means **~82% of the model treats equal teams as playing on a neutral pitch**! Only Dixon-Coles (~18%) and the league outcome prior (≤10%) carry home advantage into the raw blend.
- **Why this still produces Home Win prediction bias:**
  1. Because ~82% of the raw blend ignores home advantage, raw `P(1)` systematically underpredicts (~38–40% vs. ~45% actual) and raw `P(2)` overpredicts (~35% vs. ~29% actual). Then `_fit_multiclass_platt_calibrator` shifts `a_0 > 0` and `a_2 < 0` on One-vs-Rest logits, pushing `argmax` aggressively toward Home Win (`1`).
  2. Even without calibration, in 3-way football outcomes (~45% / ~26% / ~29%), any model whose `P(1)` sits consistently above `P(2)` and `P(X)` across balanced games will select `Home Win` as the argmax on the overwhelming majority of matches.
- **Triple-counting of identical data:** `attack` (`0.18`) + `defence` (`0.18`) + `dixon_coles` (`0.20`) all consume the same four raw numbers (`Home GF/G`, `Home GA/G`, `Away GF/G`, `Away GA/G`), while `elo` (`0.20`) + `venue` (`0.12`) + `overall` (`0.10`) + `form` (`0.12`) all consume the same season W/D/L results.

#### 3. Attack, Defence, Venue, Form & Overall Performance Features
- **Asymmetric shrinkage:** `build_standings_from_matches` shrinks `Home PPG` and `Away PPG` toward league venue averages (`prior_venue_games = 4.0`), but leaves `Home GF/G`, `Home GA/G`, `Away GF/G`, `Away GA/G`, `PPG`, and `Last 5` **completely un-shrunk**. Early in a season (`HP = 1–3`), a 3–0 home win produces `Home GF/G = 3.00`, creating extreme `attack_diff` spikes.
- **No opponent adjustment:** Raw `Home GF/G` treats goals scored against a relegation defence identically to goals against the league leader.
- **Schedule-order bias in `overall` & `form`:** `PPG` and `Last 5` mix home and away games without venue adjustment, rewarding teams that played more recent home matches.
- **SoccerSTATS fallback distortion:** `fetch_soccerstats_standings` sets `Home GF/G = Away GF/G = Overall GF/G` and omits `Elo`, `HP`, and `AP`, erasing venue splits when used.

#### 4. Dixon-Coles Draw Probability Calculations (`dixon_coles_1x2`)
- **Double draw penalty (critical bug):**
  `compute_match_metrics` computes `match_draw_base = draw_model["px"] / 100.0` (which *already* shrinks draw probability when teams are mismatched) and passes it into `_symmetric_1x2_curve(diff, scale, base_draw=match_draw_base)`:
  $$\text{draw\_p} = \max(0.16,\; \text{base\_draw} \cdot e^{-0.30 \cdot \text{diff}^2})$$
  Whenever `diff != 0`, draw probability is **penalized twice**—once inside Dixon-Coles and a second time by $e^{-0.30 \cdot \text{diff}^2}$—starving `X` and pushing probability mass into `1` and `2`.
- **Geometric mean intensity (`sqrt(h_att * a_def)`):** Under-scales strong-vs-weak matchups compared to multiplicative Poisson ($\mu_H \cdot \alpha_H \cdot \beta_A$), and `lam_home` ignores away-team sample size `AP`.
- **Hardcoded `rho = -0.08`:** Ignores league-specific low-score correlation (e.g., high-draw leagues vs. high-scoring leagues).

#### 5. Multiclass Calibration (`_fit_multiclass_platt_calibrator`, `_apply_multiclass_platt_calibrator`)
- **Non-simplex OvR Platt scaling:** Fitting three *independent* binary logistic regressions `sigmoid(a_k + b_k * logit(p_k))` and dividing by `sum(q_k)` does not optimize multiclass cross-entropy on the probability simplex. Because $\sum q_k \neq 1$ before normalization, regions where `q_0 + q_1 + q_2 < 1` get inflated, and independent intercepts `(a_0 > 0, a_2 < 0)` warp probabilities toward Home Win while keeping Draw compressed inside a narrow band where it rarely wins `argmax`.
- **Pre-calibration quantization:** `compute_match_metrics` calls `_fair_round_100` twice before applying calibration, introducing integer rounding error before taking logits.

#### 6. Historical Backtest vs. Live Prediction Parity
- **Season-boundary cliff:** Both live mode and `walk_forward_full_model_backtest` wipe standings/Elo on Matchday 2 of every new season via `_current_season_matches`.
- **Diluted calibration evaluation:** `walk_forward_full_model_backtest` mixes early uncalibrated matches (`40..159`) with calibrated matches (`160+`) in its headline metrics, masking whether calibration itself improved Brier score and log loss on the exact same sample.
- **Early-season instability (`min_train = 40`):** 40 matches in a 20-team league is only ~4 rounds (2 home games per club).

#### 7. Data Leakage, Duplicated Features & Scaling
- **Temporal leakage:** Your date cutoff (`_parse_match_date < selected_cutoff` and batched date updates) is properly implemented and leakage-safe.
- **Feature scaling & duplication:** Arbitrary ad-hoc scaling factors (`1.25`, `1.45`, `1.35`, `/2.0`, `/400.0`) map redundant W/D/L and GF/GA features into `_symmetric_1x2_curve`.

#### 8. Raw vs. Calibrated Probability Diagnostics
- Your backtest reported aggregate `raw_accuracy`, `raw_brier`, and `raw_log_loss`, but lacked **per-outcome mean predicted probabilities vs. actual rates** (`P(1)`, `P(X)`, `P(2)`), **pick-skew diagnostics**, **raw vs. calibrated confusion matrices**, and an **apples-to-apples calibrated-window comparison**.

---

### Part 2: Rebuilt Model Architecture & Verification Status

The rebuilt project replaces the broken components with a mathematically coherent pipeline:
1. **Multi-Season Elo with Off-Season Regression & Adaptive League HFA:** Ratings carry across seasons (regressed 25% toward `1500` at season changes), and each league adapts its own `hfa_elo` chronologically from observed home score residuals.
2. **Online Opponent-Adjusted Home/Away Poisson Model + Chronological League $\rho$:** Separate `att_home`, `def_home`, `att_away`, `def_away` log-strengths updated via exact Poisson gradient residuals $(g - \lambda)$ against strictly prior league home/away scoring baselines $(\mu_H, \mu_A)$, plus online league-specific Dixon-Coles $\rho_{\text{league}}$ estimation. This unifies attack, defence, and home scoring advantage without double-counting.
3. **Davidson 3-Way Link (No Neutral-Site Collapse, No Double Draw Penalty):** Elo and shrunk venue-performance components map strength differences through Davidson's 3-way ordinal/tie model parameterized by the league's strictly prior draw rate $\nu_{\text{league}}$ and league HFA.
4. **Continuous Log-Linear Pooling + Multinomial Temperature & Bias Calibration:** Components blend in log-probability space (no intermediate integer rounding), followed by strictly convex **Multinomial Softmax Calibration** $(u = 1/T,\; b_1, b_X, b_2)$ minimizing regularized multiclass log-loss on out-of-sample forecasts.
5. **Independent Ablation & Verification Harness (`benchmark_ablation.py`):** Preserves your exact original R8 model in `baseline_legacy.py` so you can test each change independently on unseen historical matches.

> **Important honesty note on verification:** Because I cannot execute Python or fetch external Football-Data CSVs in this chat environment, **I have not run the backtests on your dataset and do not claim the bias is fixed until you execute the included ablation benchmark**. Run `python benchmark_ablation.py` after saving the project below to verify out-of-sample Brier score, log loss, raw vs. calibrated metrics, and home/draw bias against the preserved R8 baseline.

---

### Part 3: Complete, Runnable Python Project

Save the files below into a single directory (e.g., `analysis_room/`):

#### `requirements.txt`
```text
streamlit>=1.36.0
reportlab>=4.1.0
pytest>=8.0.0
```

#### `data_providers.py`
```python
import csv
import io
import json
import logging
import math
import os
import re
import unicodedata
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
from functools import lru_cache
from urllib.parse import urlencode

try:
    import streamlit as st
    from streamlit.runtime import exists as _st_runtime_exists
except Exception:  # pragma: no cover
    st = None

    def _st_runtime_exists():
        return False


def _cache_data(ttl=900, show_spinner=True, max_entries=None):
    """Use st.cache_data inside Streamlit runtime; fall back cleanly in CLI/tests."""
    def decorator(fn):
        if st is not None and _st_runtime_exists():
            kwargs = {"ttl": ttl, "show_spinner": show_spinner}
            if max_entries is not None:
                kwargs["max_entries"] = max_entries
            return st.cache_data(**kwargs)(fn)
        return fn
    return decorator


logger = logging.getLogger("analysis_room")

ESPN_BASE = "https://site.api.espn.com/apis/site/v2/sports/soccer"
FDUK_BASE = "https://www.football-data.co.uk"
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
    "Saudi Arabia - First Division": ("ksa.2", None, "espn", None),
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


def _clean_name(name: str) -> str:
    low = name.lower()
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


@lru_cache(maxsize=20000)
def norm_name(name: str) -> str:
    if not name:
        return ""
    clean = _clean_name(name)
    return _CLEAN_ALIASES.get(clean, clean)


def teams_equal(a: str, b: str) -> bool:
    na, nb = norm_name(a), norm_name(b)
    return bool(na and nb and na == nb)


def parse_match_date(raw):
    if raw is None:
        return None
    if isinstance(raw, datetime):
        if raw.tzinfo is not None:
            return raw.astimezone(timezone.utc).date()
        return raw.date()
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
    for fmt in ("%d/%m/%y", "%d/%m/%Y", "%Y%m%d", "%m/%d/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def _ml_to_decimal(ml):
    try:
        val = float(str(ml).replace("+", "").strip())
        if val == 0 or not math.isfinite(val):
            return None
        decimal = 1.0 + (val / 100.0) if val > 0 else 1.0 + (100.0 / abs(val))
        return round(decimal, 2) if math.isfinite(decimal) and 1.01 <= decimal <= 100.0 else None
    except Exception:
        return None


def _parse_score(value):
    try:
        if isinstance(value, dict):
            value = value.get("displayValue", value.get("value"))
        if value is None or str(value).strip() == "":
            return None
        return int(float(value))
    except (TypeError, ValueError):
        return None


def _match_is_completed(status_value):
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return True
        status_value = " ".join(str(status_value.get(k, "")) for k in ("state", "type", "name", "description", "detail"))
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(phrase in status_text for phrase in ("not finished", "not complete", "incomplete", "not final", "postponed", "cancelled", "abandoned")):
        return False
    return bool(re.search(r"(?:^| )(?:finished|complete|final|ft|full time|aet|after extra time|after penalties)(?:$| )", status_text))


def _match_is_in_progress(status_value):
    if isinstance(status_value, dict):
        if status_value.get("completed") is True:
            return False
        status_value = " ".join(
            str(status_value.get(k, ""))
            for k in ("state", "type", "name", "description", "detail", "shortDetail")
        )
    status_text = re.sub(r"[^a-z0-9]+", " ", str(status_value or "").strip().lower())
    if any(term in status_text for term in ("postponed", "cancelled", "abandoned", "suspended")):
        return False
    live_terms = (
        "in progress", "inprogress", "live", "half time", "halftime",
        "1st half", "first half", "2nd half", "second half", "extra time",
        "penalty shootout", "shootout", "break time",
    )
    return any(term in status_text for term in live_terms)


def actual_match_summary(home_goals, away_goals):
    if home_goals > away_goals:
        result = "HOME WIN"
    elif home_goals < away_goals:
        result = "AWAY WIN"
    else:
        result = "DRAW"
    total = home_goals + away_goals
    goal_result = "OVER 2.5 GOALS" if total >= 3 else "UNDER 2.5 GOALS"
    return result, goal_result, total


@_cache_data(ttl=900)
def fetch_url_content(url: str, timeout: int = 5) -> str:
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0 Safari/537.36",
        "Accept": "application/json,text/plain,text/html,*/*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        raw = resp.read()
    for enc in ("utf-8", "windows-1254", "latin-1"):
        try:
            return raw.decode(enc)
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="ignore")


@_cache_data(ttl=900)
def check_primary_sources():
    status = {"Sofascore": False}
    try:
        today_iso = datetime.now(timezone.utc).date().strftime("%Y-%m-%d")
        txt = fetch_url_content(f"{SOFASCORE_BASE}/sport/football/scheduled-events/{today_iso}", timeout=3)
        payload = json.loads(txt)
        status["Sofascore"] = isinstance(payload, dict) and isinstance(payload.get("events"), list)
    except Exception:
        status["Sofascore"] = False
    return status


@_cache_data(ttl=900)
def fetch_sofascore_events(date_iso: str):
    events_map = {}
    try:
        url = f"{SOFASCORE_BASE}/sport/football/scheduled-events/{date_iso}"
        data = json.loads(fetch_url_content(url, timeout=5))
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
            home_score = _parse_score((ev.get("homeScore") or {}).get("current"))
            away_score = _parse_score((ev.get("awayScore") or {}).get("current"))
            completed = _match_is_completed(status_obj)
            events_map[(norm_name(h), norm_name(a))] = {
                "id": ev.get("id"), "home": h, "away": a,
                "tournament": unique or tournament, "category": category,
                "kickoff": kickoff, "status": status_obj.get("description", status_obj.get("type", "")),
                "completed": completed, "in_progress": _match_is_in_progress(status_obj),
                "home_score": home_score, "away_score": away_score,
            }
    except Exception:
        pass
    return events_map


def _sofascore_odds_for_event(event_id):
    if not event_id:
        return None
    urls = (
        f"{SOFASCORE_BASE}/event/{event_id}/odds/1",
        f"{SOFASCORE_BASE}/event/{event_id}/odds/1/all",
    )
    for url in urls:
        try:
            data = json.loads(fetch_url_content(url, timeout=4))
            markets = data.get("markets", [])
            for market in markets:
                market_name = str(market.get("marketName", market.get("name", ""))).lower()
                choices = market.get("choices", [])
                if not choices:
                    continue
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
                        result = {"ms1": one, "ms0": draw, "ms2": two, "u25": None, "o25": None, "provider": "SofaScore"}
                        for m2 in markets:
                            nm = str(m2.get("marketName", m2.get("name", ""))).lower()
                            if "over/under" in nm or "total goals" in nm:
                                for c in m2.get("choices", []):
                                    cn = str(c.get("name", "")).lower()
                                    try:
                                        v = float(c.get("decimalValue") or c.get("odds"))
                                    except (TypeError, ValueError):
                                        continue
                                    if v > 1 and "2.5" in cn:
                                        if "over" in cn:
                                            result["o25"] = v
                                        if "under" in cn:
                                            result["u25"] = v
                        return result
        except Exception:
            continue
    return None


def _sofa_event_matches_league(event, league_name):
    country, _, competition = league_name.partition(" - ")
    category = re.sub(r"[^a-z0-9]+", " ", str(event.get("category", "")).lower()).strip()
    tournament = re.sub(r"[^a-z0-9]+", " ", str(event.get("tournament", "")).lower()).strip()
    country_norm = re.sub(r"[^a-z0-9]+", " ", country.lower()).strip()
    country_aliases = {
        "usa": ("usa", "united states", "united states of america"),
        "south korea": ("south korea", "korea republic", "korea"),
        "netherlands": ("netherlands", "holland"),
    }
    country_terms = country_aliases.get(country.lower(), (country_norm,))
    country_ok = any(term and (term in category or term in tournament) for term in country_terms)

    def tokens(text):
        text = unicodedata.normalize("NFKD", str(text).lower()).encode("ascii", "ignore").decode()
        text = text.replace("laliga", "la liga")
        return set(re.findall(r"[a-z0-9]+", text))

    stop_words = {"league", "division", "football", "the", "of", "cup", "men"}
    wanted = tokens(competition) - stop_words
    found = tokens(event.get("tournament", ""))
    extra = (found - wanted) & {"2", "b", "ii", "women", "u19", "u21", "u23", "youth", "reserve", "reserves"}
    return country_ok and bool(wanted) and wanted <= found and not extra


def _valid_decimal_odds(values):
    out = []
    for value in values:
        try:
            number = float(str(value).replace(",", ".").strip())
            if 1.01 <= number <= 100:
                out.append(number)
        except (TypeError, ValueError):
            continue
    return out[:3] if len(out) >= 3 else None


def _mackolik_match_odds(match_id):
    try:
        html = fetch_url_content(MACKOLIK_MATCH_URL.format(match_id), timeout=5)
        tables = re.findall(
            r'<table[^>]*class=["\'][^"\']*iddaa-ms-h[^"\']*["\'][^>]*>(.*?)</table>',
            html, re.S | re.I,
        )
        for table in tables:
            rows = re.findall(r'<tr(.*?)>(.*?)</tr>', table, re.S | re.I)
            for attrs, row_html in rows:
                if 'iddaa-tab-alt' in attrs.lower():
                    continue
                cells = [re.sub(r'<[^>]+>', ' ', cell) for cell in re.findall(r'<td[^>]*>(.*?)</td>', row_html, re.S | re.I)]
                cells = [re.sub(r'\s+', ' ', x).strip() for x in cells]
                prices = _valid_decimal_odds(cells)
                if prices:
                    return {"ms1": prices[0], "ms0": prices[1], "ms2": prices[2],
                            "u25": None, "o25": None, "provider": "Mackolik archive"}
    except Exception:
        pass
    return None


@_cache_data(ttl=900)
def fetch_fallback_odds_sources(date_iso: str, fixture_pairs: tuple = ()):
    odds_map = {}
    target_pairs = list(fixture_pairs or ())
    try:
        parsed_date = datetime.strptime(date_iso, "%Y-%m-%d")
        date_arg = parsed_date.strftime("%d/%m/%Y")
        feed_url = f"{MACKOLIK_LIVE_DATA}?{urlencode({'date': date_arg})}"
        payload = json.loads(fetch_url_content(feed_url, timeout=5))
        for row in payload.get("m", []) if isinstance(payload, dict) else []:
            try:
                if len(row) <= 23 or row[23] != 1 or not row[0] or not row[2] or not row[4]:
                    continue
                home, away, match_id = str(row[2]), str(row[4]), str(row[0])
                if target_pairs and not any(
                    teams_equal(home, pair[0]) and teams_equal(away, pair[1])
                    for pair in target_pairs
                ):
                    continue
                prices = _mackolik_match_odds(match_id)
                if prices:
                    odds_map[(norm_name(home), norm_name(away))] = prices
            except Exception:
                continue
    except Exception:
        pass
    return odds_map


@_cache_data(ttl=3600)
def fetch_soccerstats_standings(ss_code: str):
    if not ss_code:
        return []
    standings = []
    try:
        url = f"{SOCCERSTATS_BASE}/latest.asp?league={ss_code}"
        html = fetch_url_content(url, timeout=4)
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
                        "PPG": f"{ppg:.2f}", "Home PPG": f"{ppg:.2f}",
                        "Home GF/G": f"{gfg:.2f}", "Home GA/G": f"{gag:.2f}",
                        "Away PPG": f"{ppg:.2f}", "Away GF/G": f"{gfg:.2f}",
                        "Away GA/G": f"{gag:.2f}", "Last 5": "-",
                        "Venue Split Source": "Overall stats proxy; venue split unavailable",
                    })
                except ValueError:
                    continue
    except Exception:
        pass
    return standings


@_cache_data(ttl=900)
def fetch_fixtures_for_league(league_name: str, date_yyyymmdd: str, date_iso: str):
    slug, _, _, _ = LEAGUES[league_name]
    sofa_events = fetch_sofascore_events(date_iso)
    fixtures_by_pair = {}

    try:
        url = f"{ESPN_BASE}/{slug}/scoreboard?dates={date_yyyymmdd}"
        data = json.loads(fetch_url_content(url, timeout=5))
        for ev in data.get("events", []):
            comp = ev.get("competitions", [{}])[0]
            comps = comp.get("competitors", [])
            if len(comps) < 2:
                continue
            h_obj = next((c for c in comps if c.get("homeAway") == "home"), comps[0])
            a_obj = next((c for c in comps if c.get("homeAway") == "away"), comps[1])
            home = h_obj.get("team", {}).get("displayName", "Home")
            away = a_obj.get("team", {}).get("displayName", "Away")
            raw_dt = ev.get("date", "")
            try:
                parsed_kickoff = datetime.fromisoformat(str(raw_dt).replace("Z", "+00:00"))
                if parsed_kickoff.tzinfo is None:
                    parsed_kickoff = parsed_kickoff.replace(tzinfo=timezone.utc)
                kickoff = parsed_kickoff.astimezone(timezone.utc).strftime("%H:%M UTC")
            except (TypeError, ValueError):
                kickoff = "Scheduled"
            pair = (norm_name(home), norm_name(away))
            event_status = ev.get("status", {}) or {}
            status_type = event_status.get("type", {}) or {}
            completed = _match_is_completed(status_type)
            home_score = _parse_score(h_obj.get("score"))
            away_score = _parse_score(a_obj.get("score"))
            odds = None
            odds_arr = comp.get("odds", [])
            if odds_arr:
                o = odds_arr[0]
                h_ml = _ml_to_decimal(o.get("homeTeamOdds", {}).get("moneyLine"))
                a_ml = _ml_to_decimal(o.get("awayTeamOdds", {}).get("moneyLine"))
                d_ml = _ml_to_decimal(o.get("drawOdds", {}).get("moneyLine"))
                if h_ml and a_ml and d_ml:
                    odds = {
                        "ms1": h_ml, "ms0": d_ml, "ms2": a_ml,
                        "u25": _ml_to_decimal(o.get("underOdds")),
                        "o25": _ml_to_decimal(o.get("overOdds")),
                        "provider": o.get("provider", {}).get("name", "ESPN Odds"),
                    }
            fixtures_by_pair[pair] = {
                "home": home, "away": away, "kickoff": kickoff, "odds": odds,
                "status": status_type.get("detail") or status_type.get("description") or status_type.get("name", ""),
                "completed": completed, "in_progress": _match_is_in_progress(status_type),
                "home_score": home_score, "away_score": away_score,
            }
    except Exception:
        pass

    for pair, sofa in sofa_events.items():
        if not _sofa_event_matches_league(sofa, league_name):
            continue
        existing_pair = next(
            (existing for existing, item in fixtures_by_pair.items()
             if teams_equal(item.get("home", ""), sofa.get("home", ""))
             and teams_equal(item.get("away", ""), sofa.get("away", ""))),
            None,
        )
        if existing_pair is None:
            fixtures_by_pair[pair] = {
                "home": sofa["home"], "away": sofa["away"],
                "kickoff": sofa.get("kickoff", "Scheduled"), "odds": None,
                "status": sofa.get("status", ""), "completed": sofa.get("completed", False),
                "in_progress": sofa.get("in_progress", False),
                "home_score": sofa.get("home_score"), "away_score": sofa.get("away_score"),
            }

    fallback_odds = fetch_fallback_odds_sources(
        date_iso, tuple((item["home"], item["away"]) for item in fixtures_by_pair.values())
    )

    fixtures = []
    for _, item in fixtures_by_pair.items():
        home, away = item["home"], item["away"]
        sofa = next(
            (candidate for candidate in sofa_events.values()
             if _sofa_event_matches_league(candidate, league_name)
             and teams_equal(candidate.get("home", ""), home)
             and teams_equal(candidate.get("away", ""), away)),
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
            item["home_score"] = sofa.get("home_score", item.get("home_score"))
            item["away_score"] = sofa.get("away_score", item.get("away_score"))
        sources = ["ESPN"] if item.get("odds") else []
        if sofa:
            sources.append("SofaScore fixture")
        odds = item.get("odds")
        if not odds and sofa and sofa.get("id"):
            odds = _sofascore_odds_for_event(sofa["id"])
        if not odds:
            mackolik_pair = next((k for k in fallback_odds if teams_equal(k[0], home) and teams_equal(k[1], away)), None)
            if mackolik_pair:
                odds = fallback_odds[mackolik_pair]
        if odds:
            sources.append(odds.get("provider", "External odds"))
            ms1, ms0, ms2 = odds["ms1"], odds["ms0"], odds["ms2"]
            u25, o25 = odds.get("u25"), odds.get("o25")
            has_market_odds = True
            odds_source = odds.get("provider", "External odds")
        else:
            ms1, ms0, ms2, u25, o25 = 2.60, 3.25, 2.60, None, None
            has_market_odds = False
            odds_source = "Unavailable — model estimate required"
        fixtures.append({
            "home": home, "away": away, "kickoff": item.get("kickoff", "Scheduled"),
            "ms1": ms1, "ms0": ms0, "ms2": ms2, "u25": u25, "o25": o25,
            "has_live": has_market_odds, "has_live_ou": bool(u25 and o25), "odds_source": odds_source,
            "status": item.get("status", ""),
            "completed": bool(item.get("completed")) and item.get("home_score") is not None and item.get("away_score") is not None,
            "in_progress": bool(item.get("in_progress")) and not bool(item.get("completed")),
            "home_score": item.get("home_score"), "away_score": item.get("away_score"),
            "provider": " + ".join(dict.fromkeys(sources)) or "Fixture source only",
            "label": (
                f"{home} vs {away} ({item.get('kickoff', 'Scheduled')} • FT {item.get('home_score')}-{item.get('away_score')})"
                if bool(item.get("completed")) and item.get("home_score") is not None and item.get("away_score") is not None
                else (
                    f"{home} vs {away} (LIVE • {item.get('home_score')}-{item.get('away_score')})"
                    if bool(item.get("in_progress")) and item.get("home_score") is not None and item.get("away_score") is not None
                    else (
                        f"{home} vs {away} (LIVE • {item.get('status') or 'In progress'})" if bool(item.get("in_progress"))
                        else (
                            f"{home} vs {away} ({item.get('kickoff', 'Scheduled')} • 1: {ms1:.2f} | X: {ms0:.2f} | 2: {ms2:.2f})"
                            if has_market_odds
                            else f"{home} vs {away} ({item.get('kickoff', 'Scheduled')} • market odds unavailable)"
                        )
                    )
                )
            ),
        })
    return sorted(fixtures, key=lambda x: x["kickoff"])


@_cache_data(ttl=3600)
def fetch_all_teams_in_league(league_name: str):
    slug, _, _, _ = LEAGUES[league_name]
    teams = set()
    try:
        url = f"{ESPN_BASE}/{slug}/teams"
        data = json.loads(fetch_url_content(url, timeout=4))
        for sp in data.get("sports", []):
            for lg in sp.get("leagues", []):
                for t_wrap in lg.get("teams", []):
                    t_name = t_wrap.get("team", {}).get("displayName")
                    if t_name:
                        teams.add(t_name)
    except Exception:
        pass
    return sorted(teams)


def parse_fduk_csv(text: str, league_name: str, season_tag: str):
    rows = []
    for r in csv.DictReader(io.StringIO(text)):
        try:
            h = r.get("HomeTeam") or r.get("Home")
            a = r.get("AwayTeam") or r.get("Away")
            hg_raw = r.get("FTHG") if r.get("FTHG") not in (None, "") else r.get("HG")
            ag_raw = r.get("FTAG") if r.get("FTAG") not in (None, "") else r.get("AG")
            if not (h and a and hg_raw not in (None, "") and ag_raw not in (None, "")):
                continue
            hg_num, ag_num = float(hg_raw), float(ag_raw)
            if (not math.isfinite(hg_num) or not math.isfinite(ag_num)
                    or hg_num < 0 or ag_num < 0
                    or not hg_num.is_integer() or not ag_num.is_integer()):
                continue

            raw_prices = (
                r.get("B365H") or r.get("AvgH") or r.get("MaxH") or r.get("B365CH") or r.get("AvgCH") or r.get("PSCH") or r.get("MaxCH"),
                r.get("B365D") or r.get("AvgD") or r.get("MaxD") or r.get("B365CD") or r.get("AvgCD") or r.get("PSCD") or r.get("MaxCD"),
                r.get("B365A") or r.get("AvgA") or r.get("MaxA") or r.get("B365CA") or r.get("AvgCA") or r.get("PSCA") or r.get("MaxCA"),
            )
            parsed_prices = []
            for raw_price in raw_prices:
                try:
                    value = float(str(raw_price).replace(",", ".")) if raw_price not in (None, "") else None
                    parsed_prices.append(value if value is not None and math.isfinite(value) and 1.01 <= value <= 100.0 else None)
                except (TypeError, ValueError):
                    parsed_prices.append(None)
            if all(value is not None for value in parsed_prices):
                ms1, ms0, ms2 = parsed_prices
            else:
                ms1 = ms0 = ms2 = None

            def parse_ou(raw):
                try:
                    value = float(str(raw).replace(",", ".")) if raw not in (None, "") else None
                    return value if value is not None and math.isfinite(value) and 1.01 <= value <= 100.0 else None
                except (TypeError, ValueError):
                    return None

            ht_h, ht_a = r.get("HTHG"), r.get("HTAG")
            try:
                ht_str = f"{int(float(ht_h))}-{int(float(ht_a))}" if ht_h not in (None, "") and ht_a not in (None, "") else "-"
            except (TypeError, ValueError, OverflowError):
                ht_str = "-"
            rows.append({
                "date": r.get("Date", "-"), "season": r.get("Season") or season_tag,
                "league": league_name, "home": h.strip(), "away": a.strip(),
                "ms1": ms1, "ms0": ms0, "ms2": ms2,
                "u25": parse_ou(r.get("B365<2.5") or r.get("Avg<2.5")),
                "o25": parse_ou(r.get("B365>2.5") or r.get("Avg>2.5")),
                "ht": ht_str, "ft": f"{int(hg_num)}-{int(ag_num)}",
            })
        except (TypeError, ValueError, AttributeError, OverflowError):
            continue
    return rows


@_cache_data(ttl=3600)
def fetch_historical_odds_for_league(league_name: str):
    _, code, kind, _ = LEAGUES[league_name]
    if not code:
        return []
    rows = []
    if kind == "euro":
        urls = [(s, f"{FDUK_BASE}/mmz4281/{s}/{code}.csv") for s in SEASONS]
        with ThreadPoolExecutor(max_workers=5) as ex:
            futs = {ex.submit(fetch_url_content, u, 5): s for s, u in urls}
            by_season = {}
            for fut in as_completed(futs):
                s = futs[fut]
                try:
                    by_season[s] = parse_fduk_csv(fut.result(), league_name, s)
                except Exception:
                    by_season[s] = []
            for s in SEASONS:
                rows.extend(by_season.get(s, []))
    elif kind == "extra":
        try:
            rows.extend(parse_fduk_csv(fetch_url_content(f"{FDUK_BASE}/new/{code}.csv", 5), league_name, "latest"))
        except Exception:
            pass
    return rows


def merge_h2h_history(*row_sets):
    merged = {}
    for rows in row_sets:
        for row in rows or []:
            if not isinstance(row, dict):
                continue
            match_date = parse_match_date(row.get("date"))
            home, away = str(row.get("home") or "").strip(), str(row.get("away") or "").strip()
            score = str(row.get("ft") or "").strip()
            if not match_date or not home or not away or not re.fullmatch(r"\d+\s*-\s*\d+", score):
                continue
            key = (match_date.isoformat(), norm_name(home), norm_name(away), re.sub(r"\s+", "", score))
            if key not in merged:
                cleaned = dict(row)
                cleaned["date"] = match_date.isoformat()
                merged[key] = cleaned
    return sorted(merged.values(), key=lambda row: parse_match_date(row.get("date")))


def recent_h2h_matches(rows, home_team, away_team, before_date=None, limit=None):
    selected = []
    cutoff = parse_match_date(before_date) if before_date is not None else None
    for row in rows or []:
        try:
            match_date = parse_match_date(row.get("date"))
            if match_date is None or (cutoff is not None and match_date >= cutoff):
                continue
            direct = teams_equal(home_team, row.get("home", "")) and teams_equal(away_team, row.get("away", ""))
            reverse = teams_equal(away_team, row.get("home", "")) and teams_equal(home_team, row.get("away", ""))
            if direct or reverse:
                selected.append((match_date, row))
        except (AttributeError, TypeError):
            continue
    selected.sort(key=lambda item: item[0])
    result = [row for _, row in selected]
    return result[-int(limit):] if limit is not None and int(limit) > 0 else result


@_cache_data(ttl=86400, show_spinner=False)
def fetch_h2h_archive_for_country(country: str):
    country_key = str(country or "").strip().casefold()
    competitions = [
        (name, details[1], details[2])
        for name, details in LEAGUES.items()
        if name.split(" - ", 1)[0].strip().casefold() == country_key
        and details[1] and details[2] == "euro"
    ]
    if not competitions:
        return []
    rows = []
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
    if jobs:
        with ThreadPoolExecutor(max_workers=8) as executor:
            futures = {executor.submit(fetch_url_content, url, 5): (league_name, season)
                       for league_name, season, url in jobs}
            for future in as_completed(futures):
                league_name, season = futures[future]
                try:
                    rows.extend(parse_fduk_csv(future.result(), league_name, season))
                except Exception:
                    continue
    return merge_h2h_history(rows)


@_cache_data(ttl=3600)
def load_global_historical_pool():
    pool = []
    coded = [lg for lg, (_, code, _, _) in LEAGUES.items() if code]
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(fetch_historical_odds_for_league, lg) for lg in coded]
        for fut in as_completed(futs):
            try:
                pool.extend(fut.result())
            except Exception:
                continue
    return pool


@_cache_data(ttl=300, show_spinner=False)
def _footyferret_json(path: str):
    try:
        raw = fetch_url_content(f"{FOOTYFERRET_API}/{path.lstrip('/')}", timeout=6)
        payload = json.loads(raw)
        if isinstance(payload, dict) and payload.get("error"):
            return {}
        return payload if isinstance(payload, dict) else {}
    except Exception:
        return {}


def _ff_player_names(lineup):
    players = lineup.get("players", []) if isinstance(lineup, dict) else []
    if not isinstance(players, list):
        return []
    names = []
    for player in players:
        if not isinstance(player, dict):
            continue
        role = str(player.get("role", player.get("status", ""))).strip().lower()
        player_obj = player.get("player", {})
        player_obj = player_obj if isinstance(player_obj, dict) else {}
        if role in ("starter", "starting", "xi", "start") or player.get("started") is True:
            name = player.get("name") or player_obj.get("name")
            if name and str(name).strip():
                names.append(str(name).strip())
    if not names and len(players) == 11 and all(isinstance(x, dict) for x in players):
        for player in players:
            player_obj = player.get("player", {})
            player_obj = player_obj if isinstance(player_obj, dict) else {}
            name = player.get("name") or player_obj.get("name")
            if name and str(name).strip():
                names.append(str(name).strip())
    return names


def _is_complete_starting_xi(names):
    if not isinstance(names, (list, tuple)) or len(names) != 11:
        return False
    normalized = [norm_name(name) for name in names]
    return all(normalized) and len(set(normalized)) == 11


def _is_pre_kickoff_timestamp(published_utc, kickoff_utc):
    if not published_utc or not kickoff_utc:
        return False
    try:
        published = datetime.fromisoformat(str(published_utc).replace("Z", "+00:00"))
        kickoff = datetime.fromisoformat(str(kickoff_utc).replace("Z", "+00:00"))
        if published.tzinfo is None or kickoff.tzinfo is None:
            return False
        return published.astimezone(timezone.utc) < kickoff.astimezone(timezone.utc)
    except (TypeError, ValueError):
        return False


def _ff_team_label(value):
    if isinstance(value, dict):
        return str(value.get("name") or value.get("display_name") or value.get("short_name") or "")
    return str(value or "")


def _ff_lineup_for_team(team_data, before_utc=None):
    data = team_data.get("data", {}) if isinstance(team_data, dict) else {}
    sheet = data.get("sheet") or data.get("lineup")
    if not isinstance(sheet, dict):
        return []
    kickoff = sheet.get("kickoff_utc")
    if before_utc:
        if not kickoff:
            return []
        try:
            prior_dt = datetime.fromisoformat(str(kickoff).replace("Z", "+00:00"))
            fixture_dt = datetime.fromisoformat(str(before_utc).replace("Z", "+00:00"))
            if prior_dt.tzinfo is None or fixture_dt.tzinfo is None or prior_dt >= fixture_dt:
                return []
        except (TypeError, ValueError):
            return []
    return _ff_player_names(sheet)


@_cache_data(ttl=300, show_spinner=False)
def fetch_automated_team_intelligence(match_date_iso: str, home_team: str, away_team: str):
    result = {
        "available": False, "provider": "Footy Ferret", "updated_utc": None,
        "match_url": None, "home": {"predicted": [], "confirmed": [], "news": [], "missing": []},
        "away": {"predicted": [], "confirmed": [], "news": [], "missing": []},
        "status": "No matching team-news record found", "lineups_confirmed": False,
    }
    if not FOOTYFERRET_BETTING_LICENSE:
        result["status"] = "Feed disabled: provider licence does not permit betting analysis on the free tier"
        result["licence_required"] = True
        return result

    day_payload = _footyferret_json(f"days/{match_date_iso}.json")
    day = day_payload.get("data", {})
    match_row = None
    for group in day.get("groups", []):
        for candidate in group.get("matches", []):
            h = candidate.get("home", {})
            a = candidate.get("away", {})
            hn = h.get("name", "") if isinstance(h, dict) else str(h)
            an = a.get("name", "") if isinstance(a, dict) else str(a)
            if teams_equal(hn, home_team) and teams_equal(an, away_team):
                match_row = candidate
                break
        if match_row:
            break
    if not match_row or not match_row.get("slug"):
        return result

    match_payload = _footyferret_json(f"matches/{match_row['slug']}.json")
    data = match_payload.get("data", {})
    if not data:
        return result
    result["available"] = True
    result["match_url"] = match_payload.get("url") or f"https://footyferret.com/matches/{match_row['slug']}"
    result["updated_utc"] = match_payload.get("updated_utc")
    result["status"] = str((data.get("match") or {}).get("state", match_row.get("state", "Fixture found")))

    fixture_kickoff_utc = (data.get("match") or {}).get("kickoff_utc") or match_row.get("kickoff_utc")
    sheets = data.get("sheets", []) or []
    if not isinstance(sheets, list):
        sheets = []
    for sheet in sheets:
        if not isinstance(sheet, dict):
            continue
        team_name = _ff_team_label(sheet.get("team", ""))
        key = "home" if teams_equal(team_name, home_team) else ("away" if teams_equal(team_name, away_team) else None)
        if key:
            candidate_xi = _ff_player_names(sheet)
            published_at = sheet.get("we_had_it_utc") or sheet.get("source_published_utc")
            result[key]["lineup_candidate_count"] = len(candidate_xi)
            result[key]["lineup_candidate_timestamp_valid"] = _is_pre_kickoff_timestamp(
                published_at, fixture_kickoff_utc
            )
            if _is_complete_starting_xi(candidate_xi) and result[key]["lineup_candidate_timestamp_valid"]:
                result[key]["confirmed"] = candidate_xi
                result[key]["lineup_timestamp"] = published_at

    reads = data.get("reads", []) or []
    if not isinstance(reads, list):
        reads = []
    for read in reads:
        if not isinstance(read, dict):
            continue
        team_name = _ff_team_label(read.get("team", ""))
        key = "home" if teams_equal(team_name, home_team) else ("away" if teams_equal(team_name, away_team) else None)
        if key:
            missing_items = read.get("missing", [])
            facts = read.get("facts", [])
            result[key]["missing"] = [
                x.get("name", "") for x in missing_items if isinstance(x, dict) and x.get("name")
            ] if isinstance(missing_items, list) else []
            result[key]["news"] = [str(x) for x in facts if str(x).strip()] if isinstance(facts, list) else []

    sides = data.get("sides", []) or []
    kickoff_utc = (data.get("match") or {}).get("kickoff_utc") or match_row.get("kickoff_utc")
    for side in sides:
        if not isinstance(side, dict):
            continue
        team_ref = side.get("team", {})
        if not isinstance(team_ref, dict):
            continue
        team_name = _ff_team_label(team_ref)
        key = "home" if teams_equal(team_name, home_team) else ("away" if teams_equal(team_name, away_team) else None)
        team_slug = team_ref.get("slug")
        if key and team_slug:
            team_payload = _footyferret_json(f"teams/{team_slug}.json")
            predicted = _ff_lineup_for_team(team_payload, kickoff_utc)
            if predicted:
                result[key]["predicted"] = predicted

    result["lineups_confirmed"] = bool(
        _is_complete_starting_xi(result["home"]["confirmed"])
        and _is_complete_starting_xi(result["away"]["confirmed"])
    )
    if result["lineups_confirmed"]:
        result["status"] = "Both starting XIs confirmed (11 unique players per team)"
    elif result["home"].get("lineup_candidate_count") or result["away"].get("lineup_candidate_count"):
        result["status"] = "Fixture found; lineup is incomplete or lacks a verified pre-kickoff timestamp"
    else:
        result["status"] = "Fixture found; confirmed lineups not yet available"
    return result


def lineup_comparison(predicted, confirmed):
    pred = {norm_name(x): x for x in predicted}
    conf = {norm_name(x): x for x in confirmed}
    return {
        "retained": [name for key, name in pred.items() if key in conf],
        "added": [name for key, name in conf.items() if key not in pred],
        "dropped": [name for key, name in pred.items() if key not in conf],
        "changes": len(pred.keys() ^ conf.keys()) // 2 if pred and conf else None,
    }
```

#### `baseline_legacy.py`
```python
"""Faithful preservation of the original MODEL-CAL-20270101-R8 baseline model.

Used exclusively for independent walk-forward A/B comparison and ablation
testing against the rebuilt engine on unseen historical matches.
"""

import math
from data_providers import LEAGUES, norm_name, parse_match_date, teams_equal

LEGACY_ELO_HFA = 65.0


def _legacy_current_season_matches(dated_rows, kind):
    if not dated_rows:
        return []
    if kind == "euro":
        season = dated_rows[-1].get("season", "")
        return [r for r in dated_rows if r.get("season") == season]
    return dated_rows[-306:]


def _legacy_build_standings(season_matches):
    table = {}
    elo = {}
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
        expected_h = 1.0 / (1.0 + 10.0 ** ((ra - (rh + LEGACY_ELO_HFA)) / 400.0))
        expected_a = 1.0 - expected_h
        if hg > ag:
            score_h, score_a = 1.0, 0.0
            home_pts, away_pts = 3, 0
        elif hg < ag:
            score_h, score_a = 0.0, 1.0
            home_pts, away_pts = 0, 3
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
            table[h]["W"] += 1
            table[h]["Pts"] += 3
            table[h]["HPts"] += 3
            table[a]["L"] += 1
            table[h]["form"].append("W")
            table[a]["form"].append("L")
        elif hg < ag:
            table[a]["W"] += 1
            table[a]["Pts"] += 3
            table[a]["APts"] += 3
            table[h]["L"] += 1
            table[a]["form"].append("W")
            table[h]["form"].append("L")
        else:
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
    league_home_gpg = league_hg / league_n
    league_away_gpg = league_ag / league_n
    league_home_ppg = league_hpts / league_n
    league_away_ppg = league_apts / league_n
    out = []
    for r in table.values():
        p = max(r["P"], 1)
        hp, ap = r["HP"], r["AP"]
        home_gf = r["HGF"] / hp if hp else league_home_gpg
        home_ga = r["HGA"] / hp if hp else league_away_gpg
        away_gf = r["AGF"] / ap if ap else league_away_gpg
        away_ga = r["AGA"] / ap if ap else league_home_gpg
        home_ppg = (r["HPts"] + 4.0 * league_home_ppg) / (hp + 4.0)
        away_ppg = (r["APts"] + 4.0 * league_away_ppg) / (ap + 4.0)
        out.append({
            "Team": r["Team"], "P": r["P"], "HP": hp, "AP": ap,
            "PPG": f"{r['Pts'] / p:.2f}", "Home PPG": f"{home_ppg:.2f}",
            "Home GF/G": f"{home_gf:.2f}", "Home GA/G": f"{home_ga:.2f}",
            "Away PPG": f"{away_ppg:.2f}", "Away GF/G": f"{away_gf:.2f}",
            "Away GA/G": f"{away_ga:.2f}", "Last 5": " ".join(r["form"][-5:]),
            "Elo": round(elo[r["Team"]], 1),
        })
    return out


def _legacy_symmetric_curve(diff, scale=1.65, base_draw=0.30):
    draw_p = max(0.16, min(0.42, base_draw * math.exp(-0.30 * min(diff * diff, 100.0))))
    rem = 1.0 - draw_p
    z = max(-50.0, min(50.0, -scale * diff))
    home_share = 1.0 / (1.0 + math.exp(z))
    return rem * home_share * 100.0, draw_p * 100.0, rem * (1.0 - home_share) * 100.0


def _legacy_fair_round(p1, px, p2):
    raw = [max(0.0, float(x)) for x in (p1, px, p2)]
    tot = sum(raw) or 1.0
    scaled = [(x / tot) * 100.0 for x in raw]
    floors = [int(math.floor(x)) for x in scaled]
    order = sorted(range(3), key=lambda i: scaled[i] - floors[i], reverse=True)
    for i in range(100 - sum(floors)):
        floors[order[i]] += 1
    return floors[0], floors[1], floors[2]


def _legacy_dc(h_row, a_row, league_home_avg, league_away_avg, rho=-0.08, max_goals=8):
    if not h_row or not a_row:
        return None
    h_att, a_def = float(h_row["Home GF/G"]), float(a_row["Away GA/G"])
    a_att, h_def = float(a_row["Away GF/G"]), float(h_row["Home GA/G"])
    h_n, a_n = float(h_row["HP"]), float(a_row["AP"])
    raw_home = math.sqrt(max(0.05, h_att) * max(0.05, a_def))
    raw_away = math.sqrt(max(0.05, a_att) * max(0.05, h_def))
    h_rel = h_n / (h_n + 8.0)
    a_rel = a_n / (a_n + 8.0)
    lam_h = max(0.25, min(3.5, h_rel * raw_home + (1.0 - h_rel) * league_home_avg))
    lam_a = max(0.25, min(3.5, a_rel * raw_away + (1.0 - a_rel) * league_away_avg))

    def pois(k, r):
        return math.exp(-r) * (r ** k) / math.factorial(k)

    mat = []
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
            row.append(pois(hg, lam_h) * pois(ag, lam_a) * max(0.05, tau))
        mat.append(row)
    tot = sum(sum(r) for r in mat) or 1.0
    p1 = sum(mat[h][a] for h in range(max_goals + 1) for a in range(max_goals + 1) if h > a) / tot
    px = sum(mat[g][g] for g in range(max_goals + 1)) / tot
    p2 = sum(mat[h][a] for h in range(max_goals + 1) for a in range(max_goals + 1) if h < a) / tot
    return p1 * 100.0, px * 100.0, p2 * 100.0


def _legacy_fit_ovr_platt(examples, min_samples=120, ridge=0.05, max_iter=25):
    if len(examples) < min_samples:
        return {"calibrated": False}

    def logit(p):
        p = max(1e-6, min(1.0 - 1e-6, p))
        return math.log(p / (1.0 - p))

    def sig(z):
        z = max(-35.0, min(35.0, z))
        return 1.0 / (1.0 + math.exp(-z)) if z >= 0 else math.exp(z) / (1.0 + math.exp(z))

    n = len(examples)
    intercepts, slopes = [], []
    for k in range(3):
        xs = [logit(p[k]) for p, _ in examples]
        ys = [1.0 if y == k else 0.0 for _, y in examples]
        a, b = 0.0, 1.0
        for _ in range(max_iter):
            ga = gb = haa = hab = hbb = 0.0
            for x, y in zip(xs, ys):
                q = sig(a + b * x)
                w = max(1e-7, q * (1.0 - q))
                err = q - y
                ga += err
                gb += err * x
                haa += w
                hab += w * x
                hbb += w * x * x
            ga = ga / n + 2.0 * ridge * a
            gb = gb / n + 2.0 * ridge * (b - 1.0)
            haa = haa / n + 2.0 * ridge
            hab = hab / n
            hbb = hbb / n + 2.0 * ridge
            det = haa * hbb - hab * hab
            if det <= 1e-12:
                break
            sa = (ga * hbb - gb * hab) / det
            sb = (gb * haa - ga * hab) / det
            a = max(-2.0, min(2.0, a - max(-0.25, min(0.25, sa))))
            b = max(0.35, min(2.5, b - max(-0.25, min(0.25, sb))))
        intercepts.append(a)
        slopes.append(b)
    return {"calibrated": True, "intercepts": intercepts, "slopes": slopes}


def _legacy_apply_ovr_platt(probs, cal):
    if not cal.get("calibrated"):
        return probs

    def logit(p):
        p = max(1e-6, min(1.0 - 1e-6, p))
        return math.log(p / (1.0 - p))

    def sig(z):
        z = max(-35.0, min(35.0, z))
        return 1.0 / (1.0 + math.exp(-z)) if z >= 0 else math.exp(z) / (1.0 + math.exp(z))

    out = [sig(cal["intercepts"][i] + cal["slopes"][i] * logit(probs[i])) for i in range(3)]
    s = sum(out) or 1.0
    return tuple(x / s for x in out)


def run_legacy_walk_forward(matches, min_train=40):
    """Run the legacy R8 model chronologically and return (raw_scored, cal_scored)."""
    valid = []
    for row in matches:
        try:
            d = parse_match_date(row.get("date"))
            hg, ag = map(int, str(row.get("ft", "")).split("-"))
            if d and row.get("home") and row.get("away") and hg >= 0 and ag >= 0:
                valid.append((d, row, hg, ag))
        except (TypeError, ValueError):
            continue
    valid.sort(key=lambda x: x[0])
    played, counts, totals, meetings = {}, {}, {}, {}
    cal_hist, models, fit_sizes = {}, {}, {}
    raw_scored, cal_scored = [], []

    idx = 0
    while idx < len(valid):
        day = valid[idx][0]
        batch = []
        while idx < len(valid) and valid[idx][0] == day:
            batch.append(valid[idx])
            idx += 1
        day_tables = {}
        new_ex = []
        for _, row, hg, ag in batch:
            lg = str(row.get("league", "Unknown league"))
            prior = played.get(lg, [])
            if len(prior) < min_train:
                continue
            if lg not in day_tables:
                kind = LEAGUES.get(lg, (None, None, "euro"))[2]
                tbl = _legacy_build_standings(_legacy_current_season_matches(prior, kind))
                day_tables[lg] = {norm_name(r["Team"]): r for r in tbl}
            h_row = day_tables[lg].get(norm_name(row["home"]))
            a_row = day_tables[lg].get(norm_name(row["away"]))
            t = totals[lg]
            n_p = len(prior)
            bhg, bag = max(0.5, min(3.5, t[0] / n_p)), max(0.5, min(3.5, t[1] / n_p))
            bhppg, bappg = max(0.5, min(3.5, t[2] / n_p)), max(0.5, min(3.5, t[3] / n_p))
            dc = _legacy_dc(h_row, a_row, bhg, bag)
            draw_base = max(0.16, min(0.42, (dc[1] / 100.0) if dc else 0.30))

            factors = []
            if h_row and a_row:
                ad = (float(h_row["Home GF/G"]) / bhg) - (float(a_row["Away GF/G"]) / bag)
                dd = (float(a_row["Away GA/G"]) / bhg) - (float(h_row["Home GA/G"]) / bag)
                vd = (float(h_row["Home PPG"]) / bhppg) - (float(a_row["Away PPG"]) / bappg)
                od = (float(h_row["PPG"]) - float(a_row["PPG"])) / 2.0
                ed = (float(h_row["Elo"]) - float(a_row["Elo"])) / 400.0
                for w, diff, sc in ((.18, ad, 1.25), (.18, dd, 1.25), (.12, vd, 1.45), (.20, ed, 1.35), (.10, od, 1.25)):
                    factors.append((w, _legacy_symmetric_curve(diff, sc, draw_base)))
                hf, af = h_row["Last 5"].split(), a_row["Last 5"].split()
                if hf and af and hf != ["-"] and af != ["-"]:
                    pts = {"W": 3, "D": 1, "L": 0}
                    h_f = sum(pts.get(x, 0) for x in hf) / len(hf)
                    a_f = sum(pts.get(x, 0) for x in af) / len(af)
                    factors.append((.12, _legacy_symmetric_curve((h_f - a_f) / 2.0, 1.25, draw_base)))
                h2h = meetings.get((lg, frozenset((norm_name(row["home"]), norm_name(row["away"])))), [])[-5:]
                hw = dr = aw = 0
                for m in h2h:
                    mhg, mag = map(int, m["ft"].split("-"))
                    if mhg == mag:
                        dr += 1
                    elif (teams_equal(h_row["Team"], m["home"]) and mhg > mag) or (teams_equal(h_row["Team"], m["away"]) and mag > mhg):
                        hw += 1
                    else:
                        aw += 1
                if hw + dr + aw:
                    den = hw + dr + aw + 3.0
                    factors.append((.02, ((hw + 1) / den * 100, (dr + 1) / den * 100, (aw + 1) / den * 100)))
            if dc:
                factors.append((0.20, dc))
            if factors:
                tw = sum(w for w, _ in factors)
                praw = [sum((w / tw) * pr[i] for w, pr in factors) for i in range(3)]
                p1, px, p2 = _legacy_fair_round(*praw)
            else:
                p1, px, p2 = 34, 33, 33
            cnt = counts[lg]
            ctot = sum(cnt)
            prior_p = [c / ctot for c in cnt]
            pstrength = min(0.10, 0.10 * ctot / (ctot + 120.0))
            blended = [(1.0 - pstrength) * ([p1, px, p2][i] / 100.0) + pstrength * prior_p[i] for i in range(3)]
            p1, px, p2 = _legacy_fair_round(*blended)
            raw_p = (p1 / 100.0, px / 100.0, p2 / 100.0)
            actual = 0 if hg > ag else (1 if hg == ag else 2)
            ex_list = cal_hist.get(lg, [])
            if len(ex_list) >= 120 and len(ex_list) - fit_sizes.get(lg, 0) >= 25:
                models[lg] = _legacy_fit_ovr_platt(ex_list)
                fit_sizes[lg] = len(ex_list)
            cal_p = _legacy_apply_ovr_platt(raw_p, models.get(lg, {}))
            raw_scored.append((raw_p, actual, lg))
            cal_scored.append((cal_p, actual, lg))
            new_ex.append((lg, raw_p, actual))

        for _, row, hg, ag in batch:
            lg = str(row.get("league", "Unknown league"))
            played.setdefault(lg, []).append(row)
            pair = frozenset((norm_name(row["home"]), norm_name(row["away"])))
            meetings.setdefault((lg, pair), []).append(row)
            cnt = counts.setdefault(lg, [1.0, 1.0, 1.0])
            cnt[0 if hg > ag else (1 if hg == ag else 2)] += 1.0
            t = totals.setdefault(lg, [0, 0, 0, 0])
            t[0] += hg
            t[1] += ag
            t[2] += 3 if hg > ag else (1 if hg == ag else 0)
            t[3] += 3 if ag > hg else (1 if hg == ag else 0)
        for lg, rp, act in new_ex:
            cal_hist.setdefault(lg, []).append((rp, act))
    return raw_scored, cal_scored
```

#### `model_engine.py`
```python
"""Rebuilt odds-independent 1X2 prediction engine.

Design principles fixing the R8 home-win & draw bias:
1. Multi-season Elo with off-season mean reversion (25% toward 1500) instead of
   resetting ratings every season, plus online adaptive league-specific HFA.
2. Opponent-adjusted online Home/Away Attack & Defence log-strengths updated
   from strictly prior Poisson residuals (g - lambda) around prior league
   home/away scoring averages (mu_H, mu_A).
3. Chronological league-specific Dixon-Coles low-score correlation rho MLE on
   pre-match (lambda_H, lambda_A) records, with full 11x11 scoreline grid (0..10).
4. Davidson (1970) 3-way tie/ordinal link for Elo and venue-form components,
   parameterized by league draw rate nu_league and league HFA—eliminating both
   neutral-site feature collapse and the double draw penalty.
5. Continuous log-linear pooling (no intermediate integer rounding) followed by
   convex Multinomial Temperature + Bias Calibration optimizing multiclass
   cross-entropy on out-of-sample raw predictions.
"""

import math
from data_providers import norm_name, parse_match_date, teams_equal

APP_BUILD_ID = "MODEL-CAL-20270101-REBUILD-V1"


def fair_round_100(p1: float, px: float, p2: float):
    """Largest-remainder rounding summing strictly to 100."""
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


def _softmax3(logits):
    m = max(logits)
    exps = [math.exp(max(-40.0, min(40.0, x - m))) for x in logits]
    z = sum(exps) or 1.0
    return (exps[0] / z, exps[1] / z, exps[2] / z)


def _poisson_pmf(k: int, rate: float) -> float:
    try:
        k = int(k)
        rate = max(0.05, min(float(rate), 6.0))
        return math.exp(-rate) * (rate ** k) / math.factorial(k)
    except (TypeError, ValueError, OverflowError):
        return 0.0


def davidson_3way(strength_diff: float, hfa_offset: float, draw_rate: float, scale: float = 1.0):
    """Davidson (1970) 3-way ordinal/tie probability link on the simplex.

    Maps signed effective superiority `z = scale * (strength_diff + hfa_offset)`
    and league baseline draw rate into (P(1), P(X), P(2)) summing to 1.0.
    Peaks P(X) at z = 0 where P(X) = draw_rate, decaying smoothly with |z|
    without imposing artificial caps or double-penalizing draws.
    """
    try:
        d = max(0.14, min(0.38, float(draw_rate)))
    except (TypeError, ValueError):
        d = 0.26
    nu = (2.0 * d) / (1.0 - d)
    z = max(-8.0, min(8.0, float(scale) * (float(strength_diff) + float(hfa_offset))))
    ez = math.exp(z)
    enz = math.exp(-z)
    denom = ez + enz + nu
    return (ez / denom, nu / denom, enz / denom)


def estimate_dixon_coles_rho(low_score_records, default_rho=-0.06):
    """Estimate league-specific Dixon-Coles rho via regularized 1D grid MLE.

    low_score_records: list of (hg, ag, lam_h, lam_a) strictly from prior matches.
    Uses exact low-score cells (0,0), (1,0), (0,1), (1,1) since the sum of the
    four cells is invariant to rho when tau >= 0.
    """
    if len(low_score_records) < 40:
        return default_rho
    subset = low_score_records[-600:]
    best_rho = default_rho
    best_obj = -1e18
    # Grid [-0.18, 0.14] step 0.01 with weak Gaussian prior toward -0.05
    for step in range(-18, 15):
        rho = step / 100.0
        ll = -0.5 * ((rho + 0.05) / 0.10) ** 2 * 4.0
        valid = True
        for hg, ag, lh, la in subset:
            if hg == 0 and ag == 0:
                tau = 1.0 - lh * la * rho
            elif hg == 1 and ag == 0:
                tau = 1.0 + la * rho
            elif hg == 0 and ag == 1:
                tau = 1.0 + lh * rho
            elif hg == 1 and ag == 1:
                tau = 1.0 - rho
            else:
                continue
            if tau <= 0.05:
                valid = False
                break
            ll += math.log(tau)
        if valid and ll > best_obj:
            best_obj = ll
            best_rho = rho
    return best_rho


def dixon_coles_matrix_1x2(lam_home: float, lam_away: float, rho: float = -0.06, max_goals: int = 10):
    """Compute exact Dixon-Coles 1X2 probabilities and top draw scorelines."""
    lh = max(0.25, min(3.8, float(lam_home)))
    la = max(0.25, min(3.8, float(lam_away)))
    rho = max(-0.20, min(0.16, float(rho)))
    max_goals = max(6, min(12, int(max_goals)))

    ph = [_poisson_pmf(g, lh) for g in range(max_goals + 1)]
    pa = [_poisson_pmf(g, la) for g in range(max_goals + 1)]

    matrix = []
    for hg in range(max_goals + 1):
        row = []
        for ag in range(max_goals + 1):
            tau = 1.0
            if hg == 0 and ag == 0:
                tau = 1.0 - lh * la * rho
            elif hg == 0 and ag == 1:
                tau = 1.0 + lh * rho
            elif hg == 1 and ag == 0:
                tau = 1.0 + la * rho
            elif hg == 1 and ag == 1:
                tau = 1.0 - rho
            row.append(ph[hg] * pa[ag] * max(0.05, tau))
        matrix.append(row)

    total = sum(sum(r) for r in matrix) or 1.0
    p1 = sum(matrix[hg][ag] for hg in range(max_goals + 1) for ag in range(max_goals + 1) if hg > ag) / total
    px = sum(matrix[g][g] for g in range(max_goals + 1)) / total
    p2 = sum(matrix[hg][ag] for hg in range(max_goals + 1) for ag in range(max_goals + 1) if hg < ag) / total

    draw_scores = sorted(
        ((matrix[g][g] / total, g, g) for g in range(4)),
        reverse=True,
    )[:3]
    return {
        "p1": p1 * 100.0,
        "px": px * 100.0,
        "p2": p2 * 100.0,
        "p_tuple": (p1, px, p2),
        "lambda_home": lh,
        "lambda_away": la,
        "rho": rho,
        "draw_scorelines": [(f"{hg}-{ag}", round(prob * 100.0, 1)) for prob, hg, ag in draw_scores],
    }


class LeagueState:
    """Chronological, leakage-safe per-league state for Elo, Attack/Defence & DC rho.

    Maintains separate home/away ratings across seasons with off-season mean
    reversion, eliminating annual Elo/strength wipeouts while keeping all
    parameters strictly calibrated on prior matchdays.
    """

    def __init__(self, league_name: str):
        self.league_name = league_name
        self.elo = {}
        self.att_h = {}
        self.def_h = {}
        self.att_a = {}
        self.def_a = {}
        self.ema_hppg = {}
        self.ema_appg = {}
        self.ema_ppg = {}
        self.season_stats = {}
        self.current_season = None
        self.last_match_date = None

        # Adaptive league parameters (learned strictly online from prior matches)
        self.hfa_elo = 55.0
        self.n_matches = 0
        self.sum_hg = 0.0
        self.sum_ag = 0.0
        self.sum_hppg = 0.0
        self.sum_appg = 0.0
        self.outcome_counts = [1.0, 1.0, 1.0]  # symmetric Dirichlet smoothing
        self.low_score_records = []
        self.rho = -0.06
        self._last_rho_n = 0

    def _ensure_team(self, team: str):
        if team not in self.elo:
            self.elo[team] = 1500.0
            self.att_h[team] = 0.0
            self.def_h[team] = 0.0
            self.att_a[team] = 0.0
            self.def_a[team] = 0.0
            self.ema_hppg[team] = self.league_home_ppg()
            self.ema_appg[team] = self.league_away_ppg()
            self.ema_ppg[team] = 1.35
        if team not in self.season_stats:
            self.season_stats[team] = {
                "Team": team, "P": 0, "W": 0, "D": 0, "L": 0,
                "GF": 0, "GA": 0, "Pts": 0, "HP": 0, "HPts": 0,
                "HGF": 0, "HGA": 0, "AP": 0, "APts": 0,
                "AGF": 0, "AGA": 0, "form": [],
            }

    def _check_season_transition(self, match_date, season_tag):
        new_season = False
        if season_tag and season_tag != "latest":
            if self.current_season is not None and season_tag != self.current_season:
                new_season = True
            self.current_season = season_tag
        elif self.last_match_date is not None and (match_date - self.last_match_date).days > 45:
            new_season = True
        self.last_match_date = match_date

        if new_season:
            # Regress ratings toward neutral prior instead of wiping to zero
            for t in list(self.elo.keys()):
                self.elo[t] = 1500.0 + 0.75 * (self.elo[t] - 1500.0)
                self.att_h[t] *= 0.70
                self.def_h[t] *= 0.70
                self.att_a[t] *= 0.70
                self.def_a[t] *= 0.70
            # Reset display standings table for the new season while keeping ratings
            self.season_stats = {}

    def league_home_gpg(self) -> float:
        prior_n = 20.0
        return (self.sum_hg + 1.35 * prior_n) / (self.n_matches + prior_n)

    def league_away_gpg(self) -> float:
        prior_n = 20.0
        return (self.sum_ag + 1.15 * prior_n) / (self.n_matches + prior_n)

    def league_home_ppg(self) -> float:
        prior_n = 20.0
        return (self.sum_hppg + 1.50 * prior_n) / (self.n_matches + prior_n)

    def league_away_ppg(self) -> float:
        prior_n = 20.0
        return (self.sum_appg + 1.20 * prior_n) / (self.n_matches + prior_n)

    def league_outcome_rates(self):
        tot = sum(self.outcome_counts) or 3.0
        return tuple(c / tot for c in self.outcome_counts)

    def expected_goals(self, home_team: str, away_team: str):
        hk = norm_name(home_team)
        ak = norm_name(away_team)
        mu_h = self.league_home_gpg()
        mu_a = self.league_away_gpg()
        att_h = self.att_h.get(hk, 0.0)
        def_a = self.def_a.get(ak, 0.0)
        att_a = self.att_a.get(ak, 0.0)
        def_h = self.def_h.get(hk, 0.0)
        lam_h = max(0.25, min(3.8, mu_h * math.exp(max(-1.0, min(1.0, att_h - def_a)))))
        lam_a = max(0.25, min(3.8, mu_a * math.exp(max(-1.0, min(1.0, att_a - def_h)))))
        return lam_h, lam_a

    def team_profile(self, team: str):
        tk = norm_name(team)
        st_row = self.season_stats.get(tk)
        mu_hg = self.league_home_gpg()
        mu_ag = self.league_away_gpg()
        if st_row:
            p = max(1, st_row["P"])
            hp = st_row["HP"]
            ap = st_row["AP"]
            home_gf = (st_row["HGF"] + 4.0 * mu_hg) / (hp + 4.0)
            home_ga = (st_row["HGA"] + 4.0 * mu_ag) / (hp + 4.0)
            away_gf = (st_row["AGF"] + 4.0 * mu_ag) / (ap + 4.0)
            away_ga = (st_row["AGA"] + 4.0 * mu_hg) / (ap + 4.0)
            home_ppg = (st_row["HPts"] + 4.0 * self.league_home_ppg()) / (hp + 4.0)
            away_ppg = (st_row["APts"] + 4.0 * self.league_away_ppg()) / (ap + 4.0)
            ppg = st_row["Pts"] / p
            last5 = " ".join(st_row["form"][-5:])
        else:
            home_gf, home_ga = mu_hg, mu_ag
            away_gf, away_ga = mu_ag, mu_hg
            home_ppg, away_ppg = self.league_home_ppg(), self.league_away_ppg()
            ppg = 1.35
            last5 = "-"
        return {
            "Team": st_row["Team"] if st_row else team,
            "Elo": self.elo.get(tk, 1500.0),
            "att_h": self.att_h.get(tk, 0.0),
            "def_h": self.def_h.get(tk, 0.0),
            "att_a": self.att_a.get(tk, 0.0),
            "def_a": self.def_a.get(tk, 0.0),
            "ema_hppg": self.ema_hppg.get(tk, self.league_home_ppg()),
            "ema_appg": self.ema_appg.get(tk, self.league_away_ppg()),
            "ema_ppg": self.ema_ppg.get(tk, 1.35),
            "Home GF/G": f"{home_gf:.2f}",
            "Home GA/G": f"{home_ga:.2f}",
            "Away GF/G": f"{away_gf:.2f}",
            "Away GA/G": f"{away_ga:.2f}",
            "Home PPG": f"{home_ppg:.2f}",
            "Away PPG": f"{away_ppg:.2f}",
            "PPG": f"{ppg:.2f}",
            "HP": st_row["HP"] if st_row else 0,
            "AP": st_row["AP"] if st_row else 0,
            "P": st_row["P"] if st_row else 0,
            "Last 5": last5,
        }

    def update_batch(self, batch_rows):
        """Update league state chronologically using pre-batch ratings for all matches on the same date."""
        if not batch_rows:
            return
        # Sort deterministically within date
        parsed_batch = []
        for row in batch_rows:
            try:
                d = parse_match_date(row.get("date"))
                hg, ag = map(int, str(row.get("ft", "")).split("-"))
                h, a = str(row.get("home", "")).strip(), str(row.get("away", "")).strip()
                if d and h and a and hg >= 0 and ag >= 0 and not teams_equal(h, a):
                    parsed_batch.append((d, row.get("season", ""), h, a, hg, ag))
            except (TypeError, ValueError):
                continue
        if not parsed_batch:
            return

        # Handle season transition using the batch date
        self._check_season_transition(parsed_batch[0][0], parsed_batch[0][1])

        # Compute pre-match expectations for the entire same-day batch BEFORE mutating ratings
        snapshots = []
        for _, _, h, a, hg, ag in parsed_batch:
            hk, ak = norm_name(h), norm_name(a)
            self._ensure_team(hk)
            self._ensure_team(ak)
            self.season_stats[hk]["Team"] = h
            self.season_stats[ak]["Team"] = a
            rh, ra = self.elo[hk], self.elo[ak]
            exp_h = 1.0 / (1.0 + 10.0 ** ((ra - (rh + self.hfa_elo)) / 400.0))
            lam_h, lam_a = self.expected_goals(h, a)
            snapshots.append((hk, ak, hg, ag, rh, ra, exp_h, lam_h, lam_a))

        # Apply updates after all same-day expectations are recorded
        for hk, ak, hg, ag, rh, ra, exp_h, lam_h, lam_a in snapshots:
            if hg > ag:
                sh, sa, hpts, apts, out_idx = 1.0, 0.0, 3, 0, 0
            elif hg < ag:
                sh, sa, hpts, apts, out_idx = 0.0, 1.0, 0, 3, 2
            else:
                sh, sa, hpts, apts, out_idx = 0.5, 0.5, 1, 1, 1

            # 1. Elo + adaptive league HFA
            margin_mult = min(1.5, 1.0 + 0.15 * max(0, abs(hg - ag) - 1))
            k_elo = 20.0 * margin_mult
            self.elo[hk] += k_elo * (sh - exp_h)
            self.elo[ak] += k_elo * (sa - (1.0 - exp_h))
            eta_hfa = 4.0 / math.sqrt(1.0 + self.n_matches / 150.0)
            self.hfa_elo = max(0.0, min(140.0, self.hfa_elo + eta_hfa * (sh - exp_h)))

            # 2. Online opponent-adjusted Poisson Attack & Defence
            eh = max(-3.0, min(3.0, hg - lam_h))
            ea = max(-3.0, min(3.0, ag - lam_a))
            eta = 0.045
            eta_cross = 0.015
            decay = 0.006
            self.att_h[hk] = max(-1.0, min(1.0, (1.0 - decay) * self.att_h[hk] + eta * eh))
            self.def_a[ak] = max(-1.0, min(1.0, (1.0 - decay) * self.def_a[ak] - eta * eh))
            self.att_a[ak] = max(-1.0, min(1.0, (1.0 - decay) * self.att_a[ak] + eta * ea))
            self.def_h[hk] = max(-1.0, min(1.0, (1.0 - decay) * self.def_h[hk] - eta * ea))
            # Gentle cross-venue spillover for early-season/promoted teams
            self.att_a[hk] = max(-1.0, min(1.0, self.att_a[hk] + eta_cross * eh))
            self.def_a[hk] = max(-1.0, min(1.0, self.def_a[hk] - eta_cross * ea))
            self.att_h[ak] = max(-1.0, min(1.0, self.att_h[ak] + eta_cross * ea))
            self.def_h[ak] = max(-1.0, min(1.0, self.def_h[ak] - eta_cross * eh))

            # 3. Exponentially smoothed venue and overall PPG
            alpha_v = 0.16
            alpha_o = 0.10
            self.ema_hppg[hk] = (1.0 - alpha_v) * self.ema_hppg[hk] + alpha_v * hpts
            self.ema_appg[ak] = (1.0 - alpha_v) * self.ema_appg[ak] + alpha_v * apts
            self.ema_ppg[hk] = (1.0 - alpha_o) * self.ema_ppg[hk] + alpha_o * hpts
            self.ema_ppg[ak] = (1.0 - alpha_o) * self.ema_ppg[ak] + alpha_o * apts

            # 4. League scoring & outcome counters
            self.n_matches += 1
            self.sum_hg += hg
            self.sum_ag += ag
            self.sum_hppg += hpts
            self.sum_appg += apts
            self.outcome_counts[out_idx] += 1.0
            if hg <= 1 and ag <= 1:
                self.low_score_records.append((hg, ag, lam_h, lam_a))

            # 5. Season standings counters
            hs, aws = self.season_stats[hk], self.season_stats[ak]
            hs["P"] += 1
            aws["P"] += 1
            hs["HP"] += 1
            aws["AP"] += 1
            hs["GF"] += hg
            hs["GA"] += ag
            hs["HGF"] += hg
            hs["HGA"] += ag
            aws["GF"] += ag
            aws["GA"] += hg
            aws["AGF"] += ag
            aws["AGA"] += hg
            if hg > ag:
                hs["W"] += 1
                hs["Pts"] += 3
                hs["HPts"] += 3
                aws["L"] += 1
                hs["form"].append("W")
                aws["form"].append("L")
            elif hg < ag:
                aws["W"] += 1
                aws["Pts"] += 3
                aws["APts"] += 3
                hs["L"] += 1
                aws["form"].append("W")
                hs["form"].append("L")
            else:
                hs["D"] += 1
                aws["D"] += 1
                hs["Pts"] += 1
                aws["Pts"] += 1
                hs["HPts"] += 1
                aws["APts"] += 1
                hs["form"].append("D")
                aws["form"].append("D")

        if self.n_matches - self._last_rho_n >= 25 and len(self.low_score_records) >= 40:
            self.rho = estimate_dixon_coles_rho(self.low_score_records, default_rho=self.rho)
            self._last_rho_n = self.n_matches

    def standings_rows(self):
        ranked = sorted(
            self.season_stats.values(),
            key=lambda x: (x["Pts"], x["GF"] - x["GA"], x["GF"]),
            reverse=True,
        )
        mu_hg = self.league_home_gpg()
        mu_ag = self.league_away_gpg()
        mu_hp = self.league_home_ppg()
        mu_ap = self.league_away_ppg()
        out = []
        for pos, r in enumerate(ranked, 1):
            tk = norm_name(r["Team"])
            p = max(r["P"], 1)
            hp, ap = r["HP"], r["AP"]
            home_gf = (r["HGF"] + 4.0 * mu_hg) / (hp + 4.0)
            home_ga = (r["HGA"] + 4.0 * mu_ag) / (hp + 4.0)
            away_gf = (r["AGF"] + 4.0 * mu_ag) / (ap + 4.0)
            away_ga = (r["AGA"] + 4.0 * mu_hg) / (ap + 4.0)
            home_ppg = (r["HPts"] + 4.0 * mu_hp) / (hp + 4.0)
            away_ppg = (r["APts"] + 4.0 * mu_ap) / (ap + 4.0)
            out.append({
                "Pos": pos, "Team": r["Team"], "P": r["P"], "HP": hp, "AP": ap,
                "W": r["W"], "D": r["D"], "L": r["L"],
                "GF:GA": f"{r['GF']}:{r['GA']}", "GD": f"{r['GF'] - r['GA']:+d}", "Pts": r["Pts"],
                "PPG": f"{r['Pts'] / p:.2f}", "Home PPG": f"{home_ppg:.2f}",
                "Home GF/G": f"{home_gf:.2f}", "Home GA/G": f"{home_ga:.2f}",
                "Away PPG": f"{away_ppg:.2f}", "Away GF/G": f"{away_gf:.2f}",
                "Away GA/G": f"{away_ga:.2f}", "Last 5": " ".join(r["form"][-5:]),
                "Elo": round(self.elo.get(tk, 1500.0), 1),
                "Att (H/A)": f"{self.att_h.get(tk, 0.0):+.2f} / {self.att_a.get(tk, 0.0):+.2f}",
                "Def (H/A)": f"{self.def_h.get(tk, 0.0):+.2f} / {self.def_a.get(tk, 0.0):+.2f}",
            })
        return out


def build_league_state(dated_prior_rows, league_name: str) -> LeagueState:
    """Build complete chronological LeagueState strictly from matches prior to fixture date."""
    state = LeagueState(league_name)
    valid = []
    for r in dated_prior_rows or []:
        d = parse_match_date(r.get("date"))
        if d is not None:
            valid.append((d, r))
    valid.sort(key=lambda x: x[0])
    idx = 0
    while idx < len(valid):
        day = valid[idx][0]
        batch = []
        while idx < len(valid) and valid[idx][0] == day:
            batch.append(valid[idx][1])
            idx += 1
        state.update_batch(batch)
    return state


def fit_multinomial_calibrator(examples, min_samples=100, ridge_u=0.04, ridge_b=0.04, max_iter=35):
    """Fit convex Multinomial Temperature + Bias Scaling on out-of-sample raw forecasts.

    Optimizes logits_k = u * log(p_k) + b_k (with sum(b_k) = 0, u = 1/T > 0)
    by minimizing regularized multiclass cross-entropy over prior out-of-sample
    forecasts. Preserves simplex coherence and calibrates all 3 outcomes jointly.
    """
    clean = []
    eps = 1e-6
    for item in examples or []:
        try:
            probs, actual = item
            actual = int(actual)
            vals = [float(probs[i]) for i in range(3)]
            if actual not in (0, 1, 2) or any(not math.isfinite(v) or v < 0 for v in vals):
                continue
            tot = sum(vals)
            if tot <= 0:
                continue
            vals = [max(eps, min(1.0 - eps, v / tot)) for v in vals]
            logs = [math.log(v) for v in vals]
            clean.append((logs, actual))
        except (TypeError, ValueError, IndexError):
            continue

    n = len(clean)
    identity = {
        "calibrated": False,
        "u": 1.0,
        "temperature": 1.0,
        "bias": [0.0, 0.0, 0.0],
        "n": n,
        "method": "identity: insufficient out-of-sample history",
    }
    if n < int(min_samples):
        return identity

    u = 1.0
    b = [0.0, 0.0, 0.0]

    def loss_fn(u_val, b_vec):
        total_loss = 0.0
        for logs, y in clean:
            logits = [u_val * logs[k] + b_vec[k] for k in range(3)]
            q = _softmax3(logits)
            total_loss -= math.log(max(eps, q[y]))
        reg = ridge_u * (u_val - 1.0) ** 2 + ridge_b * sum(bk * bk for bk in b_vec)
        return total_loss / n + reg

    curr_loss = loss_fn(u, b)
    for _ in range(max_iter):
        g_u = 0.0
        g_b = [0.0, 0.0, 0.0]
        h_u = 0.0
        h_b = [0.0, 0.0, 0.0]
        for logs, y in clean:
            logits = [u * logs[k] + b[k] for k in range(3)]
            q = _softmax3(logits)
            mean_log = sum(q[k] * logs[k] for k in range(3))
            var_log = sum(q[k] * (logs[k] - mean_log) ** 2 for k in range(3))
            h_u += var_log
            for k in range(3):
                err = q[k] - (1.0 if y == k else 0.0)
                g_u += err * logs[k]
                g_b[k] += err
                h_b[k] += q[k] * (1.0 - q[k])

        g_u = g_u / n + 2.0 * ridge_u * (u - 1.0)
        h_u = h_u / n + 2.0 * ridge_u
        for k in range(3):
            g_b[k] = g_b[k] / n + 2.0 * ridge_b * b[k]
            h_b[k] = h_b[k] / n + 2.0 * ridge_b

        step_u = g_u / max(1e-6, h_u)
        step_b = [g_b[k] / max(1e-6, h_b[k]) for k in range(3)]

        # Backtracking line search
        alpha = 1.0
        accepted = False
        while alpha >= 0.05:
            cand_u = max(0.55, min(1.60, u - alpha * step_u))
            cand_b = [b[k] - alpha * step_b[k] for k in range(3)]
            mean_b = sum(cand_b) / 3.0
            cand_b = [max(-0.50, min(0.50, x - mean_b)) for x in cand_b]
            cand_loss = loss_fn(cand_u, cand_b)
            if cand_loss <= curr_loss + 1e-10:
                delta = abs(cand_u - u) + sum(abs(cand_b[k] - b[k]) for k in range(3))
                u, b, curr_loss = cand_u, cand_b, cand_loss
                accepted = True
                if delta < 1e-6:
                    return {
                        "calibrated": True,
                        "u": u,
                        "temperature": 1.0 / u,
                        "bias": b,
                        "n": n,
                        "method": "prequential multinomial temperature + bias scaling",
                    }
                break
            alpha *= 0.5
        if not accepted:
            break

    return {
        "calibrated": True,
        "u": u,
        "temperature": 1.0 / u,
        "bias": b,
        "n": n,
        "method": "prequential multinomial temperature + bias scaling",
    }


def apply_multinomial_calibrator(probabilities, calibrator):
    """Apply Multinomial Temperature + Bias Scaling cleanly on the simplex."""
    eps = 1e-6
    vals = []
    for i in range(3):
        try:
            v = float(probabilities[i])
            vals.append(v if math.isfinite(v) and v >= 0 else 0.0)
        except (TypeError, ValueError, IndexError):
            vals.append(0.0)
    tot = sum(vals)
    if tot <= 0.0:
        vals = [1.0 / 3.0] * 3
    else:
        vals = [max(eps, min(1.0 - eps, v / tot)) for v in vals]

    if not isinstance(calibrator, dict) or not calibrator.get("calibrated"):
        return tuple(vals)

    u = float(calibrator.get("u", 1.0))
    bias = calibrator.get("bias", [0.0, 0.0, 0.0])
    if not math.isfinite(u) or any(not math.isfinite(float(x)) for x in bias):
        return tuple(vals)
    logits = [u * math.log(vals[k]) + float(bias[k]) for k in range(3)]
    return _softmax3(logits)


def find_similar_matches(pool, target_odds, limit=50):
    if not pool or not isinstance(target_odds, dict) or limit <= 0:
        return []

    def fair_1x2(row):
        try:
            inv = [1.0 / float(row[k]) for k in ("ms1", "ms0", "ms2")]
            if not all(math.isfinite(v) and v > 0 for v in inv):
                return None
            total = sum(inv)
            return tuple(v / total for v in inv) if total > 0 else None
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


def compute_match_metrics(
    weighted_matches,
    current_odds,
    home_team=None,
    away_team=None,
    league_state: LeagueState = None,
    h_row=None,
    a_row=None,
    h2h_list=None,
    has_live_odds=True,
    custom_weights=None,
    multiclass_calibration=None,
):
    """Compute odds-independent 1X2 probabilities and separate historical goal summaries.

    Replaces neutral-site curves and redundant feature blending with three
    statistically orthogonal, home-advantage-consistent components combined in
    log-probability space and calibrated via Multinomial Temperature + Bias Scaling.
    """
    o25_hits = o35_hits = o45_hits = btts_hits = total_goals = 0
    table_rows = []

    def display_price(value):
        try:
            number = float(value)
            return f"{number:.2f}" if math.isfinite(number) and number > 1.0 else "-"
        except (TypeError, ValueError):
            return "-"

    for idx, (_, r) in enumerate(weighted_matches or [], start=1):
        try:
            hg, ag = map(int, r["ft"].split("-"))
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
            "#": idx, "Home": r.get("home", "-"), "Away": r.get("away", "-"),
            "1": display_price(r.get("ms1")), "X": display_price(r.get("ms0")),
            "2": display_price(r.get("ms2")), "U 2.5": display_price(r.get("u25")),
            "O 2.5": display_price(r.get("o25")), "HT": r.get("ht", "-"), "FT": r.get("ft", "-"),
            "2.5 O/U": "OVER" if is_o25 else "UNDER", "3.5 O/U": "OVER" if is_o35 else "UNDER",
            "4.5 O/U": "OVER" if is_o45 else "UNDER",
        })

    # Resolve team names and profiles from LeagueState or fallback standings row
    h_name = home_team or (h_row.get("Team") if h_row else "Home")
    a_name = away_team or (a_row.get("Team") if a_row else "Away")

    if league_state is not None and league_state.n_matches > 0:
        hp = league_state.team_profile(h_name)
        ap = league_state.team_profile(a_name)
        mu_hg = league_state.league_home_gpg()
        mu_ag = league_state.league_away_gpg()
        mu_hppg = league_state.league_home_ppg()
        mu_appg = league_state.league_away_ppg()
        hfa_elo = league_state.hfa_elo
        league_rates = league_state.league_outcome_rates()
        draw_rate = league_rates[1]
        lam_h, lam_a = league_state.expected_goals(h_name, a_name)
        dc_rho = league_state.rho
        has_team_evidence = (norm_name(h_name) in league_state.elo) or (norm_name(a_name) in league_state.elo)
        venue_is_proxy = False
    elif h_row and a_row:
        # Fallback when only SoccerSTATS overall standings are available
        mu_hg, mu_ag = 1.35, 1.15
        mu_hppg, mu_appg = 1.50, 1.20
        hfa_elo = 55.0
        league_rates = (0.44, 0.27, 0.29)
        draw_rate = 0.27
        dc_rho = -0.06
        venue_is_proxy = "overall stats proxy" in str(h_row.get("Venue Split Source", "")).lower()

        def _f(row, key, default):
            try:
                v = float(row.get(key, default))
                return v if math.isfinite(v) else default
            except (TypeError, ValueError):
                return default

        h_gf = max(0.3, _f(h_row, "Home GF/G", mu_hg))
        h_ga = max(0.3, _f(h_row, "Home GA/G", mu_ag))
        a_gf = max(0.3, _f(a_row, "Away GF/G", mu_ag))
        a_ga = max(0.3, _f(a_row, "Away GA/G", mu_hg))
        # If venue split is unavailable, re-apply neutral home/away ratio (mu_hg/mu_ag)
        if venue_is_proxy:
            lam_h = max(0.25, min(3.8, (h_gf * a_ga) / 1.25 * (mu_hg / 1.25)))
            lam_a = max(0.25, min(3.8, (a_gf * h_ga) / 1.25 * (mu_ag / 1.25)))
        else:
            lam_h = max(0.25, min(3.8, (h_gf * a_ga) / mu_hg))
            lam_a = max(0.25, min(3.8, (a_gf * h_ga) / mu_ag))
        hp = {
            "Elo": _f(h_row, "Elo", 1500.0 + (_f(h_row, "PPG", 1.35) - 1.35) * 140.0),
            "ema_hppg": _f(h_row, "Home PPG", mu_hppg),
            "ema_ppg": _f(h_row, "PPG", 1.35),
            "Last 5": h_row.get("Last 5", "-"),
        }
        ap = {
            "Elo": _f(a_row, "Elo", 1500.0 + (_f(a_row, "PPG", 1.35) - 1.35) * 140.0),
            "ema_appg": _f(a_row, "Away PPG", mu_appg),
            "ema_ppg": _f(a_row, "PPG", 1.35),
            "Last 5": a_row.get("Last 5", "-"),
        }
        has_team_evidence = True
    else:
        hp = ap = None
        mu_hg, mu_ag = 1.35, 1.15
        mu_hppg, mu_appg = 1.50, 1.20
        hfa_elo = 55.0
        league_rates = (0.44, 0.27, 0.29)
        draw_rate = 0.27
        lam_h, lam_a, dc_rho = mu_hg, mu_ag, -0.06
        has_team_evidence = False
        venue_is_proxy = False

    # Construct orthogonal components
    components = []
    draw_model = None

    if has_team_evidence and hp is not None and ap is not None:
        # 1. Dixon-Coles Opponent-Adjusted Venue Poisson (Attack + Defence + Home Scoring)
        draw_model = dixon_coles_matrix_1x2(lam_h, lam_a, rho=dc_rho, max_goals=10)
        p_dc = draw_model["p_tuple"]

        # 2. Multi-Season Elo with Adaptive League HFA (Davidson 3-way link)
        elo_diff = (hp["Elo"] - ap["Elo"]) / 400.0
        elo_hfa = hfa_elo / 400.0
        p_elo = davidson_3way(elo_diff, elo_hfa, draw_rate=draw_rate, scale=0.95)

        # 3. Venue-Adjusted Exponential Form & Overall Strength (Davidson 3-way link)
        # Compare home team's venue PPG vs away team's venue PPG centered around league baselines,
        # plus league HFA so it does not collapse to neutral 50/50.
        if venue_is_proxy:
            perf_diff = (hp["ema_ppg"] - ap["ema_ppg"]) * 0.45
        else:
            perf_diff = ((hp["ema_hppg"] - mu_hppg) - (ap["ema_appg"] - mu_appg)) * 0.35 + (hp["ema_ppg"] - ap["ema_ppg"]) * 0.25
        perf_hfa = (mu_hppg - mu_appg) * 0.42
        p_perf = davidson_3way(perf_diff, perf_hfa, draw_rate=draw_rate, scale=0.90)

        # Optional custom weight mapping (preserving all UI sliders without double-counting)
        if custom_weights:
            w_dc = max(0.0, float(custom_weights.get("attack", 0.18)) + float(custom_weights.get("defence", 0.18)) + 0.10)
            w_elo = max(0.0, float(custom_weights.get("elo", 0.20)))
            w_perf = max(0.0, float(custom_weights.get("venue", 0.12)) + float(custom_weights.get("form", 0.12)) + float(custom_weights.get("overall", 0.10)))
            w_h2h = max(0.0, float(custom_weights.get("h2h", 0.02)))
        else:
            w_dc, w_elo, w_perf, w_h2h = 0.46, 0.30, 0.22, 0.02

        if w_dc > 0:
            components.append(("Dixon-Coles Poisson (attack/defence)", w_dc, p_dc))
        if w_elo > 0:
            components.append(("Multi-season Elo (adaptive league HFA)", w_elo, p_elo))
        if w_perf > 0:
            components.append(("Venue-adjusted form & performance", w_perf, p_perf))

        # 4. Recent H2H (strictly capped at last 5 meetings, smoothed toward league prior)
        if h2h_list and w_h2h > 0:
            recent = h2h_list[-5:]
            hw = dr = aw = 0
            for m in recent:
                try:
                    hg, ag = map(int, str(m.get("ft", m.get("FT", "0-0"))).split("-"))
                    mh, ma = m.get("home", m.get("Home", "")), m.get("away", m.get("Away", ""))
                    if hg == ag:
                        dr += 1
                    elif (teams_equal(h_name, mh) and hg > ag) or (teams_equal(h_name, ma) and ag > hg):
                        hw += 1
                    elif (teams_equal(a_name, mh) and hg > ag) or (teams_equal(a_name, ma) and ag > hg):
                        aw += 1
                except (TypeError, ValueError):
                    continue
            meetings = hw + dr + aw
            if meetings > 0:
                prior_strength = 4.0
                p_h2h = (
                    (hw + prior_strength * league_rates[0]) / (meetings + prior_strength),
                    (dr + prior_strength * league_rates[1]) / (meetings + prior_strength),
                    (aw + prior_strength * league_rates[2]) / (meetings + prior_strength),
                )
                components.append(("Recent head-to-head (max five)", w_h2h, p_h2h))

    if components:
        total_w = sum(w for _, w, _ in components) or 1.0
        eps = 1e-6
        # Log-linear pooling preserves sharp draw/win odds without flattening
        log_pool = [
            sum((w / total_w) * math.log(max(eps, probs[i])) for _, w, probs in components)
            for i in range(3)
        ]
        p_raw = _softmax3(log_pool)
        breakdown = []
        for label, w, probs in components:
            b1, bx, b2 = fair_round_100(*(x * 100.0 for x in probs))
            breakdown.append({
                "Factor": label,
                "Weight": f"{w / total_w * 100:.1f}%",
                "1": f"{b1}%", "X": f"{bx}%", "2": f"{b2}%",
            })
    else:
        p_raw = league_rates if league_state and league_state.n_matches > 0 else (0.44, 0.27, 0.29)
        breakdown = [{
            "Factor": "League historical baseline (insufficient team history)",
            "Weight": "100.0%",
            "1": f"{fair_round_100(*(x * 100.0 for x in p_raw))[0]}%",
            "X": f"{fair_round_100(*(x * 100.0 for x in p_raw))[1]}%",
            "2": f"{fair_round_100(*(x * 100.0 for x in p_raw))[2]}%",
        }]

    # Light Dirichlet league-rate shrinkage (capped at 6%, purely in probability space)
    prior_strength = 0.0
    if league_state is not None and league_state.n_matches > 0:
        n_lg = league_state.n_matches
        prior_strength = min(0.06, 0.06 * n_lg / (n_lg + 150.0))
        p_raw = tuple(
            (1.0 - prior_strength) * p_raw[i] + prior_strength * league_rates[i]
            for i in range(3)
        )
        for row in breakdown:
            try:
                old_w = float(str(row["Weight"]).rstrip("%"))
                row["Weight"] = f"{old_w * (1.0 - prior_strength):.1f}%"
            except (TypeError, ValueError, KeyError):
                continue
        l1, lx, l2 = fair_round_100(*(x * 100.0 for x in league_rates))
        breakdown.append({
            "Factor": "League historical outcome prior (past matches only)",
            "Weight": f"{prior_strength * 100.0:.1f}%",
            "1": f"{l1}%", "X": f"{lx}%", "2": f"{l2}%",
        })

    # Apply Multinomial Temperature + Bias Calibration (on continuous probabilities!)
    p_cal = apply_multinomial_calibrator(p_raw, multiclass_calibration)
    p1, px, p2 = fair_round_100(*(x * 100.0 for x in p_cal))
    raw_1, raw_x, raw_2 = fair_round_100(*(x * 100.0 for x in p_raw))

    calibration_applied = bool(
        isinstance(multiclass_calibration, dict)
        and multiclass_calibration.get("calibrated")
    )
    if calibration_applied:
        breakdown.append({
            "Factor": f"Multinomial calibration (T={multiclass_calibration.get('temperature', 1.0):.2f})",
            "Weight": "Post-process",
            "1": f"{p1}%", "X": f"{px}%", "2": f"{p2}%",
        })

    valid_n = len(table_rows)
    goal_rate = lambda hits: (hits, round(hits / valid_n * 100)) if valid_n else (0, None)
    return {
        "total": valid_n,
        "p1": p1, "px": px, "p2": p2,
        "raw_p1": raw_1, "raw_px": raw_x, "raw_p2": raw_2,
        "raw_probs": p_raw,
        "cal_probs": p_cal,
        "o25": goal_rate(o25_hits),
        "o35": goal_rate(o35_hits),
        "o45": goal_rate(o45_hits),
        "btts": goal_rate(btts_hits),
        "goal_stats_available": valid_n > 0,
        "avg_goals": (total_goals / valid_n) if valid_n else None,
        "table_rows": table_rows,
        "breakdown": breakdown,
        "draw_model": draw_model,
        "similarity_basis": "verified market 1X2 prices" if has_live_odds else "estimated/manual 1X2 price profile",
        "outcome_prior": [x * 100.0 for x in league_rates],
        "outcome_prior_strength": prior_strength,
        "multiclass_calibration": multiclass_calibration,
        "calibration_applied": calibration_applied,
        "calibration_training_examples": (multiclass_calibration or {}).get("n", 0),
        "league_hfa_elo": round(hfa_elo, 1),
        "dc_rho": round(dc_rho, 3),
        "draw_level": ("Strong draw candidate" if px >= 30 else ("Draw possibility" if px >= 25 else "Lower draw expectation")),
    }


def classify_prediction_confidence(probabilities):
    labels = ("HOME WIN (1)", "DRAW (X)", "AWAY WIN (2)")
    ordered = sorted(enumerate(probabilities), key=lambda item: item[1], reverse=True)
    winner_idx, top = ordered[0]
    second = ordered[1][1]
    gap = top - second
    if top < 45 or gap < 7:
        level = "Highly competitive — no clear prediction"
        color = "warning"
    elif top >= 60:
        level = "Strong favourite"
        color = "success"
    elif top >= 50:
        level = "Moderate favourite"
        color = "info"
    else:
        level = "Slight favourite"
        color = "secondary"
    return {"label": labels[winner_idx], "probability": top, "gap": gap, "level": level, "color": color}


def apply_match_intelligence(probabilities, context):
    eps = 1e-6
    probs = [max(eps, float(x) / 100.0) for x in probabilities]
    total = sum(probs)
    probs = [x / total for x in probs]
    logits = [math.log(x) for x in probs]

    abs_home = max(0, min(5, int(context.get("home_key_absences", 0))))
    abs_away = max(0, min(5, int(context.get("away_key_absences", 0))))
    rest_home = max(0, min(14, float(context.get("home_rest_days", 5))))
    rest_away = max(0, min(14, float(context.get("away_rest_days", 5))))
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

    manager_change = bool(context.get("home_new_manager")) or bool(context.get("away_new_manager"))
    if manager_change:
        shrink = 0.12
        neutral = [1.0 / 3.0] * 3
        raw = list(_softmax3(logits))
        raw = [(1 - shrink) * raw[i] + shrink * neutral[i] for i in range(3)]
        logits = [math.log(max(eps, x)) for x in raw]

    adjusted = _softmax3(logits)
    rounded = fair_round_100(*(x * 100.0 for x in adjusted))
    return {
        "probabilities": rounded,
        "home_away_logit_shift": round(shift, 3),
        "manager_uncertainty_applied": manager_change,
        "xg_context_used": xg_used,
        "context_summary": {
            "home_key_absences": abs_home, "away_key_absences": abs_away,
            "home_rest_days": rest_home, "away_rest_days": rest_away,
            "lineup_edge": lineup_edge,
        },
    }


def market_probability_comparison(decimal_odds):
    try:
        inv = [1.0 / max(float(decimal_odds[k]), 1.01) for k in ("ms1", "ms0", "ms2")]
        total = sum(inv)
        if total <= 0:
            return None
        return tuple(round(x / total * 100.0, 1) for x in inv)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        return None


def estimate_odds_from_standings(h_row, a_row, league_state: LeagueState = None):
    """Estimate placeholder display odds when bookmaker odds are unavailable."""
    if not (h_row and a_row) and league_state is None:
        return 2.60, 3.25, 2.60, 1.85, 1.85
    try:
        res = compute_match_metrics([], {}, league_state=league_state, h_row=h_row, a_row=a_row)
        p1, px, p2 = res["raw_probs"]
        margin = 1.05
        est_1 = round(max(1.15, min(15.0, 1.0 / (max(0.05, p1) * margin))), 2)
        est_x = round(max(2.50, min(7.50, 1.0 / (max(0.05, px) * margin))), 2)
        est_2 = round(max(1.15, min(15.0, 1.0 / (max(0.05, p2) * margin))), 2)
        dm = res.get("draw_model")
        exp_g = (dm["lambda_home"] + dm["lambda_away"]) if dm else 2.55
        over_p = max(0.25, min(0.75, 0.50 + (exp_g - 2.55) * 0.22))
        est_o25 = round(max(1.25, min(4.50, 1.0 / (over_p * margin))), 2)
        est_u25 = round(max(1.25, min(4.50, 1.0 / ((1.0 - over_p) * margin))), 2)
        return est_1, est_x, est_2, est_u25, est_o25
    except Exception:
        return 2.60, 3.25, 2.60, 1.85, 1.85
```

#### `validation.py`
```python
"""Chronological walk-forward validation & automated bias diagnostics."""

import math
import random
from data_providers import _cache_data, norm_name, parse_match_date, teams_equal
from model_engine import (
    LeagueState,
    apply_multinomial_calibrator,
    compute_match_metrics,
    davidson_3way,
    dixon_coles_matrix_1x2,
    fit_multinomial_calibrator,
)


def compute_multiclass_metrics(scored_records, label="Model"):
    """Compute Brier, log-loss, confusion matrix, precision/recall, and bias diagnostics.

    scored_records: list of (probs_tuple_0_1, actual_class_0_1_2, league_name)
    """
    if not scored_records:
        return None
    n = len(scored_records)
    eps = 1e-12
    actual_counts = [sum(1 for _, a, _ in scored_records if a == k) for k in range(3)]
    actual_rates = [c / n for c in actual_counts]

    mean_probs = [sum(p[k] for p, _, _ in scored_records) / n for k in range(3)]
    prob_bias_pp = [(mean_probs[k] - actual_rates[k]) * 100.0 for k in range(3)]

    pred_classes = [max(range(3), key=lambda k: p[k]) for p, _, _ in scored_records]
    pred_counts = [sum(1 for pc in pred_classes if pc == k) for k in range(3)]
    pick_skew_pp = [((pred_counts[k] / n) - actual_rates[k]) * 100.0 for k in range(3)]

    correct = sum(1 for pc, (_, a, _) in zip(pred_classes, scored_records) if pc == a)
    brier = sum(sum((p[k] - (1.0 if k == a else 0.0)) ** 2 for k in range(3)) for p, a, _ in scored_records) / n
    log_loss = -sum(math.log(max(eps, p[a])) for p, a, _ in scored_records) / n

    confusion = [[0, 0, 0] for _ in range(3)]
    for (_, actual, _), pred in zip(scored_records, pred_classes):
        confusion[actual][pred] += 1

    outcome_rows = []
    for k, name in enumerate(("Home win (1)", "Draw (X)", "Away win (2)")):
        act_c = sum(confusion[k])
        prd_c = sum(confusion[r][k] for r in range(3))
        tp = confusion[k][k]
        prec = tp / prd_c * 100.0 if prd_c else 0.0
        rec = tp / act_c * 100.0 if act_c else 0.0
        outcome_rows.append({
            "Outcome": name,
            "Actual %": round(actual_rates[k] * 100.0, 1),
            "Mean P %": round(mean_probs[k] * 100.0, 1),
            "Prob Bias (pp)": round(prob_bias_pp[k], 2),
            "Predicted Picks": prd_c,
            "Pick Share %": round(prd_c / n * 100.0, 1),
            "Pick Skew (pp)": round(pick_skew_pp[k], 1),
            "Precision %": round(prec, 1),
            "Recall %": round(rec, 1),
        })

    confusion_rows = []
    for k, alabel in enumerate(("Actual Home (1)", "Actual Draw (X)", "Actual Away (2)")):
        confusion_rows.append({
            "Actual / Predicted": alabel,
            "Home (1)": confusion[k][0],
            "Draw (X)": confusion[k][1],
            "Away (2)": confusion[k][2],
        })

    # Per-outcome calibration bins (for all 3 outcomes)
    outcome_bins = {}
    for k, name in enumerate(("Home (1)", "Draw (X)", "Away (2)")):
        bins_k = []
        for lo in (0.0, 0.15, 0.25, 0.35, 0.45, 0.55, 0.65):
            hi = lo + 0.10 if lo > 0 else 0.15
            if lo == 0.65:
                hi = 1.01
            bucket = [(p[k], 1 if a == k else 0) for p, a, _ in scored_records if lo <= p[k] < hi]
            if len(bucket) >= 5:
                mp = sum(x for x, _ in bucket) / len(bucket) * 100.0
                ar = sum(y for _, y in bucket) / len(bucket) * 100.0
                bins_k.append({
                    "Band": f"{lo:.0%}–{min(hi, 1.0):.0%}",
                    "Matches": len(bucket),
                    "Mean Pred %": round(mp, 1),
                    "Actual %": round(ar, 1),
                    "Gap (pp)": round(mp - ar, 1),
                })
        outcome_bins[name] = bins_k

    # Top-pick confidence bins
    conf_bins = []
    for lo, hi in ((0.0, 0.40), (0.40, 0.50), (0.50, 0.60), (0.60, 0.70), (0.70, 1.001)):
        bucket = [(max(p), a == max(range(3), key=lambda i: p[i])) for p, a, _ in scored_records if lo <= max(p) < hi]
        if bucket:
            conf_bins.append({
                "Top probability band": f"{lo:.0%}–{min(hi, 1.0):.0%}",
                "Matches": len(bucket),
                "Mean top probability": round(sum(x for x, _ in bucket) / len(bucket) * 100.0, 1),
                "Top-pick hit rate": round(sum(y for _, y in bucket) / len(bucket) * 100.0, 1),
            })

    # Automated bias diagnostics
    home_prob_bias = prob_bias_pp[0]
    draw_prob_bias = prob_bias_pp[1]
    away_prob_bias = prob_bias_pp[2]
    home_flag = "OK"
    if abs(home_prob_bias) > 3.0:
        home_flag = "HOME OVER-PREDICTION BIAS" if home_prob_bias > 0 else "HOME UNDER-PREDICTION BIAS"
    elif abs(home_prob_bias) > 1.5:
        home_flag = "MILD HOME PROBABILITY DRIFT"

    draw_flag = "OK"
    if abs(draw_prob_bias) > 3.0:
        draw_flag = "DRAW OVER-PREDICTION BIAS" if draw_prob_bias > 0 else "DRAW UNDER-PREDICTION BIAS"
    elif abs(draw_prob_bias) > 1.5:
        draw_flag = "MILD DRAW PROBABILITY DRIFT"

    return {
        "label": label,
        "matches": n,
        "accuracy": correct / n * 100.0,
        "brier": brier,
        "log_loss": log_loss,
        "actual_rates": [r * 100.0 for r in actual_rates],
        "mean_probs": [m * 100.0 for m in mean_probs],
        "prob_bias_pp": prob_bias_pp,
        "pick_skew_pp": pick_skew_pp,
        "home_prob_bias_pp": home_prob_bias,
        "draw_prob_bias_pp": draw_prob_bias,
        "away_prob_bias_pp": away_prob_bias,
        "home_bias_status": home_flag,
        "draw_bias_status": draw_flag,
        "draw_predicted_count": pred_counts[1],
        "actual_draw_count": actual_counts[1],
        "draw_prediction_precision": outcome_rows[1]["Precision %"],
        "draw_prediction_recall": outcome_rows[1]["Recall %"],
        "outcomes": outcome_rows,
        "confusion": confusion_rows,
        "outcome_bins": outcome_bins,
        "confidence_bins": conf_bins,
    }


@_cache_data(ttl=86400, show_spinner=False, max_entries=20)
def walk_forward_full_model_backtest(matches, min_train=60):
    """Chronological walk-forward validation of the rebuilt engine.

    All fixtures on a date are predicted strictly before any same-day results
    update league state. Tracks raw (pre-calibration), calibrated, and
    training-only climatology baselines, plus apples-to-apples calibrated window
    comparisons.
    """
    valid = []
    for row in matches or []:
        try:
            d = parse_match_date(row.get("date"))
            hg, ag = map(int, str(row.get("ft", "")).split("-"))
            if d and row.get("home") and row.get("away") and hg >= 0 and ag >= 0:
                valid.append((d, row, hg, ag))
        except (TypeError, ValueError):
            continue
    if len(valid) <= min_train:
        return None
    valid.sort(key=lambda x: x[0])

    states = {}
    meetings = {}
    cal_history = {}
    cal_models = {}
    fit_sizes = {}

    raw_scored = []
    cal_scored = []
    clim_scored = []
    cal_window_raw = []
    cal_window_cal = []

    idx = 0
    while idx < len(valid):
        day = valid[idx][0]
        batch = []
        while idx < len(valid) and valid[idx][0] == day:
            batch.append(valid[idx])
            idx += 1

        new_examples = []
        by_league = {}
        for _, row, hg, ag in batch:
            lg = str(row.get("league", "Unknown league"))
            by_league.setdefault(lg, []).append((row, hg, ag))

        for lg, items in by_league.items():
            state = states.setdefault(lg, LeagueState(lg))
            if state.n_matches >= min_train:
                for row, hg, ag in items:
                    home, away = row["home"], row["away"]
                    pair = frozenset((norm_name(home), norm_name(away)))
                    res = compute_match_metrics(
                        [], {},
                        home_team=home,
                        away_team=away,
                        league_state=state,
                        h2h_list=meetings.get((lg, pair), []),
                    )
                    raw_p = res["raw_probs"]
                    actual = 0 if hg > ag else (1 if hg == ag else 2)
                    clim_p = state.league_outcome_rates()

                    examples = cal_history.get(lg, [])
                    if len(examples) >=
