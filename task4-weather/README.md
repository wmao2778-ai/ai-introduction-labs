# 神经网络天气回测

目标已由用户确认：**2026-01-15 15:00，中国标准时间 UTC+8**。
这与课程网页的“日均气温”示例不同，本项目坚持使用 15:00 观测作为标签。

模型只能读取截至 2026-01-14 23:59:59 的历史观测。目标日实测单独保存，只有预测文件冻结后才核验。
站点、下载范围和数据来源会依据实际 RP5 下载元数据记录，不能把不同机场或城市站混作同一观测点。

核心模型为 NumPy 手写 MLP，包含前向传播、ReLU、反向传播、Adam、梯度裁剪和早停。
默认使用前 7/14 天的温度/湿度统计、前一日不同时刻的已知值和季节编码，预测下一天 15:00 的气温与湿度。
严格按时间划分训练、验证与校准数据，填补器与缩放器只在相应训练期拟合。

实际来源：RP5 的 ZSHC METAR 档案，通常半小时一次，UTC+8，2019-01-01 至 2026-01-14，123,264 条有效观测、2,563 个精确 15:00 标签。
原始下载文件、来源声明和 SHA-256 保存在 `data/`，没有把普通站 58457 的三小时观测改称 15:00。

最终结构 38→32→16→2，三种子集成。气温预测 17.76°C，湿度 34.78%；冻结后独立读取实测 21°C、31%，绝对误差为 3.24°C 和 3.78 个百分点。
共同 30 天校准段的气温 MAE 为 2.97°C，持续性基线为 3.37°C；目标这一天持续性气温误差为 1°C，优于 MLP，报告没有隐瞒这一差异。

直接双击 `index.html` 离线查看真实训练和核验结果，无需运行 Python。
若需重新训练，从项目根目录执行：

```powershell
python task4-weather/prepare_data.py
python task4-weather/train.py
python task4-weather/verify_forecast.py --actual task4-weather/data/rp5_ZSHC_20260115.csv.gz
python task4-weather/bundle_results.py
python task4-weather/make_figures.py
```

训练依赖 NumPy，绘图依赖 Matplotlib。重训会覆盖结果，先备份 `results/` 以保留本次冻结记录。`freeze-audit.json` 记录本次真实冻结时间和指纹，不能将事后回测冒充当时发布的业务预报。
课程 MLP、CNN、RNN 的实际交互记录也保存在 `results/course-playground.json`。
