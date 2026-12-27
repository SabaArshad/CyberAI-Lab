# Machine Learning for Cybersecurity Investigation
## SOC case study: suspicious login triage

A reproducible, AI-assisted portfolio lab exploring how machine learning can help a SOC analyst prioritize suspicious authentication sessions. All telemetry is generated locally; no real users, passwords, IP addresses or production logs are used.

### Investigation objective
Identify sessions that warrant investigation for possible account compromise, while balancing missed detections against alert fatigue. The model assists triage; it does not establish that an account is compromised or automatically block access.

### Workflow

```mermaid
flowchart LR
    A[Synthetic login telemetry] --> B[Six behavioral features]
    B --> C[Account-disjoint train / validation / test]
    C --> D[Logistic regression]
    D --> E[Validation-selected F2 threshold]
    E --> F[Held-out evaluation]
    F --> G[Ranked analyst review queue]
```

Features: recent failed sign-ins, distinct IP count, unfamiliar device, off-hours login, MFA failures and inferred travel speed. Session and account identifiers are excluded from training. The injected label is used only for supervised learning and evaluation.

### Reproduce

Python 3.10+; tested with Python and scikit-learn 1.8.0, pandas 2.2.3 and NumPy 2.3.5.

```bash
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows: .venv\Scripts\activate
pip install -r requirements.txt
python investigate.py
python -m unittest discover -s tests -v
```

The default seed is 42. To run a fresh synthetic experiment, use `python investigate.py --seed 123 --output experiment-123`.

### Recorded results

Seed 42: 5,760 sessions across 240 fictional accounts; account-disjoint train/validation/test split (3,456 / 1,152 / 1,152 sessions). The test set contains 92 injected positives. The threshold was chosen solely on validation data using F2, which emphasizes recall. Scores are ranking signals, not calibrated probabilities.

| Test metric | Logistic regression | Fixed failed-login/MFA rule |
|---|---:|---:|
| Precision | 93.2% | 91.3% |
| Recall | 89.1% | 45.7% |
| F2 | 89.9% | 50.7% |
| Average precision | 95.0% | 46.0% |
| ROC AUC | 99.2% | 72.6% |

| Held-out confusion matrix | Predicted normal | Flagged for review |
|---|---:|---:|
| Simulated normal | 1,054 | 6 |
| Injected suspicious | 10 | 82 |

The model flagged 88 sessions, including 82 injected suspicious sessions and 6 simulated normal sessions. It missed 10 injected suspicious sessions. The simple baseline flagged 46 sessions (42 positives, 4 false positives). Better recall comes with more alerts.

These figures describe **only this simulated dataset**, whose generating process intentionally makes suspicious activity statistically distinguishable. They are not evidence of real-world accuracy.

### SOC investigation playbook

1. Review the high-risk session and its observed signals in the [triage queue](reports/triage_queue.csv).
2. Correlate sign-in activity with trusted identity provider and MFA logs; verify device ownership, approved travel/VPN usage and legitimate changes.
3. Check related sessions and account privileges; preserve relevant records securely.
4. Record confirmed, benign or unresolved status, with analyst rationale.
5. If compromise is confirmed, follow authorized incident response procedures (e.g. session revocation and account containment).
6. Track false positives and missed incidents; recalibrate on representative, authorized telemetry before operational deployment.

### Repository contents
- [investigate.py](investigate.py): synthetic telemetry generator, account-separated evaluation, model and queue export.
- [sample_sessions.csv](data/sample_sessions.csv): first 30 fictional records with labels; regenerate full data using the script.
- [metrics.json](reports/metrics.json): actual held-out evaluation and standardized coefficients.
- [triage_queue.csv](reports/triage_queue.csv): ranked flagged sessions without ground-truth labels.
- [tests](tests/): reproducibility, data separation and end-to-end checks.
- [Case notes](reports/investigation-notes.md): example alert review and limitations.

### Limitations and next steps

This is an educational proof of concept, not production threat detection. Labels are simulated, feature distributions are simplified, and the model is not calibrated or tested on real-world logs. Travel speed and off-hours signals can reflect legitimate VPN use, travel or shift work. Evidence strings are heuristic observations, not causal explanations of model predictions. Actual deployment would require authorization, privacy controls, temporal validation, drift monitoring and analyst feedback.

Created as an AI-assisted learning project for a cybersecurity portfolio. Review, reproduce and extend the code before presenting it as personal hands-on experience.
