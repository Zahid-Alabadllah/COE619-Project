## 2026-12-11 | Is moving the VMs worth the CPU cost?

Keep the four-VM rule for now. The new rule saved no extra energy on either day.

| PlanetLab recording | Energy, four-VM to new (kWh) | CPU work missed | Moves |
| --- | ---: | ---: | ---: |
| March 25, 2011 | 20.0821 to 20.3141 | 0.01701% to 0.01393% | 294 to 239 |
| April 3, 2011 | 22.7267 to 22.7267 | 0.00217% to 0.00217% | 18 to 18 |

On March 25 the new rule protected CPU work but kept servers running for 79.5 extra minutes in total. April 3 offered few moves and the results tied.

Both planners used the same five-minute forecast and the 16 highest average CPU traces on each day for 24 hours. These days were new to this policy comparison. The experimental rule estimates the work lost while copying each VM as its CPU demand times copy duration times the simulated 10% penalty. We chose a budget equivalent to copying one 2 GiB VM using half a server. Equal VM memory and link speeds make this a 50% source demand cutoff here. The planner still ranks plans by expected powered time. This is our own simplified test inspired by VDC Planner. It does not measure network energy directly.

All 12 simulations passed the power, placement and CPU work checks. Run python -B scripts/research/summarize_transfer_budget.py to reproduce the comparison from the archived logs in online_holdout_20110325 and online_holdout_20110403. Evidence is in results/predictor_investigation/evacuation_cost_study.

## 2026-12-11 | Should we move VMs based on expected shutdown time?

Keep the four-VM rule. On both days with meaningful energy savings, the new rule delivered less CPU work. These are four previously studied PlanetLab days.

| Recording | Energy change | Server-minutes saved | CPU work missed, four-VM to new | Moves |
| --- | ---: | ---: | ---: | ---: |
| March 25 | 1.229% less | 84.62 | 0.017007% to 0.018706% | 294 to 423 |
| April 3 | 0.001% less | 0.11 | 0.002173% to 0.001743% | 18 to 8 |
| April 11 | 2.103% more | -144.62 | 0.022679% to 0.020524% | 387 to 402 |
| April 12 | 0.692% less | 44.56 | 0.015815% to 0.018292% | 293 to 380 |

The experimental planner replaces the four-VM limit with a check on the selected plan. It estimates typical off time using the lower median of up to ten recent completed shutdowns across all servers, capped at five minutes or the time remaining. It starts at five minutes. April 3 had no completed shutdown intervals and rejected all three optional plans.

The planner estimates savings at 175 W per net server switched off and allows 250 W per VM during copying as a conservative screening assumption. The simulation reports server energy only. Transfer electricity was not measured separately. Both planners use the same five-minute CPU predictor. CPU performance here means the share of requested processing left undone.

Run python -B scripts/research/summarize_payback.py to verify the history and rebuild results/predictor_investigation/evacuation_cost_study/payback.json. Use -Payback in place of -MaxEvacuationVms 4 to repeat the simulations with fresh labels. All 12 new policy runs passed the simulator checks.

## 2026-12-11 | Does adding a shutdown savings check help?

Keep the four-VM rule alone for energy savings. The combined rule delivered more CPU work on all four days but increased energy use on three. April 3 saved only about seven server-seconds.

| Recording | Energy change | CPU work missed, four-VM to combined | VM moves |
| --- | ---: | ---: | ---: |
| March 25 | +1.23% | 0.01701% to 0.01391% | 294 to 280 |
| April 3 | -0.001% | 0.00217% to 0.00174% | 18 to 8 |
| April 11 | +1.67% | 0.02268% to 0.01863% | 387 to 351 |
| April 12 | +1.16% | 0.01582% to 0.01465% | 293 to 247 |

The combined planner applied the same four-VM limit, then checked whether the selected plan would save enough energy to justify copying the VMs. All 276 rejected proposals had zero predicted benefit. Every proposal with positive predicted savings cleared the estimated copying cost. Repeated proposals may refer to the same move. The copying allowance alone therefore made no difference to these decisions.

All 12 new simulations passed power, placement and CPU work checks. The same four previously studied days and predictor were used. Run python -B scripts/research/summarize_payback.py --combined to rebuild results/predictor_investigation/evacuation_cost_study/combined.json. The runner options are -Payback -MaxEvacuationVms 4.

## 2026-12-11 | Using the forecast only to break ties

Keep the existing four-VM rule. The alternative saved energy on all four days but moved more VMs and left more requested CPU work undone every day.

Both rules limited optional moves to four VMs per source server. The alternative first preferred plans that emptied the most servers, then used the five-minute forecast to choose among equally sized shutdowns.

| Recording | Energy saved | Server-minutes saved | CPU work missed, existing to alternative | Moves |
| --- | ---: | ---: | ---: | ---: |
| March 25 | 1.009% | 69.45 | 0.01701% to 0.01836% | 294 to 363 |
| April 3 | 0.064% | 4.95 | 0.00217% to 0.00261% | 18 to 28 |
| April 11 | 0.212% | 14.51 | 0.02268% to 0.02466% | 387 to 409 |
| April 12 | 0.074% | 4.73 | 0.01582% to 0.01689% | 293 to 294 |

All 12 new runs passed power, placement and CPU accounting checks. These are the same four development workloads. Add -ForecastTieOnly to the original -MaxEvacuationVms 4 run with a fresh label. Rebuild results/predictor_investigation/evacuation_cost_study/forecast_tie.json with python -B scripts/research/summarize_forecast_tie.py.
