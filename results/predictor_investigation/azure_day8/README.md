# Independent Azure test of alternative four-VM destinations

The new rule tries another eligible destination if its first choices leave a four-VM evacuation incomplete. It found the day-7 middle-group move at minute 820 and made all three day-7 groups pass. The rule was frozen in commit 88b4e5e before the independent day-8 selection.

| Group | Energy (kWh), baseline to candidate | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.481077 to 15.277027 | 70 to 69 | 0.0042551% to 0.0054752% |
| Middle | 18.853241 to 18.662744 | 145 to 93 | 0.0054858% to 0.0045681% |
| Heavy | 24.627149 to 23.632008 | 247 to 124 | 0.0099487% to 0.0064845% |

Over the 48 fresh VMs, total energy fell 2.36%, migrations fell from 462 to 286, and total missed CPU work fell 20.49%. Middle and heavy beat the baseline on all measures. Light missed more CPU work despite using less energy and making one fewer move.

The largest extra light-group CPU loss occurred at minute 185. The candidate's server 1 needed 9,811 MIPS, while the busiest baseline server needed 8,327 MIPS. Both had 8,000 MIPS available. The two policies had moved different VMs when emptying server 2 at minute 165. The candidate lost about 2,803 fewer million instructions to copying but about 19,435 more to other CPU shortfalls over the day. Rerunning light with the four-VM destination search disabled produced the same headline metrics, so that new search did not cause the regression in this group.

The duplicate audit verified 48 unique, complete CPU files. Both rules received the same CPU requests. All 18 policy simulations and the three diagnostic runs passed power, placement and CPU-work checks. Forecast replay matched exactly.

- [Matched results](history_variants.json)
- [Trace identity and hash checks](disjointness.json)
- [Light CPU loss and move details](light_cpu_loss.json)
- [Day-7 development comparison](../azure_day7/history_variants.json)

Reproduce the paired evaluation in a clean run directory with scripts/research/run_azure_45fourth.ps1 -Day8. Verify the saved runs with python -B scripts/research/audit_azure_day6_history.py --day8.
