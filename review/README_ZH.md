# RootPainter 课题复盘交付包

## 文件

- [主报告](REPORT_ZH.md)：经典案例复盘、全流程状态、模型评价边界、课题建议。
- [方法综述材料](METHOD_REVIEW_ZH.md)：多尺度表征手段优缺点、瓶颈和综述写作结构。
- [可复现核查](REPRODUCIBILITY_ZH.md)：环境、来源、校验和、命令和边界。
- [证据链 CSV](case_analysis/evidence_chain.csv)：主张、来源、证据等级和允许用途。
- [公开论文 R² 表](case_analysis/published_r2_table.csv)：纠正式与密标注六组结果。
- [案例统计](case_analysis/case_summary.json)：200 张公开图像的尺寸、日期和灰度分布。
- [代表图](case_analysis/representative_contact_sheet.jpg)：跨图像变异示例。
- [自测项目审计](case_analysis/pipeline_audit.json)：项目结构、标注、分割、指标和测量完整性。
- [自测测量汇总](case_analysis/pipeline_measurement_summary.md)：长度 CSV 的汇总示例。

## 数据状态

公开案例数据为真实出版数据；模型训练、推理未执行，原因是本机运行环境不满足 RootPainter trainer 要求。所有演示掩膜和数值均明确标记为流程自测，不能当作模型结果或生物炭效应证据。
