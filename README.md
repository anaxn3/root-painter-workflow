# RootPainter 生物炭—根际界面研究复盘

这个仓库既是一个可直接使用的 Codex 技能，也是一个可复现的研究复盘包。
仓库根目录包含 `SKILL.md`，因此可以克隆到个人技能目录，由 Codex 直接发现。

HTML 报告入口：[在线观看 HTML 报告](https://anaxn3.github.io/root-painter-workflow/)

GitHub 仓库：<https://github.com/anaxn3/root-painter-workflow>

## 内容

```text
.
|-- SKILL.md                         # Codex 技能入口
|-- README.md
|-- agents/openai.yaml
|-- scripts/
|   |-- check_environment.py
|   |-- audit_project.py
|   |-- summarize_measurements.py
|   |-- install_skill.py
|   `-- verify_reproducibility.py
|-- references/
|   |-- official_workflow.md
|   |-- project_artifacts_and_conclusions.md
|   |-- source_provenance.md
|   `-- root_painter_repository/     # 完整官方仓库快照
`-- review/
    |-- report.html                   # 合并后的中文报告
    |-- REPORT_ZH.md
    |-- METHOD_REVIEW_ZH.md
    |-- REPRODUCIBILITY_ZH.md
    |-- case_analysis/                # 证据链、指标、代表图
    |-- case_data/                    # 论文 PDF、公开案例 zip
    |-- pipeline_selftest/            # 明确标注的流程自测
    `-- logs/                         # 可复现运行日志
```

本次运行日志索引见 [review/logs/README.md](review/logs/README.md)。

## 快速安装技能

### 方式一：直接克隆到个人技能目录

Windows PowerShell：

```powershell
git clone https://github.com/anaxn3/root-painter-workflow.git `
  "$env:USERPROFILE\.codex\skills\root-painter-workflow"
```

macOS / Linux：

```bash
git clone https://github.com/anaxn3/root-painter-workflow.git \
  ~/.codex/skills/root-painter-workflow
```

随后新建一个 Codex 对话，调用：

```text
$root-painter-workflow
```

如果设置了 `CODEX_HOME`，请把目标路径改为：

```text
$CODEX_HOME/skills/root-painter-workflow
```

### 方式二：先克隆到任意位置，再安装

```powershell
git clone https://github.com/anaxn3/root-painter-workflow.git
cd root-painter-workflow
python scripts/install_skill.py
```

若目标位置已存在，安装器会拒绝覆盖。确认要更新时显式使用：

```powershell
python scripts/install_skill.py --force
```

## 直接查看报告

[点击在线观看 GitHub Pages 报告](https://anaxn3.github.io/root-painter-workflow/)

离线查看无需安装 Python 即可打开：

```powershell
start review\report.html
```

HTML 使用相对路径引用代表图与证据文件。克隆后保持目录结构不变，即可在另一台电脑离线查看。

## 分析环境

### 复盘包依赖

建议 Python 3.11 或 3.12：

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-review.txt
```

这些依赖只用于公开案例统计、流程自测、CSV 汇总和 HTML 重建。

### RootPainter 训练环境

RootPainter 训练和文件夹分割是可选能力，需要：

- Python `>=3.11,<3.13`；
- NVIDIA CUDA GPU 或 Apple Silicon；
- PyTorch、torchvision；
- `root-painter-trainer`；
- RootPainter GUI client；
- client 与 trainer 共用的 sync 目录。

官方安装入口：

```powershell
pip install root-painter-trainer
start-trainer
```

当前仓库固定的是 RootPainter `0.3.3` 源码快照。Windows 具体版本安装请阅读
[官方说明](references/root_painter_repository/docs/windows_11_trainer_install.md)。

## 一键复现校验

```powershell
python scripts/verify_reproducibility.py
```

校验内容包括：

1. 必需文件与技能入口存在；
2. 公开案例 zip 的 MD5 与 SHA256；
3. zip 内 200 张图像可正确解压；
4. 图像尺寸、日期分组和灰度统计可重建；
5. 演示项目的数据契约可重建；
6. 项目审计与长度测量汇总可运行；
7. HTML 可由 Markdown 重新生成并通过结构检查；
8. 所有 JSON 和 CSV 可解析。

训练与真实 RootPainter 推理不会在该校验中伪造或跳过成“成功”：

```text
RootPainter trainer execution: SKIPPED
Biological treatment inference: SKIPPED
```

## 手工复现报告

```powershell
python review\scripts\analyze_public_case.py `
  --dataset-dir review\case_data\extracted\towers_750_training `
  --output-dir review\case_analysis `
  --representatives 8

python review\scripts\build_report_html.py
```

若尚未解压公开案例：

```powershell
Expand-Archive review\case_data\towers_750_training.zip `
  -DestinationPath review\case_data\extracted
```

完整手工步骤见 [review/REPRODUCIBILITY_ZH.md](review/REPRODUCIBILITY_ZH.md)。

## 技能提供的分析能力

- RootPainter 环境兼容性检查；
- 项目目录、标注、模型、分割、指标和测量文件审计；
- RootPainter 测量 CSV 与实验元数据连接；
- 两组描述统计、Welch 检验和 Mann–Whitney 检验；
- 模型质量、测量质量和生物学推断的分离；
- 将二维根系表型放入 µCT、光极、DGT、酶谱、谱学和空间组学方法链。

详细规则只在需要时读取：

- [官方工作流](references/official_workflow.md)
- [项目产物与结论边界](references/project_artifacts_and_conclusions.md)
- [来源与版本](references/source_provenance.md)

## 数据和证据

- 公开案例：<https://doi.org/10.5281/zenodo.3754046>
- 方法论文：<https://doi.org/10.1111/nph.18387>
- RootPainter：<https://github.com/Abe404/root_painter>

案例数据压缩包：

- MD5：`BAA1963524602F9D32766F9014B64017`
- SHA256：`7E60ABE3BFD29F3E6543DFE019B5353EF733CCC1EAC47DF8A4E54A7495B75571`

## 结论边界

本仓库完成的是公开案例数据审计、RootPainter 方法边界复盘和离线流程自测。
由于当前构建环境不满足 trainer/GPU 要求，没有生成真实 RootPainter 模型指标。
公开案例也不包含生物炭处理设计，因此仓库不提供生物炭效应结论。

第三方许可与数据归属见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。
