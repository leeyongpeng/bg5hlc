"""数据层：通联日志与内容条目的读取、归一化和统计。

通联日志写在 `data/qso/` 下，一条通联一个 Markdown 文件：
frontmatter 放字段，frontmatter 下面的正文当作备注。

    ---
    date: 2026-03-14
    time: 08:42
    call: JA1KWF
    band: 20m
    mode: SSB
    ---
    交换 QSL 卡片

内容条目支持 `.en.md` 后缀的英文版本：

    content/qsl/ja1kwf.md      ← 中文
    content/qsl/ja1kwf.en.md   ← 英文（可选，缺字段就回退到中文）
"""

from __future__ import annotations

import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

from . import frontmatter, markdown

# 波段从低到高排列，界面上的色标也按这个顺序取色。
BAND_LIST = [
    "160m", "80m", "60m", "40m", "30m", "20m", "17m", "15m", "12m", "10m",
    "6m", "4m", "2m", "70cm", "23cm", "13cm",
]

# 统计时把 USB/LSB 归到 SSB，显示仍用原始值。
MODE_GROUPS = {"USB": "SSB", "LSB": "SSB", "PHONE": "SSB", "FT4": "FT8"}

# 模式标签配色分组（见 style.css 的 .mode-*）
MODE_CLASSES = {
    "SSB": "ssb", "USB": "ssb", "LSB": "ssb", "AM": "ssb",
    "CW": "cw",
    "FT8": "ft8", "FT4": "ft8", "JT65": "ft8", "WSPR": "ft8",
    "SSTV": "sstv",
    "FM": "fm",
    "RTTY": "rtty",
    "PSK31": "psk", "PSK63": "psk",
}

# 一条通联的字段顺序；写回 Markdown（导入工具 / 后续录入工具）时按这个顺序排。
QSO_FIELDS = (
    "date", "time", "call", "freq", "uplink", "offset", "ctcss", "band", "mode",
    "rst_sent", "rst_rcvd", "power", "dxcc", "qth", "my_qth", "grid",
    "rig", "antenna", "their_rig", "their_power", "their_antenna",
    "their_height", "my_height",
)

# 字段别名：英文旧表头、常见写法、中文键名都认。
FIELD_ALIASES = {
    "qso_date": "date",
    "date_utc": "date",
    "utc_date": "date",
    "time_on": "time",
    "utc": "time",
    "callsign": "call",
    "call_sign": "call",
    "frequency": "freq",
    "freq_mhz": "freq",
    "tx_freq": "freq",
    "downlink": "freq",
    "downlink_freq": "freq",
    "uplink": "uplink",
    "uplink_freq": "uplink",
    "uplink_mhz": "uplink",
    "offset": "offset",
    "freq_offset": "offset",
    "shift": "offset",
    "ctcss": "ctcss",
    "ctcss_tone": "ctcss",
    "tone": "ctcss",
    "freq_band": "band",
    "mode_type": "mode",
    "rst_tx": "rst_sent",
    "rstsent": "rst_sent",
    "rst_rx": "rst_rcvd",
    "rstrcvd": "rst_rcvd",
    "tx_power": "power",
    "power_w": "power",
    "pwr": "power",
    "watts": "power",
    "my_qth": "my_qth",
    "station_qth": "my_qth",
    "own_qth": "my_qth",
    "their_rig": "their_rig",
    "dx_rig": "their_rig",
    "other_rig": "their_rig",
    "their_power": "their_power",
    "dx_power": "their_power",
    "other_power": "their_power",
    "their_antenna": "their_antenna",
    "dx_antenna": "their_antenna",
    "other_antenna": "their_antenna",
    "their_height": "their_height",
    "their_alt": "their_height",
    "their_altitude": "their_height",
    "dx_height": "their_height",
    "other_height": "their_height",
    "my_height": "my_height",
    "my_alt": "my_height",
    "my_altitude": "my_height",
    "station_height": "my_height",
    "own_height": "my_height",
    "country": "dxcc",
    "gridsquare": "grid",
    "equipment": "rig",
    "radio": "rig",
    "transceiver": "rig",
    "tx": "rig",
    "antenna_type": "antenna",
    "ant": "antenna",
    "aerial": "antenna",
    "comment": "notes",
    "note": "notes",
    "remark": "notes",
    # 中文键名
    "日期": "date",
    "时间": "time",
    "呼号": "call",
    "频率": "freq",
    "下行": "freq",
    "下行频率": "freq",
    "上行": "uplink",
    "上行频率": "uplink",
    "频差": "offset",
    "亚音": "ctcss",
    "波段": "band",
    "模式": "mode",
    "发射报告": "rst_sent",
    "接收报告": "rst_rcvd",
    "功率": "power",
    "国家": "dxcc",
    "地点": "qth",
    "对方_qth": "qth",
    "对方qth": "qth",
    "对方地点": "qth",
    "本台_qth": "my_qth",
    "本台qth": "my_qth",
    "本台地点": "my_qth",
    "网格": "grid",
    "设备": "rig",
    "本台设备": "rig",
    "天线": "antenna",
    "本台天线": "antenna",
    "对方设备": "their_rig",
    "对方功率": "their_power",
    "对方天线": "their_antenna",
    "对方高度": "their_height",
    "本台高度": "my_height",
    "备注": "notes",
}


def _text(value) -> str:
    return ("" if value is None else str(value)).strip()


def parse_date(raw) -> date | None:
    text = _text(raw)
    if not text:
        return None
    for fmt in ("%Y-%m-%d", "%Y%m%d", "%Y/%m/%d", "%Y.%m.%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            continue
    return None


def normalize_time(raw) -> str:
    """把时间统一成 `HH:MM`。

    手写或旧日志可能写成 `9:52`、`09:52:00` 或纯数字 `0952`，
    统一补零，排序和「北京时间 / UTC」换算才不会被个别行漏掉。
    认不出来的原样返回，至少不会丢内容。
    """
    text = _text(raw).replace("：", ":")
    if not text:
        return ""
    match = re.fullmatch(r"(\d{1,2}):(\d{2})(?::\d{2}(?:\.\d+)?)?", text)
    if match:
        hour, minute = int(match.group(1)), int(match.group(2))
    elif re.fullmatch(r"\d{4}", text):
        hour, minute = int(text[:2]), int(text[2:])
    else:
        return text
    if hour > 23 or minute > 59:
        return text
    return f"{hour:02d}:{minute:02d}"


def normalize_band(raw) -> str:
    text = _text(raw).lower().replace(" ", "")
    if not text:
        return ""
    if text in BAND_LIST:
        return text
    if text.endswith("cm") or text.endswith("m"):
        return text
    if text.isdigit():
        return f"{text}m"
    return text


def normalize_mode(raw) -> str:
    text = _text(raw).upper()
    return MODE_GROUPS.get(text, text)


def canonical_row(raw: dict) -> dict:
    """把任意写法的字段名转成统一的规范字段，并补齐派生字段。"""
    row: dict[str, str] = {}
    for key, value in raw.items():
        name = _text(key).lower().replace(" ", "_")
        name = FIELD_ALIASES.get(name, name)
        if name and name not in row:
            row[name] = _text(value)

    parsed = parse_date(row.get("date"))
    row["date_obj"] = parsed
    row["date"] = parsed.isoformat() if parsed else _text(row.get("date"))
    row["time"] = normalize_time(row.get("time"))
    row["call"] = _text(row.get("call")).upper()
    row["band"] = normalize_band(row.get("band"))
    row["mode"] = _text(row.get("mode")).upper()
    row["mode_group"] = normalize_mode(row.get("mode"))
    row["rst_sent"] = _text(row.get("rst_sent"))
    row["rst_rcvd"] = _text(row.get("rst_rcvd"))
    row["freq"] = _text(row.get("freq"))
    row["uplink"] = _text(row.get("uplink"))
    row["offset"] = _text(row.get("offset"))
    row["ctcss"] = _text(row.get("ctcss"))
    row["power"] = _text(row.get("power"))
    row["dxcc"] = _text(row.get("dxcc"))
    row["qth"] = _text(row.get("qth"))
    row["my_qth"] = _text(row.get("my_qth"))
    row["grid"] = _text(row.get("grid"))
    row["rig"] = _text(row.get("rig"))
    row["antenna"] = _text(row.get("antenna"))
    row["their_rig"] = _text(row.get("their_rig"))
    row["their_power"] = _text(row.get("their_power"))
    row["their_antenna"] = _text(row.get("their_antenna"))
    row["their_height"] = _text(row.get("their_height"))
    row["my_height"] = _text(row.get("my_height"))
    row["notes"] = _text(row.get("notes"))
    return row


def _note_text(body: str) -> str:
    """frontmatter 下面的正文当作备注：压成一行，卡片上按纯文本显示。"""
    return " ".join(body.split())


def _yaml_value(value) -> str:
    """写回 frontmatter 时，给会被解析成列表/布尔的明文加引号。"""
    text = _text(value)
    if not text:
        return ""
    plain = text.lower() in ("true", "false", "yes", "no", "on", "off")
    listy = text.startswith("[") and text.endswith("]")
    if (plain or listy) and '"' not in text:
        return f'"{text}"'
    return text


def qso_markdown(row: dict) -> str:
    """把一条已归一化的通联写成 Markdown（导入工具用）。"""
    lines = ["---"]
    for field in QSO_FIELDS:
        value = _yaml_value(row.get(field))
        if value:
            lines.append(f"{field}: {value}")
    lines.append("---")
    notes = _text(row.get("notes"))
    if notes:
        lines.extend(["", notes])
    return "\n".join(lines) + "\n"


def load_qso(folder: Path) -> list[dict]:
    """读取 `data/qso/` 下的通联 Markdown；目录不存在时返回空列表。

    以 `_` 开头的文件是模板，会被跳过；缺少 call 或日期不认识的文件会
    打印一行提示后跳过，不影响其它记录。
    """
    if not folder.is_dir():
        return []

    rows: list[dict] = []
    for path in sorted(folder.glob("*.md")):
        if path.name.startswith("_"):
            continue
        try:
            raw = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            print(f"  ! 无法读取 {path.name}：{exc}")
            continue
        meta, body = frontmatter.parse(raw)
        row = canonical_row(meta)
        if not row["call"] or not row["date_obj"]:
            print(f"  ! 跳过 {path.name}：缺少 call 或 date，或日期格式不认识")
            continue
        if not row["notes"]:
            row["notes"] = _note_text(body)
        row["source"] = path.name
        rows.append(row)

    rows.sort(key=lambda r: (r["date_obj"], r["time"]), reverse=True)
    return number_contacts(rows)


def merge_rows(groups: list[list[dict]]) -> list[dict]:
    """合并几组已归一化的通联（真实日志 + 演示数据），按 日期+时间+呼号 去重。"""
    merged: list[dict] = []
    seen: set[tuple[str, str, str]] = set()
    for group in groups:
        for row in group:
            key = (row["date"], row["time"], row["call"])
            if key in seen:
                continue
            seen.add(key)
            merged.append(row)
    merged.sort(key=lambda r: (r["date_obj"] or date.min, r["time"]), reverse=True)
    return number_contacts(merged)


def number_contacts(rows: list[dict]) -> list[dict]:
    """标出「与同一呼号的第几次通联」，按时间正序数，1 表示第一次。

    结果写进每行的 contact_seq / contact_total，行本身的排列顺序不变。
    """
    totals = Counter(row["call"] for row in rows)
    seen: Counter[str] = Counter()
    for row in sorted(rows, key=lambda r: (r["date_obj"], r["time"])):
        call = row["call"]
        seen[call] += 1
        row["contact_seq"] = seen[call]
        row["contact_total"] = totals[call]
    return rows


def stats(rows: list[dict]) -> dict:
    """汇总首页与日志页要用到的所有数字。"""
    if not rows:
        today = date.today().replace(day=1)
        months = []
        cursor = today
        for _ in range(12):
            months.append((f"{cursor.year}-{cursor.month:02d}", 0))
            cursor = date(cursor.year - (cursor.month == 1), cursor.month - 1 or 12, 1)
        months.reverse()
        return {
            "total": 0, "dxcc": 0, "bands": [], "modes": [], "months": months,
            "first": "", "last": "", "band_count": 0, "dxcc_set": set(),
        }

    band_counter = Counter(row["band"] for row in rows if row["band"])
    mode_counter = Counter(row["mode_group"] or row["mode"] for row in rows if row["mode_group"] or row["mode"])
    dxcc_set = {row["dxcc"] for row in rows if row["dxcc"]}

    band_index = {band: i for i, band in enumerate(BAND_LIST)}
    bands = sorted(band_counter.items(), key=lambda kv: (band_index.get(kv[0], 99), -kv[1]))
    modes = sorted(mode_counter.items(), key=lambda kv: (-kv[1], kv[0]))

    dates = [row["date_obj"] for row in rows if row["date_obj"]]
    first, last = min(dates), max(dates)

    end = last.replace(day=1)
    month_keys: list[str] = []
    cursor = end
    for _ in range(12):
        month_keys.append(f"{cursor.year}-{cursor.month:02d}")
        cursor = date(cursor.year - (cursor.month == 1), cursor.month - 1 or 12, 1)
    month_keys.reverse()
    month_counter = Counter(row["date"][:7] for row in rows if row["date"])
    months = [(key, month_counter.get(key, 0)) for key in month_keys]

    return {
        "total": len(rows),
        "dxcc": len(dxcc_set),
        "dxcc_set": dxcc_set,
        "bands": bands,
        "modes": modes,
        "months": months,
        "first": first.isoformat(),
        "last": last.isoformat(),
        "band_count": len(band_counter),
    }


# ── 内容条目 ─────────────────────────────────────────────


def _variant(meta: dict, body: str) -> dict:
    return {
        "title": _text(meta.get("title")),
        "summary": _text(meta.get("summary")) or markdown.plain(body, 120),
        "note": _text(meta.get("note")),
        "body_html": markdown.render(body),
        "meta": meta,
    }


def load_entries(folder: Path) -> list[dict]:
    """读取 content/qsl、content/sstv、content/notes 下的条目，中英版本合并成一条。

    以 `_` 开头的文件是模板/草稿，会被跳过；`xxx.en.md` 是 xxx.md 的英文版本。
    """
    groups: dict[str, dict[str, dict]] = {}

    if not folder.is_dir():
        return []

    for path in sorted(folder.glob("*.md")):
        if path.name.startswith("_"):
            continue
        stem = path.stem
        if stem.endswith(".en"):
            lang, slug = "en", stem[:-3]
        else:
            lang, slug = "zh", stem
        try:
            raw = path.read_text(encoding="utf-8-sig")
        except OSError as exc:
            print(f"  ! 无法读取 {path.name}：{exc}")
            continue
        meta, body = frontmatter.parse(raw)
        groups.setdefault(slug, {})[lang] = _variant(meta, body)

    entries: list[dict] = []
    for slug, variants in groups.items():
        primary = variants.get("zh") or variants.get("en") or {}
        # 语言无关的字段（call / band / mode / via / freq / image）两边互补
        meta: dict = {}
        for lang in ("en", "zh"):
            meta.update({k: v for k, v in (variants.get(lang, {}).get("meta") or {}).items() if k not in meta})
        parsed = parse_date(meta.get("date"))
        entries.append(
            {
                "slug": slug,
                "date": parsed,
                "meta": meta,
                "variants": variants,
                "is_placeholder": slug.lower().startswith("sample"),
                "image_name": _text(meta.get("image")),
                "image_url": "",
                "thumb_url": "",
            }
        )

    entries.sort(key=lambda item: (item["date"] or date.min), reverse=True)
    return entries


def pick(entry: dict, lang: str, field: str, default: str = "") -> str:
    """取某语言的字段，缺了回退到另一种语言。"""
    variants = entry.get("variants") or {}
    current = variants.get(lang) or {}
    value = current.get(field)
    if value:
        return value
    fallback = variants.get("zh") or variants.get("en") or {}
    return fallback.get(field) or default


def pick_meta(entry: dict, lang: str, field: str, default=None):
    """取某语言 frontmatter 里的字段（例如 tags），缺了回退到另一种语言。"""
    variants = entry.get("variants") or {}
    value = ((variants.get(lang) or {}).get("meta") or {}).get(field)
    if value:
        return value
    fallback = variants.get("zh") or variants.get("en") or {}
    return ((fallback.get("meta") or {}).get(field)) or default


def group_by_year(items: list[dict]) -> list[tuple[str, list[dict]]]:
    buckets: dict[str, list[dict]] = {}
    for item in items:
        key = str(item["date"].year) if item["date"] else "—"
        buckets.setdefault(key, []).append(item)
    return sorted(buckets.items(), key=lambda kv: kv[0], reverse=True)
