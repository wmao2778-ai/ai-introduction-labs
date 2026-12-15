# 天气数据来源

提供者：Reliable Prognosis（rp5.ru）。使用数据时请指出网站名称；原始文件头的声明保留在 `data/source.json`。

老师指定页：https://rp5.ru/杭州市(机场)历史天气_

实际使用该页所链接的机场 METAR 档案：https://rp5.ru/METAR杭州市(机场)历史天气_

ICAO ZSHC，RP5 内部编号 5248；图示坐标 30.2333°N、120.4333°E。当地时间 UTC+8，通常半小时观测一次。

历史下载范围：2019-01-01 至 2026-01-14。
目标实测下载范围：2026-01-15 单日，预测文件冻结后才读取。

历史原始下载链接、原始文件头、解析质量计数、原始及规范文件 SHA-256 见 `data/source.json`。
目标单日文件下载自：https://a1.rp5.ru/download/files.metar/ZS/ZSHC.15.01.2026.15.01.2026.1.0.0.cn.utf8.00000000.csv.gz

这不是普通 WMO 58457 三小时档案的时刻改名，也不是日均温度任务。
目标为 2026-01-15 15:00:00 UTC+8 的观测；原始 METAR 气温通常按整度报告，精度受观测本身限制。

课程讲义：https://relumeow.top/AIIntroduceCourse/ch6-dl/index.html#weather

交互工作台：https://relumeow.top/AIIntroduceCourse/ch6-dl/playground.html#mlp
