# Example investigation note

**Case:** S009-02 | **Fictional account:** demo-009

**Status:** Requires review. No compromise is established by a model score alone.

| Observation | Value |
|---|---:|
| Model risk score (not calibrated probability) | 1.0000 |
| Recent failed logins | 2 |
| Distinct IP count | 5 |
| Unrecognized device | True |
| Off-hours sign-in | True |
| Recent MFA failures | 1 |
| Inferred travel speed (km/h) | 989.3 |

Observed signals: multiple IPs; unrecognized device; off-hours sign-in; high inferred travel speed.

## Analyst next steps

Review authentication source logs, validate the account owner's legitimate activity through the approved process, inspect related sessions and determine whether the sign-in requires containment. In this offline lab no external investigation or containment was performed; the account and its telemetry are fictional.

## What the comparison tells us

The classifier found 82 of the 92 injected suspicious sessions in held-out accounts, compared to 42 for the fixed rule. It also produced six false alerts and missed ten positives. This illustrates a practical trade-off between detection coverage and triage workload, not a production performance claim.

## Validation needed before deployment

Obtain permission and representative logs, validate feature definitions and labels, use a time-based holdout, measure drift and false-alert burden, and add human review. Avoid using or sharing real personal information without authorization.
