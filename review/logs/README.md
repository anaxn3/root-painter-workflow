# 运行日志索引

日期：2026-12-14

| 文件 | 内容 | 结果 |
|---|---|---|
| `environment.log` | Python、trainer、PyTorch、GPU 检查 | 训练环境不满足要求 |
| `case_audit.log` | 8 图像演示项目的数据契约审计 | 通过 |
| `measurement_summary.log` | 长度 CSV 与元数据连接、描述统计 | 通过；无生物学推断 |
| `html_build.log` | Markdown 汇总为 HTML | 通过 |
| `reproducibility_check.log` | 临时解压、统计、自测、审计、测量和 HTML 重建 | 全部通过 |
| `remote_verification.log` | 从 GitHub 下载远程归档并再次安装、复现 | 全部通过 |
| `publish.log` | 仓库地址、远程提交、文件数与版本状态 | 已发布 |

HTML 与数据可复现；RootPainter 真实训练因当前机器 Python 版本、trainer、PyTorch 和 GPU 不满足条件而未执行。
