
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
