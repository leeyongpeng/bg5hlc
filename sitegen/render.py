"""页面渲染：按语言生成单语页面。

中文站：/            英文站：/en/
每种语言只出现自己的文字，不再同屏双语。

视觉稿：preview/bg5hlc-v3.html（v3 皮肤）。本模块只负责把真实数据
（site.config.json / data/qso.csv / content/）填进这套版式。
"""

from __future__ import annotations

import html
import re
from datetime import datetime, timedelta, timezone

from . import __version__, data
from . import strings as S

TZ = timezone(timedelta(hours=8))

NAV = [
    ("index.html", "nav.home", "home"),
    ("qso.html", "nav.qso", "qso"),
    ("qsl.html", "nav.qsl", "qsl"),
    ("sstv.html", "nav.sstv", "sstv"),
    ("notes.html", "nav.notes", "notes"),
]

KICKERS = {
    "qso": "QSO LOGBOOK",
    "qsl": "QSL GALLERY",
    "sstv": "SLOW-SCAN TELEVISION",
    "notes": "SHACK NOTES",
    "station": "STATION",
    "notfound": "404",
}

ICONS = {
    "qso": '<svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"><path d="M4 7h16M4 12h16M4 17h10"/></svg>',
    "qsl": '<svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="6" width="18" height="12" rx="2"/><path d="M7 10h4M7 14h6"/><circle cx="17" cy="10.5" r="1.6"/></svg>',
    "sstv": '<svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="5" width="18" height="14" rx="2"/><circle cx="8.5" cy="10" r="1.6"/><path d="M21 16l-5-5-7 7"/></svg>',
    "notes": '<svg class="empty-icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"><path d="M6 3h9l4 4v14H6z"/><path d="M14 3v5h5M9 13h7M9 17h5"/></svg>',
    "wave": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round"><path d="M2 12h3l2-6 3 12 3-9 2 6h3l2-4h2"/></svg>',
    "sun": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round"><circle cx="12" cy="12" r="4.2"/><path d="M12 2.6v2.2M12 19.2v2.2M2.6 12h2.2M19.2 12h2.2M5.4 5.4l1.6 1.6M17 17l1.6 1.6M18.6 5.4L17 7M7 17l-1.6 1.6"/></svg>',
    "moon": '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round"><path d="M20 14.5A8.2 8.2 0 1 1 9.5 4a6.6 6.6 0 0 0 10.5 10.5z"/></svg>',
}

VIA_LABELS = {
    "卡片局": "BUREAU",
    "直寄": "DIRECT",
    "卡片局（bureau）": "BUREAU",
    "eqsl": "EQSL",
    "lotw": "LOTW",
    "bureau": "BUREAU",
    "direct": "DIRECT",
}


def esc(value) -> str:
    return html.escape("" if value is None else str(value), quote=True)


def t(lang: str, key: str) -> str:
    return S.tr(lang, key)


def url(prefix: str, path: str) -> str:
    """把站点内相对路径拼上当前页面前缀。"""
    if not path:
        return prefix or "./"
    return prefix + path


def page_url(lang: str, prefix: str, path: str) -> str:
    """站内页面链接：英文页保持在 /en/ 下，不跳回中文页。"""
    lang_root = "en/" if lang == "en" else ""
    return url(prefix, lang_root + path)


def via_label(raw: str) -> str:
    text = (raw or "").strip()
    return VIA_LABELS.get(text.lower(), VIA_LABELS.get(text, text.upper()))


def _with_unit(raw, unit: str) -> str:
    text = str(raw or "").strip()
    if not text:
        return ""
    if re.search(r"[a-zA-Z]", text):
        return text
    return f"{text} {unit}"


def _freq_parts(raw) -> tuple[str, str]:
    text = str(raw or "").strip()
    if not text:
        return "", ""
    match = re.search(r"([0-9]+(?:\.[0-9]+)?)\s*(MHz|kHz|GHz|Hz)?", text, re.I)
    if not match:
        return text, ""
    return match.group(1), (match.group(2) or "MHz")


def _rst(row: dict) -> str:
    sent, rcvd = row.get("rst_sent", ""), row.get("rst_rcvd", "")
    if sent and rcvd:
        return f'{esc(sent)}<span class="sep">/</span>{esc(rcvd)}'
    return esc(sent or rcvd)


def _qso_when(date_txt: str, time_txt: str, lang: str) -> str:
    """通联时间：CSV 里统一存 UTC，中文页面换算成北京时间显示。"""
    if not time_txt:
        return date_txt
    if date_txt:
        try:
            moment = datetime.strptime(f"{date_txt} {time_txt}", "%Y-%m-%d %H:%M")
        except ValueError:
            moment = None
        if moment:
            if lang == "zh":
                local = moment.replace(tzinfo=timezone.utc).astimezone(TZ)
                return f"{local:%Y-%m-%d} · {local:%H:%M} 北京时间"
            return f"{moment:%Y-%m-%d} · {moment:%H:%M} UTC"
    return " · ".join(x for x in (date_txt, time_txt) if x)


class Ctx:
    """一次构建里所有页面共享的数据。"""

    def __init__(self, cfg: dict, *, rows, stats, cards, sstv, notes, built_at: str, demo: bool):
        self.cfg = cfg
        self.rows = rows
        self.stats = stats
        self.cards = cards
        self.sstv = sstv
        self.notes = notes
        self.built_at = built_at
        self.demo = demo
        # 资源版本号：每次构建都会变，避免 CDN / 浏览器缓存旧样式
        self.build_id = re.sub(r"[^0-9]", "", built_at) or __version__

    def description(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("description_en") or self.cfg.get("description") or ""
        return self.cfg.get("description") or ""

    def tagline(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("tagline_en") or self.cfg.get("tagline") or ""
        return self.cfg.get("tagline") or ""

    def license(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("license_en") or self.cfg.get("license") or ""
        return self.cfg.get("license") or ""

    def country(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("country_en") or self.cfg.get("country") or ""
        return self.cfg.get("country") or ""

    def qth(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("qth_en") or self.cfg.get("qth") or ""
        return self.cfg.get("qth") or ""

    def qsl_address(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("qsl_address_en") or self.cfg.get("qsl_address") or ""
        return self.cfg.get("qsl_address") or ""

    def qsl_note(self, lang: str) -> str:
        if lang == "en":
            return self.cfg.get("qsl_via_en") or self.cfg.get("qsl_via") or ""
        return self.cfg.get("qsl_via") or ""

    def zone(self) -> str:
        """PM00 · CQ 24 · ITU 44"""
        cfg = self.cfg
        grid = cfg.get("grid", "")
        cq = cfg.get("cq_zone", "")
        itu = cfg.get("itu_zone", "")
        return " · ".join(
            x for x in (grid, f"CQ {cq}" if cq else "", f"ITU {itu}" if itu else "") if x
        )


# ── 版面 ─────────────────────────────────────────────────


def _header(ctx: Ctx, lang: str, active: str, prefix: str, page_path: str) -> str:
    cfg = ctx.cfg
    callsign = cfg.get("callsign", "")
    subtitle = " · ".join(
        x
        for x in ("HF / VHF", f"GRID {cfg.get('grid')}" if cfg.get("grid") else "", ctx.qth(lang))
        if x
    )
    items = []
    for href, key, key_active in NAV:
        cls = "nav-tab is-active" if active == key_active else "nav-tab"
        current = ' aria-current="page"' if active == key_active else ""
        items.append(
            f'<a class="{cls}" href="{page_url(lang, prefix, href)}"{current}>'
            f"{esc(t(lang, key))}</a>"
        )
    other = S.other(lang)
    switch_target = url(prefix, ("en/" if lang == "zh" else "") + page_path)
    switch_label = "EN" if lang == "zh" else "中文"
    theme_label = t(lang, "theme.v2_light")
    return (
        '<header class="site-header">'
        '<div class="wrap header-inner">'
        f'<a class="brand" href="{page_url(lang, prefix, "index.html")}" '
        f'aria-label="{esc(callsign)} — {esc(t(lang, "a11y.home"))}">'
        f'<span class="brand-badge" aria-hidden="true">{ICONS["wave"]}</span>'
        f'<span class="brand-title"><strong>{esc(callsign)}</strong>'
        f"<span>{esc(subtitle)}</span></span></a>"
        f'<nav class="nav-tabs" aria-label="{esc(t(lang, "a11y.nav"))}">{"".join(items)}</nav>'
        '<div class="header-actions">'
        f'<a class="lang-btn" href="{switch_target}" hreflang="{other}">{esc(switch_label)}</a>'
        '<button type="button" class="theme-btn" id="theme-toggle" '
        f'data-label-light="{esc(t(lang, "theme.v2_light"))}" '
        f'data-label-dark="{esc(t(lang, "theme.v2_dark"))}" '
        f'aria-label="{esc(theme_label)}">'
        f'<span class="theme-icon theme-icon-moon" aria-hidden="true">{ICONS["moon"]}</span>'
        f'<span class="theme-icon theme-icon-sun" aria-hidden="true">{ICONS["sun"]}</span>'
        "</button>"
        "</div></div></header>"
    )


def _lightbox(close_label: str) -> str:
    return (
        '<div class="lightbox-v2" id="lightbox-v2" hidden>'
        f'<button type="button" class="lightbox-v2-close" aria-label="{esc(close_label)}">×</button>'
        '<img id="lightbox-v2-img" alt="">'
        '<p class="lightbox-v2-cap" id="lightbox-v2-cap"></p>'
        "</div>"
    )


def layout(
    ctx: Ctx,
    lang: str,
    *,
    prefix: str,
    page_path: str,
    active: str,
    title: str,
    description: str,
    body: str,
    with_lightbox: bool = False,
) -> str:
    cfg = ctx.cfg
    callsign = cfg.get("callsign", "")
    lang_attr = "zh-CN" if lang == "zh" else "en"
    year = datetime.now(TZ).year
    close_label = "关闭" if lang == "zh" else "Close"

    demo_bar = ""
    if ctx.demo:
        demo_bar = f'<div class="demo-bar">{esc(t(lang, "misc.demo"))}</div>'

    alternates = ""
    if cfg.get("url"):
        base = cfg["url"].rstrip("/")
        alternates = (
            f'<link rel="alternate" hreflang="zh-CN" href="{esc(base + "/" + page_path)}">'
            f'<link rel="alternate" hreflang="en" href="{esc(base + "/en/" + page_path)}">'
        )

    footer_meta = f"<!-- built {esc(ctx.built_at)} · bg5hlc-sitegen {__version__} -->"
    return f"""<!doctype html>
{footer_meta}
<html lang="{lang_attr}" data-theme="light" data-theme-mode="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<meta name="color-scheme" content="light dark">
<meta name="theme-color" content="#f5f2eb">
<meta name="generator" content="bg5hlc-sitegen {__version__} · built {esc(ctx.built_at)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(callsign)}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
{alternates}
<link rel="icon" href="{url(prefix, "assets/favicon.svg")}" type="image/svg+xml">
<link rel="preload" href="{url(prefix, "assets/fonts/archivo-black-latin-400.woff2")}" as="font" type="font/woff2" crossorigin>
<link rel="preload" href="{url(prefix, "assets/fonts/space-grotesk-latin-var.woff2")}" as="font" type="font/woff2" crossorigin>
<script>
(function () {{
  var root = document.documentElement;
  var saved = null;
  try {{ saved = localStorage.getItem("bg5hlc-theme"); }} catch (e) {{}}
  var systemDark = window.matchMedia ? window.matchMedia("(prefers-color-scheme: dark)").matches : false;
  var mode = (saved === "light" || saved === "dark") ? saved : (systemDark ? "dark" : "light");
  root.setAttribute("data-theme", mode);
  root.setAttribute("data-theme-mode", mode);
}})();
</script>
<link rel="stylesheet" href="{url(prefix, "assets/css/site-v2.css")}?v={ctx.build_id}">
</head>
<body class="page-{esc(active)} skin-v2">
{demo_bar}
<a class="skip-link" href="#main">{esc(t(lang, "a11y.skip"))}</a>
{_header(ctx, lang, active, prefix, page_path)}
<main id="main" class="wrap">
{body}
</main>
<footer class="site-footer">
  <div class="wrap footer-inner">
    <span>© {year} <code>{esc(callsign)}</code> · Amateur Radio Station ({esc(ctx.qth(lang))} · {esc(cfg.get('grid', ''))})</span>
    <span><code>73 &amp; GOOD DX · PSE QSL VIA DIRECT</code> · {esc(t(lang, "footer.updated"))} {esc(ctx.built_at)}</span>
  </div>
</footer>
{_lightbox(close_label) if with_lightbox else ""}
<script src="{url(prefix, "assets/js/site-v2.js")}?v={ctx.build_id}" defer></script>
</body>
</html>
"""


def page_head(kicker: str, title: str, lead: str = "") -> str:
    lead_html = f'<p class="page-lead">{esc(lead)}</p>' if lead else ""
    return (
        '<div class="page-head">'
        f'<p class="kicker">{esc(kicker)}</p>'
        f'<h1 class="page-title">{esc(title)}</h1>'
        f"{lead_html}"
        "</div>"
    )


def empty_state(kind: str, title: str, lead: str, extra: str = "") -> str:
    icon = ICONS.get(kind, ICONS["qso"])
    return (
        '<div class="empty-v2">'
        f'<div class="empty-v2-icon" aria-hidden="true">{icon}</div>'
        f"<h2>{esc(title)}</h2><p>{esc(lead)}</p>{extra}"
        "</div>"
    )


# ── 首页 ─────────────────────────────────────────────────


def _spec(label: str, value: str) -> str:
    if not value:
        value = "—"
    return f"<div><span>{esc(label)}</span><strong>{esc(value)}</strong></div>"


def _terminal(lang: str) -> str:
    return (
        '<div class="ascii-terminal">'
        '<div class="terminal-header">'
        '<div class="terminal-dots"><i></i><i></i><i></i>'
        '<span style="margin-left:6px;">HF SKY-WAVE SIMULATOR · 7.030 MHz</span></div>'
        '<div class="terminal-actions">'
        '<button type="button" class="t-btn" id="ascii-speed" '
        f'data-slow="1.0x" data-fast="2.0x">1.0x</button>'
        f'<button type="button" class="t-btn" id="ascii-pause" '
        f'data-pause="{esc(t(lang, "home.v2_pause"))}" data-play="{esc(t(lang, "home.v2_play"))}">'
        f'{esc(t(lang, "home.v2_pause"))}</button>'
        f'<button type="button" class="t-btn" id="ascii-step">{esc(t(lang, "home.v2_step"))}</button>'
        "</div></div>"
        '<div class="ascii-viewport"><pre class="ascii-canvas" id="ascii-canvas"></pre></div>'
        '<div class="terminal-footer">'
        '<span id="ascii-status">01/16 · STANDBY · 7.030 MHz CW</span>'
        "<strong id=\"ascii-swr\">SWR 1.1:1 · RX</strong>"
        "</div></div>"
    )


def _qrz_url(ctx: Ctx) -> str:
    callsign = str(ctx.cfg.get("callsign") or "").strip().upper()
    return f"https://www.qrz.com/db/{callsign}" if callsign else "https://www.qrz.com/"


def _link_qrz(ctx: Ctx, text: str) -> str:
    """把文案里的 QRZ.com 变成外链，其余部分照常转义。"""
    url = esc(_qrz_url(ctx))
    pattern = re.compile(r"QRZ\.com", re.I)
    parts: list[str] = []
    last = 0
    for match in pattern.finditer(text):
        parts.append(esc(text[last:match.start()]))
        parts.append(
            f'<a href="{url}" target="_blank" rel="noopener">{esc(match.group(0))}</a>'
        )
        last = match.end()
    parts.append(esc(text[last:]))
    return "".join(parts)


def _contact_info_line(label: str, value_html: str) -> str:
    """QSL 联系卡里的一行：标签 + 已转义/已拼好的值。"""
    return (
        f'<div class="info-line"><span>{esc(label)}</span>'
        f"<strong>{value_html}</strong></div>"
    )


def _overview(ctx: Ctx, lang: str) -> str:
    cfg = ctx.cfg
    stats = ctx.stats
    zone = ctx.zone()

    modes = " / ".join(name for name, _count in stats["modes"][:5])
    qrz_link = (
        f'<a class="qsl-info-link" href="{esc(_qrz_url(ctx))}" '
        f'target="_blank" rel="noopener">QRZ.com</a>'
    )

    station = "".join(
        f'<div class="info-line"><span>{esc(label)}</span><strong>{value}</strong></div>'
        for label, value in (
            (t(lang, "home.v3_country"), esc(ctx.country(lang))),
            (t(lang, "op.grid"), esc(zone) or "—"),
            (t(lang, "home.v3_modes"), esc(modes) or "—"),
            (t(lang, "home.v3_qsl_info"), qrz_link),
        )
    )

    pills = "".join(
        f'<span class="s-pill">{esc(label)} <b>{esc(value)}</b></span>'
        for label, value in (
            (t(lang, "stat.total"), str(stats["total"])),
            (t(lang, "stat.dxcc_entity"), str(stats["dxcc"])),
            (t(lang, "stat.paper_qsl"), str(len(ctx.cards))),
            (t(lang, "stat.sstv_images"), str(len(ctx.sstv))),
        )
    )

    contact = ""
    recipient = str(cfg.get("callsign") or "").strip()
    if recipient:
        contact += _contact_info_line(t(lang, "home.qsl_recipient"), esc(recipient))
    phone = str(cfg.get("phone") or "").strip()
    if phone:
        contact += _contact_info_line(t(lang, "home.qsl_phone"), esc(phone))
    address = ctx.qsl_address(lang)
    if address:
        contact += _contact_info_line(t(lang, "home.qsl_address"), esc(address))
    email = str(cfg.get("email") or "").strip()
    if email:
        contact += _contact_info_line(t(lang, "home.qsl_email"), esc(email))

    return (
        f'<section class="console-strip" aria-label="{esc(t(lang, "home.v3_overview"))}">'
        '<div class="strip-card">'
        f'<div class="strip-head">{esc(t(lang, "home.v3_station"))} <span>STATION</span></div>'
        f'<div class="info-lines">{station}</div>'
        "</div>"
        '<div class="strip-card">'
        f'<div class="strip-head">{esc(t(lang, "home.v3_logbook"))} <span>LOGBOOK</span></div>'
        f'<div class="logbook-pills">{pills}</div>'
        "</div>"
        '<div class="strip-card">'
        f'<div class="strip-head">{esc(t(lang, "home.v3_contact"))} <span>QSL &amp; CONTACT</span></div>'
        '<div class="strip-card-body">'
        f'<div class="info-lines qsl-contact-lines">{contact}</div>'
        "</div></div>"
        "</section>"
    )


def _spec_table(rows: list[dict], lang: str, kind: str) -> str:
    if kind == "equipment":
        headers = (
            t(lang, "station.eq_col_model"),
            t(lang, "station.eq_col_band"),
            t(lang, "station.eq_col_note"),
        )
    else:
        headers = (
            t(lang, "station.ant_col_name"),
            t(lang, "station.ant_col_band"),
            t(lang, "station.ant_col_note"),
        )
    head = "<thead><tr>" + "".join(f'<th scope="col">{esc(h)}</th>' for h in headers) + "</tr></thead>"
    if not rows:
        return (
            f'<table class="spec-table">{head}<tbody><tr>'
            f'<td class="muted" colspan="3">{esc(t(lang, "station.empty_item"))}</td>'
            "</tr></tbody></table>"
        )
    body = "".join(
        "<tr>"
        f'<td class="spec-name">{esc(item.get("name", ""))}</td>'
        f'<td>{esc(item.get("role", ""))}</td>'
        f'<td class="muted">{esc(item.get("note", ""))}</td>'
        "</tr>"
        for item in rows
    )
    return f'<table class="spec-table">{head}<tbody>{body}</tbody></table>'


def _station_grid(ctx: Ctx, lang: str) -> str:
    cfg = ctx.cfg
    return (
        '<div class="station-grid">'
        '<div class="panel">'
        f'<h3 class="panel-title">{esc(t(lang, "station.equipment_v3"))}</h3>'
        f'{_spec_table(cfg.get("equipment") or [], lang, "equipment")}'
        "</div>"
        '<div class="panel">'
        f'<h3 class="panel-title">{esc(t(lang, "station.antennas_v3"))}</h3>'
        f'{_spec_table(cfg.get("antennas") or [], lang, "antennas")}'
        "</div>"
        "</div>"
    )


def _qsl_art(entry: dict) -> str:
    meta = entry["meta"]
    call = str(meta.get("call", "") or "")
    band = str(meta.get("band", "") or "")
    mode = str(meta.get("mode", "") or "").upper()
    sub = " · ".join(x for x in (band, mode) if x)
    return (
        '<div class="qsl-art-v2">'
        f'<span class="qsl-art-call">{esc(call or "QSL")}</span>'
        f'<span class="qsl-art-sub">{esc(sub)}</span>'
        '<span class="qsl-art-mark">QSL</span>'
        "</div>"
    )


def _qsl_card(entry: dict, lang: str, prefix: str, *, lightbox: bool = False) -> str:
    meta = entry["meta"]
    call = str(meta.get("call", "") or "")
    date_txt = entry["date"].isoformat() if entry["date"] else ""
    band = str(meta.get("band", "") or "")
    mode = str(meta.get("mode", "") or "").upper()
    via = via_label(str(meta.get("via", "") or ""))
    thumb = entry.get("thumb_url") or ""
    full = entry.get("image_url") or thumb
    target = page_url(lang, prefix, "qsl.html")

    if thumb:
        if lightbox and full:
            caption = " · ".join(x for x in (call, date_txt) if x)
            media = (
                f'<a class="qsl-media" href="{url(prefix, full)}" data-lightbox '
                f'data-caption="{esc(caption)}">'
                f'<img src="{url(prefix, thumb)}" alt="{esc(call)} QSL" loading="lazy" decoding="async">'
                "</a>"
            )
        else:
            media = (
                f'<a class="qsl-media" href="{target}">'
                f'<img src="{url(prefix, thumb)}" alt="{esc(call)} QSL" loading="lazy" decoding="async">'
                "</a>"
            )
    else:
        media = f'<a class="qsl-media" href="{target}">{_qsl_art(entry)}</a>'

    tags = ""
    if band:
        tags += f'<span class="qsl-tag is-band">{esc(band)}</span>'
    if mode:
        tags += f'<span class="qsl-tag is-mode">{esc(mode)}</span>'
    if via:
        tags += f'<span class="qsl-tag is-via">{esc(via)}</span>'

    summary = data.pick(entry, lang, "summary")
    summary_html = f'<p class="qsl-note">{esc(summary)}</p>' if summary else ""
    date_html = (
        f'<time class="qsl-date" datetime="{esc(date_txt)}">{esc(date_txt)}</time>'
        if date_txt
        else ""
    )
    return (
        '<article class="qsl-card">'
        f"{media}"
        '<div class="qsl-body">'
        f'<div class="qsl-head"><span class="qsl-call">{esc(call or "QSL")}</span>{date_html}</div>'
        f'<div class="qsl-tags">{tags}</div>{summary_html}'
        "</div></article>"
    )


def _qsl_empty(ctx: Ctx, lang: str) -> str:
    callsign = ctx.cfg.get("callsign", "QSL")
    return (
        '<div class="qsl-empty">'
        f'<div class="qsl-empty-art" aria-hidden="true"><span>{esc(callsign)}</span><small>QSL</small></div>'
        '<div class="qsl-empty-copy">'
        f'<h3>{esc(t(lang, "empty.qsl_title"))}</h3>'
        "</div></div>"
    )


def _home_qsl(ctx: Ctx, lang: str, prefix: str) -> str:
    cards = ctx.cards[:6]
    if cards:
        right = (
            f'<a class="text-link" href="{page_url(lang, prefix, "qsl.html")}">'
            f'{esc(S.fmt(lang, "home.v3_view_cards", n=len(ctx.cards)))} '
            '<span aria-hidden="true">→</span></a>'
        )
        hint = t(lang, "home.v3_qsl_hint")
        grid = f'<div class="qsl-grid">{"".join(_qsl_card(card, lang, prefix, lightbox=True) for card in cards)}</div>'
    else:
        right = ""
        hint = t(lang, "home.v2_qsl_lead")
        grid = _qsl_empty(ctx, lang)
    return (
        '<section class="section-block" id="home-qsl">'
        '<div class="section-bar">'
        '<div class="section-heading">'
        f'<h2>{esc(t(lang, "home.section_qsl"))}</h2><span>{esc(hint)}</span>'
        "</div>"
        f"{right}"
        "</div>"
        f"{grid}"
        "</section>"
    )


def page_home(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    cfg = ctx.cfg
    callsign = cfg.get("callsign", "")
    zone = ctx.zone()
    latest = ctx.rows[0] if ctx.rows else {}
    latest_text = " · ".join(
        x for x in (latest.get("call", ""), latest.get("date", "")) if x
    )
    monitor = str(cfg.get("monitor") or "").strip()

    specs = "".join(
        [
            _spec(t(lang, "home.v3_spec_qth"), ctx.qth(lang)),
            _spec(t(lang, "home.v3_spec_latest"), latest_text),
            _spec(t(lang, "home.v3_spec_monitor"), monitor),
            _spec(t(lang, "home.v3_spec_license"), ctx.license(lang)),
        ]
    )

    body = (
        '<section class="hero">'
        '<div class="hero-copy">'
        "<div>"
        '<div class="hero-top-row">'
        f'<div class="hero-status"><i class="pulse-dot"></i>{esc(t(lang, "home.v3_status"))}</div>'
        f'<span class="hero-qth-tag">{esc(zone)}</span>'
        "</div>"
        '<div class="hero-call-copy">'
        '<h1 class="hero-call">'
        f'<button type="button" class="hero-call-btn" id="copy-call-btn" '
        f'data-call="{esc(callsign)}" data-copied="{esc(t(lang, "home.v3_copied"))}" '
        f'aria-label="{esc(callsign)} · {esc(t(lang, "home.v3_copy"))}" '
        f'title="{esc(t(lang, "home.v3_copy"))}">{esc(callsign)}</button>'
        f'<span class="copy-toast" id="copy-toast" role="status" aria-live="polite"></span>'
        "</h1>"
        "</div>"
        f'<p class="hero-subtitle">{esc(ctx.tagline(lang))}</p>'
        "</div>"
        f'<div class="hero-specs">{specs}</div>'
        "</div>"
        f"{_terminal(lang)}"
        "</section>"
        f"{_overview(ctx, lang)}"
        '<section class="section-block" id="station">'
        '<div class="section-bar"><div class="section-heading">'
        f'<h2>{esc(t(lang, "home.station_gear"))}</h2><span>RIG &amp; ANTENNA</span>'
        "</div></div>"
        f"{_station_grid(ctx, lang)}"
        "</section>"
        f"{_home_qsl(ctx, lang, prefix)}"
    )

    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="home",
        title=f"{callsign} · {t(lang, 'home.v3_title')}",
        description=ctx.description(lang),
        body=body,
        with_lightbox=True,
    )


# ── 通联记录 ─────────────────────────────────────────────


def _repeater_cell(label: str, value: str) -> str:
    if not value:
        return ""
    return (
        f'<div class="repeater-cell"><span>{esc(label)}</span>'
        f"<strong>{esc(value)}</strong></div>"
    )


def _qso_detail(label: str, value: str) -> str:
    text = str(value or "").strip()
    if not text:
        return ""
    return (
        f'<div class="detail-row"><dt>{esc(label)}</dt>'
        f'<dd title="{esc(text)}">{esc(text)}</dd></div>'
    )


def _qso_card(row: dict, lang: str) -> str:
    call = row.get("call", "")
    date_txt = row.get("date", "")
    time_txt = row.get("time", "")
    band = row.get("band", "")
    mode = row.get("mode", "")

    freq_value, freq_unit = _freq_parts(row.get("freq", ""))
    freq_html = f"{esc(freq_value)}<small>{esc(freq_unit)}</small>" if freq_value else "—"
    rst_html = _rst(row) or "—"

    badges = ""
    if band:
        badges += f'<span class="badge badge-band">{esc(band)}</span>'
    if mode:
        badges += f'<span class="badge badge-mode">{esc(mode)}</span>'
    grid = row.get("grid", "")
    if grid:
        badges += f'<span class="badge badge-grid">{esc(grid)}</span>'

    # 与同一呼号的第几次通联：计数在数据层按 UTC 时间正序算好。
    seq_badge = ""
    seq = row.get("contact_seq") or 0
    if seq:
        label = S.fmt(lang, "qso.contact_seq", n=seq)
        total = row.get("contact_total") or seq
        if total > 1:
            hint = S.fmt(lang, "qso.contact_seq_hint", n=seq, total=total)
            tone = ""
        else:
            hint = t(lang, "qso.contact_first")
            tone = " is-first"
        seq_badge = (
            f'<span class="badge badge-count{tone}" title="{esc(hint)}">'
            f"{esc(label)}</span>"
        )

    when = _qso_when(date_txt, time_txt, lang)
    place = " · ".join(x for x in (row.get("dxcc", ""), row.get("qth", "")) if x)
    my_qth = row.get("my_qth", "")
    my_height = row.get("my_height", "")
    rig = row.get("rig", "")
    antenna = row.get("antenna", "")
    their_rig = row.get("their_rig", "")
    their_power = _with_unit(row.get("their_power", ""), "W")
    their_antenna = row.get("their_antenna", "")
    their_height = row.get("their_height", "")

    repeater_cells = "".join(
        item
        for item in (
            _repeater_cell("UPLINK", _with_unit(row.get("uplink", ""), "MHz")),
            _repeater_cell("DOWNLINK", _with_unit(row.get("freq", ""), "MHz")),
            _repeater_cell("OFFSET", _with_unit(row.get("offset", ""), "MHz")),
            _repeater_cell("CTCSS", _with_unit(row.get("ctcss", ""), "Hz")),
        )
        if item
    )
    repeater_html = (
        '<div class="qso-repeater">'
        '<div class="repeater-head">REPEATER</div>'
        f'<div class="repeater-grid">{repeater_cells}</div></div>'
        if repeater_cells
        else ""
    )

    my_station = "".join(
        item
        for item in (
            _qso_detail("QTH", my_qth),
            _qso_detail("RIG", rig),
            _qso_detail("PWR", _with_unit(row.get("power", ""), "W")),
            _qso_detail("ANT", antenna),
            _qso_detail("ALT", my_height),
        )
        if item
    )
    their_station = "".join(
        item
        for item in (
            _qso_detail("QTH", place),
            _qso_detail("RIG", their_rig),
            _qso_detail("PWR", their_power),
            _qso_detail("ANT", their_antenna),
            _qso_detail("ALT", their_height),
        )
        if item
    )
    my_block = (
        '<div class="station-block">'
        '<div class="station-label">MY STATION</div>'
        f'<dl class="qso-details">{my_station}</dl></div>'
        if my_station
        else ""
    )
    their_block = (
        '<div class="station-block">'
        '<div class="station-label">THEIR STATION</div>'
        f'<dl class="qso-details">{their_station}</dl></div>'
        if their_station
        else ""
    )
    stations_html = (
        f'<div class="qso-stations">{my_block}{their_block}</div>'
        if (my_block or their_block)
        else ""
    )

    notes = row.get("notes", "")
    note_html = f'<p class="qso-note">{esc(notes)}</p>' if notes else ""

    search = " ".join(
        [
            call, row.get("dxcc", ""), row.get("qth", ""), my_qth, my_height, rig, antenna,
            their_rig, row.get("their_power", ""), their_antenna, their_height, notes,
            grid, row.get("freq", ""), row.get("uplink", ""),
            row.get("offset", ""), row.get("ctcss", ""), row.get("power", ""),
            band, mode,
        ]
    ).lower()

    return (
        '<article class="qso-card" data-qso'
        f' data-search="{esc(search)}" data-band="{esc(band)}" data-mode="{esc(mode)}"'
        f' data-date="{esc(date_txt)}" data-time="{esc(time_txt)}" data-call="{esc(call)}">'
        '<div class="qso-top"><div class="qso-call-group">'
        f'<div class="qso-call-row"><span class="qso-call">{esc(call)}</span>{seq_badge}{badges}</div>'
        f'<span class="qso-time">{esc(when)}</span>'
        "</div>"
        '<div class="qso-metrics">'
        '<div class="metric-cell"><span class="metric-label">FREQUENCY</span>'
        f'<span class="metric-val is-freq">{freq_html}</span></div>'
        '<div class="metric-cell"><span class="metric-label">RST (S/R)</span>'
        f'<span class="metric-val">{rst_html}</span></div>'
        "</div></div>"
        f"{repeater_html}{stations_html}{note_html}"
        "</article>"
    )


def _qso_summary(stats: dict, lang: str) -> str:
    pills = "".join(
        f'<span class="s-pill">{esc(label)} <b>{esc(value)}</b></span>'
        for label, value in (
            (t(lang, "stat.qso"), str(stats["total"])),
            (t(lang, "stat.dxcc"), str(stats["dxcc"])),
            (t(lang, "stat.first"), stats["first"] or "—"),
            (t(lang, "stat.last"), stats["last"] or "—"),
        )
    )
    return f'<div class="qso-summary">{pills}</div>'


def _qso_filter_bar(rows: list[dict], lang: str) -> str:
    bands = sorted(
        {row["band"] for row in rows if row["band"]},
        key=lambda b: (data.BAND_LIST.index(b) if b in data.BAND_LIST else 99, b),
    )
    modes = sorted({row["mode"] for row in rows if row["mode"]})
    band_opts = "".join(f'<option value="{esc(b)}">{esc(b)}</option>' for b in bands)
    mode_opts = "".join(f'<option value="{esc(m)}">{esc(m)}</option>' for m in modes)
    sort_opts = "".join(
        f'<option value="{value}">{esc(t(lang, key))}</option>'
        for value, key in (
            ("date-desc", "sort.newest"),
            ("date-asc", "sort.oldest"),
            ("call", "sort.call"),
        )
    )
    template = t(lang, "filter.showing")
    initial = S.fmt(lang, "filter.showing", n=len(rows), total=len(rows))
    return (
        f'<div class="filter-bar is-qso" data-count="{esc(template)}">'
        f'<input type="search" class="filter-input" id="qso-search" '
        f'placeholder="{esc(t(lang, "filter.search"))}" autocomplete="off">'
        f'<select class="filter-select" id="qso-sort">{sort_opts}</select>'
        f'<select class="filter-select" id="qso-band">'
        f'<option value="">{esc(t(lang, "filter.all_bands"))}</option>{band_opts}</select>'
        f'<select class="filter-select" id="qso-mode">'
        f'<option value="">{esc(t(lang, "filter.all_modes"))}</option>{mode_opts}</select>'
        f'<span class="filter-summary" id="qso-count">{esc(initial)}</span>'
        "</div>"
    )


def page_qso(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    head = page_head(KICKERS["qso"], t(lang, "nav.qso"))

    if not ctx.rows:
        extra = (
            f'<p class="empty-hint-v2">{esc(t(lang, "empty.qso_hint"))}</p>'
            '<pre class="empty-code">date,time,call,freq,uplink,offset,ctcss,band,mode,rst_sent,rst_rcvd,power,dxcc,qth,my_qth,grid,rig,antenna,their_rig,their_power,their_antenna,their_height,my_height,notes\n'
            "2026-03-14,08:42,JA1KWF,14.270,,,,20m,SSB,59,59,100,Japan,Tokyo,Hangzhou,PM95,IC-7300,DP,,,,,,\"交换 QSL 卡片\"</pre>"
            f'<p class="empty-hint-v2">{esc(t(lang, "empty.qso_note"))}</p>'
        )
        content = empty_state(
            "qso", t(lang, "empty.qso_title"), t(lang, "empty.qso_lead"), extra
        )
    else:
        cards = "".join(_qso_card(row, lang) for row in ctx.rows)
        content = (
            f"{_qso_summary(ctx.stats, lang)}"
            f"{_qso_filter_bar(ctx.rows, lang)}"
            f'<div class="qso-grid" id="qso-grid">{cards}</div>'
        )

    body = head + f'<section class="section-block">{content}</section>'
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="qso",
        title=f"{t(lang, 'nav.qso')} — {ctx.cfg.get('callsign')}",
        description=t(lang, "page.qso_lead"),
        body=body,
    )


# ── QSL 卡片 ─────────────────────────────────────────────


def _year_toolbar(lang: str, years: list[str], total: int) -> str:
    year_opts = "".join(
        f'<option value="{esc(y)}">{esc(S.fmt(lang, "filter.year_value", y=y))}</option>'
        for y in years
    )
    template = t(lang, "filter.count_cards")
    return (
        f'<div class="filter-bar" data-count="{esc(template)}">'
        f'<select class="filter-select" id="gallery-year">'
        f'<option value="">{esc(t(lang, "filter.all_years"))}</option>{year_opts}</select>'
        f'<span class="filter-summary" id="gallery-count">'
        f'{esc(S.fmt(lang, "filter.count_cards", n=total))}</span>'
        "</div>"
    )


def page_qsl(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    head = page_head(KICKERS["qsl"], t(lang, "nav.qsl"))
    cards = ctx.cards

    if cards:
        years = sorted({str(item["date"].year) for item in cards if item["date"]}, reverse=True)
        toolbar = _year_toolbar(lang, years, len(cards))
        blocks = []
        for year, group in data.group_by_year(cards):
            grid = "".join(_qsl_card(item, lang, prefix, lightbox=True) for item in group)
            blocks.append(
                f'<section class="year-group" data-year="{esc(year)}">'
                f'<h2 class="year-title">{esc(year)}<small>{len(group)}</small></h2>'
                f'<div class="qsl-grid">{grid}</div></section>'
            )
        content = toolbar + "".join(blocks)
    else:
        content = _qsl_empty(ctx, lang).replace(
            'class="qsl-empty"', 'class="qsl-empty is-qsl-page"'
        )

    body = head + f'<section class="section-block">{content}</section>'
    title = t(lang, "nav.qsl")
    if cards:
        title = f"{title} ({len(cards)})"
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="qsl",
        title=f"{title} — {ctx.cfg.get('callsign')}",
        description=t(lang, "page.qsl_lead"),
        body=body,
        with_lightbox=True,
    )


# ── SSTV ─────────────────────────────────────────────────


def _sstv_card(entry: dict, lang: str, prefix: str) -> str:
    meta = entry["meta"]
    call = str(meta.get("call", "") or "")
    freq = str(meta.get("freq", "") or "")
    mode = str(meta.get("mode", "") or "")
    date_txt = entry["date"].isoformat() if entry["date"] else ""
    thumb = entry.get("thumb_url") or ""
    full = entry.get("image_url") or thumb

    caption = " · ".join(x for x in (call, freq, date_txt) if x)
    if thumb:
        screen_cls = "sstv-screen"
        media = (
            f'<a href="{url(prefix, full)}" data-lightbox data-caption="{esc(caption)}">'
            f'<img src="{url(prefix, thumb)}" alt="{esc((call + " " + mode).strip())}" '
            'loading="lazy" decoding="async"></a>'
        )
    else:
        screen_cls = "sstv-screen is-empty"
        media = "<span>SSTV</span>"

    mode_tag = f'<span class="sstv-mode-tag">{esc(mode)}</span>' if mode else ""
    freq_html = f"<span>{esc(freq)}</span>" if freq else ""
    date_html = f'<div class="sstv-meta">{esc(date_txt)}</div>' if date_txt else ""
    desc = data.pick(entry, lang, "note") or data.pick(entry, lang, "summary")
    desc_html = f'<p class="sstv-desc">{esc(desc)}</p>' if desc else ""

    return (
        '<article class="sstv-card">'
        f'<div class="{screen_cls}">{mode_tag}{media}</div>'
        '<div class="sstv-body">'
        f'<div class="sstv-head"><strong>{esc(call or "SSTV")}</strong>{freq_html}</div>'
        f"{date_html}{desc_html}"
        "</div></article>"
    )


def page_sstv(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    head = page_head(KICKERS["sstv"], t(lang, "page.sstv_title"))
    items = ctx.sstv

    if items:
        years = sorted({str(item["date"].year) for item in items if item["date"]}, reverse=True)
        toolbar = _year_toolbar(lang, years, len(items))
        blocks = []
        for year, group in data.group_by_year(items):
            grid = "".join(_sstv_card(item, lang, prefix) for item in group)
            blocks.append(
                f'<section class="year-group" data-year="{esc(year)}">'
                f'<h2 class="year-title">{esc(year)}<small>{len(group)}</small></h2>'
                f'<div class="sstv-grid">{grid}</div></section>'
            )
        content = toolbar + "".join(blocks)
    else:
        content = empty_state(
            "sstv",
            t(lang, "empty.sstv_title"),
            t(lang, "empty.sstv_lead"),
            extra=f'<p class="empty-hint-v2">{esc(t(lang, "empty.card_hint"))}</p>',
        )

    body = head + f'<section class="section-block">{content}</section>'
    title = t(lang, "page.sstv_title")
    if items:
        title = f"{title} ({len(items)})"
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="sstv",
        title=f"{title} — {ctx.cfg.get('callsign')}",
        description=t(lang, "page.sstv_lead"),
        body=body,
        with_lightbox=True,
    )


# ── 随笔 ─────────────────────────────────────────────────


def page_notes(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    head = page_head(KICKERS["notes"], t(lang, "page.notes_title"))

    if not ctx.notes:
        content = empty_state(
            "notes",
            t(lang, "empty.notes_title"),
            t(lang, "empty.notes_lead"),
            extra=f'<p class="empty-hint-v2">{esc(t(lang, "empty.notes_hint"))}</p>',
        )
    else:
        rows = []
        for item in ctx.notes:
            date_txt = item["date"].isoformat() if item["date"] else ""
            raw_tags = data.pick_meta(item, lang, "tags") or []
            tags = [raw_tags] if isinstance(raw_tags, str) else raw_tags
            tag_html = "".join(
                f'<span class="chip tag">{esc(str(tag))}</span>' for tag in tags
            )
            title = data.pick(item, lang, "title") or item["slug"]
            summary = data.pick(item, lang, "summary")
            rows.append(
                f'<li class="note-item"><a class="note-link" '
                f'href="{page_url(lang, prefix, "notes/" + item["slug"] + ".html")}">'
                f'<time class="note-date" datetime="{esc(date_txt)}">{esc(date_txt)}</time>'
                f'<span class="note-main"><span class="note-title">{esc(title)}</span>'
                f'<span class="note-sum">{esc(summary)}</span></span>'
                '<span class="note-arrow" aria-hidden="true">→</span></a>'
                f'<span class="note-tags">{tag_html}</span></li>'
            )
        content = f'<ul class="note-list">{"".join(rows)}</ul>'

    body = head + f'<section class="section-block">{content}</section>'
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="notes",
        title=f"{t(lang, 'page.notes_title')} — {ctx.cfg.get('callsign')}",
        description=t(lang, "page.notes_lead"),
        body=body,
    )


def page_note(ctx: Ctx, lang: str, prefix: str, page_path: str, item: dict) -> str:
    date_txt = item["date"].isoformat() if item["date"] else ""
    raw_tags = data.pick_meta(item, lang, "tags") or []
    tags = [raw_tags] if isinstance(raw_tags, str) else raw_tags
    tag_html = "".join(f'<span class="chip tag">{esc(str(tag))}</span>' for tag in tags)
    title = data.pick(item, lang, "title") or item["slug"]
    summary = data.pick(item, lang, "summary")
    body_html = data.pick(item, lang, "body_html")

    body = f"""
<article class="note-detail">
  <header class="note-head">
    <p class="kicker">NOTES</p>
    <h1 class="page-title">{esc(title)}</h1>
    <p class="note-meta"><time datetime="{esc(date_txt)}">{esc(date_txt)}</time>{tag_html}</p>
  </header>
  <div class="prose">{body_html}</div>
  <footer class="note-foot">
    <a class="link-arrow" href="{page_url(lang, prefix, "notes.html")}"><span aria-hidden="true">←</span>{esc(t(lang, "btn.back_notes"))}</a>
  </footer>
</article>
"""
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="notes",
        title=f"{title} — {ctx.cfg.get('callsign')}",
        description=summary or title,
        body=body,
    )


# ── 电台室 ───────────────────────────────────────────────


def page_station(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    cfg = ctx.cfg
    contact = ""
    if cfg.get("email"):
        contact += (
            f'<span class="filter-label">{esc(t(lang, "home.v3_email"))}</span>'
            f'<a class="btn-v2" href="mailto:{esc(cfg["email"])}">{esc(cfg["email"])}</a>'
        )
    if cfg.get("github"):
        contact += (
            f'<a class="btn-v2 btn-v2-ghost" href="{esc(cfg["github"])}" '
            'target="_blank" rel="noopener">GitHub</a>'
        )
    if not contact:
        contact = f'<span class="info-missing">{esc(t(lang, "station.empty_item"))}</span>'

    body = (
        page_head(KICKERS["station"], t(lang, "nav.station"), t(lang, "page.station_lead"))
        + '<section class="section-block">'
        + _station_grid(ctx, lang)
        + '<div class="panel">'
        + f'<h3 class="panel-title">{esc(t(lang, "station.contact"))}</h3>'
        + f'<p class="panel-text">{_link_qrz(ctx, ctx.qsl_note(lang))}</p>'
        + f'<p class="panel-text"><span class="filter-label">{esc(t(lang, "op.qsl_address"))}</span> '
        + f"{esc(ctx.qsl_address(lang))}</p>"
        + f'<div class="contact-actions">{contact}</div>'
        + "</div></section>"
    )
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="station",
        title=f"{t(lang, 'nav.station')} — {cfg.get('callsign')}",
        description=t(lang, "page.station_lead"),
        body=body,
    )


# ── 404 ──────────────────────────────────────────────────


def page_404(ctx: Ctx, lang: str, prefix: str, page_path: str) -> str:
    body = (
        '<section class="notfound-v2">'
        '<p class="kicker">404</p>'
        f'<h1 class="page-title">{esc(t(lang, "404.title"))}</h1>'
        f'<p class="page-lead">{esc(t(lang, "404.lead"))}</p>'
        f'<a class="btn-v2" href="{page_url(lang, prefix, "index.html")}">{esc(t(lang, "404.btn"))}</a>'
        "</section>"
    )
    return layout(
        ctx,
        lang,
        prefix=prefix,
        page_path=page_path,
        active="404",
        title=f"404 — {ctx.cfg.get('callsign')}",
        description=t(lang, "404.lead"),
        body=body,
    )
