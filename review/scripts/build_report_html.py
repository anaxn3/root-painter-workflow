#!/usr/bin/env python3
"""Render the Chinese review package into one portable HTML report."""

from __future__ import annotations

import argparse
import html
import json
import re
from pathlib import Path

import markdown


SCRIPT_ROOT = Path(__file__).resolve().parents[1]


def render_markdown(path: Path) -> str:
    text = path.read_text(encoding="utf-8")
    rendered = markdown.markdown(
        text,
        extensions=[
            "extra",
            "tables",
            "fenced_code",
            "sane_lists",
        ],
        output_format="html5",
    )
    rendered = re.sub(
        r'<a href="(https?://[^"]+)"',
        r'<a href="\1" target="_blank" rel="noopener noreferrer"',
        rendered,
    )
    rendered = rendered.replace("<img ", '<img loading="lazy" ')
    return rendered


def metric_card(value: str, label: str, note: str) -> str:
    return f"""
    <article class="metric-card">
      <strong>{html.escape(value)}</strong>
      <span>{html.escape(label)}</span>
      <small>{html.escape(note)}</small>
    </article>
    """


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=SCRIPT_ROOT)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    output_path = (args.output or (root / "report.html")).resolve()

    case_summary = json.loads(
        (root / "case_analysis" / "case_summary.json").read_text(encoding="utf-8")
    )
    pipeline_audit = json.loads(
        (root / "case_analysis" / "pipeline_audit.json").read_text(encoding="utf-8")
    )
    project = pipeline_audit["projects"][0]
    metric_summary = project["metric_files"][0]["summaries"]

    cards = "".join(
        [
            metric_card(
                str(case_summary["source_images"]),
                "公开案例图像",
                f'{len(case_summary["date_prefix_counts"])} 个采集日期',
            ),
            metric_card(
                "0.80",
                "纠正式平均 R²",
                "原论文六组训练，Dense 为 0.75",
            ),
            metric_card(
                f'{metric_summary["accuracy"]["mean"]:.3f}',
                "流程自测 Accuracy",
                "阈值演示，不是 RootPainter 性能",
            ),
            metric_card(
                f'{metric_summary["f1"]["mean"]:.3f}',
                "流程自测 F1",
                f'Area error 均值 {metric_summary["area_error"]["mean"]:,.0f} px',
            ),
        ]
    )

    report_html = render_markdown(root / "REPORT_ZH.md")
    methods_html = render_markdown(root / "METHOD_REVIEW_ZH.md")
    repro_html = render_markdown(root / "REPRODUCIBILITY_ZH.md")

    output = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="生物炭—根系界面土壤异质性及多尺度表征 RootPainter 分析复盘">
  <title>RootPainter 课题分析复盘</title>
  <style>
    :root {{
      --ink: #17231f;
      --muted: #65716c;
      --paper: #f7f5ef;
      --surface: #fffefa;
      --line: #ddd9ce;
      --green: #256451;
      --green-soft: #dfeee8;
      --amber: #9c5d12;
      --amber-soft: #f6e8cf;
      --blue: #2f5f83;
      --shadow: 0 18px 48px rgba(33, 43, 38, .09);
    }}

    * {{ box-sizing: border-box; }}
    html {{ scroll-behavior: smooth; }}
    body {{
      margin: 0;
      color: var(--ink);
      background:
        radial-gradient(circle at 15% 0%, #e8efe7 0, transparent 30rem),
        linear-gradient(180deg, #f9f7f1 0, #f4f1e9 100%);
      font-family: "Noto Sans SC", "Microsoft YaHei", "PingFang SC", system-ui, sans-serif;
      line-height: 1.75;
    }}

    a {{ color: var(--green); text-underline-offset: 3px; }}
    a:hover {{ color: #123e31; }}
    .progress {{
      position: fixed; inset: 0 auto auto 0; z-index: 100;
      height: 4px; width: 0; background: linear-gradient(90deg, #2f765f, #a5c86f);
    }}
    .layout {{
      display: grid; grid-template-columns: 260px minmax(0, 1fr);
      max-width: 1500px; margin: 0 auto; min-height: 100vh;
    }}
    aside {{
      position: sticky; top: 0; align-self: start; height: 100vh;
      padding: 34px 24px; border-right: 1px solid rgba(150, 145, 130, .25);
      background: rgba(248, 246, 239, .82); backdrop-filter: blur(16px);
    }}
    .brand-kicker {{
      margin: 0 0 7px; color: var(--green); font-size: 12px;
      font-weight: 800; letter-spacing: .16em; text-transform: uppercase;
    }}
    .brand-title {{ margin: 0; font-size: 23px; line-height: 1.25; letter-spacing: -.03em; }}
    .brand-sub {{ margin: 9px 0 26px; color: var(--muted); font-size: 13px; }}
    nav {{ display: grid; gap: 6px; }}
    nav a {{
      display: flex; align-items: center; gap: 10px; padding: 9px 11px;
      color: #44504b; border-radius: 11px; text-decoration: none; font-size: 14px;
    }}
    nav a::before {{
      content: ""; width: 7px; height: 7px; border: 1px solid #9aa49f;
      border-radius: 50%; flex: 0 0 auto;
    }}
    nav a:hover {{ background: #eeece5; color: var(--ink); }}
    nav a.active {{ background: var(--green-soft); color: var(--green); font-weight: 750; }}
    nav a.active::before {{ background: var(--green); border-color: var(--green); }}
    .side-note {{
      margin-top: 28px; padding-top: 18px; border-top: 1px solid var(--line);
      color: var(--muted); font-size: 12px;
    }}
    .badge {{
      display: inline-flex; align-items: center; gap: 6px; padding: 3px 9px;
      border-radius: 999px; font-size: 12px; font-weight: 700;
    }}
    .badge.warn {{ color: var(--amber); background: var(--amber-soft); }}
    .badge.ok {{ color: var(--green); background: var(--green-soft); }}
    main {{ min-width: 0; padding: 44px clamp(24px, 5vw, 78px) 90px; }}
    .hero {{
      position: relative; overflow: hidden; padding: clamp(30px, 5vw, 62px);
      color: #f9fbf8; border-radius: 26px;
      background: linear-gradient(135deg, #173b30, #2d5d4c 55%, #5b7858);
      box-shadow: var(--shadow);
    }}
    .hero::after {{
      content: ""; position: absolute; right: -70px; top: -100px; width: 370px;
      height: 370px; border-radius: 50%; border: 1px solid rgba(255,255,255,.16);
      box-shadow: 0 0 0 42px rgba(255,255,255,.045), 0 0 0 96px rgba(255,255,255,.025);
    }}
    .hero-kicker {{ position: relative; z-index: 1; margin: 0 0 15px; color: #d9ebdf; font-weight: 700; letter-spacing: .08em; }}
    .hero h1 {{ position: relative; z-index: 1; max-width: 900px; margin: 0; font-size: clamp(31px, 5vw, 58px); line-height: 1.13; letter-spacing: -.045em; }}
    .hero p {{ position: relative; z-index: 1; max-width: 820px; margin: 20px 0 0; color: #e0ebe5; font-size: 17px; }}
    .hero-badges {{ position: relative; z-index: 1; display: flex; gap: 9px; flex-wrap: wrap; margin-top: 25px; }}
    .hero-badges span {{ padding: 5px 11px; border: 1px solid rgba(255,255,255,.24); border-radius: 999px; color: #f4faf6; font-size: 12px; }}
    .metrics {{ display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 14px; margin: 20px 0 48px; }}
    .metric-card {{
      display: grid; padding: 18px 19px; background: rgba(255,254,250,.9);
      border: 1px solid var(--line); border-radius: 16px; box-shadow: 0 8px 25px rgba(30,45,37,.055);
    }}
    .metric-card strong {{ color: var(--green); font-size: 29px; line-height: 1.15; }}
    .metric-card span {{ margin-top: 5px; font-weight: 750; font-size: 14px; }}
    .metric-card small {{ margin-top: 3px; color: var(--muted); font-size: 12px; }}
    .doc-section {{
      margin: 0 0 34px; padding: clamp(24px, 4vw, 46px);
      background: rgba(255,254,250,.92); border: 1px solid rgba(213,208,196,.85);
      border-radius: 22px; box-shadow: 0 12px 36px rgba(38,47,42,.065);
      scroll-margin-top: 24px;
    }}
    .section-label {{ margin: 0 0 4px; color: var(--green); font-size: 12px; font-weight: 800; letter-spacing: .13em; text-transform: uppercase; }}
    .doc-section > h1 {{ margin: 0 0 26px; font-size: clamp(27px, 3vw, 39px); line-height: 1.22; letter-spacing: -.035em; }}
    .doc-section h2 {{ margin: 2.2em 0 .7em; padding-top: .2em; font-size: 25px; line-height: 1.35; letter-spacing: -.02em; }}
    .doc-section h3 {{ margin: 1.65em 0 .55em; color: #2f5045; font-size: 19px; }}
    .doc-section p, .doc-section li {{ font-size: 15.5px; }}
    .doc-section ul, .doc-section ol {{ padding-left: 1.5em; }}
    .doc-section li + li {{ margin-top: .35em; }}
    blockquote {{
      margin: 1.4em 0; padding: 14px 18px; color: #354842;
      border-left: 4px solid #8bb09b; background: #f0f4f0; border-radius: 0 10px 10px 0;
    }}
    code {{
      padding: .15em .38em; border-radius: 5px; background: #efede7;
      color: #714425; font-family: Consolas, "SFMono-Regular", monospace; font-size: .9em;
    }}
    pre {{
      overflow: auto; padding: 18px 20px; border: 1px solid #d7d4cb;
      border-radius: 13px; background: #1e2925; color: #ecf4ef; line-height: 1.55;
    }}
    pre code {{ padding: 0; color: inherit; background: transparent; }}
    .table-wrap, .doc-section {{ overflow-wrap: anywhere; }}
    table {{ width: 100%; margin: 1.35em 0; border-collapse: separate; border-spacing: 0; border: 1px solid var(--line); border-radius: 12px; overflow: hidden; }}
    th, td {{ padding: 10px 12px; border-right: 1px solid var(--line); border-bottom: 1px solid var(--line); vertical-align: top; text-align: left; }}
    th {{ background: #edf2ee; color: #284d40; font-size: 13px; }}
    td {{ background: #fffefa; font-size: 13.5px; }}
    tr:last-child td {{ border-bottom: 0; }}
    th:last-child, td:last-child {{ border-right: 0; }}
    img {{ display: block; width: min(100%, 1100px); height: auto; margin: 22px auto; border-radius: 15px; box-shadow: 0 12px 30px rgba(20,35,28,.15); }}
    hr {{ margin: 2.5em 0; border: 0; border-top: 1px solid var(--line); }}
    .evidence-grid {{ display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; margin-top: 18px; }}
    .evidence-card {{ padding: 18px; border: 1px solid var(--line); border-radius: 15px; background: #faf9f4; }}
    .evidence-card h3 {{ margin: 0 0 8px; font-size: 16px; }}
    .evidence-card p {{ margin: 0; color: var(--muted); font-size: 13.5px; }}
    .file-links {{ display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }}
    .file-links a {{ padding: 8px 12px; border: 1px solid #c9d7d0; border-radius: 999px; background: #f3f7f4; text-decoration: none; font-size: 13px; }}
    .to-top {{
      position: fixed; right: 22px; bottom: 22px; width: 44px; height: 44px;
      display: grid; place-items: center; border: 0; border-radius: 50%;
      color: white; background: var(--green); box-shadow: 0 10px 25px rgba(28,67,53,.25);
      cursor: pointer; text-decoration: none; font-size: 20px;
    }}
    footer {{ padding: 28px 4px; color: var(--muted); font-size: 12px; }}

    @media (max-width: 1050px) {{
      .layout {{ display: block; }}
      aside {{ position: relative; height: auto; padding: 20px 24px; border-right: 0; border-bottom: 1px solid var(--line); }}
      .brand-sub, .side-note {{ display: none; }}
      nav {{ display: flex; overflow-x: auto; padding-bottom: 2px; }}
      nav a {{ white-space: nowrap; }}
      main {{ padding: 24px 18px 70px; }}
      .metrics {{ grid-template-columns: repeat(2, minmax(0, 1fr)); }}
    }}
    @media (max-width: 650px) {{
      .hero {{ border-radius: 18px; }}
      .doc-section {{ padding: 22px 17px; border-radius: 16px; }}
      .metrics, .evidence-grid {{ grid-template-columns: 1fr; }}
      table {{ display: block; overflow-x: auto; }}
    }}
    @media print {{
      body {{ background: white; }}
      .progress, aside, .to-top {{ display: none; }}
      .layout {{ display: block; }}
      main {{ padding: 0; }}
      .doc-section, .hero {{ box-shadow: none; break-inside: avoid; }}
      a {{ color: inherit; }}
    }}
  </style>
</head>
<body>
  <div class="progress" id="progress"></div>
  <div class="layout">
    <aside>
      <p class="brand-kicker">Research Review</p>
      <h2 class="brand-title">RootPainter 课题分析复盘</h2>
      <p class="brand-sub">生物炭—根系界面土壤异质性<br>与多尺度表征方法</p>
      <nav>
        <a href="#overview" class="active">研究概览</a>
        <a href="#report">案例复盘</a>
        <a href="#methods">方法比较</a>
        <a href="#reproducibility">可复现核查</a>
        <a href="#deliverables">证据文件</a>
      </nav>
      <div class="side-note">
        <span class="badge ok">公开案例已完成</span><br><br>
        <span class="badge warn">真实训练受环境门槛阻止</span>
        <p>报告明确区分模型指标、测量指标和生物学推断。</p>
      </div>
    </aside>

    <main>
      <section id="overview">
        <div class="hero">
          <p class="hero-kicker">ROOTPAINTER · 生物炭—根际界面</p>
          <h1>二维根表型如何进入多尺度界面研究</h1>
          <p>依托 RootPainter 原论文公开案例，复盘从数据、交互训练、分割、测量到证据解释的完整边界。</p>
          <div class="hero-badges">
            <span>经典论文案例</span>
            <span>官方文档核查</span>
            <span>证据链可追溯</span>
            <span>禁止过度解读</span>
          </div>
        </div>
        <div class="metrics">{cards}</div>

        <div class="evidence-grid">
          <article class="evidence-card">
            <h3>能说什么</h3>
            <p>RootPainter 在二维根系、生物孔和根瘤任务中可快速形成可审计分割与测量，适合作为根箱或 rhizotron 表型入口。</p>
          </article>
          <article class="evidence-card">
            <h3>不能说什么</h3>
            <p>Dice、F1 或 Accuracy 不是生物炭处理效应。没有三维结构与化学证据时，不能据此推断界面机制。</p>
          </article>
          <article class="evidence-card">
            <h3>本次边界</h3>
            <p>公开案例数据真实；环境不满足 trainer，因此训练与真实推理未执行。演示阈值结果只用于核查流程。</p>
          </article>
        </div>
      </section>

      <section id="report" class="doc-section">
        <p class="section-label">Section 01 · Case Review</p>
        {report_html}
      </section>

      <section id="methods" class="doc-section">
        <p class="section-label">Section 02 · Method Review</p>
        {methods_html}
      </section>

      <section id="reproducibility" class="doc-section">
        <p class="section-label">Section 03 · Reproducibility</p>
        {repro_html}
      </section>

      <section id="deliverables" class="doc-section">
        <p class="section-label">Section 04 · Evidence Files</p>
        <h1>可追溯文件</h1>
        <p>以下文件保留了原始数据、指标、证据映射和复现脚本，可直接进入综述写作、附录或后续真实项目。</p>
        <div class="file-links">
          <a href="case_analysis/evidence_chain.csv">证据链表 CSV</a>
          <a href="case_analysis/published_r2_table.csv">论文 R² 结果</a>
          <a href="case_analysis/case_summary.json">案例统计 JSON</a>
          <a href="case_analysis/pipeline_audit.json">项目审计 JSON</a>
          <a href="case_analysis/environment_check.md">环境核查</a>
          <a href="case_data/RootPainter_2022.pdf">原论文 PDF</a>
          <a href="case_data/towers_750_training.zip">公开案例压缩包</a>
          <a href="logs/README.md">运行日志索引</a>
          <a href="../README.md">项目 README</a>
        </div>
        <hr>
        <h2>证据等级</h2>
        <table>
          <thead><tr><th>等级</th><th>材料</th><th>可以支持的判断</th></tr></thead>
          <tbody>
            <tr><td>官方实现</td><td>RootPainter 仓库、文档、源码</td><td>操作流程、目录、指标定义、软件限制</td></tr>
            <tr><td>同行评议</td><td>原论文及独立九数据集比较</td><td>历史性能、任务范围、跨数据域风险</td></tr>
            <tr><td>公开数据</td><td>Zenodo 200 张菊苣根图像</td><td>案例数据特征与采集变异</td></tr>
            <tr><td>本机复现</td><td>环境、审计、阈值演示、汇总</td><td>工具链可执行性，不证明真实模型性能</td></tr>
          </tbody>
        </table>
      </section>

      <footer>
        生成时间：2026-12-14 · 本报告不包含真实生物炭处理效应结论。
      </footer>
    </main>
  </div>
  <a class="to-top" href="#overview" title="返回顶部">↑</a>
  <script>
    const progress = document.getElementById('progress');
    const links = [...document.querySelectorAll('nav a')];
    const sections = [...document.querySelectorAll('main section[id]')];
    const update = () => {{
      const max = document.documentElement.scrollHeight - innerHeight;
      progress.style.width = `${{max > 0 ? (scrollY / max) * 100 : 0}}%`;
      let current = sections[0]?.id;
      for (const section of sections) {{
        if (section.getBoundingClientRect().top <= 140) current = section.id;
      }}
      links.forEach(link => link.classList.toggle('active', link.getAttribute('href') === `#${{current}}`));
    }};
    addEventListener('scroll', update, {{passive: true}});
    addEventListener('resize', update);
    update();
  </script>
</body>
</html>
"""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(output, encoding="utf-8")
    print(output_path)
    print(f"bytes={output_path.stat().st_size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
