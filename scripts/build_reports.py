"""生成可编辑 Word 实验报告；依赖 python-docx、Pillow。"""
from pathlib import Path
import json
from PIL import Image
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
REPORTS = ROOT / "reports"
SHOTS = REPORTS / "screenshots"
CROPS = ROOT / "tmp" / "report-images"
CROPS.mkdir(parents=True, exist_ok=True)
ASTAR = json.loads((ROOT / "task1-astar/results/benchmarks.json").read_text(encoding="utf-8"))
DIAG = json.loads((ROOT / "task2-diagnosis/results/evaluation.json").read_text(encoding="utf-8"))
NAMES = {"urti": "上呼吸道感染", "bron": "支气管炎", "pneu": "肺炎", "flu": "流感", "sinu": "过敏性鼻窦炎"}


def make_document(title):
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Inches(8.5), Inches(11)
    sec.top_margin = sec.bottom_margin = sec.left_margin = sec.right_margin = Inches(1)
    sec.header_distance = sec.footer_distance = Inches(.45)
    for name in ["Normal", "Title", "Subtitle", "Heading 1", "Heading 2", "Caption", "Header", "Footer"]:
        style = doc.styles[name]
        style.font.name = "Times New Roman"
        style.element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")
        style.font.color.rgb = RGBColor.from_string("000000")
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.line_spacing = 1.1
    doc.styles["Normal"].font.size = Pt(12)
    doc.styles["Title"].font.size = Pt(18)
    doc.styles["Title"].paragraph_format.space_after = Pt(12)
    doc.styles["Heading 1"].font.size = Pt(15)
    doc.styles["Heading 1"].paragraph_format.space_before = Pt(12)
    doc.styles["Heading 1"].paragraph_format.keep_with_next = True
    doc.styles["Heading 2"].font.size = Pt(12)
    doc.styles["Heading 2"].paragraph_format.space_before = Pt(8)
    doc.styles["Caption"].font.size = Pt(10)
    for border in doc.styles["Title"].element.xpath("./w:pPr/w:pBdr/w:bottom"):
        border.set(qn("w:val"), "nil")
    p = sec.header.paragraphs[0]
    p.text = "人工智能导论课程实验报告"
    p.runs[0].font.size = Pt(9)
    p.runs[0].font.color.rgb = RGBColor.from_string("666666")
    p = sec.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    p._p.append(fld)
    doc.core_properties.title = title
    doc.core_properties.author = ""
    doc.core_properties.subject = "人工智能导论课程实验"
    return doc


def p(doc, text, style=None):
    return doc.add_paragraph(text, style)


def heading(doc, text):
    doc.add_heading(text, 1)


def new_page(doc, title):
    doc.add_page_break()
    heading(doc, title)


def metadata(doc, title):
    doc.add_paragraph(title, "Title")
    for text in ["姓名：________________    学号：________________", "班级：________________    实验日期：________________"]:
        p(doc, text)
    repository = ROOT / "repository.json"
    if repository.exists():
        p(doc, "GitHub 仓库链接：")
        url = json.loads(repository.read_text(encoding="utf-8"))["url"]
        hyperlink(doc, url, url)
    else:
        p(doc, "GitHub 仓库链接（上传后填写）：")
        p(doc, "________________________________________________________")


def table(doc, headers, rows, widths=None, size=10):
    t = doc.add_table(rows=1, cols=len(headers))
    t.autofit = False
    widths = widths or [6.5 / len(headers)] * len(headers)
    for i, width in enumerate(widths):
        t.columns[i].width = Inches(width)
    for i, val in enumerate(headers):
        t.rows[0].cells[i].text = str(val)
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = str(val)
    for ri, row in enumerate(t.rows):
        for i, cell in enumerate(row.cells):
            cell.width = Inches(widths[i])
            tcpr = cell._tc.get_or_add_tcPr()
            borders = OxmlElement("w:tcBorders")
            for side in ["top", "left", "bottom", "right"]:
                item = OxmlElement("w:" + side)
                for key, val in [("val", "single"), ("sz", "4"), ("color", "D9D9D9")]:
                    item.set(qn("w:" + key), val)
                borders.append(item)
            tcpr.append(borders)
            if ri == 0:
                shade = OxmlElement("w:shd")
                shade.set(qn("w:fill"), "EEEEEE")
                tcpr.append(shade)
            for para in cell.paragraphs:
                para.paragraph_format.space_after = Pt(4)
                para.paragraph_format.space_before = Pt(3)
                para.paragraph_format.line_spacing = 1.0
                if i and ri and str(rows[ri - 1][i]).replace(".", "").replace("%", "").isdigit():
                    para.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                for run in para.runs:
                    run.font.size = Pt(size)
                    run.font.bold = ri == 0
    repeat = OxmlElement("w:tblHeader")
    t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in t.rows:
        cant = OxmlElement("w:cantSplit")
        row._tr.get_or_add_trPr().append(cant)
    return t


def code(doc, text):
    if text.startswith("g[start]") or text.startswith("def build_tree"):
        text = "# 核心流程伪代码，可执行实现见项目源码\n" + text
    para = doc.add_paragraph()
    para.paragraph_format.space_after = Pt(8)
    para.paragraph_format.line_spacing = 1.0
    para.paragraph_format.keep_together = True
    run = para.add_run(text)
    run.font.name = "Consolas"
    run.font.size = Pt(9)
    shade = OxmlElement("w:shd")
    shade.set(qn("w:fill"), "F5F5F5")
    para._p.get_or_add_pPr().append(shade)


def hyperlink(doc, label, url):
    para = doc.add_paragraph()
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), para.part.relate_to(url, RT.HYPERLINK, is_external=True))
    run = OxmlElement("w:r")
    pr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1A4C8A")
    pr.append(color)
    size = OxmlElement("w:sz")
    size.set(qn("w:val"), "20")
    pr.append(size)
    run.append(pr)
    text = OxmlElement("w:t")
    text.text = label
    run.append(text)
    link.append(run)
    para._p.append(link)


def crop(name, box, out):
    image = Image.open(SHOTS / name)
    image.crop(box).save(CROPS / out, quality=95)
    return CROPS / out


def image(doc, path, caption, width=6.5):
    para = doc.add_paragraph()
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next = True
    para.add_run().add_picture(str(path), width=Inches(width))
    p(doc, caption, "Caption")


def percent(value):
    return f"{value * 100:.1f}%"


def finalize(doc):
    # 直接设置 run 的字体，避免不同渲染器应用默认的 TitleChar / HeadingChar。
    paragraphs = list(doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                paragraphs.extend(cell.paragraphs)
    for sec in doc.sections:
        paragraphs.extend(sec.header.paragraphs)
        paragraphs.extend(sec.footer.paragraphs)
    for para in paragraphs:
        for run in para.runs:
            if not run.font.name:
                run.font.name = "Times New Roman"
            if not run.font.size:
                run.font.size = para.style.font.size or Pt(12)
            if not run.font.color.rgb:
                run.font.color.rgb = RGBColor.from_string("000000")
            if para.style.name.startswith("Heading"):
                run.bold = True
            run._element.get_or_add_rPr().get_or_add_rFonts().set(qn("w:eastAsia"), "宋体")


def task1():
    doc = make_document("A* 图搜索与路径规划实验报告")
    metadata(doc, "A* 图搜索与路径规划实验报告")
    heading(doc, "一、实验目标与完成情况")
    p(doc, "本实验从零实现 A* 图搜索，并将其用于二维栅格地图路径规划。系统提供可编辑地图、逐步搜索回放、Open / Closed 表、路径回溯以及 UCS 对照，能够观察启发函数对搜索过程的影响。")
    p(doc, "在固定走廊迷宫中，A* 与 UCS 的最短路径代价均为 50，扩展节点数分别为 224 和 404。100 张随机加权地图在四方向、八方向两种规则下，均与独立 Dijkstra 对照实现一致。")
    heading(doc, "二、问题建模")
    p(doc, "将每个可通行格作为一个状态，移动到相邻格作为动作，起点为 S，目标为 G。默认地图为 28×18，坐标从左上角 (0,0) 开始；S=(2,2)，G=(25,15)。普通格代价为 1，泥地为 5，障碍不可通过。")
    table(doc, ["项目", "具体约定"], [
        ["四方向移动", "上、下、左、右；边代价为进入目标格的地形代价"],
        ["八方向移动", "允许对角；对角边代价乘 √2，禁止穿过障碍拐角"],
        ["解与优化目标", "从 S 到 G 的合法路径，使边代价总和最小"],
        ["终止条件", "G 从优先队列取出时成功；Open 耗尽时报告不可达"],
    ], [1.25, 5.25], 10)
    p(doc, "实现采用纯 HTML / CSS / JavaScript，离线双击即可运行。搜索核心位于 task1-astar/search.js，界面与自动化检查共用同一份核心代码。")

    new_page(doc, "三、A* 核心机制")
    p(doc, "评价函数 f(n)=g(n)+h(n)。g(n) 是起点到当前状态的已知最小累计代价；h(n) 是到目标的剩余代价下界。Open 表由最小堆维护，优先扩展 f 最小的节点，f 相同时依次按 h 和插入顺序打破平局。")
    p(doc, "设 dx、dy 为到目标的坐标距离，cmin 为所有可通行格的最小地形代价。四方向使用 h=cmin×(dx+dy)；八方向使用 h=cmin×[max(dx,dy)+(√2−1)×min(dx,dy)]。障碍和更贵地形不会使实际剩余代价更低，因此这些启发值不会高估。")
    code(doc, "g[start] = 0\nOpen.push(start, priority=h(start))\nwhile Open is not empty:\n    n = Open.pop_min()\n    if n is stale or already closed: continue\n    remove n from frontier; add n to Closed\n    if n == goal: return reconstruct(parent)\n    for (m, edge_cost) in neighbors(n):\n        candidate = g[n] + edge_cost\n        if candidate < g[m]:\n            g[m] = candidate; parent[m] = n\n            remove m from Closed if present\n            Open.push(m, priority=g[m]+h(m))\nreturn NO_PATH")
    doc.add_heading("松弛、过期堆项与节点重开", 2)
    p(doc, "发现更短路径时更新 g 与 parent，并插入新的堆项；旧项保留到弹出时过滤，避免实现昂贵的堆内查找。frontier 用 Map 记录每个状态的有效 Open 项，因此显示的 Open 数和峰值不包含重复旧项。若更短路径到达已关闭节点，允许将其重开。")
    doc.add_heading("路径回溯与性能", 2)
    p(doc, "到达目标后沿 parent 指针逆向回溯并翻转，得到最终路径。对本实验具有一致启发函数的有限栅格图，堆式搜索通常可按 O((V+E)log V) 分析，核心状态占用 O(V+E) 量级；界面还保存搜索轨迹，回放的额外内存不计入这一核心分析。")

    new_page(doc, "四、可视化界面与运行结果")
    main = crop("task1-maze.jpg", (28, 90, 1406, 1055), "astar-main.jpg")
    image(doc, main, "图 1 走廊迷宫的实际运行界面：蓝色为最终路径，右侧显示 Open / Closed 表。")
    p(doc, "左侧选择场景与移动规则，并使用障碍、擦除、泥地、起点和终点工具修改地图。中间显示搜索过程与最终路径；右侧显示排序最前的 7 个 Open 节点、当前 g/h/f 以及最近的 Closed 节点。")
    p(doc, "播放、暂停、上一步、下一步和显示结果均可使用。地图发生变化时旧结果自动失效，避免把上一张地图的最短路误当作当前答案。JSON 导出包含地图、移动规则、路径、代价和统计值，便于复核。")
    p(doc, "图中路径代价为 50、长度为 50 步，A* 扩展 224 个节点，Open 峰值为 39。结果来自实际浏览器操作，完整截图保存在 reports/screenshots。")

    new_page(doc, "五、加权地形与不可达情况")
    a = crop("task1-weighted.jpg", (290, 220, 1107, 1055), "astar-weighted-map.jpg")
    b = crop("task1-unreachable.jpg", (290, 220, 1107, 1055), "astar-blocked-map.jpg")
    t = doc.add_table(rows=1, cols=2)
    for cell, source in zip(t.rows[0].cells, [a, b]):
        cell.width = Inches(3.25)
        cell.paragraphs[0].add_run().add_picture(str(source), width=Inches(3.1))
    p(doc, "图 2 加权地形绕行（左）与障碍隔离导致不可达（右），均为实际运行截图裁切。", "Caption")
    p(doc, "加权场景中，黄色矩形格的进入代价为 5。最短代价路径选择绕行，总代价为 38。这个例子说明路径规划要优化累计代价，不能只按直线距离或表面上的步数判断路线优劣。")
    p(doc, "不可达场景用一整列障碍隔开 S 和 G。A* 扩展起点侧全部 252 个格后，Open 表耗尽，界面明确显示“无可达路径”，没有输出伪造路线。")
    p(doc, "八方向空白场景的最优代价为 28.3848，路径共 23 步，其中对角移动按 √2 计费。专门的拐角检查保证对角线不会从两个相邻障碍之间穿过。")

    new_page(doc, "六、实验对照与正确性验证")
    rows = []
    cn = {"empty": "空白", "maze": "迷宫", "weighted": "加权", "random": "随机", "blocked": "不可达"}
    for r in ASTAR["summary"]:
        rows.append([cn[r["scenario"]], "八方向" if r["diagonal"] else "四方向", f'{r["cost"]:.2f}' if r["found"] else "无解", r["aExpanded"], r["uExpanded"]])
    table(doc, ["场景", "移动", "最优代价", "A* 扩展", "UCS 扩展"], rows, [1.0, 1.05, 1.4, 1.5, 1.55], 10)
    p(doc, "表 1 固定场景的程序实测结果。随机场景固定种子为 2026；两种算法的最短路代价逐项一致。扩展数包含取出目标节点这一轮，Open 峰值统计不同状态的有效 frontier 数。", "Caption")
    p(doc, "四方向迷宫中扩展数减少约 44.6%，加权场景减少约 76.4%。这种改善来自启发函数减少无关状态扩展；Open 峰值并不保证下降，也不能把一次毫秒级计时当作稳定的速度结论。")
    doc.add_heading("验证方法", 2)
    p(doc, "tests/test_astar.cjs 实现了独立的线性扫描 Dijkstra，不复用 A* 的堆与邻居函数。对 100 张 9×7 随机加权地图分别测试四方向和八方向，核对可达性、最优代价、路径端点、逐步移动合法性及累计代价。")
    p(doc, "总计 216 项检查通过，覆盖起终点重合、空地图、完全隔离、泥地绕行、对角障碍拐角、非法代价输入、搜索轨迹完整性和最小堆顺序。浏览器另验证了单步、完整结果、场景切换和对照计算。")

    new_page(doc, "七、总结、心得与复现说明")
    p(doc, "本实验将 A* 的状态、动作、边代价和启发函数落实到可操作的地图中。Open / Closed 表与 g/h/f 同步显示，使“优先扩展哪个节点”可以逐步解释；最终路线则通过 parent 回溯生成，而不是预先绘制。")
    p(doc, "从实验结果可以体会到，启发函数的价值是给出可靠方向，同时保留对已付代价的考虑。四方向和八方向必须配合不同的距离估计；地形权重和禁止穿角也必须同时体现在邻接规则与代价计算中。")
    p(doc, "验证最短路应与独立算法比较，而不能只看界面上画出了一条看起来合理的路线。随机图对照和极端情况检查，能够发现普通演示地图难以暴露的边界错误。")
    p(doc, "当前系统面向小型静态栅格地图。后续可研究大地图轨迹压缩、多终点规划、动态障碍和更高效的搜索方法；计时比较应固定设备、重复运行并分离动画与核心算法开销。")
    doc.add_heading("运行与复现", 2)
    p(doc, "保持项目文件夹完整，双击 index.html 或“启动实验.cmd”，进入任务 1。无需联网或安装前端依赖。如需 HTTP 方式，运行 node scripts/serve.cjs，再打开程序打印的网址。")
    code(doc, "node tests/test_astar.cjs\n# 结果文件：task1-astar/results/benchmarks.json")
    doc.add_heading("参考资料与 AI 协助说明", 2)
    hyperlink(doc, "课程网站：图搜索原理与扩展", "https://relumeow.top/AIIntroduceCourse/ch3-search/theory.html")
    p(doc, "本项目使用 AI 协助代码搭建、原理解释、测试与报告整理。实验统计由实际程序执行得到；报告中的个人信息和真实 GitHub 仓库链接由提交者补全，心得可按本人实际理解调整。")
    path = REPORTS / "任务1_A星路径规划实验报告.docx"
    finalize(doc)
    doc.save(path)
    print(path)


def task2():
    doc = make_document("基于 ID3 决策树的疾病诊断系统实验报告")
    metadata(doc, "基于 ID3 决策树的疾病诊断系统")
    p(doc, "实验报告", "Subtitle")
    heading(doc, "一、实验目标与实现概况")
    p(doc, "本实验依据知识表达与推理教程，从零实现 ID3 决策树疾病诊断系统。程序将症状、风险因素和人口学特征表示为离散属性，用训练病例学习 IF–THEN 规则，并在独立测试划分上评估。")
    hyperlink(doc, "课程教程：用 Python 从零实现知识表达实验", "https://relumeow.top/AIIntroduceCourse/ch4-kr/tutorial.html")
    p(doc, "核心训练代码使用 Python 标准库，独立实现信息熵、信息增益、递归建树、预剪枝、规则提取和指标计算。浏览器读取训练导出的模型，提供病例选择、证据编辑、树结构高亮、推理回放及测试集重算。")
    table(doc, ["模块", "职责"], [
        ["train.py", "读取与解码、ID3 训练、对照模型、规则与指标导出"],
        ["model.js", "浏览器解码、沿树推理、独立重算测试集结果"],
        ["index.html / app.js", "编辑输入、可视化结构与路径、显示分类解释"],
        ["results/evaluation.json", "保存可复核的实际评估与数据文件哈希"],
    ], [1.7, 4.8], 10)
    p(doc, "默认预剪枝模型实测准确率 85.8%、Macro-F1 0.8575，共 17 个节点、9 个叶子。无预剪枝对照树准确率为 96.5%，规模增至 334 个节点。")

    new_page(doc, "二、数据来源与知识表示")
    p(doc, "实际使用课程提供的 ddxplus.js，而任务说明中的 ddrplus.js 是文件名笔误。该文件是 DDXPlus 的五分类教学子集，原始 DDXPlus 为合成病例数据；本项目没有用工作目录中约 760 MB 的完整 CSV 重新采样。")
    hyperlink(doc, "课程 DDXPlus 教学数据文件", "https://relumeow.top/AIIntroduceCourse/ch4-kr/data/ddxplus.js")
    hyperlink(doc, "DDXPlus 官方项目与数据说明", "https://github.com/mila-iqia/ddxplus")
    table(doc, ["疾病", "训练数", "测试数"], [[n, 800, 200] for n in NAMES.values()] + [["合计", 4000, 1000]], [3.5, 1.5, 1.5], 10)
    p(doc, "每条原始记录为 [年龄, 性别编码, 疾病索引, 证据位掩码]。第 j 个二元证据用 (mask >> j) & 1 解码。示例 train-0=[33,1,0,20495] 对应 33 岁男性、上呼吸道感染；咳嗽=1，COPD 史=0。")
    table(doc, ["特征组", "具体属性"], [
        ["呼吸道症状", "鼻塞/流涕、咽痛、咳嗽、咳痰、呼吸困难、喘鸣、夜间加重"],
        ["其他症状", "寒战、多汗、肌肉酸痛、食欲下降、乏力"],
        ["风险因素", "吸烟、COPD 史、二手烟、接触史"],
        ["人口学特征", "年龄段：未成年、18–39、40–64、65+；性别：男、女"],
    ], [1.4, 5.1], 10)
    p(doc, "共 18 个候选属性。0 和 1 是数据编码值；交互中的“未知”通过删除键表示，不可用 0 代替。类别标签独立存放，不传入预测证据字典。")
    p(doc, "保留课程的训练/测试划分。文件缺少原始患者 ID，无法独立逐条复核来源身份；五类均衡比例也不能解释为真实发病率。数据许可、文件哈希及范围限制记录于 DATA_SOURCES.md。")

    new_page(doc, "三、ID3 训练与推理机制")
    p(doc, "信息熵 H(S)=−Σ p(c)log₂p(c)，衡量节点类别分布的不确定性。候选属性 A 的信息增益为 Gain(S,A)=H(S)−Σ(|Sᵥ|/|S|)H(Sᵥ)。ID3 选择符合叶样本约束、且增益最大的属性分裂。")
    code(doc, "def build_tree(rows, features, depth):\n    counts = count_labels(rows)\n    node = majority_class_and_counts(counts)\n    if pure(rows) or depth >= max_depth:\n        return node\n    best = None\n    for feature in features:\n        gain, groups = split_score(rows, feature)\n        if len(groups) > 1 and min_size(groups) >= min_leaf:\n            best = choose_largest_positive_gain(best, gain)\n    if best is None: return node\n    for value, subset in best.groups:\n        node.children[value] = build_tree(\n            subset, features - {best.feature}, depth + 1)\n    return node")
    p(doc, "预剪枝参数固定为最大深度 4、最小叶样本 4、最小正增益 10⁻⁹。节点类别纯净、达到深度限制、没有剩余属性或没有合格增益时停止。每条路径移除已用属性，避免重复判断。")
    p(doc, "预测时逐个读取分裂属性，按取值选择子节点。缺失或未见取值时，停止并返回当前节点多数类别，同时记录 fallback。多数类票数相同时按标签字符串排序，保证 Python 与浏览器结果可复现。")
    p(doc, "所有节点保存训练类别计数、样本量和熵。叶内多数类占比提供规则支持程度，但不是校准后的临床概率。规则表由根到叶的完整路径自动提取，其叶支持样本数之和为 4,000。")

    new_page(doc, "四、交互界面与典型病例")
    main = crop("task2-complete.jpg", (28, 90, 1406, 1080), "diagnosis-main.jpg")
    image(doc, main, "图 1 独立实现的诊断界面：输入症状、可视化树、当前分类和规则解释。")
    p(doc, "典型病例 test-156 的真实标签为上呼吸道感染。模型的判断路径为：COPD 史=否，乏力=否，咽痛=是，寒战=否，最终输出上呼吸道感染。到达叶节点有 729 条训练样本，其中 619 条为上呼吸道感染，多数类占比约 84.9%。")
    p(doc, "界面可以逐步回放路径，查看当前节点的训练分布，并导出本次输入、判断条件和分类结果。年龄与性别作为候选属性保存，但默认浅树不一定选用它们。")
    doc.add_heading("课程 playground 交互对照", 2)
    p(doc, "原站连接不稳定时，将原始 playground、studio 脚本、样式、核心算法和数据按原路径保存，在本机运行离线副本。实际切换了决策树模式、隐藏 COPD 史并运行 1,000 例评估，观察到与本项目一致的多数类回退、85.8% 浅树准确率和 96.5% 对照准确率。")
    hyperlink(doc, "课程 playground 原页面", "https://relumeow.top/AIIntroduceCourse/ch4-kr/playground.html")

    new_page(doc, "五、未知值与误分类分析")
    miss = crop("task2-missing.jpg", (326, 220, 1406, 1060), "diagnosis-missing-main.jpg")
    image(doc, miss, "图 2 隐藏 COPD 史后的实际结果：根节点回退，输出节点多数类而非继续假定为否。", 6.0)
    p(doc, "将 test-156 的 COPD 史从“否”改为“未知”后，根节点缺少可走分支，推理立即停止。五类在根节点均为 800 例，占比均为 20%，程序按既定平局规则输出支气管炎。这里的输出仅是回退规则，不能解释为证据支持某一疾病更多。")
    p(doc, "误分类示例 test-11 的真实类别为支气管炎，但浅树仍沿 COPD 史=否、乏力=否、咽痛=是、寒战=否到达同一叶，预测为上呼吸道感染。该叶仍含 77 条支气管炎训练病例，因此多数类规则无法区分所有症状相近的病例。")
    p(doc, "这一现象说明浅树用较少条件换取了可读性，也丢失了一部分区分信息。完整误分类截图保存在 reports/screenshots/task2-misclassified.jpg。")

    new_page(doc, "六、测试集结果与验证")
    table(doc, ["模型", "准确率", "Macro-F1", "节点", "叶子", "深度"], [
        ["预剪枝 ID3", percent(DIAG["pruned"]["accuracy"]), f'{DIAG["pruned"]["macroF1"]:.4f}', 17, 9, 4],
        ["无预剪枝 ID3", percent(DIAG["baseline"]["accuracy"]), f'{DIAG["baseline"]["macroF1"]:.4f}', 334, 180, 18],
        ["均衡多数类基线", "20.0%", "—", "—", "—", "—"],
    ], [1.7, 1.05, 1.1, .85, .9, .9], 10)
    p(doc, "表 1 两个模型均只用 4,000 例训练；测试集 1,000 例。无预剪枝仍在类别纯净或无正增益时停止，不是强制把每个训练样本分成单独叶子。", "Caption")
    doc.add_heading("浅树混淆矩阵", 2)
    labels = DIAG["pruned"]["labels"]
    short = ["上呼吸道", "支气管炎", "肺炎", "流感", "过敏鼻窦"]
    table(doc, ["真实/预测"] + short, [[short[i]] + row for i, row in enumerate(DIAG["pruned"]["matrix"])], [1.25, 1.05, 1.05, 1.05, 1.05, 1.05], 9)
    p(doc, "表 2 行是真实类别，列为预测类别。每行 200 例，对角线共 858 例。上呼吸道感染中有 34 例被判为肺炎，18 例被判为过敏性鼻窦炎。", "Caption")
    table(doc, ["类别", "Precision", "Recall", "F1"], [[NAMES[r["label"]], f'{r["precision"]:.4f}', f'{r["recall"]:.4f}', f'{r["f1"]:.4f}'] for r in DIAG["pruned"]["perClass"]], [2.6, 1.3, 1.3, 1.3], 10)
    p(doc, "无预剪枝树的准确率在本划分更高，说明固定深度 4 存在较强的模型限制；同时规模约为浅树的 19.6 倍。不能据此断言预剪枝总会提高准确率，或据测试集结果继续挑选最优参数。")
    p(doc, "验证包括 7 项 Python 单元测试，以及两个模型共 2,000 次 Python/JavaScript 预测一致性检查。熵、分裂选择、最小叶样本、未知值回退、位掩码解码和规则覆盖检查均通过。浏览器实际重算也得到相同矩阵。")

    new_page(doc, "七、总结、心得与复现说明")
    p(doc, "本实验完成了数据解码、知识学习、规则表达、可视化推理和测试集评估这一完整流程。决策树把训练样本中的统计差异转换为可检查的分支条件，能够清楚说明当前结论由哪些观测得到。")
    p(doc, "实验中最值得注意的是“未知”和“否”具有不同含义。把未知当作否，会让模型沿未经观测支持的分支继续推理；显式回退虽然简单，却能清楚地暴露信息不足。在根节点五类平票时，应同时展示分布和回退原因，而不是只给一个看似肯定的疾病名。")
    p(doc, "浅树与复杂树的对照也说明，可解释性与分类能力需要通过实验权衡。浅树容易展示，但会把相似病例合并到同一叶。未来可在训练集内部保留验证集选择参数，尝试后剪枝、概率校准或贝叶斯网络，并单独评估缺失症状情境。")
    p(doc, "当前结果只适用于五类均衡合成病例。没有真实患者外部验证，节点频率不能替代真实患病概率，项目定位是知识表达与推理课程实验。")
    doc.add_heading("运行、重新训练与验证", 2)
    p(doc, "双击项目 index.html，选择任务 2 即可使用已训练模型。重新训练需要 Python 3.9+，训练与测试不依赖第三方机器学习库。")
    code(doc, "python task2-diagnosis/train.py\npython -m unittest discover -s tests -p \"test_*.py\" -v\nnode tests/test_diagnosis_js.cjs")
    p(doc, "数据文件 SHA-256：" + DIAG["dataSha256"])
    doc.add_heading("来源与 AI 协助说明", 2)
    p(doc, "数据来源为 DDXPlus（Tchango 等，NeurIPS 2022）课程教学子集，原项目按 CC-BY 发布。详细许可与抽样限制见 DATA_SOURCES.md。")
    p(doc, "项目使用 AI 协助理解教程、编写代码、检查结果与整理报告。算法输出均经实际运行，个人署名、GitHub 仓库链接由提交者补充，心得应结合本人理解修改后提交。")
    path = REPORTS / "任务2_ID3疾病诊断实验报告.docx"
    finalize(doc)
    doc.save(path)
    print(path)


if __name__ == "__main__":
    REPORTS.mkdir(exist_ok=True)
    task1()
    task2()
