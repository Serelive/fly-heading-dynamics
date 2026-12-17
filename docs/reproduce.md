# V5 复现指南

[项目首页](../README.md) · [结果索引](../results/README.md) · [组内报告](report-v5.pdf)

## 使用同一环境

从仓库根目录运行 `uv sync --locked`。`.python-version` 选择 Python 3.13，`uv.lock` 固定 NumPy、SciPy、Matplotlib 等版本。只需 CPU。图中文字若显示为方框，请安装微软雅黑、苹方或 Noto Sans CJK SC。所有新输出写进 `outputs/`，重复运行更新同名文件。

| 要完成的任务 | 命令 |
|---|---|
| 重算平衡环，使用参考表画两组数据图 | `uv run --locked python scripts/reproduce.py quick` |
| 另跑六组旧预实验、七参数双层模型 | `uv run --locked python scripts/reproduce.py models` |
| 从 MAT 重算真实数据、双层和单环回放、时间窗与增益 | `uv run --locked python scripts/reproduce.py data --mat materials/Noorman2024.mat` |
| 全部主实验及连接组提取 | `uv run --locked python scripts/reproduce.py all --mat materials/Noorman2024.mat --connectome materials/connectome` |

## 下载公开输入

黑暗实验使用 [Figshare 数据页](https://doi.org/10.25378/janelia.26169355) 的文件 47507636。原始 MAT 约 173 MB，仅从头回放需要。建立本地 `materials/` 目录，将下载的文件命名为 `Noorman2024.mat`，或把实际路径传给 `--mat`。也可使用以下命令。

```sh
uv run --locked python -c "from pathlib import Path; Path('materials').mkdir(exist_ok=True)"
curl -fL https://figshare.com/ndownloader/files/47507636 -o materials/Noorman2024.mat
```

Windows PowerShell 若将 `curl` 解析为别名，请使用 `curl.exe`。`fly_comparison.py` 核验 MD5 `bd38869687de1198d480c14b6b686890`。原始数据、课程材料和每次运行的临时输出保留在本地。

连接组的计数表、原始与分组矩阵已放在 [results/connectome](../results/connectome/)。若需从上游 notebook 重新提取标签和核对分组矩阵，执行以下命令。

```sh
git clone https://github.com/Dominic-DallOsto/insect-navigation-sinusoidal-optimality.git materials/connectome
git -C materials/connectome checkout fc38e4ac20cd8885f08ac8df91662bed45396f39
uv run --locked python scripts/connectome.py materials/connectome
```

矩阵行表示突触前细胞，列表示突触后细胞，列状态向量需用转置矩阵。152 个细胞含 46 EPG、4 EPGt、20 PEN_a、22 PEN_b、18 PEG 和 42 Δ7。两张热图的坐标统一为 EPG 行、PEN 列。`counts.csv` 只列 EPG 与两类 PEN 之间的双向计数。细胞标签见上游 `fruit_fly_data_analysis.ipynb`。突触效能和符号需另行建模。

## 在自己的脚本中使用模型

在 `scripts/` 下新建脚本，使用 `uv run --locked python scripts/文件名.py`。时间单位为秒，角度单位为度，转速单位为 °/s。`run_trial` 用静止期补足时间，在第 10 秒结束 ±90° 转动。`run_phases` 接收 `(持续时间, 角速度)` 列表，总时长取 0.02 秒的整数倍。

```python
from connection_tuning import rebalance
from fly_heading_dynamics import Network, initial_bump, run_trial
from fly_heading_dynamics.simulation import SAMPLE_DT

for model in [Network(1.0), rebalance()]:
    state = initial_bump(model, tight=True)
    target, decoded, rates = run_trial(model, state, 10, tight=True)
    print(target[-1], decoded[round(10 / SAMPLE_DT)], decoded[-1])
```

原模型和调参模型的末值约为 0.54° 与 90.19°。用 `rebalance()` 得到满足两类切换边界条件的候选参数。报告中的四舍五入值会引入额外漂移。

## 单独复核分析

```sh
uv run --locked python scripts/connection_tuning.py
uv run --locked python scripts/equilibrium.py
uv run --locked python scripts/fly_comparison.py materials/Noorman2024.mat
uv run --locked python scripts/noorman_replay.py materials/Noorman2024.mat 40
uv run --locked python scripts/periodic.py outputs
uv run --locked python scripts/heading.py materials/Noorman2024.mat
```

- `noorman_replay.py` 最后一项设为 `20` 可做较粗步长对照，主图用 `40`。单环 Python 复现直接求解宽度根，取轨迹瞬时速度极值。恒速单环采样 1 ms，双层 20 ms，精确排名需先统一采样。
- 周期分析分左右转向，保留 BumpR > 0.125、5 < |ω| < 300°/s 的样本并去除试次首尾。64 个朝向箱的速度残差拟合正弦。`fly_published_protocol` 另保留原流程作为参照。双层回放按文件中的采样率和 5 ms 最大步长向上取整，实际每帧 21 子步。单环主结果每帧 40 子步。
- 路径积分沿用 V5 的精确 10 Hz、每帧 20 子步。将峰相位取负，按试次展开，两个端点均筛查 BumpR，跳过前 3 秒。角差折回 ±180°，先在个体内平均绝对值，再取动物中位数。`heading` 用行为朝向，`speed` 用梯形积分的行为转速。阈值 0.2 为敏感性检查。重叠窗口共享记录，独立样本单位为动物。
- `gain_cv.csv` 以 4 段拟合、1 段检验，轮换 5 次，按有效窗口数加权。`gain` 是展开转角无截距回归的有效增益。`baseline`、`gain_only`、`period9`、`both9`、`period8_16`、`both8_16` 是各模型的留出绝对残差（°）。周期特征使用实测峰相位，只适合事后分析。

## 验证与来源

```sh
uv run --locked ruff check
uv run --locked ruff format --check
uv run --locked pytest -q
```

GitHub Actions 在推送到 main 和提交 PR 时运行这些检查。测试包括六个预实验的 CSV 回归、平衡线段和增益分析的基准一致性。完整 MAT 回放需单独运行。

- Turner-Evans 等，2017。[论文图 10](https://elifesciences.org/articles/23496#fig10) · [原代码](https://github.com/hrouault/ang_veloc_integr/tree/d20978df4580dd215a7390957ccbcbd1ff5b6a60) · [原模型许可](../LICENSE_original_model.md)。`turner_evans_core.py` 提取自作者 `veloc_integr.py`。
- Noorman 等，2024。[论文](https://www.nature.com/articles/s41593-024-01766-5) · [MATLAB v1.0](https://doi.org/10.5281/zenodo.12789923) · [许可](../LICENSE_noorman.txt) · [公开实验数据](https://doi.org/10.25378/janelia.26169355)。
- Hulse 等，2021。[中央复合体连接组](https://elifesciences.org/articles/66039)。Vilimelis Aceituno 等，2024。[论文](https://elifesciences.org/articles/91533) · [矩阵来源](https://github.com/Dominic-DallOsto/insect-navigation-sinusoidal-optimality/tree/fc38e4ac20cd8885f08ac8df91662bed45396f39) · [许可](../LICENSE_connectome.txt)。

本组使用 AI 助手协作整理代码和图表。模型优化、交叉验证和跨模型对照为本组课程研究。
