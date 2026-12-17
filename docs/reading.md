# 全组共读与分方向文献导读

先读三篇共读论文。每个方向的第一篇为优先阅读，其余按需要查阅。编号沿用 [V6 报告](report-v6.pdf) 的第 13～14 页。[4] 是 [Noorman 等公开的黑暗行走数据](https://doi.org/10.25378/janelia.26169355)。[7]–[9] 为预印本。

<a id="reading-0"></a>
## 全组共读

| 论文原文 | 建议先看 | 读完要回答的问题 |
|---|---|---|
| 5 · [Seelig 与 Jayaraman · 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4704792/) | 图 4 | 比较有地标和黑暗条件，说明为什么要对齐初始朝向、跟踪相对转角。 |
| 1 · [Turner-Evans 等 · 2017](https://elifesciences.org/articles/23496#fig10) | 图 10–11 | 追踪左右 PEN 如何推动 EPG 峰，再看模型预测如何与实验对照。 |
| 2 · [Noorman 等 · 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11537979/) | 图 1–3 | 区分静止漂移、启动阈值和速度线性度，解释连续记忆为何仍可能伴随积分误差。 |

<a id="reading-1"></a>
## 方向一 · 真实连接组

| 论文原文 | 建议先看 | 读完要回答的问题 |
|---|---|---|
| 7 · [Hulse 等 · 2026 · bioRxiv v1](https://www.biorxiv.org/content/10.64898/2026.05.18.725766v1.full.pdf) | 图 2、4–6 | 按偏好角分组后比较连接轮廓。检验保持组输出的异质性与随机扰动有何差别。 |
| 8 · [Biswas 等 · 2026 修订 · bioRxiv v2](https://www.biorxiv.org/content/10.1101/2024.11.01.621596v2.full.pdf) | 图 4–5 | 比较固定参数与重新缩放通路权重两种条件，检验结构变化能否补偿。 |
| 9 · [Yad 与 Nabila · 2026 · arXiv v2](https://arxiv.org/pdf/2610.29205v2) | §2.1–2.5 | 记录重建版本与过滤阈值，区分同一个体的技术差异和个体间差异。 |
| 3 · [Hulse 等 · 2021](https://elifesciences.org/articles/66039) | EPG、PEN 与 Δ7 | 核对细胞类型、投射方向和解剖分组。 |
| 6 · [Vilimelis Aceituno 等 · 2024](https://elifesciences.org/articles/91533) | 果蝇连接分析及配套代码 | 核对 152 个细胞的排列与分组矩阵。 |

<a id="reading-2"></a>
## 方向二 · 噪声与扩散

| 论文原文 | 建议先看 | 读完要回答的问题 |
|---|---|---|
| 9 · [Yad 与 Nabila · 2026 · arXiv v2](https://arxiv.org/pdf/2610.29205v2) | §2.6、补充 S7 | 先在模拟数据上检验短时均方位移法，再区分扩散和测量噪声。 |
| 2 · [Noorman 等 · 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11537979/) | 零输入漂移与噪声分析 | 用无噪声轨迹估计确定性漂移，另看重复试次的离散程度。 |
| 5 · [Seelig 与 Jayaraman · 2015](https://pmc.ncbi.nlm.nih.gov/articles/PMC4704792/) | 图 4 | 用黑暗记录区分运动中的累积偏差和低转速片段的漂移。 |

<a id="reading-3"></a>
## 方向三 · 连续环形吸引子与朝向编码

| 论文原文 | 建议先看 | 读完要回答的问题 |
|---|---|---|
| 8 · [Biswas 等 · 2026 修订 · bioRxiv v2](https://www.biorxiv.org/content/10.1101/2024.11.01.621596v2.full.pdf) | 图 1、4 和稳定性推导 | 参考有效矩阵的退化条件，在有偏置的 EPG–PEN 模型中重新检查方程相容性。 |
| 2 · [Noorman 等 · 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11537979/) | 图 2–3 | 对照激活集合切换与分段平衡，解释零特征值和横向稳定性。 |
| 7 · [Hulse 等 · 2026 · bioRxiv v1](https://www.biorxiv.org/content/10.64898/2026.05.18.725766v1.full.pdf) | 图 4–5 | 讨论不同微观连接如何维持等价动力学，区分神经元数量与计算单元数量。 |

<a id="reading-4"></a>
## 方向四 · 增益与校准

| 论文原文 | 建议先看 | 读完要回答的问题 |
|---|---|---|
| 10 · [Vafidis 等 · 2022](https://elifesciences.org/articles/69841) | 图 2C、4 | 对照输入与峰速的斜率，区分直接改变输入系数和通过学习适应新增益。 |
| 1 · [Turner-Evans 等 · 2017](https://elifesciences.org/articles/23496#fig10) | 图 10–11 | 联系左右 PEN 驱动、峰速与行为转速。 |
| 7 · [Hulse 等 · 2026 · bioRxiv v1](https://www.biorxiv.org/content/10.64898/2026.05.18.725766v1.full.pdf) | 图 2 | 比较细胞速度调谐与整个网络积分增益。 |
| 8 · [Biswas 等 · 2026 修订 · bioRxiv v2](https://www.biorxiv.org/content/10.1101/2024.11.01.621596v2.full.pdf) | 讨论 | 区分维持连续记忆所需的权重和运动输入的增益校准。 |

## 论文题名与原文

- 1 · Turner-Evans 等 · 2017 · [Angular velocity integration in a fly heading circuit](https://elifesciences.org/articles/23496#fig10)
- 2 · Noorman 等 · 2024 · [Maintaining and updating accurate internal representations of continuous variables with a handful of neurons](https://pmc.ncbi.nlm.nih.gov/articles/PMC11537979/)
- 3 · Hulse 等 · 2021 · [A connectome of the Drosophila central complex reveals network motifs suitable for flexible navigation and context-dependent action selection](https://elifesciences.org/articles/66039)
- 5 · Seelig 与 Jayaraman · 2015 · [Neural dynamics for landmark orientation and angular path integration](https://pmc.ncbi.nlm.nih.gov/articles/PMC4704792/)
- 6 · Vilimelis Aceituno 等 · 2024 · [Theoretical principles explain the structure of the insect head direction circuit](https://elifesciences.org/articles/91533)
- 7 · Hulse 等 · 2026 · bioRxiv v1 · [Hidden symmetries in network connectivity support ring attractor dynamics in the fly’s neural compass](https://www.biorxiv.org/content/10.64898/2026.05.18.725766v1.full.pdf)
- 8 · Biswas 等 · 2026 修订 · bioRxiv v2 · [From the fly connectome to exact ring attractor dynamics](https://www.biorxiv.org/content/10.1101/2024.11.01.621596v2.full.pdf)
- 9 · Yad 与 Nabila · 2026 · arXiv v2 · [Reconstruction differences rival individual differences in the fly compass connectome and break trained circuit models](https://arxiv.org/pdf/2610.29205v2)
- 10 · Vafidis 等 · 2022 · [Learning accurate path integration in ring attractor models of the head direction system](https://elifesciences.org/articles/69841)

[实验结果](../results/README.md) · [代码、数据及复现命令](reproduce.md)
