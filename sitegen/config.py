"""读取并规范化 site.md（站点信息 + 设备 / 天线表）。

呼号、简介、QTH、执照、联系方式、QSL 政策写在根目录 `site.md` 的
frontmatter 里；设备和天线写在正文的两张 Markdown 表格里。
改这些内容不需要碰任何模板代码。
"""

from __future__ import annotations

import re
from pathlib import Path

from . import frontmatter

DEFAULTS: dict = {
    "callsign": "BG5HLC",
    "operator": "",
    "tagline": "业余无线电 · HF / VHF · QSL via direct",
    "tagline_en": "",
    "description": "记录我的业余无线电通联、收到的 QSL 卡片、SSTV 图像与设备笔记。",
    "description_en": "",
    "country": "",
    "country_en": "",
    "qth": "",
    "qth_en": "",
    "grid": "",
    "cq_zone": "",
    "itu_zone": "",
    "license": "",
    "license_en": "",
    "email": "",
    "phone": "",
    "monitor": "",
    "qsl_address": "",
    "qsl_address_en": "",
    "github": "",
    "url": "",
    "since": "",
    "qsl_via": "",
    "qsl_via_en": "",
    "equipment": [],
    "antennas": [],
    "bands": [],
}

# 英文页缺字段时用中文配置兜底，这里只列出需要单独提供英文的项。
EN_PAIRS = ("tagline", "description", "license", "qsl_via", "country", "qth", "qsl_address")

_HEADING = re.compile(r"^#{1,6}\s+(.*)$")
_SEPARATOR = re.compile(r":?-{3,}:?")


def _cells(line: str) -> list[str]:
    """把 `| A | B |` 切成 ["A", "B"]。"""
    text = line.strip()
    if text.startswith("|"):
        text = text[1:]
    if text.endswith("|"):
        text = text[:-1]
    return [cell.strip() for cell in text.split("|")]


def _is_separator(cells: list[str]) -> bool:
    filled = [cell for cell in cells if cell]
    return bool(filled) and all(_SEPARATOR.fullmatch(cell) for cell in filled)


def _tables(body: str) -> list[tuple[str, list[list[str]]]]:
    """按小标题找出正文里的 Markdown 表格，返回 [(标题, 表格行), ...]。"""
    tables: list[tuple[str, list[list[str]]]] = []
    heading = ""
    lines = body.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        match = _HEADING.match(line)
        if match:
            heading = match.group(1).strip()
            index += 1
            continue
        if line.startswith("|"):
            block: list[list[str]] = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                block.append(_cells(lines[index]))
                index += 1
            tables.append((heading, block))
            continue
        index += 1
    return tables


def _table_rows(block: list[list[str]]) -> list[list[str]]:
    """去掉表头与分隔行，只留数据行。"""
    separator = next((i for i, cells in enumerate(block) if _is_separator(cells)), None)
    if separator is None:
        return block
    return block[separator + 1:]


def _items(body: str) -> tuple[list[dict], list[dict]]:
    """从正文里读出设备表和天线表。表格第一列名称、第二列用途、第三列备注。"""
    equipment: list[dict] = []
    antennas: list[dict] = []

    for heading, block in _tables(body):
        title = heading.lower()
        if any(key in title for key in ("天线", "天馈", "antenna", "aerial")):
            target = antennas
        elif any(key in title for key in ("设备", "equipment", "rig", "电台")):
            target = equipment
        else:
            continue
        for cells in _table_rows(block):
            cells = cells + [""] * (3 - len(cells))
            if not any(cells):
                continue
            target.append({"name": cells[0], "role": cells[1], "note": cells[2]})

    return equipment, antennas


def load(root: Path) -> dict:
    """读取 <root>/site.md，缺失的字段用默认值补齐。"""
    path = root / "site.md"
    if not path.is_file():
        raise SystemExit("找不到 site.md：呼号、简介、设备、天线、联系方式都写在根目录的 site.md 里。")

    meta, body = frontmatter.parse(path.read_text(encoding="utf-8-sig"))
    if not meta:
        raise SystemExit("site.md 缺少 frontmatter：文件要以 --- 开头，一行一个字段，再用 --- 结束。")

    cfg = dict(DEFAULTS)
    cfg.update(meta)
    cfg["equipment"], cfg["antennas"] = _items(body)

    # 统一去掉字符串两端空白，避免手写配置时多出来的空格影响显示。
    for key, value in list(cfg.items()):
        if isinstance(value, str):
            cfg[key] = value.strip()

    cfg["url"] = str(cfg.get("url") or "").rstrip("/")
    cfg["callsign"] = cfg["callsign"] or "N0CALL"
    cfg["site_name"] = cfg.get("site_name") or cfg["callsign"]
    return cfg


def absolute_url(cfg: dict, path: str) -> str:
    """把站内相对路径拼成绝对地址；没配置 url 时返回空串。"""
    if not cfg.get("url"):
        return ""
    return f"{cfg['url']}/{path.lstrip('/')}"
