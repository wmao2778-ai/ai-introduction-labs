import importlib.util
from pathlib import Path
import unittest

BASE = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("train", BASE / "task2-diagnosis" / "train.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ID3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw, cls.train, cls.test, cls.features, cls.labels = module.load_data(BASE / "task2-diagnosis" / "data" / "ddxplus.js")
        cls.tree = module.build_tree(cls.train, [f["k"] for f in cls.features])

    def test_entropy_known_values(self):
        rows = [{"y": "a"}, {"y": "b"}]
        self.assertAlmostEqual(module.entropy(rows), 1.0)
        self.assertEqual(module.entropy([{"y": "a"}] * 3), 0)

    def test_perfect_informative_split(self):
        rows = [{"x": {"a": i % 2, "b": 0}, "y": str(i % 2)} for i in range(20)]
        tree = module.build_tree(rows, ["b", "a"])
        self.assertEqual(tree["feature"], "a")
        self.assertAlmostEqual(tree["gain"], 1.0)
        self.assertEqual(module.predict(tree, {"a": 1})["label"], "1")

    def test_empty_or_invalid_training_rejected(self):
        with self.assertRaises(ValueError):
            module.build_tree([], ["a"])
        with self.assertRaises(ValueError):
            module.build_tree(self.train, ["E_123"], min_leaf=0)

    def test_prepruning_and_no_reused_features(self):
        def walk(node, used):
            self.assertLessEqual(node["depth"], 4)
            if node["children"]:
                self.assertNotIn(node["feature"], used)
                self.assertAlmostEqual(sum(c["n"] for c in node["children"].values()), node["n"])
                for child in node["children"].values():
                    self.assertGreaterEqual(child["n"], 4)
                    walk(child, used | {node["feature"]})
        walk(self.tree, set())

    def test_unknown_is_distinct_from_false(self):
        missing = module.predict(self.tree, {})
        negative = module.predict(self.tree, {self.tree["feature"]: 0})
        self.assertTrue(missing["fallback"])
        self.assertEqual(missing["node"]["id"], "n")
        self.assertNotEqual(negative["node"]["id"], "n")
        self.assertTrue(module.predict(self.tree, {self.tree["feature"]: "not-seen"})["fallback"])

    def test_dataset_and_bitmask_contract(self):
        self.assertEqual((len(self.train), len(self.test)), (4000, 1000))
        self.assertEqual(self.train[0]["x"]["E_201"], 1)
        self.assertEqual(self.train[0]["x"]["E_123"], 0)
        self.assertEqual(self.train[0]["x"]["age"], "18–39")
        self.assertNotIn("y", self.train[0]["x"])

    def test_evaluation_and_rule_coverage(self):
        result = module.evaluate(self.tree, self.test, self.labels)
        self.assertEqual(sum(sum(r) for r in result["matrix"]), 1000)
        self.assertAlmostEqual(result["accuracy"], .858)
        self.assertEqual(sum(r["support"] for r in module.extract_rules(self.tree)), 4000)
        self.assertEqual(module.tree_size(self.tree), {"nodes": 17, "leaves": 9, "depth": 4})


if __name__ == "__main__":
    unittest.main(verbosity=2)
