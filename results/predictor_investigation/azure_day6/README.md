# Independent test of overload destination history

The rule fixed the original light-group CPU regression and beat the four-VM baseline on all three measures in the six development groups. The independent day-6 test used CPU files from 48 different VMs. The light and heavy groups passed all three measures. The middle group still used 0.38% more energy.

| Group | Energy, baseline to candidate (kWh) | VM migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.989284 to 15.799552 | 71 to 61 | 0.004048% to 0.003741% |
| Middle | 18.925245 to 18.997097 | 150 to 116 | 0.007097% to 0.006002% |
| Heavy | 22.237914 to 21.780394 | 200 to 22 | 0.007303% to 0.001889% |

Total energy fell from 57.1524 to 56.5770 kWh (1.01%). Migrations fell from 421 to 199 (52.73%). Missed CPU work fell 41.57%, measured from the sum of missed instructions under identical processing requests. The middle group kept servers powered on 24.62 server-minutes longer. Its largest occupied-time differences were 15 extra server-minutes in each of simulation hours 16 and 18, counting from hour 0.

The code was frozen in commit 4c63be2 before selection and simulation on day 6. The input check compared VM identities and file hashes against all earlier traces. Each run used 16 VMs, 288 five-minute readings per VM and a matched 24-hour simulation window. All 18 policy simulations passed the physical, placement and CPU accounting checks. Forecast replay matched exactly.

The per-group acceptance criterion remains open. If a future change is tuned on day 6, validate it on a different unused cohort.

- [Matched results](relief_target_history.json)
- [Trace overlap check](disjointness.json)
- [Middle-group occupancy by hour](middle_occupancy.json)
- [Development method and results](../azure_day5/README.md)

## Middle-group shutdowns and shorter CPU history

In hour 16 the baseline emptied server 1 at minute 990 for 15 minutes. The candidate kept four occupied servers, each with four VMs. At minutes 995 and 1000 the offline candidate placements fit the current and forecast demand but failed the four-reading history check. No screened plan would have moved the candidate at minute 990 within its current and forecast limits. In hour 18 the baseline had short shutdowns at minutes 1080 and 1100. The candidate first emptied a server at minute 1110. The offline check found earlier possible evacuations under current and forecast demand but none passing four readings until minute 1105. The forecast in this screen is estimated from the trace where the live forecast is unavailable. The results cannot establish which candidate would have run with different checks.

We tested 15, 10 and 5 minutes of CPU history for receiving servers with RAM left after a move. Destinations that would fill their RAM kept the 25-minute check. The overload destination rule stayed the same. The 10-minute variant cut the middle group's excess powered time from 24.62 to about 14.7 server-minutes. Its hour 16 and 18 occupancy gaps fell from 15 to 5 minutes each. The 5-minute variant closed the hour 18 gap, but the full-day energy gap stayed about the same.

| Azure day-6 group | Four-VM baseline to 10-minute energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.989284 to 15.799552 | 71 to 61 | 0.004048% to 0.003741% |
| Middle | 18.925245 to 18.968098 | 150 to 113 | 0.007097% to 0.005807% |
| Heavy | 22.237914 to 21.751072 | 200 to 20 | 0.007303% to 0.001833% |

Middle still used 0.23% more energy, made 37 fewer migrations and missed 18.17% less CPU work. Its 15-minute variant used 0.53% more energy and the 5-minute variant used 0.23% more. Both preserved fewer migrations and lower CPU loss. All 27 policy runs passed simulator checks, and forecast replay matched exactly. Fresh testing was deferred because no variant passed all three groups. The 15-minute light and middle runs use the original residual_shorthistory flag. Heavy used residual_open3 after the equivalent setting became a parameter.
[Matched history variants](history_variants.json). Reproduce a variant with `./scripts/research/run_azure_45fourth.ps1 -Day6 -OpenHistorySteps 2` in a clean run directory. One step is 5 minutes.
