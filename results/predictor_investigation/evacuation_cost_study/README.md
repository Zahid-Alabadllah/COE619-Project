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

## 2026-12-11 | When should a busy server move a VM?

The new rule met all three goals on the four days tested. Compared with the four-VM rule, it used 1.38% less energy (81.67 to 80.54 kWh), made 330 fewer moves (992 to 662) and reduced the share of requested CPU work missed from 0.01381% to 0.01215%.

Keep room for incoming VMs by retaining the 95% admission limit. For VMs already running, start overload relief only when total CPU demand exceeds 100% of capacity. A server at 97% can still do all the work. The four-VM limit for optional shutdowns stays in place. The forecast breaks ties between plans that empty the same number of servers.

| Recording | Energy saved | Server-minutes saved | Moves, old to new | CPU work missed, old to new |
| --- | ---: | ---: | ---: | ---: |
| March 25 | 2.102% | 144.73 | 294 to 226 | 0.017007% to 0.015847% |
| April 3 | 0.065% | 5.05 | 18 to 16 | 0.002173% to 0.002164% |
| April 11 | 2.036% | 140.05 | 387 to 259 | 0.022679% to 0.019697% |
| April 12 | 1.480% | 95.44 | 293 to 161 | 0.015815% to 0.012923% |

The earlier forecast tie-breaker emptied four-VM servers more often on every day. It made 1,094 moves and used 81.39 kWh. Changing only the overload trigger cut those moves to 662 and saved another 0.85 kWh. The change is a scheduling improvement. These trials do not isolate the value of forecasting itself. CPU performance here means total work delivered. These are reused development days, so validate on fresh workloads before changing the default.

Two other tests fell short. Preferring fewer moves within one plan passed only on April 12 with negligible savings. Moving the busiest VM first missed more CPU work on every day. All 36 additional simulation runs passed the power, placement and work checks.

Rebuild the comparisons with python -B scripts/research/summarize_forecast_tie.py --variant band (or fewest or relief). The timing test added -PhysicalTrigger to -ForecastTieOnly -MaxEvacuationVms 4. Evidence is in results/predictor_investigation/evacuation_cost_study/band.json, fewest.json and relief.json.

## 2026-12-11 | When should we leave the VMs alone?

The revised rule saved energy, reduced moves and delivered more CPU work on four days. It matched the four-VM baseline on the other two. Across six days, energy fell from 126.499 to 125.708 kWh, moves fell from 1,012 to 652 and missed CPU work fell by 14.9%. April 3 saved only about seven server-seconds.

| PlanetLab day | Energy saved | VM moves, baseline to revised | Requested CPU work missed |
| --- | ---: | ---: | ---: |
| March 3 | 0% | 8 to 8 | 0.001633% to 0.001633% |
| March 6 | 0% | 12 to 12 | 0.001509% to 0.001509% |
| March 25 | 2.545% | 294 to 213 | 0.017007% to 0.015450% |
| April 3 | 0.0013% | 18 to 8 | 0.002173% to 0.001743% |
| April 11 | 0.658% | 387 to 235 | 0.022679% to 0.017717% |
| April 12 | 0.782% | 293 to 176 | 0.015815% to 0.013661% |

Keep the four-VM limit and 95% admission limit. Skip an optional plan that moves four VMs from one server if the five-minute forecast shows no net reduction in running servers. Keep the 95% overload trigger until the first selected plan predicts a net shutdown. Then switch to a 100% overload trigger for the rest of that run. The switch occurs at planning time. Required overload moves remain available.

The first version switched immediately and slightly increased missed work on both March 3 and 6. Waiting for a worthwhile plan removed those losses. All 36 new simulations passed power, placement and CPU work checks. We used these six days to develop the rule, so independent validation is still needed. The comparison measures the combined scheduling changes.

Evidence is in results/predictor_investigation/evacuation_cost_study. Run python -B scripts/research/summarize_forecast_tie.py --variant delayed for delayed.json or use reserve for the first version. The revised run adds -ForecastTieOnly -PhysicalTrigger -CheckReserve -WaitForPlan to the four-VM baseline.
