# 实验结果索引

[项目首页](../README.md) · [复现命令和字段说明](../docs/reproduce.md) · [文献导读](../docs/reading.md) · [V6 报告](../docs/report-v6.pdf)

## V6 共同框架

| 内容 | 图与数据 | 源程序 |
|---|---|---|
| 90° 转弯与恒速响应 | [示例](equilibrium/intro.png) · [调参前后](connection_tuning/comparison.png) · [转角](connection_tuning/turn90.csv) · [峰速](connection_tuning/motion.csv) | [连接调节](../scripts/connection_tuning.py) |
| 零输入与参数敏感性 | [20 个起点](connection_tuning/rest.csv) · [微调局部兴奋](connection_tuning/sensitivity.csv) | [候选参数](search/optimal.txt) |
| 平衡流形 | [投影与位移](equilibrium/manifold.png) · [18 段检验](equilibrium/segments.csv) · [顶点状态](equilibrium/vertices.csv) | [平衡环](../scripts/equilibrium.py) |
| 双层真实转速回放 | [三组图](fly_comparison/comparison.png) · [分动物与转向](fly_comparison/fits.csv) · [早期复核](fly_comparison/check.csv) | [回放](../scripts/fly_comparison.py) |
| 2024 单环复现 | [不同单元数](noorman_replay/comparison.png) · [恒速](noorman_replay/constant.csv) · [40 子步](noorman_replay/fits_40.csv) · [20 子步](noorman_replay/fits_20.csv) | [单环](../scripts/noorman_replay.py) |
| 四组同频比较 | [报告图](periodic/comparison.png) · [PDF](periodic/comparison.pdf) · [六频扩展](periodic/extended.png) · [PDF](periodic/extended.pdf) | [绘图](../scripts/periodic.py) |
| 黑暗中的角度误差 | [时间窗与留出检验](heading/errors.png) · [逐只误差](heading/windows.csv) · [增益与周期项](heading/gain_cv.csv) | [角度分析](../scripts/heading.py) |
| 连接组材料 | [热图](connectome/counts.png) · [双向突触数](connectome/counts.csv) · [单细胞矩阵](connectome/connectivity_matrix_drosophila_janelia.npy) · [分组矩阵](connectome/connectivity_matrix_drosophila_janelia_grouped.npy) | [提取与核对](../scripts/connectome.py) |

`vertices.csv` 的 19 行含首尾重复点，前 54 列是 EPG，后 18 列是 PEN。`segments.csv` 中 `neutral_abs` 是最接近零的特征值的模，`largest_transverse_real` 是其余特征值的最大实部。使用锁定环境重新计算后，浮点残差的末位与报告略有不同。

[参数搜索记录](search/) 中的 `seed`、`best`、`refined`、`balanced`、`optimal` 记录不同阶段的参数。`search.log` 每行首列为搜索分数，余下为参数。七参数顺序为主偏移、主集中度、次权重、次偏移、次集中度、局部兴奋、全局抑制。`fourier.txt` 是另一次加入 14 个系数的探索。正式复现从 `optimal.txt` 对应的 `CANDIDATE` 开始求解边界条件。连接组部分目前完成了计数提取，四个方向的后续计划见报告第 8～12 页。

## 早期预实验

| 实验 | 图 | CSV | 脚本 |
|---|---|---|---|
| 2017 基线 | [图](pilot.png) | [数据](pilot_results.csv) | [pilot](../scripts/pilot.py) |
| 速度扫描 | [图](speed_sweep.png) | [数据](speed_sweep_results.csv) | [speed_sweep](../scripts/speed_sweep.py) |
| 单角度方程与完整网络 | [图](theory_pilot.png) | [数据](theory_pilot_results.csv) | [theory_pilot](../scripts/theory_pilot.py) |
| PEN 反馈偏移 | [图](feedback_pilot.png) | [数据](feedback_pilot_results.csv) | [feedback_pilot](../scripts/feedback_pilot.py) |
| 转速顺序和初始角 | [图](followup_pilot.png) | [数据](followup_pilot_results.csv) | [followup_pilot](../scripts/followup_pilot.py) |
| 同一条带噪转速 | [图](noise_pilot.png) | [数据](noise_pilot_results.csv) | [noise_pilot](../scripts/noise_pilot.py) |

噪声实验固定种子 20261213，每种条件 32 次。为降低不同平台的积分差异，带噪轨迹使用更严格的求解精度。[早期参考图表](noise_legacy/)保留原精度结果。起点实验的 `after_stop_12s_deg` 表示停步后经过 12 秒，常规 90° 试次的 `t12_deg` 是试次开始后第 12 秒。
