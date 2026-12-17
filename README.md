# 从细胞回路到连续吸引子：果蝇如何记住并更新朝向？

BIO4502e 计算神经科学 · 2026 年 12 月 22 日课堂汇报 · V6 组内研究进度

[阅读 14 页报告](docs/report-v6.pdf) · [编辑 Word 版](docs/report-v6.docx) · [共读与分方向文献](docs/reading.md) · [全部结果与原始表格](results/README.md) · [复现指南](docs/reproduce.md)

**果蝇在黑暗中慢慢转过 90°，停下来时脑内的指南针指向哪里？** 我们从 Turner-Evans 等（2017）的 EPG–PEN 回路出发，尝试在保留两类细胞和偏移反馈的条件下，实现 Noorman 等（2024）描述的连续记忆机制。再把果蝇真实的转速输入模型，分别检验记忆、积分均匀性和累计转角的准确性。

![以 10°/s 慢转 90° 时的累计读数，以及恒定 30°/s 时的峰速](results/equilibrium/intro.png)

## 共同框架已完成哪些实验？

### 慢转能跟上，匀速仍有波动

两套双层模型都有 54 个 EPG 和左右各 9 个 PEN。调参模型用七个连接参数改变反馈形状、局部兴奋和全局抑制。每次从同一起点转 90°，第 10 秒停步，第 12 秒读数。

| 转速 | 原模型 | 调参模型 | 理想转角 |
|---:|---:|---:|---:|
| 10°/s | 0.54° | 90.19° | 90° |
| 15°/s | 0.81° | 90.19° | 90° |
| 20°/s | 78.89° | 90.17° | 90° |
| 30°/s | 80.48° | 90.14° | 90° |
| 45°/s | 80.77° | 89.99° | 90° |
| 60°/s | 80.86° | 89.68° | 90° |

在 ±0.1°/s 下，调参模型均跨过一个 40° 周期。恒定 30°/s 时平均增益约 0.999，瞬时峰速仍在 27.82～31.89°/s 之间波动。[停步读数](results/connection_tuning/turn90.csv) · [恒速结果](results/connection_tuning/motion.csv) · [参数敏感性](results/connection_tuning/sensitivity.csv)

### 平衡状态能否连成一圈？

![左图为平衡环在群体向量平面上的投影，右图为人工平移后撤去输入时的峰位变化](results/equilibrium/manifold.png)

数值检验得到 18 条首尾相接的平衡线段，相邻端点的解码角相差 20°。每段取 101 点，最大稳态残差约 1.4 × 10⁻¹⁴。每段内部有一个中性方向，另 71 个方向的特征值实部均小于 −5.63 s⁻¹。顶点附近的局部吸引性与精确参数解的存在性仍待证明。人工平移的状态可能偏离平衡环，初期曾观察到最高约 1.66° 的调整。[逐段检验](results/equilibrium/segments.csv) · [静止实验](results/connection_tuning/rest.csv)

### 四组数据的周期性误差

![真实果蝇、2017 原模型、调参模型及 2024 六单元模型的周期振幅与拟合解释度](results/periodic/extended.png)

使用 10 只果蝇的行为转速，分左右转向分析，每组 20 个点。每圈 9 次对应双层模型的 40° 连接周期。六单元单环另看每圈 6 次和 12 次。R² 表示该周期对角度箱之间速度残差差异的解释度。[四频原图](results/periodic/comparison.png) · [扩展图 PDF](results/periodic/extended.pdf)

| 每圈 9 次，中位数 | 果蝇实测 | 2017 原模型 | 调参模型 | 2024 单环复现（N=6，JE=4） |
|---|---:|---:|---:|---:|
| 振幅（°/s） | 0.411 | 4.492 | 1.172 | 0.380 |
| R² | 0.0059 | 0.6477 | 0.1751 | 0.0195 |

### 周期项弱，长期角误差仍然很大

![同一行为轨迹的多时间窗误差，以及每只果蝇的增益和周期项留出检验](results/heading/errors.png)

用行为朝向作参照，剔除朝向字段与转速明显不一致的 377、378 号，保留 8 只、40 段。10 秒窗的平均绝对角误差中位数为果蝇 **56.06°**、原模型 **15.61°**、调参模型 **7.84°**。钙信号滤波和角速度输入的差别也会影响比较。

每只果蝇用四段拟合、留一段检验。10 秒窗中，固定增益模型残差为 **38.48°**，单独引入 40° 周期项为 **56.00°**。增益项比所测周期项更有解释力，个体误差降幅中位数为 28.5%。剩余误差的来源仍待研究。[每只果蝇的结果](results/heading/gain_cv.csv) · [两种参照和阈值](results/heading/windows.csv)

## 全组共读

先看 Seelig 与 Jayaraman（2015）图 4 的黑暗行为记录，再看 Turner-Evans 等（2017）图 10–11 的 EPG–PEN 回路，最后读 Noorman 等（2024）图 1–3 的连续记忆机制。[共读论文及原文入口](docs/reading.md#reading-0)

## 四人并行分工

发起人负责共同框架与预实验，并建议认领方向三。每人从同一基线独立开展一项研究，具体人选由组内确认。以下为后续任务，已有证据见上文和结果索引。

| 方向 | 从哪里开始 | 交付的关键对照 | 优先阅读 |
|---|---|---|---|
| 一 · 真实连接组 | [突触数与矩阵](results/connectome/) · [提取脚本](scripts/connectome.py) · 报告第 9 页 | 数量与排列、真实与对称化连接任选一组。同步比较总波动、周期项和终点误差。增加细胞类型可选做。 | [Hulse 2026 · 图 2、4–6](docs/reading.md#reading-1) |
| 二 · 噪声与扩散 | [共同输入预实验](scripts/noise_pilot.py) · [误差曲线](results/heading/) · 第 10 页 | 固定平均增益，比较静止、转动和反转时的平均偏差与试次分散。 | [Yad 与 Nabila · §2.6、S7](docs/reading.md#reading-2) |
| 三 · 连续环形吸引子的数学性质与朝向编码准确性 | [平衡线段](scripts/equilibrium.py) · [候选网络](scripts/connection_tuning.py) · 第 11 页 | 推导连续平衡条件、检验内部稳定性、测初始角到稳定角的映射。顶点和精确参数证明为拓展。 | [Biswas · 图 1、4 与稳定性推导](docs/reading.md#reading-3) |
| 四 · 增益与校准 | [增益与留出检验](scripts/heading.py) · 第 12 页 | 扫描输入系数，比较平均增益和线性度，再检验个体校准能否降低留出误差。 | [Vafidis · 图 2C、4](docs/reading.md#reading-4) |

## 第一次运行

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Git 后，在终端运行以下命令。已克隆的同学可在仓库根目录从 `uv sync` 开始。

```sh
git clone https://github.com/Serelive/fly-heading-dynamics.git
cd fly-heading-dynamics
uv sync --locked
uv run --locked python scripts/reproduce.py quick
```

`quick` 重新计算平衡环和慢转示例，使用仓库内的表格重画四组比较和路径误差。打开 `outputs/equilibrium/`、`outputs/periodic/` 和 `outputs/heading/` 查看。所有公开参考图表在 [results](results/README.md)。

各方向建议从更新后的 `main` 新建各自分支。在 `scripts/` 加入独立脚本，提交主图、CSV、运行命令和结果解释。记录起点、单位、采样步长及随机种子，开 Pull Request 供同学复跑。[完整运行命令、数据和文献](docs/reproduce.md)
