# Invoice reconciliation

A partner sends a pre-invoice. Before paying, each line is matched to our own service log and every difference gets a label a reviewer can act on.

```
python reconcile.py
```

| Result (synthetic) | Rows |
|---|---|
| OK | 726 |
| Rounding only | 25 |
| Wrong rate | 25 |
| Delivered, not billed | 24 |
| Billed, not in our log | 12 |
| Billed twice | 9 |

91% of rows need no review, so the reviewer only sees real differences.

## The bug that matters
Excel turns ids into decimals when a column has blanks: `1001.0` never matches `1001`. Nothing fails, the join just returns **0 matches out of 797**. The key is cast to a whole number first.

Names are normalised too, so `GÓMEZ, Ana` equals `Ana Gomez`. Differences of one unit are labelled as rounding instead of being mixed with real errors.
