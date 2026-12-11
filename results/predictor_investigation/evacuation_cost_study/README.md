## 2026-12-11 | Is moving the VMs worth the CPU cost?

Keep the four-VM rule for now. The new rule saved no extra energy on either day.

| PlanetLab recording | Energy, four-VM to new (kWh) | CPU work missed | Moves |
| --- | ---: | ---: | ---: |
| March 25, 2011 | 20.0821 to 20.3141 | 0.01701% to 0.01393% | 294 to 239 |
| April 3, 2011 | 22.7267 to 22.7267 | 0.00217% to 0.00217% | 18 to 18 |

On March 25 the new rule protected CPU work but kept servers running for 79.5 extra minutes in total. April 3 offered few moves and the results tied.

Both planners used the same five-minute forecast and the 16 highest average CPU traces on each day for 24 hours. These days were new to this policy comparison. The experimental rule estimates the work lost while copying each VM as its CPU demand times copy duration times the simulated 10% penalty. We chose a budget equivalent to copying one 2 GiB VM using half a server. Equal VM memory and link speeds make this a 50% source demand cutoff here. The planner still ranks plans by expected powered time. This is our own simplified test inspired by VDC Planner. It does not measure network energy directly.

All 12 simulations passed the power, placement and CPU work checks. Run python -B scripts/research/summarize_transfer_budget.py to reproduce the comparison from the archived logs in online_holdout_20110325 and online_holdout_20110403. Evidence is in results/predictor_investigation/evacuation_cost_study.
