## 2026-12-11 | Did the rule work on new VMs?

Keep the original four-VM rule. Only July triggered moves. It saved energy and reduced moves, but the VMs received slightly less CPU work. Neither other group had any moves to improve.

| Bitbrains Rnd recording | Energy saved | VM moves, original to candidate | Requested CPU work missed |
| --- | ---: | ---: | ---: |
| July 18, 2013 | 2.00% | 64 to 51 | 0.007595% to 0.007803% |
| August 23, 2013 | 0% | 0 to 0 | 0% both |
| September 27, 2013 | 0% | 0 to 0 | 0% both |

July saved 95.22 server-minutes and used 13.6213 instead of 13.8991 kWh. Direct copying losses fell by about 2,977 million instructions, while other CPU shortages increased by about 4,759 million instructions. The extra shutdown check rejected zero of 11 proposals. This test gives limited evidence about when to skip moves.

We froze the planner at f4559fe. The 48 VM IDs and source hashes had no matches in the previous Rnd records. The provider was already known. Each month used a separate 100-file block (201–300, 301–400, 401–500). We chose the complete UTC day with the busiest 16 VMs by total mean CPU before comparing rules. Each simulation used the original CPU percentages for 24 hours. All 18 simulation runs passed power, placement and CPU accounting checks.

The source is Bitbrains IT Services, Grid Workloads Archive GWA-T-12. See prepare_unseen_shutdown.py for selection. Run python -B scripts/research/summarize_forecast_tie.py --variant delayed --unseen to rebuild results/predictor_investigation/unseen_shutdown/delayed.json. Each dated folder contains unseen_cap4 and unseen_delayed runs.
