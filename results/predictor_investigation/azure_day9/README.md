# Azure day-9 results and overload relief retest

The 15-minute CPU history check for memory-filling three-VM moves passed all day-8 groups. On 48 unused day-9 VM traces, middle and heavy passed. Light used 0.56% less energy and made 20 fewer migrations but missed 0.70% more CPU work, or roughly 345 million instructions. The baseline missed 49,139 MI and the candidate missed 49,484 MI. Both received identical CPU demand.

The largest extra losses were at minutes 120 and 125. At minute 115 the candidate selected a VM that left roughly 7,415 MIPS of current and predicted demand on the source. At the next reading, that server needed 9,213 MIPS. Starting the existing overload selection check earlier did not improve the light result. We then tested leaving a 10% forecast margin when choosing a VM to move off an overloaded server. This uses the same headroom as the existing five-VM admission rule. It keeps the existing relief timing and fallback when no alternative VM meets the forecast limit.

| Day-9 group | Baseline to headroom candidate energy (kWh) | Migrations | Requested CPU work missed |
|---|---:|---:|---:|
| Light | 15.778138 to 15.762626 | 73 to 51 | 0.0035847% to 0.0028405% |
| Middle | 18.908046 to 18.832969 | 225 to 97 | 0.0116207% to 0.0067027% |
| Heavy | 22.241779 to 22.108210 | 89 to 33 | 0.0039179% to 0.0026919% |

All groups passed with the forecast margin. The light group had the smallest energy saving at 0.098%. Day 9 is development data for this change. For day 10, freeze the candidate and select 16 previously unused VMs per demand band from trace seconds [777600, 864000) and VM ID prefixes I through P. Use shards 59 through 65 and the same complete-file and highest-variance selection. Compare each demand group separately against the four-VM baseline.

All 36 policy simulations passed the run checks, and forecast replay matched exactly. See [matched results](history_variants.json), [trace checks](disjointness.json), and [light CPU loss](light_cpu_loss.json).
