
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

## Fourth-day CPU contention follow-up

The frozen rule's excess CPU work missed came from contention. Across the day, the light group's server time above CPU capacity rose from 53 to 92 seconds, and the middle group's rose from 118 to 161. Integrated excess demand explains about 11,274 and 28,604 million additional missed instructions outside the direct copying penalty.

At minute 675, the light group's server 2 forecast was 7,958 MIPS, below its 8,000 MIPS capacity. Actual demand rose to 9,219 MIPS. At minute 1110, the middle group's server 3 forecast was 7,089 MIPS and demand rose to 9,816 MIPS. In both cases the recorded VM membership matched at the two reading boundaries. The prior forecasts are reconstructed from causal prefixes. Neither warning would fire at a forecast trigger of 8,000.

We tested four changes on the same workloads. The first began checking forecasts at 90% current demand. The second started relief at 95% current demand regardless of forecast. The third required the proposed destination group for a five-VM move to fit physical CPU capacity at each of the last three readings. The fourth added a five-point buffer to the wider forecast warning. All 36 simulations passed power, placement and continuous work checks. The forecast replay and reactive controls matched.

The recent-reading placement check used 19.045 kWh and moved 140 VMs in the middle group, versus 19.439 kWh and 177 moves for the four-VM baseline. It still missed 0.009077% of CPU work against 0.008223%. The light group tied the existing frozen candidate. No variant passed the three-group target, so another fresh holdout was deferred.

[Contention around forecast misses](relief_contention.json) and [all tested policies](relief_variants.json). Regenerate these using scripts/research/audit_day4_contention.py and scripts/research/audit_day4_relief_variants.py.

## Warning margin based on recent CPU increases

For a server already above 95% CPU, add the largest CPU increase over the last three five-minute steps to its next forecast, capped at five percentage points of physical capacity. Reconstruct the CPU history for the VMs currently on the server from past trace readings. Keep other settings from the frozen early-warning rule.

| Azure day-four group | Energy baseline to candidate (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.60410 | 99 to 89 | 0.0047961% to 0.0056472% |
| Middle | 19.43930 to 19.35239 | 177 to 173 | 0.0082234% to 0.0093024% |
| Heavy | 24.38789 to 23.40665 | 281 to 154 | 0.0123784% to 0.0099138% |

The adaptive margin failed the light group on energy and CPU work, and the middle group on CPU work. Against the frozen early-warning rule it used more energy, made more moves or missed more work in every group. All nine runs passed accounting checks and matched reactive controls. The per-group target for fresh validation was missed.

## Forecast check for overload relief destinations

During overload relief, the experimental planner prefers destinations that pass the existing eligibility checks and are forecast to stay at or below 95% CPU after adding the VM. It uses the existing search when no destination qualifies. This experiment uses the same Azure day-four workloads and the frozen early-warning policy as the control.

The light and heavy groups matched the frozen early-warning policy on energy, migrations and CPU work missed. The middle group used 19.134 versus 19.177 kWh and made 171 versus 174 moves, but missed 0.009985% versus 0.009223% of requested CPU work. Its CPU loss was also above the four-VM baseline of 0.008223%. All nine runs passed the power, placement and CPU accounting checks. The per-group target for fresh validation was missed.

## VM choice during overload relief

If the usual VM choice would leave the source above physical CPU capacity after relief, choose the VM with the highest current demand. The experiment keeps the usual choice when it is sufficient, along with the frozen warning and evacuation rules.

| Azure day-four group | Energy baseline to candidate (kWh) | Migrations | Requested work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.47284 | 99 to 92 | 0.0047961% to 0.0058076% |
| Middle | 19.43930 to 19.19169 | 177 to 151 | 0.0082234% to 0.0085918% |
| Heavy | 24.38789 to 21.55184 | 281 to 71 | 0.0123784% to 0.0075335% |

Against the frozen early-warning rule, middle-group energy increased from 19.17740 to 19.19169 kWh. Migrations fell from 174 to 151 and missed work fell from 0.0092233% to 0.0085918%. The light group performed worse on all three metrics. The heavy group tied on all three. All nine simulations passed power, placement and CPU accounting checks. The light and middle groups missed the per-group CPU target for fresh validation.

## One-hour CPU history check for large shutdown moves

For optional four- and five-VM moves, the experimental policy checks the proposed destination group at each of the previous twelve five-minute readings. It rejects that destination if the group would have exceeded physical capacity at any point. It retains the current and forecast checks and the separate overload relief path.

| Azure day-four group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.61697 | 99 to 61 | 0.0047961% to 0.0043718% |
| Middle | 19.43930 to 19.33672 | 177 to 133 | 0.0082234% to 0.0085970% |
| Heavy | 24.38789 to 22.48529 | 281 to 57 | 0.0123784% to 0.0055982% |

Against the frozen early-warning rule, all three groups had fewer migrations and missed less CPU work but consumed more energy. Against the four-VM baseline, the light group failed on energy and the middle group failed on missed work. All nine simulations passed power, placement, and CPU accounting checks. The candidate missed the target for fresh validation.

## Shorter CPU history checks

Compared six and nine five-minute readings with the existing twelve-reading check for optional four- and five-VM moves. All other settings matched the frozen early-warning policy.

| Group | History | Energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|---:|
| Light | 30 min | 15.48617 | 72 | 0.0052871% |
| Light | 45 min | 15.61697 | 61 | 0.0043718% |
| Middle | 30 or 45 min | 19.33672 | 133 | 0.0085970% |
| Heavy | 30 min | 22.38290 | 58 | 0.0053206% |
| Heavy | 45 min | 22.06236 | 66 | 0.0057270% |

The light baseline used 15.48683 kWh, made 99 moves, and missed 0.0047961% of work. A 30-minute check nearly tied energy but missed more work. At 45 minutes it matched the one-hour rule, which improved CPU delivery but used 0.84% more energy than baseline. The middle group matched the one-hour rule under both shorter checks and still exceeded baseline CPU loss of 0.0082234%. Both variants beat baseline on all three measures in the heavy group. All 18 simulations passed power, placement and CPU accounting checks. The per-group target for fresh validation was missed.

## Applying the 45-minute check only to five-VM moves

The test kept the nine-reading check for optional five-VM evacuations and used the frozen early-warning rule's existing checks for smaller moves.

| Azure day-four group | Energy baseline to candidate (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.35508 | 99 to 77 | 0.0047961% to 0.0052401% |
| Middle | 19.43930 to 19.04488 | 177 to 140 | 0.0082234% to 0.0090771% |
| Heavy | 24.38789 to 22.44196 | 281 to 79 | 0.0123784% to 0.0064933% |

All nine runs passed power, placement and CPU accounting checks. The light group matched the frozen early-warning rule on the three main metrics. Compared with checking both four- and five-VM moves, energy improved in the light and middle groups, while missed work rose in both. The per-group CPU target for fresh validation was missed.

## Applying the 45-minute check only to four-VM moves

The test checked nine past CPU readings only for optional four-VM evacuations. Five-VM moves retained the earlier current and forecast CPU limits.

| Azure day-four group | Energy baseline to candidate (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.57338 | 99 to 66 | 0.0047961% to 0.0044649% |
| Middle | 19.43930 to 19.55472 | 177 to 119 | 0.0082234% to 0.0077124% |
| Heavy | 24.38789 to 22.16486 | 281 to 83 | 0.0123784% to 0.0068997% |

Missed CPU work and migrations fell in all three groups. Light and middle energy rose 0.56% and 0.59%. Heavy energy fell 9.12%. All nine simulations passed power, placement and CPU accounting checks. The light and middle groups missed the energy target for fresh validation.

## Thirty-minute CPU history check for four-VM moves

The experiment shortened the history check for optional four-VM moves from nine to six five-minute readings. Five-VM moves kept their existing CPU checks.

| Azure day-four group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.48617 | 99 to 72 | 0.0047961% to 0.0052871% |
| Middle | 19.43930 to 19.42408 | 177 to 130 | 0.0082234% to 0.0082412% |
| Heavy | 24.38789 to 22.38290 | 281 to 58 | 0.0123784% to 0.0053206% |

Compared with 45 minutes, energy fell in the light and middle groups but both made more moves and lost more CPU work. The light group effectively tied baseline energy and the middle group saved 0.08%. Both missed the per-group CPU target, so fresh validation was deferred. All nine simulations passed the power, placement and CPU accounting checks.

## Thirty-five-minute CPU history check for four-VM moves

The experiment used seven five-minute readings for optional four-VM moves. Other settings matched the 30- and 45-minute checks.

| Azure day-four group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.57338 | 99 to 66 | 0.0047961% to 0.0044649% |
| Middle | 19.43930 to 19.45324 | 177 to 131 | 0.0082234% to 0.0084902% |
| Heavy | 24.38789 to 22.48599 | 281 to 90 | 0.0123784% to 0.0072416% |

The light group matched the 45-minute check. The middle group used 0.07% more energy than the baseline and missed more CPU work. The heavy group saved 7.80% energy and improved both other metrics. All nine simulations passed power, placement and CPU accounting checks. The light and middle groups missed the per-group target for fresh validation.

## Forty-minute CPU history check for four-VM moves

The experiment used eight five-minute readings for optional four-VM moves. Other settings matched the 30-, 35- and 45-minute checks.

| Azure day-four group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.57338 | 99 to 66 | 0.0047961% to 0.0044649% |
| Middle | 19.43930 to 19.55533 | 177 to 135 | 0.0082234% to 0.0083683% |
| Heavy | 24.38789 to 22.34001 | 281 to 87 | 0.0123784% to 0.0069953% |

The light group matched the 35- and 45-minute results. The middle group missed both the energy and CPU targets. The heavy group passed all three measures. All nine simulations passed power, placement and CPU accounting checks. Fresh validation was deferred because two groups missed a target.

## Small allowance for the oldest reading in the 35-minute check

For four-VM moves, the six most recent five-minute readings kept the full capacity limit. The seventh reading could exceed capacity by up to 5%. Current demand and forecast limits stayed the same.

| Azure day-four group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.48683 to 15.57338 | 99 to 66 | 0.0047961% to 0.0044649% |
| Middle | 19.43930 to 19.45324 | 177 to 131 | 0.0082234% to 0.0084902% |
| Heavy | 24.38789 to 22.00387 | 281 to 60 | 0.0123784% to 0.0058834% |

The light and middle groups matched the strict 35-minute check. The heavy group improved on all three measures relative to the strict check. All nine simulations passed power, placement and CPU accounting checks. Fresh validation was deferred because the light and middle groups missed the per-group target.

## Where the 45-minute rule spent its extra powered time

The full-day occupancy audit agrees with the power ledger. The largest light-group gap was 25 occupied server-minutes during simulation hour 13. The largest middle-group gap was about 35 during hour 17. At five-minute boundaries in those hours, the fixed-placement screen first found a feasible source evacuation at minute 810 and 1070 respectively. The simulator selected a shutdown plan at both points. The screen checks receiving servers against current and predicted CPU demand, the VM count from resource limits, and the previous nine readings for four-VM moves. It holds all VMs outside the evacuated source in place. Forecast values come from the log where available, with a trace-prefix estimate elsewhere. The latter is approximate and may differ from the simulator's observed history.

Earlier in those hours, total CPU demand sometimes fit on fewer servers even though no single-source move passed the screen. This is a lead for a targeted redistribution test, with CPU, RAM, bandwidth, storage and transfer feasibility checked before using it in simulation. Total CPU capacity alone cannot establish that a placement works. The energy target still has to be demonstrated across groups and then checked on fresh workloads.

## Rebalancing before a shutdown

In the hours with at least 9.5 extra occupied server-minutes, screened plans that move up to two VMs between remaining servers before emptying a separate server. The screen used current demand, a five-minute estimate from the trace prefix, the nine-reading constraint for four-VM evacuations, and the resource limit of eight residents. The actual next reading was evaluated separately as a diagnostic. This is a CPU and resident-count screen. Live transfer feasibility and savings still require simulation.

In the light group's largest gap, the first qualifying plan was at minute 795, 15 minutes before the recorded evacuation. It had four total moves and fit the actual next reading. In the middle group's largest gap no plan passed, but earlier windows offered candidates. At minute 850, one rearrangement plus one evacuation move fit current demand, the forecast, and the next actual reading. These points are candidates for a bounded planner experiment with a shared move budget. They do not establish how long the servers stay off or whether the full-day target is met.

[Rebalancing screen](45fourth_two_move_screen.json). Replay with python -B scripts/research/audit_45fourth_rebalance.py.

## Checking the order of VM moves

The offline screen now checks that each helper VM fits before it moves. It tries both orders for two helper moves and keeps the original forecast and final placement checks. It assumes each move finishes before the next begins.

This ruled out the light group's apparent early shutdown at minutes 795, 800 and 805. The two helper moves traded VMs between servers. One receiving server would temporarily exceed the 7,600 MIPS planning limit, while starting with the other move would require a ninth VM slot. Other light-group opportunities, including minute 695, still passed. The middle group's two-move plan at minute 850 still passed, and its largest gap still had no qualifying plan. These are offline results. They establish neither shutdown duration nor savings in a live simulation.
[Sequential screen results](45fourth_sequential_screen.json). Replay with `python -B scripts/research/audit_45fourth_rebalance.py --sequential`.

## Transfer timing for screened plans

The 45-minute rule's migration logs show a median of 3.277 seconds per transfer in both groups. Using that duration for each proposed move in sequence, the middle group's 2-move plan at minute 850 overlaps a migration the current rule starts immediately. At minute 860, a 3-move plan has a clear window against the recorded transfers (about 10 seconds for the plan, 25 minutes until a recorded move touches those servers). At minute 1000, a 6-move plan could finish about 70 minutes before the same source next empties in the recorded run. In the light group, the 4-move plan at minute 695 could finish about 5 minutes before the recorded source empties.

The timing screen uses the existing run as a reference. If the new moves execute, subsequent decisions may change. An earlier empty source does not establish lower total powered time, lower energy, or better CPU delivery.
[Transfer window results](45fourth_transfer_windows.json). Replay with `python -B scripts/research/audit_45fourth_transfer_windows.py`.

## Live replay of the middle-group plan at minute 860

The simulator completed all 3 planned moves in 9.8304 seconds. At the next 5-minute CPU update it moved VM 8 from server 0 into the server the plan had just emptied. Server 2 was empty for 4.89 minutes. The full-day replay made 18 more migrations and accumulated 25.2 more powered server-minutes than the unchanged 45-minute rule.

| Rule | Energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Four-VM baseline | 19.439303 | 177 | 0.0082234% |
| 45-minute rule | 19.554719 | 119 | 0.0077124% |
| 45-minute rule with targeted replay | 19.628226 | 137 | 0.0087109% |

All 3 policy runs cleared the power, forecast history, placement, and continuous CPU work checks. The replay is a diagnostic on a previously examined workload. It is rejected as a policy change. The next analysis should test whether a plan leaves enough capacity over several readings, especially on the server that donated helper VMs and then received the evacuated VM.
Reproduce with the settings in [run metadata](20190365_replay_860_run.json) and [the transfer events](20190365_replay_860_events.txt).

## CPU headroom after evacuation and light-group replay

The offline audit holds each proposed placement fixed and checks recorded CPU demand for 30 minutes. In the middle-group replay at minute 860, server 0 would need 7,858 of its 8,000 MIPS at the next update, above the 7,600 MIPS planning limit. A different server would exceed physical capacity 15 minutes after the move. Every screened middle-group plan exceeded physical capacity within 30 minutes under fixed placement. This uses future readings for diagnosis only.

The light-group plan at minute 685 stayed within physical CPU capacity in the offline audit. The live replay emptied its source 14.84 minutes before that source was used again. Compared with the four-VM baseline, the replay used 15.370457 instead of 15.486825 kWh and made 82 instead of 99 migrations. The share of requested CPU work missed increased from 0.0047961% to 0.0053649%. Compared with the 45-minute rule, the replay saved 69.6 powered server-minutes and made 16 more migrations. All 3 policy runs passed the power, forecast history, placement and continuous CPU-work checks. The replay misses the CPU target, so fresh validation is deferred.
[CPU headroom audit](45fourth_shutdown_headroom.json) and [light-group replay results](20190350_replay_685_experiments.csv).

## Replay comparisons and where the CPU work went

The light-group minute-685 replay missed 12,134 more MI than the unchanged 45-minute rule. The first 30 minutes after the move accounted for 1,568 MI of that difference. The largest later differences were at minutes 1325, 990 and 850. This points to changes in later placements and migrations as well as the cost of the first moves. The work audit sums the same interval records used by the simulator and reconciles them with its full-day ledger.

| Group and diagnostic replay | Energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light four-VM baseline | 15.486825 | 99 | 0.0047961% |
| Light minute 685 with earlier overload warnings | 15.326844 | 88 | 0.0060038% |
| Light minute 690 | 15.704665 | 53 | 0.0034846% |
| Light minute 695 | 15.719249 | 53 | 0.0034738% |
| Middle four-VM baseline | 19.439303 | 177 | 0.0082234% |
| Middle minute 1000 | 19.439182 | 125 | 0.0074108% |
| Middle minute 1005 | 19.453894 | 130 | 0.0080582% |

All 15 simulations from the five completed replays passed power, forecast history, placement and continuous CPU-work checks. The middle minute-1000 replay used effectively the same energy as baseline, a difference of 0.000121 kWh. It used a plan chosen from a previously examined trace and cannot establish a general rule. The light group still misses one target in every completed replay.

The 30-minute screen checked all enumerated final placements against the six following CPU readings. It found one qualifying middle-group time, minute 850, with a different three-move plan. The simulator rejected its first move during live admission. The light-group minute-685 replay with largest-VM overload relief also stopped because the earlier policy change altered placement and the scripted VM was absent from its expected source. Neither failed replay produces a comparable result. Future CPU readings in this screen were used solely for diagnosis. In the six-reading output the legacy field fits_actual_next_reading refers to all six readings.
[Light-group CPU work audit](20190350_replay_685_work.json) and [30-minute placement screen](45fourth_sequential_observed_6.json).

## Check CPU demand left behind after overload relief

After the existing relief checks allow VM selection, the candidate checks what would stay on an overloaded server if the normal choice moved. If the remaining VMs would exceed CPU capacity now or at the next reading according to the forecast, it looks for the smallest VM whose departure clears both checks. The existing selection remains the fallback. There are no workload-specific times or replay moves in this rule.

| Azure group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.486825 to 15.355113 | 99 to 77 | 0.0047961% to 0.0043415% |
| Middle | 19.439303 to 19.787073 | 177 to 85 | 0.0082234% to 0.0048455% |
| Heavy | 24.387893 to 22.252660 | 281 to 91 | 0.0123784% to 0.0071349% |

The light and heavy groups pass all three targets. The middle group used 1.79% more energy and accumulated 119.2 extra powered server-minutes versus baseline. It emptied a source 13 times versus 28 for baseline and 20 for the unchanged 45-minute rule. Those counts describe placement behavior, and the power ledger confirms the extra runtime. Fresh validation was deferred.

Compared with the unchanged 45-minute rule, the light replay at minute 685 added 6,171 MI of direct migration copy loss and 5,963 MI of other CPU loss. The new rule, without any scripted moves, reduced both components versus the four-VM baseline in this group. All 9 simulations passed the power, placement and CPU work checks. Forecast replay matched exactly for every group. The run options differ from the 45-minute policy only by the new flag. Reproduce with scripts/research/run_azure_45fourth.ps1 -CheckResidualDemand.

## Why the middle group kept servers on and the shorter-history test

Between minutes 720 and 1070, the 45-minute rule with the new CPU relief check kept the same 16 VMs spread evenly over 4 servers. It made no moves in that window before minute 1070. The four-VM baseline emptied server 4 at minute 815. The candidate emptied that server at minute 1070. Other servers also changed occupancy, so the full-day difference was 119.2 powered server-minutes.

In an offline screen of that window, 39 five-minute points had a complete evacuation that fit both current and estimated CPU demand. None also passed the nine-reading CPU history check. The screen approximates the simulator forecast where logged values are unavailable. Preferring active destinations for overload relief matched the previous results across all groups. Using 35 minutes of history left middle-group energy essentially unchanged from the 45-minute candidate. Using 25 minutes recovered 94.6 powered server-minutes in the middle group, leaving 24.6 extra versus baseline.

| Azure group | Baseline to 25-minute energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.486825 to 15.355113 | 99 to 77 | 0.0047961% to 0.0043415% |
| Middle | 19.439303 to 19.510986 | 177 to 129 | 0.0082234% to 0.0073614% |
| Heavy | 24.387893 to 22.180036 | 281 to 102 | 0.0123784% to 0.0074873% |

The 25-minute rule still missed the middle energy target by 0.37%. All 9 policy runs in that comparison passed power, placement and continuous CPU work checks, with exact forecast replay. An initial run overlapped a shared build and failed to load a Java class. The successful comparison was executed serially.
[Middle-group placement screen](20190365_residual_cpu_placement_screen.json). Reproduce with `python -B scripts/research/audit_azure_post_burst.py 20190365 residual_cpu`.

## Twenty-minute check and stall rule

The fixed 20-minute history check closed the middle energy gap. Against the four-VM baseline it used 19.379570 instead of 19.439303 kWh, made 124 instead of 177 migrations, and missed 0.0075018% instead of 0.0082234% of requested CPU work. Heavy also beat the baseline on all three measures. Light missed the energy target at 15.616696 instead of 15.486825 kWh, with 48 instead of 99 migrations and 0.0032450% instead of 0.0047961% CPU work missed.

The stall rule uses 25 minutes normally and 20 after 60 minutes without a new shutdown plan, following the first shutdown plan. It applies only to four-VM moves, with the residual-CPU rule and all other checks unchanged. It matched the fixed 20-minute metrics in all three groups. The 20-minute and stall runs passed the simulator's power, placement and CPU work checks. No shared rule cleared all groups, so fresh-workload validation was deferred.

## Check one more CPU reading when the destination fills its memory

The same rule passed all three development groups. For an optional four-VM evacuation, check 20 minutes of CPU history. If placing a VM would use the receiving server's last available RAM, check 25 minutes for that placement. Keep the five-minute forecast and the check on CPU demand left behind after overload relief.

The first difference between the fixed 20- and 25-minute runs explained why this was worth testing. In light, the 20-minute rule moved four VMs to one server at minute 665, filling its memory. In middle, the four VMs moved to three servers at minute 775. Each destination still had room. The new rule uses available memory during planning. It never uses the group's label or a scripted time.

| Group | Baseline to candidate kWh | Powered server-minutes saved | Migrations | Requested CPU work missed |
|---|---:|---:|---:|---:|
| Light | 15.486825 to 15.355113 | 45.16 | 99 to 77 | 0.0047961% to 0.0043415% |
| Middle | 19.439303 to 19.379570 | 20.49 | 177 to 124 | 0.0082234% to 0.0075018% |
| Heavy | 24.387893 to 22.208053 | 747.51 | 281 to 59 | 0.0123784% to 0.0054730% |

Across the three matched 24-hour simulations, energy fell 4.00%, migrations fell from 557 to 260 and missed work fell 35.58% relative to baseline. Most energy savings came from heavy. Each group received identical CPU requests under both rules. All nine candidate-batch policy runs passed power, placement and continuous work checks. All 40,699 checked forecasts matched their replay. Both policies use forecasts, so the comparison measures the whole policy.

Freeze the candidate before testing day 5. Use trace seconds [345600, 432000), VM identifiers starting with g through n, and the existing selection procedure. Take 16 unique complete VM CPU files per daily average range (45% to under 55%, 60% to under 70%, 75% to under 85%), highest variance first. Reject previously used VM identities and file hashes. Each group must use less energy, make fewer migrations and miss less requested CPU work than the four-VM baseline.
[Matched results](residual_fullram_comparison.json). Reproduce the development candidate in a clean run directory with `./scripts/research/run_azure_45fourth.ps1 -FullRamHistory`.

[Fresh Azure test and limits of the result](../azure_day5/README.md).
