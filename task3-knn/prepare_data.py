"""一次性导出公开数字数据；正式训练使用随项目提供的 JSON，无需 sklearn。"""
from pathlib import Path
import json
import hashlib
from sklearn.datasets import load_digits
from sklearn.model_selection import train_test_split

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
SEED = 20261215


def main():
    original = load_digits()
    ids = list(range(len(original.target)))
    dev, test = train_test_split(ids, test_size=360, stratify=original.target, random_state=SEED)
    train, validation = train_test_split(dev, test_size=360, stratify=original.target[dev], random_state=SEED)
    membership = {i: part for part, rows in [("train", train), ("validation", validation), ("test", test)] for i in rows}
    records = [{"id": f"digits-{i:04d}", "label": int(y), "pixels": [int(x) for x in original.data[i]], "split": membership[i]}
               for i, y in enumerate(original.target)]
    dataset = {"meta": {"name": "UCI Optical Recognition / sklearn digits", "seed": SEED,
                        "width": 8, "height": 8, "pixelMax": 16, "classes": list(range(10)),
                        "source": "https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html",
                        "description": "真实手写数字压缩为 8×8 像素；按样本分层随机划分，不是按书写者独立划分。"},
               "rows": records}
    course_source = BASE / "data" / "course-digits.json"
    course = json.loads(course_source.read_text(encoding="utf-8"))
    dataset["course"] = {"meta": {"name": "课程 0/1 合成数字字形", "width": 5, "height": 7, "pixelMax": 1,
                                   "source": "https://relumeow.top/AIIntroduceCourse/ch5-ml/data.json"},
                         "rows": [{**r, "id": f"course-{i:02d}"} for i, r in enumerate(course)]}
    (BASE / "data").mkdir(exist_ok=True)
    output = BASE / "data" / "digits.json"
    output.write_text(json.dumps(dataset, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (BASE / "data" / "digits.js").write_text("/* 数据导出自公开数据与课程数据，来源见 SOURCES.md */\nwindow.KNN_DATA=" + json.dumps(dataset, ensure_ascii=False, separators=(",", ":")) + ";\n", encoding="utf-8")
    (BASE / "data" / "digits-description.txt").write_text(original.DESCR, encoding="utf-8")
    print({"train": len(train), "validation": len(validation), "test": len(test), "sha256": hashlib.sha256(output.read_bytes()).hexdigest()})


if __name__ == "__main__":
    main()
