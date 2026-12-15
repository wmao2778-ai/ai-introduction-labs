# 数据与实验边界

1. 课程教程：https://relumeow.top/AIIntroduceCourse/ch5-ml/index.html#knn
2. 课程数据：https://relumeow.top/AIIntroduceCourse/ch5-ml/data.json
   其中数字部分为 40 个 5×7 二元合成字形，只有数字 0、1；保留课程的 30/10 train/test 划分。
3. 正式实验使用 scikit-learn 内置 digits 数据（UCI Optical Recognition of Handwritten Digits 的一部分）：
   https://scikit-learn.org/stable/modules/generated/sklearn.datasets.load_digits.html
   原始项目：https://archive.ics.uci.edu/dataset/80/optical+recognition+of+handwritten+digits
   数据作者：E. Alpaydin、C. Kaynak。原始说明随 data/digits-description.txt 保留。
   1797 个 8×8 像素样本，标签 0–9，像素取值 0–16。

prepare_data.py 只负责导出与固定分层划分；正式 KNN、缩放器和指标使用 NumPy 独立实现，没有调用 sklearn 分类器。
固定种子 20261215，训练 1077、验证 360、测试 360。参数只在验证集选择，冻结后将训练与验证合为 1437 条参考样本，最后评估测试集。
这是样本级划分，没有书写者 ID，不能宣称对新书写者的独立验证。
界面允许探索参数，报告中的正式测试结果始终来自预先冻结配置的实验输出，避免依测试集表现挑选参数。
