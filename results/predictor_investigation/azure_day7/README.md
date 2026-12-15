# Independent Azure day-7 comparison

The frozen rule passed all three measures on day 6. In the middle group, server 2 emptied at minute 90 rather than 95 under the prior candidate, recovering five powered server-minutes. Compared with the four-VM baseline, that group saved 0.27 powered server-minutes and used 0.004% less energy. The same rule ran on 48 previously unused Azure VMs. The day-7 results were:

| Group | Energy (kWh), baseline to candidate | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 16.698057 to 16.404897 | 227 to 166 | 0.0204384% to 0.0177966% |
| Middle | 18.378766 to 18.391978 | 219 to 161 | 0.0114885% to 0.0100310% |
| Heavy | 22.267656 to 22.059520 | 185 to 52 | 0.0061388% to 0.0030266% |

Total energy fell 0.85%. Migrations fell from 631 to 379 and total missed work fell 20.86%. Light and heavy passed all three measures. Middle missed the energy target by 0.072% and accumulated 4.51 extra powered server-minutes. Its largest occupied-time penalty was about 15 minutes in hour 13, mostly offset by a gain in hour 16. The all-group criterion remains open.

The candidate was frozen in commit 1a8386e before selecting the day-7 workload. The selection used eight Azure V2 CPU trace shards, seconds [518400, 604800), and VM ID prefixes w through z and 0 through 3. The duplicate audit verified 48 different identities and trace hashes with 288 five-minute readings each. All 18 simulations passed power, placement and CPU work checks. All forecast replays matched exactly.

- [Matched metrics](history_variants.json)
- [Middle-group hourly occupancy](middle_occupancy.json)
- [Input overlap audit](disjointness.json)

To reproduce with the archived input files, run scripts/research/run_azure_45fourth.ps1 -Day7 in a clean simulation directory. Run python -B scripts/research/audit_azure_day6_history.py --day7 to verify the saved logs and comparison.

## Try other destinations when the first assignment fails

The 15-minute history test and ordering VMs by the larger of current or predicted CPU demand each left the middle group's results unchanged. At minute 820 the offline screen found a feasible assignment for the four VMs on server 1 under the existing history checks. That led to testing alternate destinations in the simulator.

For an optional group of four, the planner starts with the original destination ranking. If it cannot place a later VM, it restores the previous reservation and tries the next eligible destination. Every attempt uses the same resource, forecast and history checks. The experiment uses the existing VM order.

In middle, the simulator emptied server 1 at minute 820. The earlier candidate emptied server 3 at minute 825. The new plan also changed later placements. Over the whole day, the new rule used 18.348426 kWh versus 18.378766 for the four-VM baseline, made 158 migrations versus 219 and missed 0.0091819% of requested work versus 0.0114885%. Powered time fell by 10.44 server-minutes versus the baseline. Light and heavy retained the frozen rule's passing results. All three variants passed the simulator checks and replayed their forecasts exactly.

Day 7 is development data for this change. Freeze the rule before testing day 8. Use trace seconds [604800, 691200), Azure V2 CPU files 46 through 52, and VM ID prefixes 4 through 9, + and /. Use the existing 16-VM count, mean CPU bands, highest-variance selection and overlap checks. Compare energy, migrations and missed CPU work in each group.
