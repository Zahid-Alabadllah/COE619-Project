# Fresh Azure test of the memory-aware rule

All 3 development groups passed. On 48 new Azure VMs, middle and heavy passed all 3 measures. Light used less energy and made fewer moves, but missed slightly more CPU work. Keep the four-VM baseline as the reference and the new rule as a candidate.

The rule checks 20 minutes of CPU history for four-VM moves. It checks 25 minutes if adding a VM would fill the destination's memory. This gives the planner one more reading to check before it uses the last available space. The same rule ran on each group. Commit 944c910 fixed the settings before the new tests.

| Group | Energy saved | Powered server-minutes saved | Migrations, baseline to candidate | Requested CPU work missed, baseline to candidate |
|---|---:|---:|---:|---:|
| Light | 0.83% | 45.33 | 174 to 129 | 0.011686% to 0.011887% |
| Middle | 1.24% | 80.33 | 130 to 95 | 0.005970% to 0.005764% |
| Heavy | 0.006% | 0.49 | 76 to 19 | 0.003643% to 0.001808% |

Across the 3 groups, total energy fell from 56.9415 to 56.5737 kWh. The 0.65% saving came almost entirely from light and middle. Migrations fell from 380 to 243. For the same processing requests, the amount of CPU work missed fell 11.67%. Both rules use forecasts. This test compares complete policies, so the forecast's independent energy contribution remains open.

In light, the new rule reduced CPU loss from copying VMs by about 20,570 million instructions (MI). CPU loss from competing demands rose by about 23,440 MI. The largest extra loss was 6,791 MI in the 5-minute interval starting at minute 735. At its start, the busiest server faced 10,114 MI per second with 8,000 available. Under the four-VM rule the busiest server faced 8,179. Investigate whether an earlier move put several VMs with simultaneous demand spikes on the same server. Treat this day as development data for any further tuning.

## How to check the comparison

We selected 16 VMs per average daily CPU range from the fifth day of the [Azure V2 dataset](https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetV2.md). The ranges were 45% to under 55%, 60% to under 70%, and 75% to under 85%. Each VM has 288 readings at 5-minute intervals. The selection favored highly variable demand in each band. This is one simulated day and a deliberately demanding sample.

The input check excluded all previous VM file names and content hashes, and checked uniqueness across these groups. The 18 policy simulations passed the power, placement, CPU and history checks. The simulator and forecast replay agreed exactly. All group comparisons used the same 24-hour window and equal requested CPU work. The labels 20190450, 20190465 and 20190480 identify groups in the experiment and carry no calendar meaning.

- [Matched full-day results](residual_fullram_comparison.json)
- [Input checks](disjointness.json)
- [Largest extra light-group CPU loss](light_peak.json)
- [Development results](../azure_day4/residual_fullram_comparison.json)

Run `python -B scripts/research/compare_azure_history.py azure_day5` from the repository root to verify the saved logs. For a fresh simulation use a clean run directory with archived manifests, traces, provenance and the day-4 comparison in place. Run `./scripts/research/run_azure_45fourth.ps1 -FullRamHistory -Day5`. The runner protects existing experiments from overwrite.

To reconstruct the inputs separately, place Azure V2 CPU files 26 through 33 in target as azure-26.gz through azure-33.gz. Run `python -B scripts/research/azure_day2.py extract_index --day5` once per file, replacing extract_index with its number, then run `python -B scripts/research/azure_day2.py prepare --day5` in a checkout without day-5 outputs. The selector uses trace seconds 345600 through 431999, VM ID prefixes g through n and the highest variance first.

## Check the recent CPU demand at overload relief destinations

The day-5 light-group spike followed an overload move at minute 730. The receiving server had spare CPU then, but its VM group plus the new VM would have needed 9,153 MIPS five minutes earlier. It needed 10,114 MIPS at minute 735, against 8,000 available.

The new candidate prefers an occupied destination when all of its VMs plus the arriving VM would have fit in each of the last five CPU readings. If no occupied destination passes, it uses the existing placement rule. The five readings cover 25 minutes. The new preference applies to overload relief. It uses only readings available when the decision is made.

At minute 730 the candidate still moved VM 1, but chose server 1 instead of server 2. CPU work missed in the next five-minute interval fell from 7,898 to 1,122 million instructions. Day-5 light finished with 95 moves instead of the baseline's 174, 25.48% less CPU work missed, and 0.10% less energy. All six development groups beat the baseline on all three measures. Margins were small in some groups. Retesting day 5 measures the effect on the data used to design the change.

Day 6 is the next independent check. Use Azure trace seconds [432000, 518400), VM identifier prefixes o through v, and files 33 through 39. Select 16 complete files per prior mean CPU band by descending variance. Verify identities and file hashes against all prior trials. The same code and five-reading choice apply to all groups. Compare each with the four-VM baseline across energy, migrations and missed CPU work.
[Six matched development comparisons](relief_target_history.json).
