# No-show risk

**Question:** a team can only call some patients to confirm. Which appointments should they call first?

**Method:** 12,000 synthetic appointments. Models train on the first 160 days and are tested on the following 80, as they would be used. History features only use what was known before each appointment.

```
python model.py
```

| | AUC | Average precision |
|---|---|---|
| Rule: has missed before | 0.582 | 0.111 |
| **Logistic regression** | **0.658** | **0.170** |
| Gradient boosting | 0.624 | 0.158 |

![Share of no-shows reached](gains.png)

**Decision:** use logistic regression. It scores best here and the team can see why an appointment was flagged. Calling the riskiest 20% reaches 38% of no-shows, against 20% at random.

## Limits
- The data was generated with a roughly linear pattern, which favours logistic regression. On real data the comparison has to be repeated.
- The model is modest: most flagged patients would have come anyway, so it suits a cheap action like a reminder, never cancelling a slot.
- It ranks risk. Whether a call prevents the no-show needs an experiment.
