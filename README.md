# BG5HLC · 个人业余无线电主页

呼号 **BG5HLC** 的静态站点：通联记录、QSL 卡片、SSTV 相册、随笔、电台室。

- 线上地址：<https://leeyongpeng.github.io/bg5hlc/>（中文）· <https://leeyongpeng.github.io/bg5hlc/en/>（English）
- 技术栈：Python 标准库（零第三方依赖）+ GitHub Pages + GitHub Actions
- 工作流：本地写内容 → `git push` → Actions 自动构建 → 刷新网页即更新

> 产品设计与功能规划见 [docs/网站策划.md](docs/网站策划.md)。

---

## 一、快速开始

```powershell
# 本地预览（改完内容刷新浏览器即可）
python build.py --serve

# 用演示数据预览（网站还没有真实内容时，先看看长什么样）
python build.py --demo --serve
```

打开 <http://127.0.0.1:8080>。构建产物在 `dist/`，不提交到仓库。

要求：Python 3.10+，不装任何包也能跑。装了 Pillow 会自动生成缩略图（可选）：

```powershell
python -m pip install pillow
```

---

## 二、目录结构

```
.
├── site.md                 # 站点信息：呼号、简介、QTH、设备、天线、联系方式
├── data/
│   └── qso/                # 通联记录：一条通联一个 .md
├── content/
│   ├── qsl/                # QSL 卡片：一个 .md + 一张图
│   ├── sstv/               # SSTV 图像：一个 .md + 一张图
│   └── notes/              # 随笔
├── assets/                 # CSS / JS / favicon（site-v2.css = 当前；style.css = 旧版遗留）
├── demo/                   # 演示数据，只在 --demo 时使用
├── sitegen/                # 生成器源码
├── build.py                # 入口
└── dist/                   # 构建产物（不入库）
    ├── *.html              # 中文
    └── en/*.html           # 英文
```

`content/` 和 `data/qso/` 下以 `_` 开头的文件是模板，不会被发布。

---

## 三、语言与主题

### 3.1 中英切换

站点不是同屏双语，而是**两套独立页面**：

| 地址 | 语言 |
|---|---|
| `/`、`/qso.html`、`/qsl.html` … | 中文 |
| `/en/`、`/en/qso.html` … | English |

右上角的 `English` / `中文` 按钮会跳到当前页面的另一种语言版本，链接是自动算好的，不用手写。

内容也一样：给某个条目再建一个同名的 `.en.md`，英文页就会用它。

```
content/qsl/ja1kwf.md        ← 中文正文
content/qsl/ja1kwf.en.md     ← 英文正文（可选）
content/notes/pota-2026.md
content/notes/pota-2026.en.md
```

`.en.md` 里没写的字段（call、date、band、image、tags…）会自动回退到中文版本，所以英文文件通常只需要写一段英文正文，最多再补个 `title` / `summary` / `tags`。

界面文案（导航、按钮、空状态）在 `sitegen/strings.py` 里集中维护，每条都是 `(中文, 英文)` 一对。

### 3.2 日夜主题

全站使用 v3 清爽皮肤：`assets/css/site-v2.css` + `assets/js/site-v2.js`。版式来自设计稿 `preview/bg5hlc-v3.html`，页面结构是多页站点（设计稿是它的单文件演示版）。

右上角是**太阳 / 月亮图标按钮**，切换浅色 / 深色；选择存在浏览器 `localStorage` 的 `bg5hlc-theme` 里，没有手动选择时跟随系统。按钮本身不显示文字，只在 `aria-label` 里保留读屏提示。

配色在 `assets/css/site-v2.css` 顶部，两套主题各一组：

```css
html[data-theme="light"] { --bg: #f5f2eb; --brand: #1f4e36; --accent: #d46213; … }
html[data-theme="dark"]  { --bg: #0e1311; --brand: #58b37f; --accent: #f3923f; … }
```

> `assets/css/style.css` 和 `assets/js/app.js` 是上一版纸张风的遗留文件，页面已不再加载，保留仅作参考。

### 3.3 首页结构

- 顶部：呼号 + 导航 tab + `English` + 日夜切换；
- 首屏左侧：`QRV · ON AIR` 状态条（右侧显示今日 / 累计独立访客，用 Abacus 统计）、呼号（点击呼号即可复制）、标语，以及所在地 / QTH、最近通联、常守频率、操作证书；
- 首屏右侧是 QRZ 日志状态卡片（QRZ.com 实时 iframe，需要联网）；
- 呼号卡内还列出 QSL 收件人、联系方式、收件地址和邮箱；
- 设备与天线：首页直接展示设备和天线表（导航里的「电台室」tab 已移除，`station.html` 仍保留为直达页）；
- 最新交换 QSL 卡片：最多 6 张，按时间倒序；有图显示大图，没图用 CSS 画卡面；点开可看灯箱大图；
- 页脚：呼号、QTH、73 标语和最后更新时间（同时写在 HTML 注释和 `<meta name="generator">` 里）。

### 3.4 字体

`Archivo Black`（标题）和 `Space Grotesk`（正文）是**自托管**的，放在 `assets/fonts/`，不依赖 Google Fonts——国内访问不会被字体域名拖慢或卡住。中文仍然用系统字体（苹方 / 微软雅黑）。

换字体：把 woff2 放进 `assets/fonts/`，改 `assets/css/site-v2.css` 顶部的 `@font-face` 和 `--display` / `--sans` 变量。

---

## 四、怎么加内容

### 4.1 通联记录

一条通联一个 Markdown 文件，放在 `data/qso/` 下。最省事的做法是复制 `data/qso/_template.md`，改文件名（建议 `日期-时间-呼号.md`，例如 `2026-03-14-0842-ja1kwf.md`），再改字段：

```markdown
---
date: 2026-03-14
time: 08:42
call: JA1KWF
freq: 14.270
band: 20m
mode: SSB
rst_sent: "59"
rst_rcvd: "59"
power: 100
dxcc: Japan
qth: Tokyo
my_qth: Hangzhou
grid: PM95
rig: IC-7300
antenna: 20m 偶极
---

交换 QSL 卡片
```

字段写在两条 `---` 之间，一行一个；`---` 下面的正文是备注（显示在卡片底部，纯文本）。用不到的字段整行删掉，不用留空。字段说明：

| 字段 | 必填 | 说明 | 示例 |
|---|---|---|---|
| `date` | ✓ | 北京时间日期 | `2026-03-14` |
| `time` | | 北京时间开始时间 | `08:42` |
| `call` | ✓ | 对方呼号 | `JA1KWF` |
| `freq` | | QSO 频率 / 中继下行频率（不带单位按 MHz） | `14.270` / `145.400` |
| `uplink` | | 中继上行频率（MHz） | `144.800` |
| `offset` | | 中继频差（MHz） | `-0.6` |
| `ctcss` | | 发射亚音（Hz） | `107.2` |
| `band` | ✓ | 波段 | `20m` / `70cm` |
| `mode` | ✓ | 模式 | `SSB` / `FT8` / `CW` / `FM` / `SSTV` |
| `rst_sent` / `rst_rcvd` | | 收发信号报告 | `59` / `579` |
| `power` | | 本台功率（W） | `100` / `5` |
| `dxcc` | | DXCC 实体 | `Japan` |
| `qth` | | 对方 QTH | `Tokyo` |
| `my_qth` | | 本台 QTH | `Hangzhou` |
| `grid` | | 网格 | `PM95` |
| `rig` | | 本台设备（可留空） | `IC-7300` |
| `antenna` | | 本台天线（可留空） | `20m 偶极` |
| `their_rig` | | 对方设备（可留空） | `FT-7500 车台` |
| `their_power` | | 对方功率（W，可留空） | `8` |
| `their_antenna` | | 对方天线（可留空） | `八木天线` |
| `their_height` | | 对方天线架设高度 / 楼层（可留空） | `四楼` / `20m` |
| `my_height` | | 本台天线架设高度 / 楼层（可留空） | `六楼` |
| `notes` | | 备注（也可以直接写在 frontmatter 下面） | `交换 QSL 卡片` |

通联记录页把每条通联渲染成一张卡片：呼号右侧是频率和 RST 读数，中继参数（上行 / 下行 / 频差 / 亚音）单独一块，本台和对方的 QTH / 设备 / 功率 / 天线 / 架设高度分两栏展示；备注（正文或 `notes`）显示在卡片底部。呼号旁边还会标出**这是与该呼号的第几次通联**（按时间正序计数，鼠标悬停可看到累计次数）。中文页面显示北京时间（填表时的时间，标注「北京时间」），英文页面自动换算成 UTC。支持搜索、波段/模式筛选和排序；首页不再放通联列表，只有个人信息和 QSL 展示。

注意：

- 时间统一用**北京时间**（UTC+8）填写，中文页面原样显示并标注「北京时间」，英文页面自动换算成 UTC（跨零点时日期一起变）；
- 文件名随便取，只要不重复；建议用 `日期-时间-呼号.md`，方便自己找；
- 日期支持 `2026-03-14`、`2026/03/14`、`20260314` 几种写法；
- 中继信息填 `uplink`、`offset`、`ctcss`，不要塞进备注；
- 本台设备填 `rig` / `antenna`，本台架设高度填 `my_height`（如 `六楼`）；对方设备填 `their_rig` / `their_power` / `their_antenna`，对方架设高度填 `their_height`（如 `四楼`）。两栏都会显示 `ALT` 一行；
- 字段名也可以用中文（`日期`、`呼号`、`频率`、`波段`、`模式`、`备注`…），两种写法都认；
- 如果旧日志还在 Excel / CSV 里，先跑一次 `python tools/import_qso.py 旧日志.csv`，会自动转成 `data/qso/*.md`。

### 4.2 QSL 卡片

1. 卡片拍照/扫描后放进 `content/qsl/`，建议长边 ≤ 1600px、单张 ≤ 300KB；
2. 复制 `content/qsl/_template.md` 改名（例如 `2026-03-14-ja1kwf.md`），填字段：

```yaml
---
call: JA1KWF
date: 2026-03-14
band: 20m
mode: SSB
via: 卡片局          # 卡片局 / 直寄 / eQSL / LoTW
image: ja1kwf.jpg    # 与 .md 同目录的图片文件名
---
卡片背后的故事，支持 Markdown。
```

### 4.3 SSTV 图像

模板是 `content/sstv/_template.md`：

```yaml
---
call: JA1KWF
date: 2026-06-21
freq: 14.230 MHz
mode: Scottie 1
image: ja1kwf-scottie.jpg
note: 20m 段收到的第一张。
---
```

### 4.4 随笔

复制 `content/notes/_template.md`：

```yaml
---
title: 周末在江边架台
date: 2026-09-13
tags: [POTA, 便携]
summary: 列表页显示的摘要。
---
正文用 Markdown 写。
```

### 4.5 呼号、设备、联系方式

改根目录的 `site.md`：上半部分是 frontmatter（一行一个字段），下半部分是设备表和天线表。和英文页相关的字段都以 `_en` 结尾，缺省时英文页显示中文值：

```markdown
---
callsign: BG5HLC
tagline: 业余无线电 · HF / VHF · QSL via direct
qth: 浙江 · 杭州
grid: PM00
email: you@example.com
qsl_address: 收件地址
---

## 设备

| 设备 | 用途 | 备注 |
| --- | --- | --- |
| 泉盛 UV-K6 | VHF / UHF | 主力设备 |

## 天线

| 天线 | 用途 | 备注 |
| --- | --- | --- |
| 原装天线 | VHF / UHF | 泉盛 UV-K6 原装 |
```

设备表和天线表都是「名称 | 用途 | 备注」三列，第三列可以空着；加设备、换天线只要往表里加一行。frontmatter 字段：

| 字段 | 用途 |
|---|---|
| `callsign` / `tagline` / `tagline_en` | 呼号与品牌标语 |
| `description` / `description_en` | 首页的 meta 描述（搜索引擎摘要） |
| `country` / `country_en` | 国家（个人信息卡片） |
| `qth` / `grid` | QTH 与网格坐标 |
| `cq_zone` / `itu_zone` | CQ / ITU 分区 |
| `qsl_address` / `qsl_address_en` | 收件地址（首页 QSL 联系卡、电台室） |
| `license` / `license_en` / `since` | 操作证书与入坑年份 |
| `email` / `phone` | 邮箱与联系电话（首页 QSL 联系卡） |
| `monitor` | 常守频率（首页规格区） |
| `qsl_via` / `qsl_via_en` | QSL 政策文案 |
| `url` | 部署地址，用于 hreflang 备用链接 |

> 首页呼号卡里的 QSL 联系信息（呼号、电话、收件地址、邮箱）和 `/station.html` 的「联系方式」都会读这些字段；没填的会显示「待填写」，不会报错。电台室 tab 已从导航移除，设备和天线直接放在首页。

### 4.6 导出单文件 HTML（给外部改版）

把页面打包成一个不依赖服务器、双击就能打开的 HTML，方便发给别人调 UI：

```powershell
python tools/export_qso_design.py                    # 通联卡片页，含真实 + 演示数据
python tools/export_offline.py                       # 全站单文件离线版：导航、筛选、灯箱、主题都能用
python tools/export_design.py --page qso.html       # 任意页面，只用演示数据
```

输出在 `preview/`。CSS、JS、字体、favicon 全部内联，搜索、筛选、排序、主题切换都能直接用；文件开头的注释标了 CSS 变量和 `.qso-card` 相关样式的位置。改完把 HTML 发回来，再按改动回填到 `sitegen/` 和 `assets/`。

`export_offline.py` 生成的是一个文件装下整站的版本（首页 / 通联 / QSL / SSTV / 随笔及文章详情），页面靠顶部导航切换，图片也内联成 data URI，断网、拷到任何目录双击都能用；因为 QSL / SSTV / 随笔目前只有演示数据，顶部会保留「演示数据」提示条。首页的 QRZ 状态框是外部 iframe，离线打开时会空白，需要联网。

---

## 五、发布到 GitHub Pages

站点支持两种发布方式，选一种即可。

### 方式 A：GitHub Actions（自动化，推荐）

**首次配置**

1. 仓库必须是**公开**的（免费账号的 Pages 不支持私有仓库）；
2. 仓库 → **Settings** → **Pages** → **Source** 选 **GitHub Actions**。

之后每次 `git push` 都会自动构建部署。

### 方式 B：发布到 gh-pages 分支（Actions 不可用时）

如果 Actions 因为账号限制、额度或设置问题跑不起来，用这个方式：

```powershell
python tools/publish.py          # 构建 + 发布到 gh-pages 分支
```

**首次配置**：仓库 → **Settings** → **Pages** → **Source** 选 **Deploy from a branch** → Branch 选 `gh-pages` → 目录选 `/(root)` → Save。

提交 history 不变，构建产物单独放在 `gh-pages` 分支里，主分支保持干净。

### 日常更新

```powershell
# 方式 A
git add -A; git commit -m "新增一张 QSL 卡片"; git push

# 方式 B
git add -A; git commit -m "新增一张 QSL 卡片"; git push
python tools/publish.py
```

### 怎么确认发布成功

- 仓库 **Actions** 标签页看 `Build & Deploy` 是否变绿（方式 A）；
- 页脚最后的「最后更新时间」、页面源码开头的 `<!-- built … -->` 注释或 `<meta name="generator">` 里的构建时间变了就是新版本；
- 没变化先 `Ctrl + F5` 强刷（GitHub Pages 有 1～2 分钟 CDN 缓存）。

### 如果 Actions 一直不跑

表现：`Actions` 页显示 "There are no workflow runs yet."，即使反复 push 也没有任何运行记录。这通常是账号或仓库层面禁用了 Actions，检查：

- 仓库 **Settings → Actions → General**，确认 **Allow all actions** 且没有被 Disable；
- 账号的 **Settings → Billing** 是否有异常；
- 邮箱是否已验证。

在修好之前，用方式 B 发布即可，站点内容完全一样。

---

## 六、国内访问说明

`*.github.io` 在中国大陆**没有保证**：多数时候能打开，但会遇到 DNS 污染、连接重置、加载慢，不同运营商和时段差别很大。GitHub 本身不属于在国内有稳定接入的服务。

如果想更稳，可以按顺序考虑：

1. **换 Cloudflare Pages**：免费、支持 Git 自动部署，绑定自己的域名后国内一般能访问，仍会波动；
2. **国内对象存储 + CDN**（阿里云 OSS / 腾讯云 COS）：最稳，但域名需要 ICP 备案；
3. **双部署**：GitHub Pages 主站 + Cloudflare Pages 镜像，用同一个域名切换。

本站是纯静态的，迁移成本很低——同一份 `dist/` 放到任何静态托管都能跑。

---

## 七、常见问题

**Q：push 之后网站没更新？**
先看 Actions 是否成功。红色 × 表示构建或部署失败，点进去看日志；常见原因是通联 `.md` 少了 `---`、日期写错，或者 `site.md` 的字段名拼错。构建时遇到读不懂的通联文件会打印「跳过 某文件」，照着改即可。

**Q：本地 `python` 找不到？**
装 Python 3.10+ 并勾选 "Add python.exe to PATH"。本项目只用标准库。

**Q：一篇 `.md` 里能放多条通联吗？**
不能。一条通联一个文件，构建时按日期 + 时间排序；文件名只是给你自己找起来方便。

**Q：数据文件要用什么编码？**
`site.md`、`data/qso/*.md` 都用 **UTF-8** 保存，带不带 BOM 都能读。Windows 记事本「另存为」时把编码选成 UTF-8；VS Code 看右下角确认是 UTF-8。中文直接写，不用转义。

**Q：以前是 `site.config.json` 和 `data/qso.csv`，现在呢？**
现在都改成 Markdown：站点信息在 `site.md`，通联记录在 `data/qso/*.md`。旧 CSV 用 `python tools/import_qso.py 旧日志.csv` 转一次即可。

**Q：首页的 QRZ 框一直空白？**
QRZ 的 iframe 需要联网，国内访问 QRZ 有时不稳定。可以直接访问 <https://logbook.qrz.com/lbstat/BG5HLC/>，或者稍后刷新试试。

**Q：今日 / 累计访客怎么算的？**
用 Abacus（abacus.jasoncameron.dev）免费计数，并用浏览器 localStorage 按「北京日期」去重：同一浏览器当天只算一次，刷新或换页面不增加；北京时间过了零点再刷新，会算作新一天的新访客（今日 +1，累计也 +1）。换浏览器、清缓存或隐私模式会再算一次。本地预览只读取线上数字，不计数。

**Q：英文页有中文？**
说明该条目还没有 `.en.md`，或英文文件里缺字段导致回退到中文。补一个同名 `.en.md` 即可。

**Q：图片太大？**
单张压到 300KB 以内、长边 ≤ 1600px。装了 Pillow 后构建会自动生成 900px 缩略图。

**Q：`--demo` 会不会把演示数据发布出去？**
不会。`--demo` 只读 `demo/` 目录，Actions 跑的是 `python build.py`，只读真实内容。

**Q：想换配色？**
改 `assets/css/site-v2.css` 顶部两套主题的 CSS 变量即可。

---

## 八、后续计划

- **M2**：命令行录入 `tools/add_qso.py`、ADIF 日志导入、图片批量压缩（旧 CSV 已可用 `tools/import_qso.py` 转换）
- **M3**：随笔 RSS、相册归档细化
- **M4**：DXCC 世界地图、Open Graph 分享图、性能与 SEO

---

## 九、许可

站点内容（通联记录、卡片照片、图像与文字）版权归 BG5HLC 所有，转载请联系。
生成器代码可自由取用。
