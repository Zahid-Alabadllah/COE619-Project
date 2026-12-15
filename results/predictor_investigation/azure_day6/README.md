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
