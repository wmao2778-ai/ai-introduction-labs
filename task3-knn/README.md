# KNN 数字识别实验

双击 `index.html` 即可离线打开界面。数据与实验结果都随项目提供，无需联网。

正式实验：1797 个公开真实手写数字（0–9），训练 1077、验证 360、测试 360。
课堂对照：40 个合成 0/1 字形，保留课程的 30/10 划分。
核心分类器用 NumPy 和原生 JavaScript 分别实现，不调用 sklearn 分类器，不使用神经网络。

重新运行实验：`python task3-knn/experiment.py`（需要 NumPy）。
检查：`python -m unittest discover -s tests -p test_knn.py -v`、`node tests/test_knn_js.cjs`。
重新导出公开数据才需要 sklearn：`python task3-knn/prepare_data.py`。

40 组预先规定的验证配置：5 个 K 值 × 2 种距离 × 2 种缩放 × 2 种投票。
选择标准依次为验证 Macro-F1、准确率、较小 K、固定配置顺序。
确定配置后用训练+验证数据重新拟合参考集，最后评估测试集。

KNN 是惰性学习，所谓“训练”是保存参考样本与拟合预处理器，不存在神经网络式的 epoch 损失下降曲线。
实验日志因此报告各配置的验证指标、最终测试混淆矩阵、Macro-F1 与错误案例。

正式结果：测试准确率 98.06%，Macro-F1 0.9807；选定 K=3、欧氏距离、普通投票、不逐像素标准化。
课程网页使用二维墨迹特征；本项目课程对照直接使用 35 个像素，因此不是对网页的逐项复算。
已操作课程数字字形和同心环场景，记录保存在 `results/course-playground.json`。
正式 Word 报告在项目 `reports/任务3_KNN手写数字识别实验报告.docx`。
