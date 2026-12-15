"""交付完整性检查：本地资源、DOCX 内容及图片、待填写字段。"""
from pathlib import Path
from html.parser import HTMLParser
from zipfile import ZipFile
import json
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]


class Assets(HTMLParser):
    def __init__(self, base):
        super().__init__()
        self.base = base

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name not in ("src", "href") or not value or value.startswith("#") or ":" in value:
                continue
            target = self.base / value.split("?")[0]
            assert target.exists(), f"Missing asset: {target}"


def main():
    for rel in ["index.html", "task1-astar/index.html", "task2-diagnosis/index.html", "task3-knn/index.html", "task4-weather/index.html"]:
        path = ROOT / rel
        Assets(path.parent).feed(path.read_text(encoding="utf-8"))
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    summary = []
    for path in sorted((ROOT / "reports").glob("*.docx")):
        with ZipFile(path) as archive:
            assert archive.testzip() is None
            xml = ET.fromstring(archive.read("word/document.xml"))
            text = "".join(xml.itertext())
            for field in ["姓名", "学号", "班级", "GitHub", "总结", "截图", "伪代码"]:
                assert field in text, (path.name, field)
            images = [n for n in archive.namelist() if n.startswith("word/media/")]
            assert len(images) >= 2
            assert len(xml.findall(".//w:tbl", ns)) >= 2
            assert "TODO" not in text
            summary.append({"file": path.name, "embeddedImages": len(images),
                            "manualPageBreaks": len(xml.findall('.//w:br[@w:type="page"]', ns))})
    print(json.dumps({"localAssets": "passed", "wordReports": summary}, ensure_ascii=False))


if __name__ == "__main__":
    main()
