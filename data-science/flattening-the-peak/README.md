# Flattening the morning peak

**Question:** a walk-in clinic is crowded early and quiet after noon. Some patients must come early because they are fasting. If part of the others came later, how much would waiting drop?

**Method:** a queue simulation of 200 days, about 300 patients a day and 14 identical staff. Each scenario replays the same days, so the only change is when flexible patients arrive.

```
python simulate.py
```

| Flexible early patients moved | Average wait | 90th percentile |
|---|---|---|
| None | 42.1 min | 84.2 min |
| 10% | 31.2 min | 67.3 min |
| 20% | 21.9 min | 52.6 min |
| 40% | 7.7 min | 25.7 min |

![Average wait by hour](waits.png)

**Reading it:** flexible early patients are 43% of the total, so moving 20% of them means moving about 9% of all patients. That small change halves the average wait, because queues grow much faster than demand near full capacity.

## Limits
- Arrivals, service times and staffing are assumptions, not measurements.
- Real patients go through several services in sequence. Here there is one queue.
- It shows what would happen *if* people moved, not whether they would.

## Next step
Test it: offer later time slots to some client companies, keep similar ones unchanged, and compare the change in waiting between both groups.
