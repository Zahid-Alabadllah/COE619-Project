
## 2026-12-11 | Fresh Azure test

Keep the four-VM rule. On 48 new VMs from the next day, the unchanged adaptive rule cut moves from 322 to 206 but used 0.22% more energy. The share of requested CPU work missed rose from 0.005288% to 0.005562%. Only Group 3 improved all three measures.

| Mean CPU range | Energy in kWh | Moves | CPU work missed |
|---|---:|---:|---:|
| 45–55% | 16.163 → 16.526 | 83 → 49 | 0.004739% → 0.004667% |
| 60–70% | 18.982 → 18.893 | 145 → 115 | 0.008014% → 0.009821% |
| 75–85% | 22.400 → 22.252 | 94 → 42 | 0.003520% → 0.002826% |

Each row goes from four-VM to adaptive. Group 1 kept servers on for 125 extra server-minutes, outweighing the other two groups' savings. In Group 2, less copying saved about 13,898 million instructions but other missed work rose by 44,990 million. Check when demand exceeded server capacity before revising the rule. Evidence is in results/predictor_investigation/azure_day2.

### How to verify

We froze both sets of options from 637f663 before running the comparison. All 18 policy simulations passed physical and work checks. Forecast replay matched and the THR and IQR controls agreed across both runs. Total energy was 57.5437 → 57.6717 kWh. Combined CPU loss is weighted by requested work. See [the full comparison](comparison.json).

We used the second 24 hours of [Azure 2019](https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetV2.md), with ID prefixes I through P instead of A through H. No ID or file hash matched the 172 prior archived holdout traces. The three bands contained 246, 87 and 76 eligible VMs. We took the 16 most variable complete traces per band before seeing outcomes. These are selected stress cases from one provider day. The simulator sees only past and current readings.

From the repository root, run python -B scripts/research/azure_day2.py compare to audit the saved runs. The archived traces are sufficient for simulation with scripts/research/run_azure_day2.ps1 in a clean output location. To reconstruct traces from scratch, use Azure V2 CPU shards 7 through 14 as target/azure-N.gz, run python -B scripts/research/azure_day2.py N for each shard and then use prepare in place of N. Shard 14 starts after the window. Archive hashes are in each provenance.json.

## 2026-12-11 | Why the two groups regressed

Group 1 had four VMs left on server 1 at minute 55. The baseline moved them all. The adaptive rule capped the move at three and the first empty server appeared at minute 315. Across all servers this cost 125 extra powered minutes.

Group 2 had more simultaneous CPU demand than its servers could deliver. At about minute 370, the busiest server needed 10,939 units per second with 8,000 available. Integrating excess demand explains the extra 44,990 million instructions missed outside copying. Copying itself cost less.

The revised experiment favors the eligible destination with the most forecast spare CPU. It allows four VMs until the first shutdown plan, then limits moves to three when demand fits on two average servers.

| Day 2 | Energy saved vs four-VM | Moves | Requested work missed |
|---|---:|---:|---:|
| Group 1 | 0.54% | 83 → 75 | 0.004739% → 0.006027% |
| Group 2 | 0.46% | 145 → 89 | 0.008014% → 0.007037% |
| Group 3 | 0.66% | 94 → 44 | 0.003520% → 0.003119% |
| Combined | 0.56% | 322 → 208 | 0.005288% → 0.005142% |

Total energy fell from 57.544 to 57.220 kWh. Against the previous adaptive version (57.672 kWh, 206 moves), this took two more moves. Group 1 missed more work because of higher peak demand on individual servers. Keep the four-VM default. These groups have now been used for development.

[Diagnosis and all five trials](diagnosis.json). The table uses first. Spread always allowed four. Guard also checked predicted capacity for four-VM moves. Early started relief at 97.5% and relief selected by current CPU per unit of RAM. None improved every measure in every group. All 45 additional simulations passed the power, placement and work checks. The extra demand calculation assumes 8,000 MIPS per server. Group 2 has a common residual of about 434 million instructions in the baseline and adaptive runs. The table uses the full work ledger. Empty periods track VM occupancy separately from measured power.

Run python -B scripts/research/audit_azure_day2.py to rebuild the comparison. Use scripts/research/run_azure_diagnosis.ps1 for simulation in a clean output location with the baseline and adaptive runs available.
