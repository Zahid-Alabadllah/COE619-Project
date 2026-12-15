# Independent Azure test of overload CPU headroom

The frozen rule prefers a VM whose departure leaves the overloaded server below 90% of forecast CPU capacity, with the original fallback when none qualifies. It passed all three measures on day 9. The day-10 test used 48 new Azure VMs and froze the candidate in commit 6b48c74 before selecting inputs.

| Day-10 group | Energy (kWh), baseline to candidate | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.517620 to 15.458525 | 97 to 66 | 0.0066663% to 0.0056640% |
| Middle | 18.628946 to 18.889256 | 243 to 156 | 0.0142714% to 0.0100382% |
| Heavy | 24.438731 to 23.895986 | 215 to 145 | 0.0123566% to 0.0118476% |

Across the three groups, energy fell 0.58%, migrations fell from 555 to 367, and total missed CPU work fell 16.37%. The light and heavy groups passed all three measures. Middle missed its energy target by 1.40%, with 89.18 extra powered server-minutes. Most of the late occupancy gap was in hours 19 through 21. The baseline emptied a server at minute 1125 and the candidate first made a sustained shutdown in that window at minute 1155. The offline screen found earlier placements that fit current and estimated demand but failed the history check.

A focused middle replay without the new CPU margin used 18.772261 kWh, made 146 migrations and missed 0.0101456% of CPU work. It recovered about 40.1 powered server-minutes but still missed the energy target. Three more variants changed only one history setting at a time. Shortening the four-VM history for a full receiver to 15 or 10 minutes gave middle 18.773062 and 18.831078 kWh. Shortening the five-VM history for a full receiver to 15 minutes gave middle 18.831546 kWh. None beat the middle baseline on energy. Keep the day-10 data as development data for future changes.

All 18 paired policy simulations and 30 follow-up simulations passed the run checks. Forecast replay matched exactly. The input audit checked all 48 VM IDs and trace hashes against all previous cohorts. The workload uses trace seconds [777600, 864000) from Azure CPU shards 59 through 65 and prefixes I through P with the prior mean CPU bands and variance ordering.

- [Matched full-day metrics](history_variants.json)
- [Middle-group hourly occupancy](middle_occupancy.json)
- [Input overlap check](disjointness.json)
- [Day-9 development result](../azure_day9/README.md)

Re-run the frozen candidate with scripts/research/run_azure_45fourth.ps1 -Day10 in a clean simulation directory containing the archived traces and manifests. The options -Day10FourthHistorySteps 2, -Day10FourthHistorySteps 3 and -Day10FifthHistorySteps 3 run the follow-up placement variants. The baseline and candidate take the same 24-hour input.

## One small historical CPU exceedance

At minutes 1210 and 1240 the offline screen found placements that met current and forecast limits and missed the history check only once, at 8,181 and 8,083 MIPS respectively. The candidate allowed one past reading up to 5% above capacity for a four-VM move that fills a destination. Current and forecast CPU limits stayed in force.

The change lowered middle energy from 18.889256 to 18.816783 kWh. That still exceeded the four-VM baseline of 18.628946 kWh. The candidate made 171 migrations versus 243 and missed 0.0107839% of requested work versus 0.0142714%. All nine simulations for this addition passed the checks. The setting remains experimental. Reproduce it using scripts/research/run_azure_45fourth.ps1 -Day10 -AllowOneFullFourthOutlier.

## Why extra servers stayed on in hours 19–21

The baseline emptied server 3 at minute 1125 and kept it empty until the end. It also emptied another server repeatedly while adjusting VM placement. The frozen candidate emptied server 2 at minute 1155, leaving two hosts with eight VMs each. At minute 1165 a relief move brought a third server into use. It briefly emptied again at minute 1175, then took VMs at 1180, 1185 and 1195. It remained occupied until minute 1315. The occupancy differences were +25.05, +20.00 and +15.05 server-minutes in hours 19, 20 and 21.

Changing how the planner breaks ties between whole evacuation plans helped more than changing history length. When two plans offered the same number of shutdowns and the same forecast server time, one experiment preferred the plan with the lowest peak destination forecast. It saved 69.89 powered server-minutes in middle compared with the frozen candidate. In hours 19–21, the occupancy differences versus the four-VM baseline fell to +10.05, +5.00 and +5.05 server-minutes. The full-day gap still reached 19.29 powered server-minutes.

| Group | Four-VM baseline to forecast peak tie-break energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.517620 to 15.603857 | 97 to 60 | 0.0066663% to 0.0063374% |
| Middle | 18.628946 to 18.685358 | 243 to 181 | 0.0142714% to 0.0110225% |
| Heavy | 24.438731 to 23.648816 | 215 to 185 | 0.0123566% to 0.0128292% |

Restricting that comparison to larger plans preserved heavy's CPU gain but did not recover light's energy saving or meet middle's energy target. Shortening history when both current and forecast destination demand fit in 85% capacity left middle at 18.831078 kWh. Including the prior 20-minute demand peak in the tie-break left middle at 18.917921 kWh. All four variants ran on the same three groups, and all 36 policy simulations passed power, placement and continuous CPU work checks. Forecast replay matched exactly. Fresh validation was deferred because none passed every group.

The bounds seen in the placement screen explain the remaining tradeoff. At minute 1125, the best screened placement would have needed 9,213 MIPS at the next reading even though the destination had only 8,000 MIPS of capacity. The time advantage of the baseline comes with associated CPU loss and relief moves. A useful redesign will need to shape placements earlier in the cycle or anticipate the length of the shutdown. Simply starting the same late evacuation earlier could recreate the overload.

- [Late shutdown and occupancy audit](late_shutdown_audit.json)
- [Matched results for all four variants](history_variants.json)

Reproduce the experiments using scripts/research/run_azure_45fourth.ps1 -Day10 with one of -ForecastPeakTie, -LargeBatchPeakTie, -LowDemandFourthHistory or -RecentPeakTie.

Removing the 10% source headroom requirement while using the peak forecast tie-break was also tested across all three groups. Light and middle still missed the energy target at 15.647799 and 18.743562 kWh respectively. All nine simulation runs passed the checks. This diagnostic uses the same peak tie-break settings with only the residualForecastHeadroom flag omitted.

## Restrict forecast tie-breaking to busy destinations

The unrestricted tie-break left 19.29 extra powered server-minutes in middle. The biggest remaining occupied-time deficits were 15.00 minutes in hour 3 and 14.95 minutes in hour 18. In hour 3, the baseline emptied server 0 at minute 195 for 10 minutes and server 2 at minute 225 for 5 minutes. The candidate left those servers occupied. In hour 18, the baseline emptied server 3 at minute 1125 while server 2 was already empty. Other hours partly offset these differences.

At the first decision changed by the unrestricted tie-break, middle's busiest destination forecast dropped from about 7,439 to 6,984 MIPS. The corresponding forecast peaks in light and heavy started at about 6,101 and 5,237 MIPS. We tested using the tie-break only when the best available plan's peak destination forecast exceeds 90%, 85% or 80%. The 90% setting preserved all three gains in light and heavy but left middle at 18.757515 kWh. The 85% and 80% settings preserved light energy savings and matched the former 19.29-minute middle gap. Both increased heavy CPU loss above baseline.

Combining the 85% setting with the existing one-reading history allowance for a full four-VM destination reduced heavy's CPU loss below baseline, with a smaller gain than the frozen candidate. The allowance did not change middle's outcome.

| Group | Baseline to combined candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.517620 to 15.458522 | 97 to 70 | 0.0066663% to 0.0057494% |
| Middle | 18.628946 to 18.685358 | 243 to 181 | 0.0142714% to 0.0110225% |
| Heavy | 24.438731 to 23.488106 | 215 to 162 | 0.0123566% to 0.0122736% |

All 36 simulations passed the run checks. Forecast replay matched exactly. None of the variants cleared all three groups, so no fresh validation was run. The next comparison should investigate the missed hour-3 and hour-18 evacuations, including the earlier placements that determined which VMs remained together.

Reproduce with scripts/research/run_azure_45fourth.ps1 -Day10 -BusyPeakTie and optional -BusyPeakFraction 0.85 or 0.80. Add -AllowOneFullFourthOutlier to reproduce the combined candidate.

## Earlier VM placements behind the remaining shutdown gap

The middle-group baseline moved a VM from server 2 to server 3 at minute 180. That left the 4 VMs on server 0 eligible for the minute-195 evacuation. The candidate had sent three VMs from server 3 to server 1 at minutes 165 and 175. At minute 195 it still had 5 VMs on server 0 and 7,182 MIPS on server 3. Around minute 1095 the candidate emptied server 2, leaving 5 VMs on server 3. The baseline instead had 4 VMs there and emptied server 3 at minute 1125. See the [placement and migration trace](missed_shutdown_placements.json).

The first peak tie-break changes in light and heavy occurred when forecast destination demand was already below 80%. We tested applying the tie-break only when the existing best plan had a destination over 90%, 85% or 80% forecast demand. We also tested the 85% setting with the existing small history allowance, with and without using migration cost for further ties. Every variant ran in all three groups. All 45 policy simulations passed the checks, and the forecast replay matched.

The 90% setting preserved light's original energy and CPU gains and kept heavy below baseline on both. Middle used 18.757515 kWh against 18.628946 for the baseline. The 85% setting plus the history allowance matched the previous best middle result of 18.685358 kWh, leaving the 19.29 powered server-minute gap. It preserved light's energy saving and a small heavy CPU gain against the baseline. Adding migration cost raised middle energy to 18.845285 kWh. No setting beat the four-VM baseline on all three measures in every group, so the fresh test is still pending.
