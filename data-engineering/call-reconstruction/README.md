# Rebuilding real calls from a phone log

A phone system writes one row for every extension that rings. If a call rings three desks before someone picks up, the log shows two failures and one success.

```
python reconstruct_calls.py
```

| On the same synthetic data | Answer rate |
|---|---|
| Counting log rows | 32% |
| Counting real calls | **79%** |

The script groups rows into calls and labels each one as answered, not answered or abandoned in the menu. Calls abandoned in the menu are reported separately, because no agent had the chance to answer them.

**Limit:** here every row carries a call id. Without one, calls must be grouped by caller and time window, which needs checking against a sample.
