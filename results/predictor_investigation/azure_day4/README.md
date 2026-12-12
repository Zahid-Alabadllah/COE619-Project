
## 2026-12-13 | Frozen early warning on a fourth Azure day

Tested the frozen rule from 033d889 on 48 disjoint Azure 2019 VM traces. The window was [259200,345600) seconds with prefixes Y, Z and a through f. Selection used the 16 most variable complete traces within each mean CPU band. The eligible pools contained 479, 121 and 78 VMs. The audit checked 364 prior unique archived trace hashes and 316 prior unique archived names. The settings matched the day-three runs.

| Group | Energy saved | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 0.85% | 99 to 77 | 0.004796% to 0.005240% |
| Middle | 1.35% | 177 to 174 | 0.008223% to 0.009223% |
| Heavy | 11.63% | 281 to 71 | 0.012378% to 0.007534% |
| Combined | 5.45% | 557 to 322 | 0.009111% to 0.007528% |

Combined energy fell from 59.314 to 56.084 kWh. Combined missed work is weighted by offered CPU work. Energy and migrations improved in all groups. CPU delivery improved overall and in the heavy group. Increased loss beyond direct copying outweighed the copying savings in the light and middle groups. The candidate missed the per-group CPU target. All 18 simulations passed placement, power and CPU accounting checks. Reactive controls and forecast replay matched. This holdout is one Azure day and the selection favors variable CPU workloads.

[Paired comparison](comparison.json) and [trace disjointness checks](disjointness.json). Run scripts/research/run_azure_day4_earlybusy.ps1 in a clean output location with the archived manifests. Raw trace reconstruction uses Azure V2 CPU shards 20 through 26 and scripts/research/azure_day2.py with --day4.
