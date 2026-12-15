"""NumPy 从零实现 KNN；不使用 sklearn 分类器。python task3-knn/experiment.py"""
from pathlib import Path
from collections import Counter
import hashlib
import json
import time
import numpy as np

BASE = Path(__file__).resolve().parent
K_VALUES = [1, 3, 5, 7, 9]


def fit_scaler(x, mode):
    x = np.asarray(x, dtype=float)
    if mode == "none":
        return {"mean": np.zeros(x.shape[1]).tolist(), "scale": np.ones(x.shape[1]).tolist()}
    if mode != "standard":
        raise ValueError("未知缩放方式")
    scale = x.std(axis=0)
    scale[scale < 1e-12] = 1
    return {"mean": x.mean(axis=0).tolist(), "scale": scale.tolist()}


def transform(x, scaler):
    return (np.asarray(x, dtype=float) - np.asarray(scaler["mean"])) / np.asarray(scaler["scale"])


def distance_matrix(query, reference, metric="euclidean", chunk=32):
    query, reference = np.asarray(query, float), np.asarray(reference, float)
    if query.ndim != 2 or reference.ndim != 2 or query.shape[1] != reference.shape[1]:
        raise ValueError("输入应为具有相同特征数的二维数组")
    if not len(reference) or not np.isfinite(query).all() or not np.isfinite(reference).all():
        raise ValueError("参考集不能为空，所有输入必须是有限数")
    if metric not in ("euclidean", "manhattan"):
        raise ValueError("未知距离")
    output = np.empty((len(query), len(reference)))
    for start in range(0, len(query), chunk):
        delta = query[start:start + chunk, None, :] - reference[None, :, :]
        if metric == "euclidean":
            output[start:start + chunk] = np.sqrt(np.sum(delta * delta, axis=2))
        else:
            output[start:start + chunk] = np.sum(np.abs(delta), axis=2)
    return output


def vote(neighbor_labels, neighbor_distances, weights="uniform", classes=10):
    if weights not in ("uniform", "distance"):
        raise ValueError("未知投票方式")
    counts = np.zeros(classes, dtype=float)
    zero = np.asarray(neighbor_distances) <= 1e-12
    for i, (label, distance) in enumerate(zip(neighbor_labels, neighbor_distances)):
        if weights == "distance" and zero.any() and not zero[i]:
            continue
        counts[int(label)] += 1 if weights == "uniform" or zero.any() else 1 / float(distance)
    return int(np.argmax(counts)), counts


def infer_from_distances(distances, labels, k, weights):
    if not isinstance(k, int) or not 1 <= k <= len(labels):
        raise ValueError("K 必须是 1 到参考样本数之间的整数")
    labels = np.asarray(labels, dtype=int)
    ordering = np.argsort(distances, axis=1, kind="stable")[:, :k]
    predictions = [vote(labels[indices], distances[i, indices], weights)[0] for i, indices in enumerate(ordering)]
    return np.asarray(predictions), ordering


def evaluate(actual, predicted, classes):
    matrix = np.zeros((classes, classes), dtype=int)
    for y, yhat in zip(actual, predicted):
        matrix[int(y), int(yhat)] += 1
    per_class = []
    for i in range(classes):
        true_positive, support, predicted_n = int(matrix[i, i]), int(matrix[i].sum()), int(matrix[:, i].sum())
        precision = true_positive / predicted_n if predicted_n else 0
        recall = true_positive / support if support else 0
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0
        per_class.append({"label": i, "precision": precision, "recall": recall, "f1": f1, "support": support})
    return {"accuracy": float(np.trace(matrix) / matrix.sum()), "macroF1": sum(r["f1"] for r in per_class) / classes,
            "matrix": matrix.tolist(), "perClass": per_class}


def run():
    source = BASE / "data" / "digits.json"
    data = json.loads(source.read_text(encoding="utf-8"))
    parts = {part: [r for r in data["rows"] if r["split"] == part] for part in ["train", "validation", "test"]}
    x = {part: np.asarray([r["pixels"] for r in rows], dtype=float) for part, rows in parts.items()}
    y = {part: np.asarray([r["label"] for r in rows], dtype=int) for part, rows in parts.items()}
    grid = []
    start = time.perf_counter()
    # 参数搜索只使用 train -> validation，不读取测试特征或标签。
    for scaling in ["none", "standard"]:
        scaler = fit_scaler(x["train"], scaling)
        train_x, val_x = transform(x["train"], scaler), transform(x["validation"], scaler)
        for metric in ["euclidean", "manhattan"]:
            distances = distance_matrix(val_x, train_x, metric)
            for k in K_VALUES:
                for weights in ["uniform", "distance"]:
                    predicted, _ = infer_from_distances(distances, y["train"], k, weights)
                    scores = evaluate(y["validation"], predicted, 10)
                    grid.append({"scaling": scaling, "metric": metric, "k": k, "weights": weights,
                                 "accuracy": scores["accuracy"], "macroF1": scores["macroF1"]})
    best = sorted(grid, key=lambda r: (-r["macroF1"], -r["accuracy"], r["k"], r["scaling"] != "none", r["metric"] != "euclidean", r["weights"] != "uniform"))[0]
    config = {key: best[key] for key in ["k", "metric", "weights", "scaling"]}
    # 配置冻结后，在 train+validation 上重新拟合缩放器并保存参考样本。
    dev = [r for r in data["rows"] if r["split"] != "test"]
    dev_x, dev_y = np.asarray([r["pixels"] for r in dev]), np.asarray([r["label"] for r in dev])
    final_scaler = fit_scaler(dev_x, config["scaling"])
    distances = distance_matrix(transform(x["test"], final_scaler), transform(dev_x, final_scaler), config["metric"])
    predicted, ordering = infer_from_distances(distances, dev_y, config["k"], config["weights"])
    scores = evaluate(y["test"], predicted, 10)
    cases = [{"id": row["id"], "gold": row["label"], "prediction": int(predicted[i]), "correct": int(predicted[i]) == row["label"],
              "neighbors": [{"id": dev[int(j)]["id"], "label": int(dev_y[j]), "distance": float(distances[i, j])} for j in ordering[i]]}
             for i, row in enumerate(parts["test"])]
    course_train = [r for r in data["course"]["rows"] if r["split"] == "train"]
    course_test = [r for r in data["course"]["rows"] if r["split"] == "test"]
    course_distances = distance_matrix([r["pixels"] for r in course_test], [r["pixels"] for r in course_train])
    course_pred, _ = infer_from_distances(course_distances, [r["label"] for r in course_train], 3, "uniform")
    result = {"config": config, "selectionMetric": "验证集 Macro-F1，平局后按准确率、较小 K 和固定配置顺序决定",
              "partitions": {part: len(rows) for part, rows in parts.items()}, "referenceRows": len(dev),
              "seed": data["meta"]["seed"], "grid": grid, "bestValidation": best, "test": scores, "cases": cases,
              "scaler": final_scaler, "course": {"train": len(course_train), "test": len(course_test), "k": 3,
              **evaluate([r["label"] for r in course_test], course_pred, 2)}, "elapsedSeconds": time.perf_counter() - start,
              "dataSha256": hashlib.sha256(source.read_bytes()).hexdigest(),
              "limitations": ["样本级随机分层，不是书写者独立划分", "课程数据为 0/1 合成字形，不等同于真实十分类", "投票比例不是校准概率"]}
    (BASE / "results").mkdir(exist_ok=True)
    (BASE / "results" / "evaluation.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    (BASE / "results.js").write_text("/* experiment.py 实际运行生成 */\nwindow.KNN_RESULTS=" + json.dumps(result, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    print(json.dumps({"config": config, "partitions": result["partitions"], "testAccuracy": scores["accuracy"],
                      "testMacroF1": scores["macroF1"], "courseAccuracy": result["course"]["accuracy"], "seconds": result["elapsedSeconds"]}, ensure_ascii=False))
    return result


if __name__ == "__main__":
    run()
