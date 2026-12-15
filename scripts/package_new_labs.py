"""生成本次两个独立实验的提交包；保留此前任务 1、2 的文件。"""
from pathlib import Path
from zipfile import ZipFile,ZIP_DEFLATED
import shutil

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT.parent/'本次提交_机器学习与天气回测'
ITEMS=[('task3-knn','KNN数字识别实验','任务3_KNN手写数字识别实验报告.docx',['test_knn.py','test_knn_js.cjs'],['task3-knn-main.png','task3-knn-error.png']),
       ('task4-weather','神经网络杭州天气回测实验','任务4_神经网络杭州天气历史回测实验报告.docx',['test_weather_core.py'],['task4-weather-main.png','task4-weather-evaluation.png'])]


def main():
    OUT.mkdir(exist_ok=True)
    for folder,title,report,tests,shots in ITEMS:
        shutil.copy2(ROOT/'reports'/report,OUT/report)
        output=OUT/(title+'_完整项目.zip')
        with ZipFile(output,'w',ZIP_DEFLATED,compresslevel=7) as archive:
            prefix=title+'/'
            for file in sorted((ROOT/folder).rglob('*')):
                if file.is_file() and '__pycache__' not in file.parts and file.suffix!='.pyc':archive.write(file,prefix+file.relative_to(ROOT).as_posix())
            entries=['shared/style.css','scripts/serve.cjs','requirements-ml.txt','reports/'+report]
            entries+=['tests/'+t for t in tests]+['reports/screenshots/'+s for s in shots]
            if folder=='task4-weather':entries+=['scripts/check_ml_artifacts.py']
            for rel in entries:archive.write(ROOT/rel,prefix+rel)
            archive.write(ROOT/folder/'README.md',prefix+'README.md')
            page=f'<!doctype html><html lang="zh-CN"><meta charset="utf-8"><title>{title}</title><meta http-equiv="refresh" content="0;url={folder}/index.html"><body><a href="{folder}/index.html">进入{title}</a></body></html>'
            archive.writestr(prefix+'index.html',page)
        with ZipFile(output) as archive:assert archive.testzip() is None
        print(output.name,output.stat().st_size)
    note='''本次提交包含两个独立实验，各对应一份 Word 报告和一个完整项目 ZIP。

1. 常规机器学习：KNN 手写数字识别。任务3_ 开头的报告与 KNN数字识别实验_完整项目.zip 配套。
2. 神经网络：2026-01-15 北京时间 15:00 杭州天气历史回测。任务4_ 开头的报告与天气回测 ZIP 配套。

请在 Word 中填写姓名、学号、班级、实验日期，并结合本人理解核对心得，再按老师要求自行提交。
报告已含 GitHub 仓库链接、真实项目运行截图、算法说明、实验结果和总结。
仓库：https://github.com/wmao2778-ai/ai-introduction-labs
两项目目录分别为 task3-knn 和 task4-weather。

运行：先解压完整 ZIP，再双击解压文件夹中的 index.html。不要只取一个 HTML 文件，也不要在压缩包预览中运行。
离线网页不需要安装 Python。重算实验需要 NumPy，绘图需要 Matplotlib，命令见项目 README。

KNN 正式测试准确率 98.06%。天气气温预测 17.76°C，实测 21°C，误差 3.24°C；湿度预测 34.78%，实测 31%，误差 3.78 个百分点。
天气预测先冻结，再读取目标实测；目标当天持续性气温基线更好，报告如实说明，没有据此重新调参。

报告已逐页做浏览器 DOCX 排版检查；本环境无 Word/LibreOffice，填写后请在自己的 Word 中确认分页。
此前任务 1、2 不属于这次两个新实验，不需要误附到本次邮件里。
'''
    (OUT/'提交说明.txt').write_text(note,encoding='utf-8-sig')


if __name__=='__main__':main()
