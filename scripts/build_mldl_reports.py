"""根据实际结果和已检查的界面截图生成两份独立 Word 报告。"""
from pathlib import Path
import json
from build_reports import make_document,metadata,p,heading,new_page,table as base_table,code,image,hyperlink,finalize
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'reports'
SHOTS=OUT/'screenshots'
K=json.loads((ROOT/'task3-knn/results/evaluation.json').read_text(encoding='utf-8'))
W=json.loads((ROOT/'task4-weather/results/evaluation.json').read_text(encoding='utf-8'))
F=json.loads((ROOT/'task4-weather/results/forecast.json').read_text(encoding='utf-8'))
V=json.loads((ROOT/'task4-weather/results/verification.json').read_text(encoding='utf-8'))
SOURCE=json.loads((ROOT/'task4-weather/data/source.json').read_text(encoding='utf-8'))


def table(*args,**kwargs):
    result=base_table(*args,**kwargs)
    for row in result.rows:
        for cell in row.cells:
            margins=OxmlElement('w:tcMar')
            for side in ['left','right']:
                item=OxmlElement('w:'+side);item.set(qn('w:w'),'90');item.set(qn('w:type'),'dxa');margins.append(item)
            cell._tc.get_or_add_tcPr().append(margins)
    return result


def knn():
    d=make_document('KNN 手写数字识别实验报告')
    metadata(d,'KNN 手写数字识别实验报告')
    heading(d,'一、实验目标与数据')
    p(d,'本实验针对手写数字识别场景，从零实现 K 近邻（KNN）分类，并制作可离线运行的交互界面。核心分类器分别使用 NumPy 与原生 JavaScript 编写，不调用现成 KNN 分类器，不使用神经网络。')
    p(d,'在预先固定的 40 组参数中，仅根据验证集选择配置。最终 K=3、欧氏距离、普通投票、不逐像素标准化，独立测试准确率为 98.06%，Macro-F1 为 0.9807，360 张测试图中识别正确 353 张。')
    hyperlink(d,'课程教程与交互实验：第 5 章 K 近邻','https://relumeow.top/AIIntroduceCourse/ch5-ml/index.html#knn')
    p(d,'实际操作了课程数字字形与同心环两种场景。数字场景 K=3 的留出准确率为 100%；同心环 K=1 时为 100%，K=15 时降为 50%。同一查询点的邻居会随 K 改变，说明扩大邻域不一定提高分类效果。交互状态保存在 results/course-playground.json。')
    table(d,['数据','表示与数量','划分'],[
        ['公开 digits','1,797 张；0–9；8×8，64 维；像素 0–16','训练 1,077\n验证 360\n测试 360'],
        ['课程合成字形','40 张；0/1；5×7 二元像素','训练 30\n测试 10'],
    ],[1.25,3.45,1.8])
    hyperlink(d,'公开数据：scikit-learn digits（UCI 数据子集）','https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html')
    p(d,'数据原作者为 E. Alpaydin 与 C. Kaynak，原始说明随 data/digits-description.txt 保存。固定种子 20261215，按样本分层划分；没有书写者 ID，不能宣称对全新书写者做了独立验证。')
    p(d,'课程网页将字形压缩为“全部墨迹、外侧墨迹”两维坐标；本项目课程对照直接使用 35 个像素，正式实验使用 64 个像素。因此课程网页成绩与本项目对照使用不同特征，不能视作逐项复算。')

    new_page(d,'二、算法机制与实现')
    p(d,'对查询向量 x 与参考向量 z，欧氏距离为 sqrt(Σ(xᵢ−zᵢ)²)，曼哈顿距离为 Σ|xᵢ−zᵢ|。将参考样本按距离升序排列，取最近 K 个，再由类别投票产生预测。')
    p(d,'普通投票中每个邻居一票；距离加权使用 1/d。距离加权若出现零距离，仅由零距离邻居投票，避免除零。普通投票仍使用全部 K 个邻居。类别票数并列时选择较小数字，距离并列时保持原参考顺序。课程实现平票时选较近类别，本项目使用明确且可复现的另一条规则。')
    p(d,'逐像素标准化只在当前训练参考集估计均值与标准差，常量像素的标准差改为 1。查询图像不参与拟合。投票占比是邻居支持程度，不是经过校准的识别概率。')
    d.add_heading('核心流程伪代码',2)
    code(d,'固定 train / validation / test 样本 ID\nfor 配置 in 预先规定的 40 组参数:\n    在 train 上拟合缩放器\n    计算 validation 到 train 的距离\n    排序、取最近 K 个、投票并记录验证指标\n按验证 Macro-F1 等规则选择并冻结配置\n在 train+validation 上重建参考集与缩放器\n对 test 评估，保存混淆矩阵与错误样本')
    table(d,['参数','预先规定的范围'],[
        ['K','1、3、5、7、9'],['距离','欧氏、曼哈顿'],['缩放','无、逐像素标准化'],['投票','普通、距离倒数加权'],
        ['选择规则','验证 Macro-F1；随后准确率、较小 K、固定优先级'],
    ],[1.5,5])
    p(d,'KNN 属于惰性学习，训练主要是保存参考样本与拟合预处理器，没有神经网络式的 epoch 权重更新。单次查询距离计算为 O(nd)，本实现完整排序为 O(n log n)，参考数据存储为 O(nd)。Python 距离计算分块执行，以控制临时内存。')

    new_page(d,'三、参数验证与独立测试结果')
    table(d,['阶段','样本数','准确率','Macro-F1'],[
        ['选定配置的验证集',360,f"{K['bestValidation']['accuracy']*100:.2f}%",f"{K['bestValidation']['macroF1']:.4f}"],
        ['正式十分类测试集',360,'98.06%','0.9807'],['课程 0/1 合成对照',10,'100.00%','1.0000'],
    ],[2.6,1.1,1.4,1.4])
    p(d,'表 1 正式配置冻结后，参考集扩展为训练+验证共 1,437 张，再评估测试集。课程对照固定 K=3、欧氏距离与普通投票，仅用于展示机制，不能与真实十分类直接比较。','Caption')
    image(d,ROOT/'task3-knn/results/figures/validation.png','图 1 普通投票下的验证准确率。全部 40 组记录保存在 evaluation.json。',width=4.7)
    image(d,ROOT/'task3-knn/results/figures/confusion.png','图 2 正式测试混淆矩阵，行是真实类别、列是预测类别，共 7 个错误。',width=3.0)

    new_page(d,'四、可视化界面运行截图')
    image(d,SHOTS/'task3-knn-main.png','图 3 项目实际运行：digits-0006 的真实标签为 6，最近的三个邻居均为 6，预测正确。')
    p(d,'左侧可选择数据、样本、K、距离、缩放与投票；中央显示查询像素与邻居，右侧显示投票及计算流程。点击或拖动可绘制像素，右键擦除，也能恢复样本、添加噪声和导出本次实验 JSON。')
    p(d,'双击 task3-knn/index.html 即可离线打开，不依赖互联网或后端服务。正式测试指标固定对应已冻结配置；改变交互参数只进入探索模式，不重写报告中的正式测试成绩。')
    p(d,'实际检查了切换到 K=9、曼哈顿距离、距离加权和标准化，以及添加噪声、恢复正式模型、切换课程数据集。网页保持正式测试准确率 98.06%，并相应更新邻居数与查询结果。')

    new_page(d,'五、误分类案例与结果解释')
    image(d,SHOTS/'task3-knn-error.png','图 4 实际误分类：真实数字为 5，三个最近邻均为 9，预测为 9。')
    p(d,'digits-0005 到三个邻居的欧氏距离分别为 22.204、22.650、23.000。虽然邻居一致投票，结论仍然错误，说明一致支持不等同于可靠概率。低分辨率的笔画位置会让不同数字在像素空间中接近。')
    image(d,ROOT/'task3-knn/results/figures/errors.png','图 5 测试集全部 7 张误分类图，来源于实际推理结果。')

    new_page(d,'六、总结、心得与复现')
    p(d,'KNN 将“相似样本支持相似标签”的直觉转为可以检查的距离、邻居与票数。它容易实现，也容易解释单次结果，但对特征表示敏感。把图像展平成像素后，轻微平移就可能改变距离，人的视觉相似性不一定与像素距离一致。')
    p(d,'较小 K 保留局部细节，也容易受到噪声影响；较大 K 会平滑边界，却可能纳入其他类别。本次最佳 K=3 只适用于当前固定划分。逐像素标准化也没有保证提升效果，低方差背景像素可能被放大，需要验证数据作出判断。')
    p(d,'实验中的关键实践是将参数选择与最终评估分开。交互界面便于探索，但不能看着测试分数反复改配置后仍声称测试独立。后续可在训练部分研究平移对齐、降维或更快的近邻检索，并增加书写者独立数据验证。')
    d.add_heading('代码验证与复现命令',2)
    p(d,'6 项 Python 单元测试覆盖距离、零距离、平票、缩放边界、无效 K 与指标。另逐张核对 360 张测试图的 Python/JavaScript 类别与邻居顺序，全部一致。网页完成参数、数据集与噪声交互检查。')
    code(d,'python task3-knn/experiment.py\npython task3-knn/make_figures.py\npython -m unittest discover -s tests -p test_knn.py -v\nnode tests/test_knn_js.cjs')
    p(d,'重新实验需要 NumPy，绘图需要 Matplotlib；只有重新导出公开数据时才需要 scikit-learn。项目已附固定数据 JSON，运行网页不需这些 Python 依赖。')
    p(d,'固定数据 SHA-256：'+K['dataSha256'])
    d.add_heading('来源与 AI 协助说明',2)
    hyperlink(d,'课程合成数据原始文件','https://relumeow.top/AIIntroduceCourse/ch5-ml/data.json')
    hyperlink(d,'UCI Optical Recognition of Handwritten Digits','https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits')
    p(d,'AI 协助理解教程、实现代码、核对结果和整理文档；统计数值均来自实际运行。姓名、学号、班级、实验日期由提交者填写，心得应结合本人理解核对后提交。')
    finalize(d);path=OUT/'任务3_KNN手写数字识别实验报告.docx';d.save(path);print(path)


def weather():
    d=make_document('神经网络杭州天气历史回测实验报告')
    metadata(d,'神经网络杭州天气历史回测实验报告')
    heading(d,'一、实验目标与主要结果')
    p(d,'本实验使用 RP5 杭州机场历史观测，独立实现多层感知机（MLP），回测北京时间 2026 年 1 月 15 日 15:00 的气温与相对湿度。输入观测仅截至 1 月 14 日结束，先冻结预测，再单独读取目标时刻实测核验。')
    table(d,['目标','冻结预测','实测','绝对误差'],[
        ['气温 / °C','17.76','21.00','3.24'],['相对湿度 / %','34.78','31.00','3.78 个百分点'],
    ],[1.9,1.35,1.35,1.9])
    p(d,'此前 30 天滚动回测中，MLP 气温 MAE 为 2.97°C，持续性基线为 3.37°C。目标这一天，沿用前一天 15:00 气温 22°C 的误差仅 1°C，比 MLP 更小；平均表现更好不意味着每个时刻都更准确。')
    p(d,'老师要求的是 15:00 时刻，课程示例使用日均气温，两者目标不同。因此使用指定页面所链接的 ZSHC 机场 METAR 档案，采用精确 15:00:00 标签，不以三小时普通站观测、临近时刻或日均值替代。')
    hyperlink(d,'老师指定 RP5 页面','https://rp5.ru/杭州市(机场)历史天气_')
    hyperlink(d,'实际使用：RP5 杭州机场 METAR 档案','https://rp5.ru/METAR杭州市(机场)历史天气_')
    table(d,['数据项','实际记录'],[
        ['来源与站点','Reliable Prognosis（rp5.ru），ICAO ZSHC；RP5 内部编号 5248'],
        ['时间与频率','UTC+8 当地时间；通常半小时观测一次'],
        ['历史范围','2019-01-01 00:00 至 2026-01-14 23:30'],
        ['有效记录','123,264 条；精确 15:00 标签 2,563 条'],
        ['清洗情况','38 行无效记录跳过；本批次湿度由 U 列提供，露点推算数为 0'],
    ],[1.45,5.05])
    p(d,'原始 gzip、规范 history.csv 和来源清单均随项目保存。站点图示坐标为 30.2333°N、120.4333°E；时间偏移由 RP5 导出表单的 f_time_zone_add=8 与“当地时间”表头核对。')

    new_page(d,'二、课程交互与网络结构')
    hyperlink(d,'第 6 章神经网络交互工作台','https://relumeow.top/AIIntroduceCourse/ch6-dl/playground.html#mlp')
    p(d,'实际体验了 MLP、CNN 与 RNN。MLP 同心圆实验使用原始二维坐标、学习率 0.2、批量 16；无隐藏层训练 1,008 步，留出损失 0.669、准确率 62.5%；4→2 两层 Tanh 隐层训练 1,000 步，留出损失 0.249、准确率 91.7%。这是一组教学观察，训练步数有轻微差异，并非网络优劣的全面评测。')
    p(d,'CNN 中选择瓢虫图片并展开第一个卷积通道，看到 3×3 窗口各 RGB 通道乘加，再求和并加一次偏置；该图预训练预测为瓢虫 98.4%。RNN 周期波在单步训练 3 轮后，训练 MSE 为 0.0215，验证 MSE 为 0.0170，可以沿时间查看共享权重和隐藏状态。交互记录随 results/course-playground.json 保存。')
    p(d,'天气实验选择 MLP，以固定长度的历史窗口作为输入，便于检查每个特征是否越过时间边界。它没有 RNN 的循环隐藏状态；特征工程承担了近期变化与季节信息的表达。')
    table(d,['特征组','构造方式','7 天窗口维度'],[
        ['逐日统计','过去每个完整日的气温均值、最低、最高和湿度均值','7×4=28'],
        ['前一天分时值','不晚于 08、14、20、23 时的最后气温与湿度','4×2=8'],
        ['季节周期','年内日期的 sin / cos 编码','2'],['合计','不使用目标日天气输入','38'],
    ],[1.4,3.9,1.2])
    p(d,'14 天候选窗口为 66 维。每天至少需要 4 条有效气温观测；缺少某日则丢弃相应窗口。输入缺失值用训练中位数填补，随后按训练均值、标准差缩放；验证、校准与查询数据不参与拟合。')
    p(d,'最终结构为 38→32→16→2。隐层用 ReLU，输出层为线性，输出气温与湿度的标准化值后再还原单位。三个固定种子网络取平均，湿度输出限制在 0–100%。')
    code(d,'a1 = ReLU(X @ W1 + b1)\na2 = ReLU(a1 @ W2 + b2)\ny_hat = a2 @ W3 + b3\nL = mean((y_hat - y_standardized)^2) + λΣW²')

    new_page(d,'三、训练机制与选择记录')
    p(d,'NumPy 独立实现前向传播、MSE、L2 正则、反向传播和 Adam。学习率 0.001，批量 32，L2=0.0001，梯度全局范数裁剪上限 5；不依赖 PyTorch 或其他深度学习框架。')
    table(d,['阶段','日期边界','选定窗口样本数'],[
        ['训练','2019 年起，早于 2025-11-01',2475],['验证','2025-11-01 至 2025-12-15',45],['校准','2025-12-16 至 2026-01-14',30],
    ],[1.1,3.9,1.5])
    p(d,'训练日期因回看窗口和缺测筛选而少于原始 15:00 标签数。每个候选结构训练三个种子（2026、2027、2028），最多 500 epoch，验证气温 MAE 连续 60 轮未改进则早停并恢复最优权重。按三个网络平均预测的验证气温 MAE 选择结构。')
    table(d,['窗口 / 天','隐层','验证气温 MAE / °C','三次最佳 epoch'],[
        [t['lookbackDays'],'→'.join(map(str,t['hidden'])),f"{t['validation']['mae'][0]:.3f}",'/'.join(str(r['bestEpoch']) for r in t['runs'])] for t in W['trials']
    ],[1.0,1.2,2.15,2.15])
    p(d,'最终 7 天、32→16 结构的三个最佳 epoch 为 3、52、26。结构及轮数确定后，在训练+验证共 2,520 天重新拟合标准化器，按各自固定轮数重训；不使用校准段早停或选结构。')
    image(d,ROOT/'task4-weather/results/figures/training.png','图 1 选定结构初次选参的训练轨迹；竖线为最佳 epoch，MSE 为标准化目标单位。')
    d.add_heading('核心训练伪代码',2)
    code(d,'for 窗口与结构 in 4 组预设候选:\n    只在训练段拟合填补器与缩放器\n    对 3 个种子：前向 → 求损失 → 反传 → Adam\n    按验证气温 MAE 早停，保存最佳 epoch\n选结构；训练+验证上固定轮数重训\n在校准段逐日预测，估计残差区间\n预测目标时刻并冻结文件，再读取实测核验')

    new_page(d,'四、滚动回测与目标核验')
    image(d,ROOT/'task4-weather/results/figures/calibration.png','图 2 校准段逐日滚动回测，每天只使用该天之前已完成的观测。',width=6.1)
    rows=[]
    for name,m in [('MLP 集成',W['neuralOnSameBaselineDates']),('持续性基线',W['persistenceBaseline'])]:
        rows.append([name,f"{m['mae'][0]:.2f}",f"{m['rmse'][0]:.2f}",f"{m['mae'][1]:.2f}",f"{m['rmse'][1]:.2f}"])
    table(d,['共同 30 天','气温 MAE\n°C','气温 RMSE\n°C','湿度 MAE\n百分点','湿度 RMSE\n百分点'],rows,[1.5,1.25,1.25,1.25,1.25],9)
    p(d,'持续性基线沿用前一天 15:00 的观测。MLP 在相同 30 天的气温 MAE 降低约 11.9%，湿度 MAE 降低约 12.0%。样本仅 30 天，不能据此声称在其他季节也有相同改善。')
    table(d,['目标时刻','点预测','经验 80% 区间','实测'],[
        ['气温 / °C','17.76','13.80–23.23','21.00'],['相对湿度 / %','34.78','19.68–55.07','31.00'],
    ],[1.7,1.2,2.4,1.2])
    p(d,'区间来自校准残差的 10% 和 90% 分位数。时间序列并非可交换样本，该经验区间不保证 80% 覆盖率。目标实测均落在此次区间内，但单次落入不构成覆盖率验证。')
    p(d,'目标当天气温低估 3.24°C；前一天实测为 22°C，持续性气温误差为 1°C，优于 MLP。前一天湿度为 23%，基线湿度误差为 8 个百分点，MLP 为 3.78 个百分点。核验后没有修改模型或重新选参数。')
    p(d,'本次是事后按信息截止时间模拟的历史回测，不是声称在 2026 年 1 月 14 日真实发布过该预报。实际冻结时间、预测与模型指纹保存在 freeze-audit.json。')

    new_page(d,'五、项目实际运行截图')
    image(d,SHOTS/'task4-weather-main.png','图 3 项目实际运行：冻结预测、38→32→16→2 结构、时间边界与训练图。')
    p(d,'双击 task4-weather/index.html 可离线查看已训练结果。网页直接读取随项目保存的真实结果，切换随机种子可查看相应训练曲线。可导出冻结预测 JSON，并展开数据来源与文件 SHA-256。')
    p(d,'预测卡、训练记录、模型结构与结果文件一致；页面明确展示目标日未进入训练。代码检查也验证所有窗口输入都早于目标日零点。')

    new_page(d,'六、项目评估与核验截图')
    image(d,SHOTS/'task4-weather-evaluation.png','图 4 项目实际运行：共同日期的基线比较、结构验证记录和目标时刻核验。')
    p(d,'网页核验显示气温预测 17.76°C、实测 21°C，湿度预测 34.78%、实测 31%。运行截图为真实浏览器页面，不是绘图软件生成的界面效果图。')
    p(d,'数值梯度检查与有限差分一致；Adam 能学习已知数值函数；时区、重复时间戳、RP5 表头、缺失湿度、目标日输入隔离和精确 15:00 标签等 7 项代码检查通过。数值函数仅用于测试优化器，没有用来生成任何天气实验成绩。')

    new_page(d,'七、总结、心得与复现')
    p(d,'本实验让我更清楚地区分“拟合历史曲线”和“预测未来观测”。模型能够接近已有样本，不代表在只能看到过去数据时仍然准确。按日期划分训练与验证，限制每个输入窗口，并先冻结预测再读取实测，是回测可信度的基础。')
    p(d,'神经网络在 30 天平均误差上优于持续性基线，但目标这一天的气温不如直接沿用前一天，说明复杂模型不保证单次胜出。近期温度偏暖时，历史季节规律与平均回归可能低估升温幅度。该解释是对误差的合理分析，尚未通过消融实验验证。')
    p(d,'模型只使用一个机场的温湿度与日期特征，缺少数值天气预报、气压、风、云和天气系统移动等信息。METAR 温度通常按整度记录，站点也不能代表杭州所有区域。只有 45 天验证、30 天校准，估计仍有明显不确定性。')
    p(d,'后续应在多个滚动起点开展验证，在不接触最终测试日期的前提下研究残差预测、风压特征或序列模型，并比较不同季节表现。本次目标已核验，不应再将其用于调参后宣称独立测试。')
    d.add_heading('复现与文件说明',2)
    code(d,'python task4-weather/prepare_data.py\npython task4-weather/train.py\npython task4-weather/verify_forecast.py --actual task4-weather/data/rp5_ZSHC_20260115.csv.gz\npython task4-weather/bundle_results.py\npython task4-weather/make_figures.py\npython -m unittest discover -s tests -p test_weather_core.py -v')
    p(d,'模型训练仅依赖 NumPy；绘图另需 Matplotlib。重新训练会覆盖现有结果；要保留本次已冻结实验，应先备份 results 文件夹。跨运行时可能存在轻微浮点差异。')
    p(d,'预测文件 SHA-256：'+V['forecastSha256'])
    d.add_heading('来源与 AI 协助说明',2)
    hyperlink(d,'课程深度学习讲义及天气实验','https://relumeow.top/AIIntroduceCourse/ch6-dl/index.html#weather')
    p(d,'天气数据由 Reliable Prognosis（rp5.ru）提供，原始文件的来源声明与下载链接保存在 data/source.json。目标日原始文件单独保存，核验脚本检查预测指纹没有改变。')
    p(d,'AI 协助理解教程、编写和检查代码、操作交互界面及整理报告；模型训练、截图、预测与核验均实际执行。个人信息留空，提交者应核对并结合本人理解完善心得。')
    finalize(d);path=OUT/'任务4_神经网络杭州天气历史回测实验报告.docx';d.save(path);print(path)


if __name__=='__main__':
    for name in ['task3-knn-main.png','task3-knn-error.png','task4-weather-main.png','task4-weather-evaluation.png']:
        if not (SHOTS/name).exists():raise FileNotFoundError('缺少实际运行截图：'+name)
    knn();weather()
