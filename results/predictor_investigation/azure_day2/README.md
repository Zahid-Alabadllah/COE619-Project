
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
