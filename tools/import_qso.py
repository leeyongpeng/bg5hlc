#!/usr/bin/env python3
"""把 CSV 通联日志（Excel / 日志软件导出）转换成 data/qso/*.md。

只在迁移旧日志或从 Excel 批量导入时用；平时直接写 .md 即可。

列名认 README 里的英文名，也认常见别名（callsign、qso_date、呼号、日期…），
日期支持 2026-03-14 / 2026/03/14 / 20260314 几种写法。

用法：
    python tools/import_qso.py old-log.csv
    python tools/import_qso.py old-log.csv --out data/qso --force
"""

from __future__ import annotations

import argparse
import csv
import io
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from sitegen import data  # noqa: E402


def _read_text(path: Path) -> str:
    """先按 UTF-8（可带 BOM），失败再按 GB18030（Excel 中文版的默认编码）。"""
    raw = path.read_bytes()
    try:
        return raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return raw.decode("gb18030")


def _slug(row: dict) -> str:
    call = re.sub(r"[^0-9A-Za-z]+", "-", row["call"]).strip("-").lower() or "qso"
    clock = row["time"].replace(":", "")
    return f"{row['date']}-{clock}-{call}" if clock else f"{row['date']}-{call}"


def _target(out: Path, slug: str, content: str, force: bool) -> tuple[Path, bool]:
    """返回 (写入路径, 是否已存在同样内容)。"""
    target = out / f"{slug}.md"
    index = 2
    while target.exists():
        if not force and target.read_text(encoding="utf-8-sig") == content:
            return target, True
        if force and index == 2:
            return target, False
        target = out / f"{slug}-{index}.md"
        index += 1
    return target, False


def main() -> int:
    parser = argparse.ArgumentParser(description="把 CSV 通联日志转换成 data/qso/*.md")
    parser.add_argument("source", help="CSV 文件路径")
    parser.add_argument("--out", default="data/qso", help="输出目录（默认 data/qso）")
    parser.add_argument("--force", action="store_true", help="同名文件直接覆盖")
    args = parser.parse_args()

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    source = Path(args.source)
    if not source.is_file():
        raise SystemExit(f"找不到文件：{source}")
    out = Path(args.out)
    if not out.is_absolute():
        out = ROOT / out
    out.mkdir(parents=True, exist_ok=True)

    reader = csv.DictReader(io.StringIO(_read_text(source), newline=""))
    if not reader.fieldnames:
        raise SystemExit("CSV 没有表头，不知道每列是什么字段")

    written = skipped = 0
    for raw in reader:
        if not any((value or "").strip() for value in raw.values()):
            continue
        row = data.canonical_row(raw)
        if not row["call"] or not row["date_obj"]:
            print(f"  ! 跳过一行（缺少 call 或 date）：{raw}")
            skipped += 1
            continue
        content = data.qso_markdown(row)
        target, duplicated = _target(out, _slug(row), content, args.force)
        if duplicated:
            skipped += 1
            continue
        target.write_text(content, encoding="utf-8")
        print(f"  + {target.relative_to(ROOT) if target.is_relative_to(ROOT) else target}")
        written += 1

    print(f"\n✓ 完成：写入 {written} 条，跳过 {skipped} 条 → {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
