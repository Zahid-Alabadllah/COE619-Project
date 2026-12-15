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
