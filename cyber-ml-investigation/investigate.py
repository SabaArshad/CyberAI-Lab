"""Reproducible, offline SOC investigation using synthetic authentication telemetry."""
import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score, confusion_matrix, fbeta_score, precision_score,
    recall_score, roc_auc_score,
)
from sklearn.model_selection import GroupShuffleSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "failed_attempts_10m", "distinct_ips_24h", "device_unrecognized",
    "off_hours", "mfa_failures_10m", "travel_speed_kmh",
]
ROOT = Path(__file__).resolve().parent


def generate(seed=42, n_accounts=240, sessions=24):
    """Create a fictional dataset; labels represent injected suspicious sessions."""
    rng = np.random.default_rng(seed)
    rows = []
    for account in range(n_accounts):
        baseline = rng.uniform(0.3, 1.5)
        for session in range(sessions):
            suspicious = int(rng.random() < 0.085)
            # Overlapping distributions deliberately allow false positives/negatives.
            rows.append({
                "session_id": f"S{account:03d}-{session:02d}",
                "account_id": f"demo-{account:03d}",
                "failed_attempts_10m": int(rng.poisson(baseline + suspicious * 3.0)),
                "distinct_ips_24h": int(1 + rng.poisson(0.6 + suspicious * 1.5)),
                "device_unrecognized": int(rng.random() < (0.12 + 0.46 * suspicious)),
                "off_hours": int(rng.random() < (0.23 + 0.35 * suspicious)),
                "mfa_failures_10m": int(rng.poisson(0.18 + suspicious * 1.3)),
                "travel_speed_kmh": round(float(rng.gamma(1.3, 100 + suspicious * 300)), 1),
                "label": suspicious,
            })
    return pd.DataFrame(rows)


def split_data(df, seed=42):
    """Split by synthetic account to avoid account-level leakage."""
    outer = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=seed)
    trainval_idx, test_idx = next(outer.split(df, groups=df.account_id))
    trainval = df.iloc[trainval_idx]
    inner = GroupShuffleSplit(n_splits=1, test_size=0.25, random_state=seed + 1)
    train_idx, val_idx = next(inner.split(trainval, groups=trainval.account_id))
    return trainval.iloc[train_idx].copy(), trainval.iloc[val_idx].copy(), df.iloc[test_idx].copy()


def choose_threshold(y, p):
    """Choose on validation only, favoring recall (F2) for analyst triage."""
    thresholds = np.linspace(0.05, 0.95, 91)
    return float(max(thresholds, key=lambda t: (fbeta_score(y, p >= t, beta=2, zero_division=0), t)))


def evaluate(y, p, threshold):
    pred = p >= threshold
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return {
        "precision": float(precision_score(y, pred, zero_division=0)),
        "recall": float(recall_score(y, pred, zero_division=0)),
        "f2": float(fbeta_score(y, pred, beta=2, zero_division=0)),
        "average_precision": float(average_precision_score(y, p)),
        "roc_auc": float(roc_auc_score(y, p)),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def evidence(row):
    """Human-readable observed signals, not causal or model-attribution claims."""
    checks = [
        (row.failed_attempts_10m >= 4, "repeated failed logins"),
        (row.distinct_ips_24h >= 4, "multiple IPs"),
        (row.device_unrecognized == 1, "unrecognized device"),
        (row.off_hours == 1, "off-hours sign-in"),
        (row.mfa_failures_10m >= 2, "MFA failures"),
        (row.travel_speed_kmh >= 750, "high inferred travel speed"),
    ]
    return "; ".join(name for flag, name in checks if flag) or "combined weak signals"


def run(output=ROOT, seed=42):
    output = Path(output)
    (output / "data").mkdir(parents=True, exist_ok=True)
    (output / "reports").mkdir(parents=True, exist_ok=True)
    df = generate(seed)
    train, val, test = split_data(df, seed)
    model = Pipeline([
        ("scale", StandardScaler()),
        ("model", LogisticRegression(class_weight="balanced", max_iter=1000, random_state=seed)),
    ])
    model.fit(train[FEATURES], train.label)
    threshold = choose_threshold(val.label, model.predict_proba(val[FEATURES])[:, 1])
    p = model.predict_proba(test[FEATURES])[:, 1]
    # A simple rule baseline is a useful comparison, not trained on test.
    baseline = ((test.failed_attempts_10m >= 5) | (test.mfa_failures_10m >= 3)).astype(int)
    metrics = {
        "seed": seed,
        "data": "fully synthetic, simulated login sessions",
        "n_sessions": len(df),
        "split_sessions": {"train": len(train), "validation": len(val), "test": len(test)},
        "positive_test": int(test.label.sum()),
        "threshold": threshold,
        "test_model": evaluate(test.label, p, threshold),
        "test_fixed_rule": evaluate(test.label, baseline.to_numpy(), 0.5),
        "model_coefficients_standardized": dict(zip(
            FEATURES, model.named_steps["model"].coef_[0].tolist()
        )),
    }
    # Export only scored sessions, withholding truth labels from analyst-facing queue.
    queue = test.drop(columns=["label"]).copy()
    queue["risk_score"] = p.round(4)
    queue["observed_signals"] = queue.apply(evidence, axis=1)
    queue = queue.loc[p >= threshold].sort_values("risk_score", ascending=False)
    queue.to_csv(output / "reports" / "triage_queue.csv", index=False)
    df.head(30).to_csv(output / "data" / "sample_sessions.csv", index=False)
    (output / "reports" / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    return metrics


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--output", type=Path, default=ROOT)
    args = parser.parse_args()
    print(json.dumps(run(args.output, args.seed), indent=2))
