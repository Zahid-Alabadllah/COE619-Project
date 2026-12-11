## 2026-12-11 | Should we adopt the new overload rule?

Keep the four-VM baseline. On both additional PlanetLab days, the new rule saved very little energy, moved more VMs and delivered slightly less CPU work.

| Recording | Energy saved | Total server-minutes saved | Moves, baseline to new | Requested CPU work missed |
| --- | ---: | ---: | ---: | ---: |
| March 3, 2011 | 0.129% | 9.89 | 8 to 25 | 0.001633% to 0.002529% |
| March 6, 2011 | 0.065% | 4.95 | 12 to 14 | 0.001509% to 0.001891% |

Across both days, the new rule emptied a server by moving four VMs together three times. Those servers stayed empty for just 15 minutes in total. Copying and other CPU shortages both increased. Each day offered few shutdown opportunities.

Both tests used the 16 busiest traces by daily mean, the same 24 hours and the same four-VM limit. The candidate used forecast tie-breaking and triggered overload relief above physical capacity. Settings were frozen at 8d63f2e. These days were new to this rule comparison within a previously studied archive. All 12 policy runs passed power, placement and CPU accounting checks. The four development days passed all three goals but neither additional day did.

Rebuild results/predictor_investigation/band_validation/band.json with python -B scripts/research/summarize_forecast_tie.py --variant band --fresh. The paired run folders are fresh_cap4 and fresh_band under each online_holdout date.
