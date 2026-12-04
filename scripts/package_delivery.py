"""将源码、数据、报告、截图打包；排除临时预览和本机日志。"""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT.parent / "人工智能导论_两项实验完整项目.zip"
SKIP = {"tmp", "__pycache__", "node_modules", ".git", ".venv"}
with ZipFile(OUTPUT, "w", ZIP_DEFLATED) as archive:
    for file in sorted(ROOT.rglob("*")):
        rel = file.relative_to(ROOT)
        if file.is_file() and not any(p in SKIP for p in rel.parts) and file.suffix not in {".log", ".pyc"}:
            archive.write(file, Path(ROOT.name) / rel)
with ZipFile(OUTPUT) as archive:
    assert archive.testzip() is None
    assert not any("ddxplus-raw" in n or "/tmp/" in n for n in archive.namelist())
    print(f"Package verified: {len(archive.namelist())} files, {OUTPUT.stat().st_size} bytes")
