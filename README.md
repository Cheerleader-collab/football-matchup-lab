# Football Analytics — audited build R5

## Files

- `app.py` — recommended Streamlit entry point.
- `football_analytics.py` — identical copy of the application, retained for compatibility.
- `requirements.txt` — runtime dependencies.
- `test_football_analytics.py` — offline regression tests for model, parser, data-integrity and export helpers.
- `AUDIT_FINDINGS.md` — changes made and validation limits.

## Deploy

1. Replace the configured Streamlit main file with `app.py` (or explicitly set the Main file path to `football_analytics.py`).
2. Install dependencies with `python -m pip install -r requirements.txt`.
3. Launch with `streamlit run app.py`.
4. Confirm the page shows `AUDIT-FIX-20270101-R5` beneath the title.

The two application files are byte-identical in this bundle. Do not leave an older `app.py` configured as the deployment entry point.

## Regression checks

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_football_analytics.py
```

The regression tests extract pure functions from the app source, so they do not start Streamlit or call external providers. ReportLab is imported by the test module to exercise PDF generation.

## Provider configuration and limitations

- SofaScore fixtures and odds are only used when the event/market is matched and the payload is valid. ESPN and date-matched Mackolik are additional sources where supported.
- Oddstake and The Odds API are not wired into this build.
- Transfermarkt is not treated as a dated fixture or odds source.
- Footy Ferret team intelligence is disabled by default. Set `FOOTYFERRET_BETTING_LICENSE=1` only after obtaining a licence that explicitly permits this use.
- When current 1X2 inputs are estimates or manually edited, historical results are described as similar price-profile matches, not verified bookmaker-odds matches. A provider-market comparison is only shown while the current 1X2 inputs still match the fetched quote.

## Model and backtest boundaries

The live 1X2 prediction is independent of bookmaker odds and similar-match final scores. The draw-sensitive Dixon–Coles scoreline model is included as a component, and the past-results league prior is capped at 10% effective weight. This is not a promise that Draw will be selected or that a single match can be predicted correctly.

The full walk-forward backtest is a historical reconstruction, not an exact replay of all live inputs. It does not replay manual xG, team-news, lineup-edge or custom-weight inputs. The separate draw calibration backtest evaluates the Dixon–Coles draw probability, not the complete blended live 1X2 probability. Treat these as diagnostics, not proof of future performance.
