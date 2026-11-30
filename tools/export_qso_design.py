#!/usr/bin/env python3
"""导出「通联卡片页」的单文件设计稿，供外部改 UI 布局。

和 export_design.py 的区别：
- 只导出 qso.html；
- 数据 = 真实日志（data/qso/）+ 演示日志（demo/qso/），
  这样既能看真实那张带长备注的 BG5GXT 卡片，也能看多条卡片的列表布局；
- 单文件内联 CSS / JS / 字体 / favicon，双击打开，不发网络请求；
- 搜索、波段/模式筛选、排序、主题切换都能直接操作。

用法：
    python tools/export_qso_design.py
    python tools/export_qso_design.py --out qso-card-design.html
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import export_design  # noqa: E402
from sitegen import build, data  # noqa: E402

OUT_DIR = ROOT / "preview"

BANNER = """<!--
  ────────────────────────────────────────────────────────────────
  BG5HLC · 通联记录页 单文件设计稿（qso.html）
  ────────────────────────────────────────────────────────────────
  · CSS / JS / 字体 / favicon 全部内联，双击就能打开，不依赖服务器。
  · 数据 = {real} 条真实通联 + {demo} 条演示通联：
      真实记录里有带长备注的 BG5GXT，用来检查长文本布局；
      演示记录用来检查列表、两列/单列和筛选排序。
  · 搜索、波段/模式筛选、排序、主题切换（右上角按钮）都可以直接操作。
  · 想改布局，重点看 <style> 里这几段：
      .filter-bar                 搜索 / 波段 / 模式 / 排序
      .qso-grid                   卡片网格（默认 auto-fill，最窄 490px）
      .qso-card                   单张卡片
      .qso-top                    呼号 + 波段/模式/网格 + 时间
      .qso-metrics                频率 / 功率 / RST
      .qso-details                QTH / RIG / ANT
      .qso-note                   备注
    CSS 变量（配色、字体、圆角）在 <style> 最顶部。
  · 改完把这份 HTML 发回来，我按改动回填到
    sitegen/render.py、assets/css/site-v2.css 和 assets/js/site-v2.js。
  · 导航链接指向正式站点的其它页面，单文件里没有那些页面，点了会 404。
  ────────────────────────────────────────────────────────────────
-->
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="导出通联卡片页单文件设计稿")
    parser.add_argument("--out", default="qso-design.html", help="输出文件名（默认 qso-design.html）")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    real_rows = data.load_qso(ROOT / "data" / "qso")
    demo_rows = data.load_qso(ROOT / "demo" / "qso")
    merged = data.merge_rows([real_rows, demo_rows])

    try:
        print(f"· 合并数据：真实 {len(real_rows)} 条 + 演示 {len(demo_rows)} 条 → {len(merged)} 条")

        print("· 用合并数据构建 …")
        build.main(ROOT, ["--demo"], qso_rows=merged)

        dist = ROOT / "dist"
        source = dist / "qso.html"
        if not source.is_file():
            raise SystemExit("构建后找不到 dist/qso.html")

        html = source.read_text(encoding="utf-8")
        html = export_design.strip_demo_bar(html)
        html = export_design.inline_assets(html, dist)
        html = html.replace(
            "<!doctype html>\n",
            "<!doctype html>\n" + BANNER.format(real=len(real_rows), demo=len(demo_rows)),
            1,
        )

        OUT_DIR.mkdir(exist_ok=True)
        target = OUT_DIR / args.out
        target.write_text(html, encoding="utf-8")

        print(f"\n✓ 已导出：{target}")
        print(f"  体积：{target.stat().st_size / 1024:.0f} KB（字体、样式、脚本均已内联）")
        print("  双击打开即可改布局；搜索 / 筛选 / 排序 / 主题都能用。")
    finally:
        print("\n· 恢复真实内容构建 …")
        build.main(ROOT, [])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
