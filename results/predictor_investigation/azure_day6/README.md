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

## Five-VM placements that fill a receiving server

With the 10-minute four-VM check, the middle group still accumulated 15 extra occupied server-minutes. The largest remaining late gap was 10 minutes in hour 22. At minute 1315, a five-VM evacuation filled both receiving servers. One of the resulting groups had required 8,711 MIPS at minute 1310 and 9,810 MIPS at minute 1295, against 8,000 MIPS of capacity. At minute 1325 the policy moved VM 14 to server 1, then moved it back at minute 1330.

The new variant also checks 25 minutes of CPU history when a five-VM move would fill the receiving server's last RAM slot. The test keeps the four-VM placement checks and the overload destination checks. This changed placements earlier in the day too. With the 10-minute four-VM check, middle recovered 10 occupied server-minutes overall, even though its hour-22 occupancy gap grew. With the 5-minute four-VM check, middle energy was 18.982834 kWh, higher than with the 10-minute setting.

| Group | Baseline to 10-minute variant energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.989284 to 15.959817 | 71 to 54 | 0.0040480% to 0.0035300% |
| Middle | 18.925245 to 18.939078 | 150 to 118 | 0.0070965% to 0.0060925% |
| Heavy | 22.237914 to 21.751072 | 200 to 20 | 0.0073027% to 0.0018332% |

The 10-minute variant still used 0.073% more energy in middle, with 32 fewer migrations and 14.15% less CPU work missed. About 4.6 extra powered server-minutes remain. All 18 trial simulations passed the physical and CPU checks, and forecast replay matched exactly. Neither variant cleared all three groups, so fresh validation was deferred. Reproduce with scripts/research/run_azure_45fourth.ps1 -Day6 -OpenHistorySteps 2 -FullFifthHistory in a clean run directory. The first run is archived under residual_fullfifth.

## Earlier four-VM shutdown and day-7 test plan

The previous candidate had 4.73 extra powered server-minutes in middle. Its biggest occupancy gaps were 25 minutes in hour 1 and 30.05 minutes in hour 22, partly offset by earlier shutdowns elsewhere. During hour 1, the baseline emptied server 2 at minute 70 and the candidate did so at minute 95. The offline screen first found a four-VM evacuation passing estimated current and forecast demand plus four past readings at minute 90. The five-reading check first passed at minute 95.

The trial checks 20 minutes of CPU history for four-VM moves that fill a destination. It still checks 10 minutes for four-VM moves that leave memory available, and 25 minutes for five-VM moves that fill a destination. The overload destination check remains in use. Against the four-VM baseline, all three groups used less energy, made fewer migrations and missed less CPU work. Middle's energy margin was 0.000751 kWh (0.004%). It made 118 migrations versus 150 and missed 0.0060978% of CPU work versus 0.0070965%. It missed slightly more work than the previous candidate, which missed 0.0060925%. Forecasts replayed exactly and the 9 simulations passed the checks.

Freeze this rule before running day 7. Use Azure CPU shards 39 through 46, trace seconds [518400, 604800), and initial VM ID characters w, x, y, z, 0, 1, 2 or 3. Use the previous daily mean bands and select by highest variance. Require 16 complete VM CPU files per band with distinct identifiers and file hashes across all cohorts. Run the same 24-hour comparison against the four-VM baseline.
