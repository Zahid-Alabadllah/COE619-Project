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
