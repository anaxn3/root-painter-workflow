# 可复现核查与方法复盘

## 核查结论

本次完成了：

- 官方 RootPainter 仓库版本核对；
- RootPainter 原论文公开案例的下载、校验和图像审计；
- Python/训练器/PyTorch/GPU 环境检查；
- 数据项目目录和 CSV 产物审计；
- 基于 8 张公开图像的演示掩膜、指标和长度提取；
- 公开论文六组 \(R^2\) 结果的重新整理；
- 证据链、可允许结论和禁用结论编写。

本次未完成：

- RootPainter trainer 的真实启动；
- 真实纠正式标注与网络训练；
- 使用训练模型对完整案例执行 segment folder。

原因是当前 Python 3.13.5 超出当前 trainer 的 `>=3.11,<3.13` 要求，且未安装 PyTorch、`root-painter-trainer`，未检测到 GPU，未建立 client sync 配置。因此不能声称已经得到真实 RootPainter 推理结果。

## 环境证据

见 [environment_check.md](case_analysis/environment_check.md)。

核心状态：

```text
Python 3.13.5
RootPainter trainer requirement: >=3.11,<3.13
root-painter-trainer: not installed
PyTorch: not installed
Training accelerator: not detected
```

## 上游版本与来源

- RootPainter commit：`883640e21204c3aac8ad8c6b666a0be235155dde`
- RootPainter trainer source version：`0.3.3`
- 方法论文：<https://doi.org/10.1111/nph.18387>
- 公开案例：<https://doi.org/10.5281/zenodo.3754046>
- 案例压缩包：`towers_750_training.zip`

## 数据校验

公开案例：

- 文件：`case_data/towers_750_training.zip`
- 大小：11,859,365 bytes
- MD5：`BAA1963524602F9D32766F9014B64017`
- SHA256：`7E60ABE3BFD29F3E6543DFE019B5353EF733CCC1EAC47DF8A4E54A7495B75571`
- 解压图像：200 张
- 尺寸一致性：100% 为 665 × 614
- 四个日期前缀：34、44、49、73 张

论文 PDF：

- 文件：`case_data/RootPainter_2022.pdf`
- SHA256：`912FD4911906F45952EA3A794EAF3DC4E0400AFE10E2B7C7A639A48E69A9781D`

## 可复现命令

### 1. 检查 RootPainter 环境

```powershell
python "C:\Users\116机房教师端\.codex\skills\root-painter-workflow\scripts\check_environment.py"
```

### 2. 重新生成公开案例统计与图像总览

```powershell
python "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\scripts\analyze_public_case.py" `
  --dataset-dir "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\case_data\extracted\towers_750_training" `
  --output-dir "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\case_analysis" `
  --representatives 8
```

### 3. 重建演示自测项目

```powershell
python "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\scripts\build_pipeline_selftest.py"
```

如果 `pipeline_selftest` 已存在，脚本会拒绝覆盖，避免误删除已有结果。

### 4. 审计项目产物

```powershell
python "C:\Users\116机房教师端\.codex\skills\root-painter-workflow\scripts\audit_project.py" `
  --sync-dir "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\pipeline_selftest\sync" `
  --json-out "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\case_analysis\pipeline_audit.json"
```

### 5. 汇总演示长度

```powershell
python "C:\Users\116机房教师端\.codex\skills\root-painter-workflow\scripts\summarize_measurements.py" `
  --measurements "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\pipeline_selftest\sync\projects\pipeline_selftest\results\lengths.csv" `
  --metadata "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\pipeline_selftest\metadata.csv" `
  --output "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\case_analysis\pipeline_measurement_summary.md" `
  --csv-output "C:\Users\116机房教师端\Desktop\skill\root-painter-topic-review\case_analysis\pipeline_measurement_summary.csv"
```

## 自测项目核查

[pipeline_audit.json](case_analysis/pipeline_audit.json) 显示：

- 声明图像 8，数据集图像 8；
- train/val 标注 6/2；
- segmentation 8；
- 模型占位文件 1；
- corrected metric 8 行；
- length measurement 1 个；
- 文件级分析完整性为 true。

这里“模型占位文件”明确命名为 `DEMO_THRESHOLD_ONLY.pkl`，实际内容是说明文本，不是可加载的 RootPainter 模型。所有演示掩膜均来自简单亮度阈值和形态学膨胀，不是 RootPainter 推理。

## 可复现边界

本核查可复现：

- 数据来源、校验和、数量、尺寸与图像灰度统计；
- RootPainter 环境门槛；
- 项目目录与输出类型；
- CSV 解析、指标汇总、长度骨架化和分组汇总；
- 结论边界与证据链。

本核查不能复现或证明：

- 原论文模型在本次机器上的实际准确率；
- 公开根图像可以直接迁移到生物炭土壤；
- 演示阈值掩膜具有根系生物学意义；
- 任何生物炭处理效应；
- RootPainter 能独立完成三维和化学界面表征。

## 真实项目的最低复现包

当具备 Python 3.11/3.12、GPU 和 RootPainter client/server 后，应补齐：

1. RootPainter sync 目录与原始图像。
2. `.seg_proj` 与训练/验证标注。
3. 模型 `.pkl`/`.pth` 和版本记录。
4. 最终 segment folder 输出。
5. corrected metrics CSV 与指标图。
6. 随机复合图和失败案例。
7. 原始 measurement CSV。
8. 样本—处理—植株—小区元数据表。
9. 独立测试集及其模型评价。
10. 统计脚本、原始数据、结果表和运行日志。

达到这些条件前，报告只能讨论方法可行性和流程完整性，不能形成处理效应结论。
