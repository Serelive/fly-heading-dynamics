# BIO4502e · 果蝇朝向回路动力学

**同样转过 90°，果蝇朝向回路模型会记住多少？** 本项目用 Turner-Evans 等人的速率模型模拟黑暗中的转向，比较理想积分器与 E-PG 群体解码的朝向。四位组员共用同一条基线，从五个候选方向中各选一项。这里的预实验是模型模拟，不能直接当作真实果蝇的测量结果。

## 第一次运行

安装 [uv](https://docs.astral.sh/uv/getting-started/installation/) 和 Git 后，在仓库根目录运行以下命令。uv 会按 `.python-version` 选择 Python 3.13，并按 `uv.lock` 创建本地环境。仅需 CPU，无需单独下载课程材料。

```sh
uv sync --locked
uv run python scripts/pilot.py
```

打开 `outputs/pilot.png` 和 `outputs/pilot_results.csv`。第 12 秒时，10°/s 和 60°/s 两组的解码转角应分别约为 **0.54°** 和 **80.86°**。可与[参考数据](results/pilot_results.csv)对照。若图中文字显示为方框，请安装 Noto Sans CJK SC、微软雅黑或苹方等中文字体后重新运行。

![快慢转参考图。上排为 E-PG 活动，下排比较理想积分器和解码转角。](results/pilot.png)

## 选择实验

| 方向 | 运行命令 | 主要对照 |
| --- | --- | --- |
| 共同基线 | `uv run python scripts/pilot.py` | 快转、慢转、反向与静止 |
| 速度扫描 | `uv run python scripts/speed_sweep.py` | 10、15、20、30、45、60°/s 的正反向转动 |
| 候选一 · 理论预测 | `uv run python scripts/theory_pilot.py` | 独立校准的单角度方程与完整回路 |
| 候选二 · 回路连接 | `uv run python scripts/feedback_pilot.py` | 改变 P-EN 反馈偏移，保持总权重 |
| 候选三 · 转速顺序 | `uv run python scripts/followup_pilot.py` | 交换快慢两段的顺序 |
| 候选四 · 起始位置 | `uv run python scripts/followup_pilot.py` | 改变起始活动峰位置，配对零输入对照 |
| 候选五 · 输入噪声 | `uv run python scripts/noise_pilot.py` | 共用 32 条噪声序列，随机种子为 20261213 |

每个脚本在当前目录的 `outputs/` 下生成同名 PNG 和以 `_results.csv` 结尾的数据表。再次运行会覆盖该脚本的本地输出。仓库中的 [results/](results/) 保存原始参考图表，供回归测试和组内对照。

## 共用模型与读数

- [原模型](src/fly_heading_dynamics/turner_evans_core.py)包含 54 个 E-PG 单元和左右各 9 个 P-EN 单元。连接变体可参考 [feedback_pilot.py](scripts/feedback_pilot.py)，在自己的脚本内构造。
- [模拟接口](src/fly_heading_dynamics/simulation.py)以秒、度和度每秒为单位。基准试次先预平衡，再用静止期补齐时间，转过 ±90° 后在第 10 秒停步，第 12 秒再次读数。零转速为全程静止对照。
- `run_trial` 返回理想转角、相对起点的解码转角和 E-PG 活动矩阵。自定义轨迹用 `run_phases`，按顺序传入 `(持续秒数, 角速度)`。总时长应为采样间隔 0.02 秒的整数倍。
- 起始位置实验以共同原点读角，净转角为终点减起点。`after_stop_12s_deg` 指停步 **12 秒后** 的读数。反馈实验使用持续输入，统计第 6–12 秒的平均峰速。

例如，在自己的脚本中比较先慢后快的转向与理想积分器。

```python
from fly_heading_dynamics import Network, initial_bump, run_phases
from fly_heading_dynamics.simulation import SAMPLE_DT, TURN_END

net = Network(1.0)
phases = [(4, 0), (3, 10), (3, 20), (2, 0)]
ideal, decoded, rates = run_phases(net, initial_bump(net), phases)
stop = round(TURN_END / SAMPLE_DT)
print(ideal[stop], decoded[stop], decoded[-1])  # 约 90、53.67、40.90 度
```

## 四人协作

1. 在 GitHub Issue 中确认每人负责的方向和对照。同步 `main` 后为自己的方向新建分支，例如 `git switch -c experiment/turn-order`。
2. 在 `scripts/` 下新建独立脚本，复用共享包。候选三和四共用一份预实验脚本，扩展时请各自取名。用 `fly_heading_dynamics.reporting.output_path` 指定独立的输出文件名。
3. 提交脚本、必要的测试和简短说明。选定的主图和关键 CSV 可放在 `results/<方向>/`。记录实验条件、随机种子、复现命令和结论，便于最后合并报告。
4. 发起 Pull Request，请另一位组员复跑并检查对照。修改公共模型或读数时，说明对其他方向的影响。新增依赖用 `uv add`，开发工具用 `uv add --dev`，同时提交 `pyproject.toml` 和 `uv.lock`。

`materials/`、`outputs/` 和 `.venv/` 仅保留在本地。请勿将课程讲义、论文或组内讨论稿加入提交。

## 检查修改

```sh
uv run ruff check
uv run ruff format --check
uv run pytest -q -m "not slow"
uv run pytest -q
```

前三条适合开发时快速检查。最后一条还会在临时目录运行全部六个脚本，检查 PNG 生成情况并逐行比对参考 CSV。不同平台的数值积分可能有微小差别，角度允许 0.01° 的绝对误差。GitHub Actions 在向 `main` 推送或发起 Pull Request 时运行格式、静态检查和完整测试。

## 模型出处与署名

Turner-Evans et al. (2017), *Angular velocity integration in a fly heading circuit*, eLife. [论文图 10](https://elifesciences.org/articles/23496#fig10) · [作者代码固定版本](https://github.com/hrouault/ang_veloc_integr/tree/d20978df4580dd215a7390957ccbcbd1ff5b6a60)

`turner_evans_core.py` 从作者的 `veloc_integr.py` 中提取回路定义和动力学，保留原版权声明。原模型的许可见 [LICENSE_original_model.md](LICENSE_original_model.md)。本组的复现实验脚本和图表由发起人与 AI 助手协作整理。
