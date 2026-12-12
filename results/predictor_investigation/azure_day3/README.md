
## 2026-12-11 | Frozen relief rule on a fresh Azure day

The 50-minute rule fixed the original Group 1. After any server has actually been off for 50 minutes, start overload relief at 97.5% capacity. Keep the usual smallest-RAM VM choice if it clears the overload. Otherwise prefer the smallest CPU demand that restores 5% headroom, or the largest available if none suffices. Keep the previous evacuation and forecast destination rules. The 50-minute threshold uses ten five-minute intervals and was selected during development.

On the three development groups, energy fell from 57.544 to 57.279 kWh, moves from 322 to 192, and missed CPU work from 0.005288% to 0.004607%. Group 1 alone used 0.36% less energy, moved 63 instead of 83 VMs, and missed 0.004599% instead of 0.004739% of requested CPU work. All three groups improved on all three metrics.

Frozen commit 74da771 preceded the day-three comparison. From Azure 2019 seconds [172800,259200), select 16 complete traces per mean CPU band by highest variance using ID prefixes Q–X. There were 227, 114 and 99 eligible VMs. All 48 selected IDs and trace hashes were disjoint from the 220 archived prior workloads checked. Day three is one provider day, with groups selected to stress migration.

| Fresh group | Energy saved | Migrations | CPU work missed |
|---|---:|---:|---:|
| 45–55% | −6.89% | 201 → 80 | 0.019193% → 0.008681% |
| 60–70% | 1.23% | 252 → 212 | 0.015614% → 0.013469% |
| 75–85% | 6.62% | 318 → 138 | 0.012853% → 0.008893% |
| Combined | 1.24% | 771 → 430 | 0.015372% → 0.010355% |

Total energy was 58.190 → 57.468 kWh. Combined CPU loss is weighted by requested work. The lightest fresh group kept servers powered for 6.15 extra server-hours and completed 17 empty-server moves versus 35. Fewer moves helped CPU work, but the rule left more servers running. Keep the four-VM default. This comparison measures the combined policy.

All 81 development simulations and 18 fresh simulations passed power, placement and continuous work checks. Forecast replay matched. Fresh reactive controls matched across arms. Evidence is in results/predictor_investigation/azure_day3.

[Fresh comparison](comparison.json). See [development diagnosis](../azure_day2/diagnosis.json) for the nine tested variants. Run python -B scripts/research/azure_day2.py compare earned --day3 to audit the archived runs. The paired runner is scripts/research/run_azure_day3.ps1. To rebuild traces, use Azure V2 CPU shards 13 through 21 as target/azure-N.gz. Run python -B scripts/research/azure_day2.py N --day3 for each shard, then use prepare in place of N. The 21st shard starts after the window. Archive hashes and selection details are in each provenance.json.

## 2026-12-12 | Five-minute check for four-VM shutdowns

In the lightest Azure group, the four-VM baseline emptied servers 35 times, including 13 moves of four VMs. The 50-minute policy emptied servers 17 times, including three moves of four VMs. For example, the baseline emptied server 1 around minute 250 for about 100 minutes. The 50-minute policy followed a different placement path and had no four-VM evacuation until minute 520. These are observed occupancy changes. The energy ledger measures actual powered time.

The experimental rule permits a four-VM evacuation when the three-VM cap would apply, provided each destination passes both the existing current CPU limit and the five-minute CPU forecast check at the same limit. Other planner checks still apply.

| Lightest group | Energy (kWh) | Migrations | CPU work missed | Powered server hours |
|---|---:|---:|---:|---:|
| Four-VM baseline | 15.619 | 201 | 0.019193% | 68.95 |
| 50-minute rule | 16.696 | 80 | 0.008681% | 75.10 |
| Five-minute check | 16.216 | 135 | 0.016148% | 72.36 |

The check recovered 2.74 powered server-hours and 0.480 kWh compared with the 50-minute rule. It still used 3.82% more energy than the four-VM baseline and gave back some migration and CPU gains. The middle group used 18.670 kWh with 188 moves and 0.013657% missed CPU work. The heaviest group matched the 50-minute rule. All nine additional simulations passed the power, placement, and work checks. Forecast replay matched. The lightest group missed the adoption target, so there was no fresh holdout run.
\n
The full results and empty periods are in [the comparison](safe4_comparison.json). Rebuild with python -B scripts/research/audit_azure_safe4.py. The experiment runner is scripts/research/run_azure_safe4.ps1.

## 2026-12-12 | Expected downtime before a four-VM move

The first test used actual past shutdown durations to estimate savings, capped the estimate at the five-minute forecast horizon, and compared it with a modeled VM copy allowance. All three workloads matched the CPU-check-only results. Estimated copy energy is a screening assumption.

The second test also required the median of up to ten completed shutdowns to reach about ten minutes. It rejected four-VM plans until a completed shutdown was available. This threshold was chosen as two five-minute intervals. The results use the same three Azure groups.

| Group | Energy vs CPU check alone (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 16.216 → 16.391 | 135 → 127 | 0.016148% → 0.015806% |
| Middle | 18.670 → 18.729 | 188 → 183 | 0.013657% → 0.012734% |
| Heavy | 22.086 → 22.713 | 138 → 125 | 0.008893% → 0.007303% |

The light group used 4.94% more energy than the four-VM baseline and had 4.41 extra powered server-hours. All 18 additional simulations passed power, placement and continuous work checks. The energy target for fresh validation was missed.

[All five policies and empty periods](payback_comparison.json). The experiment runners are scripts/research/run_azure_pay4.ps1 and scripts/research/run_azure_pay10.ps1. Rebuild the comparison with python -B scripts/research/audit_azure_payback.py.

## 2026-12-12 | Already-running destinations

The optional four-VM move now has an experimental restriction to powered-on destinations with residents. In the light group, every transfer and the final metrics matched the five-minute CPU check. Energy was 16.216 kWh, with 135 migrations and 0.016148% of requested CPU work missed. At minute 460, four VMs moved from server 1 to two empty servers, but others remained on server 1. That batch was overload relief outside the optional evacuation rule.

| Group | Energy (kWh) | Migrations | CPU work missed |
|---|---:|---:|---:|
| Light | 16.216 | 135 | 0.016148% |
| Middle | 18.744 | 204 | 0.014363% |
| Heavy | 22.115 | 151 | 0.009968% |

The middle and heavy groups each used more energy, moved more VMs, and missed more work than with the five-minute CPU check alone. All nine corrected runs passed power, placement and CPU work checks, including identical reactive controls. Fresh validation was conditional on an energy improvement in the light group.

[Full comparison](active4_comparison.json). Run python -B scripts/research/audit_azure_active4.py to regenerate it.

## 2026-12-12 | Running destinations during overload relief

During migration planning, try eligible running servers with resident VMs first. If none qualifies, use the existing destination search. Initial allocation and the separate optional evacuation planner retain their previous rules. The experiment adds this preference to the five-minute CPU check.

All three groups matched the CPU check alone on energy, migrations, CPU work, and empty periods. The light group's transfer list matched exactly, including the minute-460 move. It used 16.216 kWh, made 135 migrations, and missed 0.016148% of requested CPU work. Compared with the four-VM baseline, energy was still 3.82% higher.

All nine policy runs passed power, VM placement, and CPU work checks. Reactive controls and forecast replay matched. The preference did not clear the energy target for fresh validation.

[Full comparison](reliefactive_comparison.json). Run scripts/research/run_azure_reliefactive.ps1 to reproduce the simulations and python -B scripts/research/audit_azure_reliefactive.py to rebuild the comparison.

## 2026-12-12 | CPU capacity at minute 460

Reconstructed the 16 VMs from the light group's five-minute CPU run. They were split between servers 1 and 2. Their demand was 12,758 and 10,995 MIPS against 8,000 physical MIPS per server. The usual 95% admission limit allows 7,600 MIPS per server, so three servers could admit at most 22,800 MIPS against 23,752 MIPS requested.

Relaxing the limit to full capacity would give 24,000 MIPS in total, but exhaustive CPU placement found no way to fit the individual VMs on three servers. At the next trace reading, 25,694 MIPS of demand exceeded even that total. This is one measured event. It explains why conserving a server at this moment would require leaving some CPU work unmet.

A CPU-only search using the actual next reading found a placement across four servers with seven VM moves while complying with the 95% limit at both readings. This is an offline reference using future data. RAM, storage, bandwidth, transient copy effects, and energy were not evaluated. No replacement policy was simulated. The remaining energy question concerns how quickly the extra servers can be released after the burst.

[CPU placement audit](minute460_cpu_placement.json). Rebuild with python -B scripts/research/audit_azure_minute460.py.

## 2026-12-12 | Forecast capacity after the Azure burst

The four-VM baseline first emptied a server at minute 480 after the minute-460 overload burst. It filled again around minute 485. The five-minute CPU policy first emptied a server at minute 520, and that server stayed empty for about 55 minutes. These times track occupancy after completed transfers.

The new test kept 5% spare CPU for current demand and allowed forecast demand up to the physical limit on optional four-VM moves. The three Azure groups matched the five-minute CPU policy exactly on energy, migrations, CPU work and reconstructed vacancy periods. The light group still used 16.216 kWh and made 135 migrations, with 0.016148% of CPU work missed. Energy remained 3.82% above the four-VM baseline. All nine simulations passed the power, placement and work checks. The forecast replay and reactive controls matched. This candidate missed the energy target for fresh validation.

[Full comparison](physical4_comparison.json). Rebuild with python -B scripts/research/audit_azure_physical4.py.

## 2026-12-12 | Post-burst placement and guarded five-VM moves

The light Azure group's five-minute rule first had a feasible complete evacuation at minute 520 on the recorded placement, and it moved then. From minutes 460 to 575 the forecast rule accrued 380 occupied server-minutes against 415 for the four-VM baseline. This window therefore favored the forecast rule on occupancy. Across the day it accrued 205 more occupied server-minutes. Actual powered time was 204.5 server-minutes higher, according to the energy ledger.

Hours 10–12 and 13–16 accounted for 255 extra occupied server-minutes before offsets elsewhere. The forecast rule usually had six, five and five VMs on three servers there. The four-VM limit prevented complete evacuations. On the exact five-minute snapshots in those hours, a five-VM evacuation passed current and forecast CPU checks at 54 points. At 53 points some five-VM placement fit the current and actual next reading. The feasible assignments can differ between the forecast and actual readings. The recorded forecasts were replayed from causal trace prefixes and checked against logged values when present. Snapshot feasibility uses the configured per-VM resource limits and cannot prove live transfer feasibility or savings.

The simulator experiment let five-VM moves compete with existing plans when the destination fit current demand and the five-minute forecast and the chosen plan predicted a net shutdown. Existing large-move eligibility checks still applied.

| Group | Energy baseline → five VMs (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.619 → 15.283 | 201 → 169 | 0.019193% → 0.020655% |
| Middle | 18.919 → 18.481 | 252 → 212 | 0.015614% → 0.015642% |
| Heavy | 23.651 → 22.495 | 318 → 152 | 0.012853% → 0.008271% |

All nine simulations passed the power, placement and continuous CPU checks. The candidate saved energy and reduced migrations in every group. Missed CPU work increased in the light and middle groups. In the light group, direct copying costs fell by about 16,759 million instructions, but remaining missed work rose by about 36,712 million. Fresh validation depends on meeting the CPU target.

[Placement audit](post_burst_placement.json) and [simulator comparison](forecast5_comparison.json). Rebuild with python -B scripts/research/audit_azure_post_burst.py and python -B scripts/research/audit_azure_forecast5.py.

## 2026-12-12 | Extra CPU headroom for five-VM moves

For optional five-VM evacuations only, the experimental rule lowered the current and five-minute destination CPU limits from 95% to 90%. The four-VM baseline comparison on the three development groups follows.

| Group | Baseline to candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.61925 to 15.34164 | 201 to 178 | 0.0191927% to 0.0203864% |
| Middle | 18.91928 to 18.81639 | 252 to 187 | 0.0156136% to 0.0123966% |
| Heavy | 23.65115 to 22.12944 | 318 to 143 | 0.0128530% to 0.0089439% |

Light-group direct copying loss fell by about 14,256 million instructions against the four-VM baseline. Other missed work rose by about 30,547 million instructions, outweighing that gain. Against the previous five-VM rule, the extra margin reduced this other loss by about 6,165 million instructions but also made nine extra moves and used 0.058 kWh more. All nine simulations passed the accounting checks and matched the reactive controls. The light group still missed the CPU target, so fresh validation was deferred.

[Full comparison](headroom5_comparison.json). Rebuild with python -B scripts/research/audit_azure_headroom5.py.

## 2026-12-13 | Forecast warning before overload

The light group with the 10% five-VM margin spent 170.6 server-seconds above CPU capacity versus 118.0 for the four-VM baseline. Integrating demand above capacity explains approximately 212,767 million instructions of lost work versus 182,224. The largest new spike came at minute 570, 40 minutes after a five-VM evacuation. One host requested 14,136 MIPS with 8,000 available. This event occurred long after the migration completed.

The experimental rule keeps the existing emergency trigger and admits an earlier warning when a server is already above 95% CPU and forecasts exceed physical CPU capacity five minutes later. It checks only hosts without a transfer when applying that warning. The 10% destination margin stays in force for optional five-VM moves.

| Azure group | Energy saved | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 1.22% | 201 to 142 | 0.019193% to 0.016109% |
| Middle | 0.70% | 252 to 194 | 0.015614% to 0.012685% |
| Heavy | 6.43% | 318 to 143 | 0.012853% to 0.008944% |

In the light group, overload-related loss fell to 167,133 million instructions and copying loss fell from 79,689 to 52,701 million instructions versus the four-VM baseline. The rule passed in all three Azure development groups.

Frozen policy commit 033d889 preceded the fresh comparison. The new Bitbrains groups contained 16 complete VM traces each from July 9, August 18 and September 16, 2013. Selection used highest mean demand among eligible traces after excluding IDs found in prior provenance and archived traces. Hashes were checked against prior archived workloads. The natural traces averaged 2.61% to 5.94% CPU. Both policies used identical energy, made zero moves and missed zero CPU work on all three. A separate stress test added 50 percentage points, capped at 100%, to the same recordings. Both policies tied on all three measures there as well, with 7, 5 and 3 moves. This round shows an Azure development win and ties on the fresh provider. Fresh validation under stronger dynamic CPU demand remains open.

All 45 policy runs in this round passed power, placement and CPU work checks. The reactive controls matched across arms and logged forecast replay matched.

[Azure comparison](earlybusy_comparison.json), [CPU contention audit](earlybusy_contention.json), [fresh Bitbrains runs](../earlybusy_bitbrains/comparison.json), and [Bitbrains stress runs](../earlybusy_bitbrains_stress/comparison.json).
