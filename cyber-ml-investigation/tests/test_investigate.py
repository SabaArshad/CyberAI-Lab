import tempfile
import unittest
from pathlib import Path

import pandas as pd
from investigate import FEATURES, generate, split_data, run


class InvestigationTests(unittest.TestCase):
    def test_reproducible_data(self):
        pd.testing.assert_frame_equal(generate(), generate())
        df = generate()
        self.assertEqual(len(df), 5760)
        self.assertTrue(set(FEATURES).issubset(df.columns))
        self.assertEqual(set(df.label), {0, 1})

    def test_group_splits(self):
        splits = split_data(generate())
        for i, first in enumerate(splits):
            for second in splits[i + 1:]:
                self.assertFalse(set(first.account_id) & set(second.account_id))
        self.assertEqual(sum(map(len, splits)), len(generate()))

    def test_end_to_end(self):
        with tempfile.TemporaryDirectory() as tmp:
            metrics = run(Path(tmp))
            cm = metrics["test_model"]["confusion_matrix"]
            self.assertEqual(sum(cm.values()), metrics["split_sessions"]["test"])
            for metric in ("precision", "recall", "f2", "average_precision", "roc_auc"):
                self.assertTrue(0 <= metrics["test_model"][metric] <= 1)
            queue = pd.read_csv(Path(tmp) / "reports" / "triage_queue.csv")
            self.assertNotIn("label", queue.columns)
            self.assertEqual(len(queue), cm["tp"] + cm["fp"])
            self.assertTrue(queue.risk_score.is_monotonic_decreasing)


if __name__ == "__main__":
    unittest.main()
