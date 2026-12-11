## 2026-12-11 | Did the rule work on new Azure workloads?

Two of three groups met all three goals. Keep the four-VM baseline until the CPU loss in the first group is understood. All groups had migrations.

| Average CPU per VM | Energy saved | Moves, baseline to new | Requested CPU work missed |
| --- | ---: | ---: | ---: |
| 45 to under 55% | 3.33% | 65 to 65 | 0.00349% to 0.00505% |
| 60 to under 70% | 0.67% | 166 to 95 | 0.01037% to 0.00823% |
| 75 to under 85% | 2.31% | 168 to 24 | 0.00709% to 0.00305% |

Together the groups used 56.08 instead of 57.24 kWh and made 184 instead of 399 moves. In the first group, CPU shortage outside the direct copying penalty rose by about 20,069 million instructions. This accounts for most of its extra loss.

The frozen candidate and four-VM baseline used the same settings as the previous Bitbrains test. The experiment measures the combined policy. All 18 runs passed power, placement and CPU checks. Forecast calculations matched replay.

We used 48 previously unused VMs from the first 24 hours of the [Microsoft Azure 2019 VM dataset](https://github.com/Azure/AzurePublicDataset/blob/master/AzurePublicDatasetV2.md). These are three disjoint groups on one day. The numbers 20190050, 20190065 and 20190080 are run identifiers. The simulator uses the original five-minute average CPU percentages on standard simulated VMs. Results apply to these heavy, variable groups.

Selection was fixed before simulation. For complete traces whose encrypted ID begins with A through H, select the 16 highest variances within each mean range. Eligible counts were 262, 48 and 49. No selected ID hash or trace digest matched the earlier project records.

Evidence is in results/predictor_investigation/azure_shutdown/delayed.json. Run python -B scripts/research/summarize_forecast_tie.py --variant delayed --azure to rebuild it. The selected traces and hashes are archived with each run. For raw extraction in a clean checkout, download the first seven CPU files from Microsoft's AzurePublicDatasetLinksV2.txt as target/azure-1.gz through target/azure-7.gz. Run scripts/research/prepare_azure_shutdown.py with each file number, then once without arguments.

## 2026-12-11 | Azure CPU follow-up

Group 1 lost more work because several VMs needed CPU at the same time on the same server. Both rules made 65 moves. About 96% of the additional loss occurred outside the direct cost of copying VMs.

When total current demand fits on two average servers, the experimental rule only empties servers with up to three VMs and favors destinations forecast to have more spare CPU. Otherwise it keeps the delayed four-VM rule. Emergency moves remain available. The predictor and default are unchanged.

| Group | Energy saved vs four-VM baseline | Moves before → after | CPU work missed before → after |
|---|---:|---:|---:|
| 1 | 1.39% | 65 → 34 | 0.003488% → 0.003052% |
| 2 | 0.23% | 166 → 95 | 0.010365% → 0.007741% |
| 3 | 2.31% | 168 → 24 | 0.007089% → 0.003053% |

Compared with the previous experiment, Group 1 loss fell from 0.005047%. Savings shrank from 3.33% and 0.67% in Groups 1 and 2. Group 3 stayed the same. Test on fresh groups before adoption.

### Evidence

Group 1 copy loss rose from 21,073 to 22,005 million instructions with the previous experiment. Other loss rose from 25,909 to 45,978. Integrating host demand above capacity independently explains 45,879 of those 45,978. With adaptive batches, copying cost 11,166 and other loss was 29,942. The independent estimate leaves 6,397 million instructions unexplained in Group 2 across all variants. Use the full CPU work ledger for comparisons.

Run python -B scripts/research/audit_azure_margin.py to rebuild [all results](cpu_diagnosis.json). Each run.json records settings. Starting relief at 97.5% (margin), preferring spare CPU (spread), and combining them (both) each left Group 1 worse than baseline. Always using three with spread (three) increased energy in Groups 2 and 3 by 9.65% and 3.80%. AdaptiveBatch passed all three comparisons. A 5% buffer gave the same totals. All 54 new policy runs passed power, placement and work checks. Forecast replay matched. This measures the combined rule. These groups were used for development.
