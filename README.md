# 人工智能导论课程实验

两个可离线运行的课程实验：A* 路径规划、ID3 决策树疾病诊断。

项目仓库：[wmao2778-ai/ai-introduction-labs](https://github.com/wmao2778-ai/ai-introduction-labs)

## 最快运行

**双击本文件夹中的 `启动实验.cmd`，或直接双击 `index.html`。**

在 Chrome / Edge 中打开即可。界面不依赖互联网、API Key、Python 服务或第三方前端库。
请保持文件夹结构完整，不要只复制一个 HTML 文件。

如果需要通过 HTTP 访问，安装 Node.js 18 或更高版本后，在项目目录执行：

```powershell
node scripts/serve.cjs
```

终端打印 `Local: http://127.0.0.1:8765` 后，在浏览器打开该网址。
服务进程关闭后，网址也会失效。端口被占用时，可在 PowerShell 中指定其他端口：

```powershell
$env:PORT = '9032'
node scripts/serve.cjs
```

离线打开 HTML 不需要启动任何服务，也不受端口占用影响。

## 任务 1：A* 路径规划

- 位置：`task1-astar/index.html`。
- 场景：空白地图、走廊迷宫、随机障碍、加权地形、不可达地图。
- 绘制：设置起终点，拖动绘制障碍、泥地（代价 5），擦除恢复普通格（代价 1）。
- 算法：最小堆 Open 表、g 值松弛、过期堆项过滤、节点重开、parent 路径回溯。
- 移动：四方向用曼哈顿启发函数，八方向用 Octile；禁止穿越障碍拐角。
- 交互：播放、暂停、上一步、下一步、显示结果、重置、速度调节、JSON 导出。
- 对照：同一地图运行 UCS（h=0），核对最短路代价、扩展数、Open 峰值。
- 键盘：聚焦地图后用方向键移动绘图光标，空格应用当前工具。

## 任务 2：ID3 疾病诊断

- 位置：`task2-diagnosis/index.html`。
- 数据：课程网站提供的 DDXPlus 子集，4,000 条训练病例、1,000 条测试病例，五类等量抽样。
- 独立实现：`train.py` 使用 Python 标准库计算熵、信息增益、递归建树、预剪枝、规则提取与评估。
- 模型：最大深度 4、最小叶样本 4；无预剪枝树作为复杂度对照。
- 交互：加载病例、编辑症状的“是/否/未知”、查看树结构和判断路径、查看规则和类别计数。
- 未知值：没有对应分支时停止，使用当前节点多数类；类别票数相同按标签字符串排序。
- 测试：可在浏览器重新计算 1,000 例的准确率、Macro-F1、混淆矩阵。
- 解释：展示的“多数类占比”是当前节点训练频率，不是经过临床校准的患病概率。

浏览器会读取随项目附带的模型，不需要运行 Python。重新训练时执行：

```powershell
python task2-diagnosis/train.py
```

将生成 `model-bundle.js` 与 `results/evaluation.json`。修改最大深度后需刷新网页：

```powershell
python task2-diagnosis/train.py --max-depth 5 --min-leaf 4
```

默认实验参数固定为教程配置，没有根据测试集挑选参数。若要系统调参，应只在训练集内部再划分验证集。

## 复现实验与检查

只需要 Python 3.9+、Node.js 18+，无训练或测试依赖安装：

```powershell
python task2-diagnosis/train.py
python -m unittest discover -s tests -p "test_*.py" -v
node tests/test_astar.cjs
node tests/test_diagnosis_js.cjs
```

检查结果：

| 检查 | 结果 |
| --- | --- |
| A* 与独立线性扫描 Dijkstra 对照 | 100 张随机加权地图 × 两种移动方式，全部一致 |
| A* 边界、路径合法性与堆 | 总计 216 项检查通过 |
| Python ID3 | 7 项单元测试通过 |
| Python / JavaScript 预测一致性 | 两个模型共 2,000 条测试预测完全一致 |
| 预剪枝 ID3 | 测试准确率 85.8%，Macro-F1 0.8575，17 节点，9 叶子，深度 4 |
| 无预剪枝 ID3 | 测试准确率 96.5%，Macro-F1 0.9649，334 节点，180 叶子，深度 18 |

真实数值保存在两个任务的 `results` 目录。计时受设备、运行时、JIT 和负载影响，不能只据一次小地图计时断言 A* 总是更快。

## 目录

```text
index.html                 实验入口
启动实验.cmd                Windows 离线启动
shared/                    共用界面样式
task1-astar/               A* 核心、界面、实验结果
task2-diagnosis/           ID3 训练、推理、数据、界面、评估结果
tests/                    自动化验证
reports/                  两份 Word 报告与实际运行截图
scripts/                  本地服务与报告生成脚本
DATA_SOURCES.md            数据来源、许可、抽样与适用范围
```

## 实验报告与提交

两份 Word 报告位于 `reports/`，已补充本项目的真实 GitHub 仓库链接。
填写姓名、学号、班级、实验日期，并按本人理解检查心得后自行提交。
任务 1、任务 2 的源码和运行截图均随本仓库提供。

## 教学资料与 AI 协助

- [图搜索原理](https://relumeow.top/AIIntroduceCourse/ch3-search/theory.html)
- [知识表达与推理教程](https://relumeow.top/AIIntroduceCourse/ch4-kr/tutorial.html)
- [课程 playground](https://relumeow.top/AIIntroduceCourse/ch4-kr/playground.html)
- [DDXPlus 原项目](https://github.com/mila-iqia/ddxplus)

项目由 AI 协助搭建、解释与验证。核心算法、测试和数据处理脚本均可阅读，报告中的心得提供了可按本人实际理解修改的内容。
