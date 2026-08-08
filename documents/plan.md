# LNHF-Transformer 实验实施计划

## 背景（Context）

仓库当前只有论文初稿（`LNHF_Transformer.tex`）、参考文献、`schedule.md` 路线图和 `documents/`，**没有任何实验代码**。论文中的 Table 1（主对比）、Table 2（消融）全部是 `--` 占位符，Fig. 1–6 也是占位。本计划按 `schedule.md` 的 8 步路线，从零搭建可复现的实验管线，最终产出真实的 MAE/RMSE/MAPE 数值和论文图表，回填到 `.tex`。

**已确认的关键决策：**
- 代码框架：基于 **Time-Series-Library (THUML/TSLib)** 改造（已内置 PatchTST/iTransformer/Autoformer/DLinear 及训练评估流程）
- 数据：ERA5 与 DKASC **均未下载**，需编写下载脚本 + 对齐预处理
- 算力：**NVIDIA 3090（24GB 显存）**

> ⚠️ **GPU 与论文不一致**：论文 `LNHF_Transformer.tex`(L479) 写的是 *NVIDIA A100 40GB*，实际环境为 *3090 24GB*。显存减小，需注意：(1) batch=32 可能需下调或用梯度累积；(2) 最终回填论文时把实验环境描述改为 3090。

**与论文一致的固定超参：** L=168（1周），P=24（1天），N_p=7，M=7（SSRD/T2M/D2M/TCC/U10/V10/SP），d=128，d_corr=64，H∈{24,48,96}；Adam lr=1e-4 + cosine，batch=32，early stop patience=10；Loss=0.6·MSE+0.4·MAE；3 个随机种子取 mean±std；划分 70/10/20 按时间顺序。

---

## 目录结构（在仓库内新建 `code/`）

```
code/
├── TSLib/                      # 克隆 Time-Series-Library 作为基础
├── data_provider/
│   └── data_loader_pv.py       # 自定义双输入 Dataset（历史序列 + 未来NWP）
├── models/
│   └── LNHF_Transformer.py     # 本文模型（复用 TSLib 的 PatchTST/iTransformer layers）
├── exp/
│   └── exp_lnhf.py             # 适配双输入的训练/评估 Exp 类
├── scripts/
│   ├── download_era5.py        # CDS API 下载 ERA5（7变量，3站点，0.25°）
│   ├── download_dkasc.py       # 下载 DKASC 三站点 5-min 数据
│   ├── preprocess.py           # 重采样1h + 时间戳对齐 + 插值 + 标准化 + 切分
│   ├── run_main.sh            # 主对比实验（7模型 × 3 horizon × 3 seed）
│   └── run_ablation.sh        # 消融实验（4变体 × H=48）
├── plotting/
│   ├── plot_correction.py     # Fig: ERA5校正前后辐照对比
│   ├── plot_prediction.py     # Fig: 预测曲线 vs 真值
│   ├── plot_attention.py      # Fig: 跨注意力热图
│   └── plot_results_bar.py    # Fig: baseline/消融柱状对比
├── results/                    # 指标 csv + checkpoints + 预测输出
└── requirements.txt
```

---

## 实施步骤（对齐 schedule.md 8步）

### 第1步 — 数据下载 + 对齐预处理（产出：可用数据集）
- `download_dkasc.py`：抓取 Alice Springs / Yulara / Tennant Creek 三站点 2018–2022 的 5-min 发电+气象数据（DKASC 提供 CSV 导出/API）。
- `download_era5.py`：用 `cdsapi` 从 Copernicus CDS 下载 7 个 ERA5 变量（SSRD/T2M/D2M/TCC/U10/V10/SP），hourly，0.25°，按各站点经纬度裁剪。**注意：** CDS 需注册 `~/.cdsapirc` 凭证，下载有排队延迟——脚本要支持断点续传/分年下载。
- `preprocess.py`：两数据集统一重采样到 1h；按 UTC 时间戳对齐；线性插值缺失值（<0.3%）；剔除传感器故障标记；用**训练集统计量**做 zero-mean/unit-variance 标准化；按时间 70/10/20 切分。输出每站点一个 `.npz`/`.csv`（含 power、co-located 气象、ERA5 NWP 三组列，并标注列分组）。

### 第2步 — 基础框架 + PatchTST 历史分支（产出：历史分支可运行）
- 克隆 TSLib 到 `code/TSLib/`，固定 commit，写 `requirements.txt`。
- `data_loader_pv.py`：核心自定义点。每个样本返回 `(x_hist, x_nwp, y)`：
  - `x_hist ∈ R^{L×(C+1)}`：历史 power+气象（L=168）
  - `x_nwp ∈ R^{H×M}`：与预测窗口对齐的未来 ERA5 NWP（M=7）——这是 TSLib 标准 loader 没有的，未来 NWP 作为真实输入特征而非 time-mark。
  - `y ∈ R^{H}`：未来 power 真值。
- 先复用 TSLib 的 `layers/PatchTST` 把历史分支单独跑通（先用单分支验证数据管线正确）。

### 第3步 — iTransformer 未来分支 + NWP 校正模块（产出：双分支可运行）
- 在 `LNHF_Transformer.py` 实现校正模块 `G_θ`：`Linear_{L→H}` 投影历史气象 → 与 raw NWP 通道拼接 → 2层 MLP(GELU, bottleneck d_corr=64) → 残差加到 raw NWP（论文式(2)(3)(4)）。
- 未来分支复用 TSLib 的 `iTransformer` 层：transpose 成变量 token（M×H）→ 投影到 d → 变量维 MHSA。

### 第4步 — Cross-Attention 融合 + 预测头（产出：模型可训练）
- 实现跨注意力：Q=H_future（M×d），K,V=H_hist（N_p×d），softmax(QKᵀ/√d_k)V（论文式(crossattn)）。
- 预测头：Flatten → 2层 MLP(GELU) → R^H。
- `exp_lnhf.py`：基于 TSLib `exp_long_term_forecasting` 改造，使 forward 接收双输入；实现复合损失 0.6·MSE+0.4·MAE；Adam+cosine+early stop；MAE/RMSE/MAPE(ε=0.1) 评估；保存每次运行指标到 `results/*.csv`。
- **冒烟测试**：tiny 子集跑 1 epoch 验证端到端 shape/loss 下降正常（可在当前环境用 CPU/小数据完成）。

---

### ⏸️ 中断点（第4步与第5步之间）—— 需人工确认

**在开始正式实验（第5步起）之前，停下来通知用户：**
- 代码已完成、冒烟测试通过；
- 请用户**切换到带 GPU 的环境（NVIDIA 3090, 24GB）**；
- 由用户确认环境就绪后，再继续执行第5步及之后的训练任务。

> 此点之前的工作（数据脚本、模型代码、冒烟测试）均为 CPU 可完成的轻量任务；之后的 baseline/消融训练才真正需要 GPU。

---

### 第5步 — Baseline 对比（产出：Table 1 数据）【需 GPU】
- 直接复用 TSLib：DLinear、Autoformer、PatchTST、iTransformer。
- **需补齐**：LSTM（2层双向，hidden=256）和 TFT（TSLib 无原生实现，移植 pytorch-forecasting 版或加 TSLib 兼容实现）。
- **公平性**：baseline 同样喂入 NWP——按论文描述用 concatenation 方式拼接未来 NWP 作为已知协变量（`data_loader_pv.py` 提供该模式开关）。
- `run_main.sh`：7 模型 × {24,48,96} × 3 seed，先在 Alice Springs 跑全量，Yulara/Tennant Creek 跑确认趋势一致。
- 24GB 显存下若 OOM：下调 batch 或启用梯度累积。

### 第6步 — 消融实验（产出：Table 2 数据，H=48）【需 GPU】
4 个变体（在 `LNHF_Transformer.py` 加 config 开关，避免复制模型）：
- `w/o NWP-Corr`：去校正，raw ERA5 直入未来分支
- `w/o Hist-Branch`：禁用 PatchTST 分支
- `w/o Fut-Branch`：退化为 PatchTST+MLP head
- `w/ Concat-Fusion`：跨注意力换成拼接

### 第7步 — 出图（产出：论文图表，统一 Python 绘制）
- `plot_correction.py`：ERA5 辐照校正前后 vs DKASC 实测（H=96，体现下午正偏差被削减）。
- `plot_prediction.py`：4天窗口预测曲线 vs 真值（含 ramp 事件）。
- `plot_attention.py`：高辐照夏日的跨注意力权重热图。
- `plot_results_bar.py`：baseline 与消融柱状对比。
- 统一 matplotlib 样式（无中文字体依赖，适配 IEEE 双栏）。

### 第8步 — 调参/缓冲 + 回填论文
- 据结果微调，跑满 3 seed 取 mean±std。
- 回填 `LNHF_Transformer.tex`：Table 1/2 数值、`\includegraphics` 图片、作者信息（从 `documents/author-info.md`）、基金项目、**实验环境改 A100→3090**、核实 `references.bib` 中 `[To be verified]` 条目。

---

## 关键复用点
- TSLib `layers/PatchTST_layers`、`layers/Transformer_EncDec`、`layers/SelfAttention_Family`、`layers/Embed`：直接复用，不重写注意力/patch/embedding。
- TSLib `exp/exp_long_term_forecasting.py`：作为 `exp_lnhf.py` 的改造蓝本（训练循环、early stopping、metric 工具 `utils/metrics.py`）。
- TSLib DLinear/Autoformer/PatchTST/iTransformer 模型文件：作为 4 个 baseline 直接使用。

## 验证方式（Verification）
1. **数据管线**：`preprocess.py` 后断言无 NaN、列分组正确、训练/验证/测试时间不重叠、标准化用训练集统计量。
2. **冒烟测试**：tiny 子集 1 epoch 跑通 LNHF 全模型，确认各张量 shape 与论文式一致、loss 下降。
3. **单模型单 horizon**：先跑 LNHF @ H=48 单 seed 收敛，确认 MAE/RMSE/MAPE 数量级合理。
4. **全量复现**：`run_main.sh` + `run_ablation.sh` 跑完，核对论文核心论断（H=96 较 TFT MAE 降~12.3%；horizon 越长优势越大；各模块消融均掉点）。
5. **图表**：plotting 脚本产出的图能直接 `\includegraphics` 进 `.tex` 并正常编译。

## 待确认/风险
- TFT 与 LSTM 需额外移植到 TSLib（最大工作量增量）。
- ERA5 CDS 下载排队可能耗时数小时～数天，建议第1步尽早启动下载脚本在后台跑。
- 3090 24GB 显存小于论文写的 A100 40GB，长 horizon/大 batch 可能 OOM，需下调 batch 或梯度累积。
- 论文写的具体提升幅度（12.3%）是预期值；真实实验结果可能不同，届时需据实回填并相应调整正文表述。
```
```
```
（执行顺序：第1–4步 + 冒烟测试 → ⏸️ 通知用户切换 3090 → 第5–8步）
```
