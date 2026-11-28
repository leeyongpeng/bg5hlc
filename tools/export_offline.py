#!/usr/bin/env python3
"""导出全站单文件离线版 HTML。

一个文件里装着首页、通联记录、QSL、SSTV、随笔（含文章详情）：
CSS / JS / 字体 / 图标 / 图片全部内联，双击打开、断网也能用。
顶部导航在原页面之间切换（hash 路由），搜索、筛选、排序、灯箱、深浅色
主题都保留。中文单语版本。

数据 = 真实通联日志 + demo/ 里的演示内容（QSL、SSTV、随笔目前只有演示
数据），页面顶部会保留「演示数据」提示条。

用法：
    python tools/export_offline.py
    python tools/export_offline.py --out bg5hlc-offline.html
"""

from __future__ import annotations

import argparse
import csv
import html as html_lib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import export_design  # noqa: E402
from sitegen import build, strings  # noqa: E402

OUT_DIR = ROOT / "preview"

# 导航：key → (文件, 文案 key)
PAGES = (
    ("home", "index.html", "nav.home"),
    ("qso", "qso.html", "nav.qso"),
    ("qsl", "qsl.html", "nav.qsl"),
    ("sstv", "sstv.html", "nav.sstv"),
    ("notes", "notes.html", "nav.notes"),
)

PAGE_LINKS = {
    "index.html": "#home",
    "../index.html": "#home",
    "qso.html": "#qso",
    "../qso.html": "#qso",
    "qsl.html": "#qsl",
    "../qsl.html": "#qsl",
    "sstv.html": "#sstv",
    "../sstv.html": "#sstv",
    "notes.html": "#notes",
    "../notes.html": "#notes",
}

BANNER = """<!--
  ────────────────────────────────────────────────────────────────
  BG5HLC · 全站单文件离线版（中文）
  ────────────────────────────────────────────────────────────────
  · 一个文件包含首页 / 通联记录 / QSL 卡片 / SSTV / 随笔与文章详情，
    顶部导航在页面之间切换；CSS / JS / 字体 / 图标 / 图片全部内联，
    不依赖服务器，也不需要联网，双击即可用。
  · 可交互：搜索与波段 / 模式筛选、排序、QSL / SSTV 年份筛选与灯箱、
    深浅色主题切换。
  · 数据 = 真实通联日志 + demo/ 演示内容（QSL / SSTV / 随笔目前只有
    演示数据），因此页面顶部保留「演示数据」提示条。
  · 生成方式：python tools/export_offline.py
  ────────────────────────────────────────────────────────────────
-->
"""

ROUTER = r"""
(() => {
  "use strict";

  const sections = Array.from(document.querySelectorAll(".offline-page"));
  const byKey = new Map(sections.map((section) => [section.dataset.page, section]));
  const tabs = Array.from(document.querySelectorAll("[data-nav]"));

  const paint = (target) => {
    sections.forEach((section) => {
      section.hidden = section !== target;
    });
    tabs.forEach((tab) => {
      const active = tab.dataset.nav === target.dataset.tab;
      tab.classList.toggle("is-active", active);
      if (active) tab.setAttribute("aria-current", "page");
      else tab.removeAttribute("aria-current");
    });
    document.body.className = target.dataset.body || "skin-v2";
    if (target.dataset.title) document.title = target.dataset.title;
  };

  const show = (key) => {
    const target = byKey.get(key) || byKey.get("home");
    if (!target) return;
    paint(target);
    window.scrollTo({ top: 0, behavior: "auto" });
  };

  const currentKey = () => decodeURIComponent((location.hash || "").replace(/^#/, ""));

  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href^="#"]');
    if (!link) return;
    const key = decodeURIComponent(link.getAttribute("href").slice(1));
    if (!byKey.has(key)) return;
    event.preventDefault();
    if (currentKey() === key) show(key);
    else location.hash = key;
  });

  window.addEventListener("hashchange", () => {
    const key = currentKey();
    if (byKey.has(key)) show(key);
  });

  /* QSL / SSTV 年份筛选：各自限定在自己的页面区块里，互不影响 */
  Array.from(document.querySelectorAll(".filter-bar")).forEach((bar) => {
    if (bar.classList.contains("is-qso")) return;
    const page = bar.closest(".offline-page");
    const select = bar.querySelector("select");
    const count = bar.querySelector(".filter-summary");
    if (!page || !select || !count) return;
    const groups = Array.from(page.querySelectorAll(".year-group"));
    const template = bar.dataset.count || "{n}";
    select.addEventListener("change", () => {
      const year = select.value;
      let shown = 0;
      groups.forEach((group) => {
        const match = !year || group.dataset.year === year;
        group.hidden = !match;
        if (match) shown += group.querySelectorAll(".qsl-card, .sstv-card").length;
      });
      count.textContent = template.replace("{n}", shown);
    });
  });

  const initial = currentKey();
  show(byKey.has(initial) ? initial : "home");

  /* 带 #qsl 这类深链接打开时，浏览器会在 load 后再做一次锚点滚动，
     这里补一次，保证每次都从页面顶端开始。 */
  window.addEventListener("load", () => {
    const key = currentKey();
    show(byKey.has(key) ? key : "home");
  });
})();
"""

EXTRA_STYLE = """<style>
.offline-page[hidden] { display: none !important; }
</style>
"""


def _text(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _main_inner(html: str) -> str:
    match = re.search(r'<main id="main"[^>]*>\n(.*?)\n</main>', html, re.S)
    if not match:
        raise SystemExit("页面里找不到 <main> 内容")
    return match.group(1)


def _body_class(html: str) -> str:
    match = re.search(r"<body class=\"([^\"]*)\">", html)
    return match.group(1) if match else "skin-v2"


def _title(html: str) -> str:
    match = re.search(r"<title>(.*?)</title>", html, re.S)
    return html_lib.unescape(match.group(1)) if match else "BG5HLC"


def _rewrite_links(text: str) -> str:
    """把页面之间的相对链接换成单文件里的 hash 路由。"""

    def swap(match: re.Match) -> str:
        href = match.group(1)
        if href in PAGE_LINKS:
            return f'href="{PAGE_LINKS[href]}"'
        detail = re.fullmatch(r"(?:\.\./)?notes/([a-z0-9_-]+)\.html", href)
        if detail:
            return f'href="#note-{detail.group(1)}"'
        return match.group(0)

    return re.sub(r'href="([^"]+)"', swap, text)


def _section(key: str, tab: str, html: str, *, hidden: bool, used: set[str]) -> str:
    content = _rewrite_links(_main_inner(html))
    content = _uniquify_ids(content, key, used)
    title = _title(html)
    body = _body_class(html)
    return (
        f'<section class="wrap offline-page" id="{key}" data-page="{key}"'
        f' data-tab="{tab}" data-body="{html_lib.escape(body, quote=True)}"'
        f' data-title="{html_lib.escape(title, quote=True)}"'
        f'{" hidden" if hidden else ""}>{content}</section>'
    )


def _uniquify_ids(content: str, key: str, used: set[str]) -> str:
    """把页面拼到一起后重复的 id 加上页面前缀，label 的 for 一起改。

    例如首页里「最近的 QSL 卡片」区块也用了 id="qsl"，会和 QSL 页面撞车；
    QSL / SSTV 两个相册的 gallery-year 也一样。
    """
    page_keys = {page[0] for page in PAGES}
    renamed: dict[str, str] = {}

    def swap(match: re.Match) -> str:
        ident = match.group(1)
        if ident in used or ident in page_keys:
            new = f"{key}-{ident}"
            renamed[ident] = new
            return f'id="{new}"'
        return match.group(0)

    content = re.sub(r'\sid="([^"]+)"', swap, content)
    for old, new in renamed.items():
        for attr in ("for", "aria-controls", "aria-labelledby"):
            content = content.replace(f'{attr}="{old}"', f'{attr}="{new}"')
    used.update(re.findall(r'\sid="([^"]+)"', content))
    return content


def _build_sections(dist: Path) -> list[str]:
    sections: list[str] = []
    used: set[str] = set()
    for index, (key, name, _label) in enumerate(PAGES):
        sections.append(
            _section(key, key, _text(dist / name), hidden=index != 0, used=used)
        )

    for note in sorted((dist / "notes").glob("*.html")):
        sections.append(
            _section(f"note-{note.stem}", "notes", _text(note), hidden=True, used=used)
        )
    return sections


def _nav_html() -> str:
    items = []
    for index, (key, _name, label) in enumerate(PAGES):
        active = " is-active" if index == 0 else ""
        current = ' aria-current="page"' if index == 0 else ""
        items.append(
            f'<a class="nav-tab{active}" href="#{key}" data-nav="{key}"{current}>'
            f"{html_lib.escape(strings.tr('zh', label))}</a>"
        )
    return f'<nav class="nav-tabs" aria-label="nav">{"".join(items)}</nav>'


def _merged_qso_rows(demo_path: Path, real_path: Path) -> None:
    """真实日志排在演示数据前面，按 日期 + 时间 + 呼号 去重。"""

    def read(path: Path) -> tuple[list[str], list[dict]]:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            return list(reader.fieldnames or []), list(reader)

    demo_fields, demo_rows = read(demo_path)
    real_fields, real_rows = read(real_path)
    fields = list(dict.fromkeys(demo_fields + real_fields))
    if not fields:
        raise SystemExit("两个 CSV 都没有表头，无法导出")
    merged: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    for row in real_rows + demo_rows:
        key = (row.get("date", ""), row.get("time", ""), row.get("call", ""))
        if key in seen:
            continue
        seen.add(key)
        merged.append({field: row.get(field, "") for field in fields})
    with demo_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(merged)


def _patch_inlined_js(bundle: str) -> str:
    """单文件里年份筛选由路由脚本按页面区块接管，去掉站点 JS 的全局版本。"""
    start_marker = "/* ── 5. QSL / SSTV 年份筛选"
    end_marker = "/* ── 6. 通联筛选与排序"
    if start_marker not in bundle or end_marker not in bundle:
        raise SystemExit("站点 JS 结构变了：找不到年份筛选代码块")
    start = bundle.index(start_marker)
    end = bundle.index(end_marker, start)
    return bundle[:start] + bundle[end:]


def main() -> int:
    parser = argparse.ArgumentParser(description="导出全站单文件离线版 HTML")
    parser.add_argument("--out", default="bg5hlc-offline.html", help="输出文件名（默认 bg5hlc-offline.html）")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    demo_path = ROOT / "demo" / "qso.csv"
    real_path = ROOT / "data" / "qso.csv"
    backup = demo_path.read_bytes()

    try:
        _merged_qso_rows(demo_path, real_path)
        print("· 合并真实通联日志与演示数据，构建演示站点 …")
        build.main(ROOT, ["--demo"])

        dist = ROOT / "dist"
        qsl_html = _text(dist / "qsl.html")

        shell = _text(dist / "index.html")
        shell = re.sub(r'<link rel="alternate"[^>]*>', "", shell)
        shell = re.sub(r'<a class="lang-btn"[^>]*>.*?</a>', "", shell)
        shell = re.sub(r'\s*·\s*<a href="https://github\.com[^>]*>GitHub</a>', "", shell)
        shell = re.sub(r'<nav class="nav-tabs"[^>]*>.*?</nav>', _nav_html(), shell, count=1)
        shell = shell.replace('class="brand" href="index.html"', 'class="brand" href="#home"')

        lightbox = re.search(
            r'<div class="lightbox-v2" id="lightbox-v2" hidden>.*?</div>', qsl_html, re.S
        )
        if not lightbox:
            raise SystemExit("找不到灯箱结构")
        shell = shell.replace(
            '<script src="assets/js/site-v2.js',
            lightbox.group(0) + '\n<script src="assets/js/site-v2.js',
            1,
        )

        sections = "".join(_build_sections(dist))
        main_tag = re.search(r'<main id="main"[^>]*>\n.*?\n</main>', shell, re.S)
        if not main_tag:
            raise SystemExit("找不到 <main> 容器")
        shell = shell[: main_tag.start()] + f'<main id="main">{sections}</main>' + shell[main_tag.end():]

        shell = shell.replace("<!doctype html>\n", "<!doctype html>\n" + BANNER, 1)

        print("· 内联 CSS / JS / 字体 / 图片 …")
        bundle = export_design.inline_assets(shell, dist)
        bundle = _patch_inlined_js(bundle)
        bundle = bundle.replace(
            "</body>", EXTRA_STYLE + "<script>" + ROUTER + "</script>\n</body>", 1
        )

        OUT_DIR.mkdir(exist_ok=True)
        target = OUT_DIR / args.out
        target.write_text(bundle, encoding="utf-8")

        size_mb = target.stat().st_size / 1024 / 1024
        print(f"\n✓ 已导出：{target}")
        print(f"  体积：{size_mb:.1f} MB（页面、样式、脚本、字体、图片全部内联）")
        print("  双击打开：顶部导航切换页面，搜索 / 筛选 / 排序 / 灯箱 / 主题都能用。")
    finally:
        demo_path.write_bytes(backup)
        print("\n· 恢复真实内容构建 …")
        build.main(ROOT, [])

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
