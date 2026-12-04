"""从零实现 ID3 决策树。仅用 Python 标准库，不调用 sklearn。

运行：python task2-diagnosis/train.py
数据：课程项目提供的 DDXPlus 五分类子集，保留原始 train/test 划分。
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import time

BASE = Path(__file__).resolve().parent


def load_data(path: Path):
    text = path.read_text(encoding="utf-8")
    data = json.loads(text[text.index("=", text.index("window.DDXPLUS")) + 1:].strip().rstrip(";"))
    features = data["features"] + [
        {"k": "age", "n": "年龄段", "type": "demographic"},
        {"k": "sex", "n": "性别", "type": "demographic"},
    ]
    labels = [d["k"] for d in data["diseases"]]

    def decode(raw, split):
        rows = []
        for i, (age, sex, disease, mask) in enumerate(raw):
            x = {f["k"]: (mask >> j) & 1 for j, f in enumerate(data["features"])}
            x["age"] = "未成年" if age < 18 else "18–39" if age < 40 else "40–64" if age < 65 else "65+"
            x["sex"] = "男" if sex else "女"
            rows.append({"id": f"{split}-{i}", "x": x, "y": labels[disease]})
        return rows

    return data, decode(data["train"], "train"), decode(data["test"], "test"), features, labels


def entropy(rows):
    if not rows:
        return 0.0
    return -sum((n / len(rows)) * math.log2(n / len(rows)) for n in Counter(r["y"] for r in rows).values())


def split_score(rows, feature):
    groups = {}
    for row in rows:
        groups.setdefault(str(row["x"][feature]), []).append(row)
    remainder = sum(len(group) / len(rows) * entropy(group) for group in groups.values())
    return entropy(rows) - remainder, groups


def build_tree(rows, features, max_depth=4, min_leaf=4, min_gain=1e-9, depth=0, node_id="n"):
    """训练只接收训练行；每个分支删除已使用的特征，避免重复判断。"""
    if not rows:
        raise ValueError("不能使用空训练集")
    if max_depth < 0 or min_leaf < 1:
        raise ValueError("max_depth 必须非负，min_leaf 必须至少为 1")
    counts = dict(sorted(Counter(r["y"] for r in rows).items()))
    label = min(counts, key=lambda y: (-counts[y], y))
    node = {"id": node_id, "label": label, "counts": counts, "n": len(rows),
            "entropy": entropy(rows), "depth": depth, "children": None}
    if len(counts) == 1 or depth >= max_depth or not features or len(rows) < 2 * min_leaf:
        return node
    best_feature, best_gain, best_groups = None, min_gain, None
    for feature in features:
        gain, groups = split_score(rows, feature)
        if len(groups) > 1 and min(map(len, groups.values())) >= min_leaf and gain > best_gain:
            best_feature, best_gain, best_groups = feature, gain, groups
    if best_feature is None:
        return node
    remaining = [f for f in features if f != best_feature]
    node.update(feature=best_feature, gain=best_gain, children={})
    for i, (value, group) in enumerate(sorted(best_groups.items())):
        node["children"][value] = build_tree(group, remaining, max_depth, min_leaf, min_gain, depth + 1, node_id + str(i))
    return node


def predict(tree, evidence):
    node, path, fallback = tree, [], False
    while node["children"]:
        value = evidence.get(node["feature"])
        child = node["children"].get(str(value)) if value is not None else None
        path.append({"id": node["id"], "feature": node["feature"], "value": value, "fallback": child is None})
        if child is None:
            fallback = True
            break
        node = child
    return {"label": node["label"], "path": path, "node": node, "fallback": fallback,
            "confidence": node["counts"][node["label"]] / node["n"]}


def tree_size(tree):
    if not tree["children"]:
        return {"nodes": 1, "leaves": 1, "depth": 0}
    sizes = [tree_size(c) for c in tree["children"].values()]
    return {"nodes": 1 + sum(s["nodes"] for s in sizes), "leaves": sum(s["leaves"] for s in sizes),
            "depth": 1 + max(s["depth"] for s in sizes)}


def extract_rules(tree, path=None):
    path = path or []
    if not tree["children"]:
        return [{"conditions": path, "label": tree["label"], "support": tree["n"],
                 "confidence": tree["counts"][tree["label"]] / tree["n"], "nodeId": tree["id"]}]
    return [rule for v, child in tree["children"].items()
            for rule in extract_rules(child, path + [{"feature": tree["feature"], "value": v}])]


def evaluate(tree, rows, labels):
    matrix = [[0 for _ in labels] for _ in labels]
    cases = []
    for row in rows:
        result = predict(tree, row["x"])
        matrix[labels.index(row["y"])][labels.index(result["label"]) ] += 1
        cases.append({"id": row["id"], "gold": row["y"], "prediction": result["label"], "correct": row["y"] == result["label"]})
    details = []
    for i, label in enumerate(labels):
        tp = matrix[i][i]
        predicted = sum(row[i] for row in matrix)
        support = sum(matrix[i])
        precision = tp / predicted if predicted else 0
        recall = tp / support if support else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        details.append({"label": label, "precision": precision, "recall": recall, "f1": f1, "support": support})
    return {"accuracy": sum(c["correct"] for c in cases) / len(rows), "macroF1": sum(d["f1"] for d in details) / len(details),
            "matrix": matrix, "labels": labels, "perClass": details, "cases": cases, "size": tree_size(tree)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-depth", type=int, default=4)
    parser.add_argument("--min-leaf", type=int, default=4)
    args = parser.parse_args()
    data_path = BASE / "data" / "ddxplus.js"
    data, train, test, features, labels = load_data(data_path)
    keys = [f["k"] for f in features]
    t0 = time.perf_counter()
    tree = build_tree(train, keys, args.max_depth, args.min_leaf)
    baseline = build_tree(train, keys, len(keys), 1)
    fit_ms = (time.perf_counter() - t0) * 1000
    summary = {"parameters": {"maxDepth": args.max_depth, "minLeaf": args.min_leaf, "minGain": 1e-9},
               "trainRows": len(train), "testRows": len(test), "fitMs": fit_ms,
               "dataSha256": hashlib.sha256(data_path.read_bytes()).hexdigest(),
               "pruned": evaluate(tree, test, labels), "baseline": evaluate(baseline, test, labels),
               "trainAccuracy": evaluate(tree, train, labels)["accuracy"], "majorityBaselineAccuracy": .2,
               "missingEvidence": predict(tree, {}),
               "provenance": "课程 DDXPlus 五分类教学子集；官方 train/test 派生；未使用测试标签训练、特征选择或调参。"}
    bundle = {"tree": tree, "baseline": baseline, "features": features, "diseases": data["diseases"],
              "rules": extract_rules(tree), "summary": summary}
    (BASE / "model-bundle.js").write_text("/* 由 train.py 自动生成，请勿手改 */\nwindow.DIAGNOSIS_MODEL = " + json.dumps(bundle, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (BASE / "results").mkdir(exist_ok=True)
    (BASE / "results" / "evaluation.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"train": len(train), "test": len(test), "prunedAccuracy": summary["pruned"]["accuracy"],
                      "baselineAccuracy": summary["baseline"]["accuracy"], "macroF1": summary["pruned"]["macroF1"],
                      "size": tree_size(tree), "fitMs": round(fit_ms, 2)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
