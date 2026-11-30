/* BG5HLC · v3 皮肤交互
   主题切换、呼号复制、灯箱、
   年份筛选、通联搜索/筛选/排序。 */
(() => {
  "use strict";

  /* ── 1. 日夜主题 ─────────────────────────────────────── */

  const root = document.documentElement;
  const themeButton = document.getElementById("theme-toggle");

  if (themeButton) {
    const labels = {
      light: themeButton.dataset.labelLight || "Switch to dark",
      dark: themeButton.dataset.labelDark || "Switch to light",
    };
    const meta = document.querySelector('meta[name="theme-color"]');

    const paint = (theme) => {
      root.setAttribute("data-theme", theme);
      root.setAttribute("data-theme-mode", theme);
      themeButton.setAttribute("aria-label", labels[theme] || theme);
      if (meta) meta.setAttribute("content", theme === "dark" ? "#0e1311" : "#f5f2eb");
    };

    paint(root.getAttribute("data-theme") === "dark" ? "dark" : "light");

    themeButton.addEventListener("click", () => {
      const next = root.getAttribute("data-theme") === "dark" ? "light" : "dark";
      paint(next);
      try {
        localStorage.setItem("bg5hlc-theme", next);
      } catch (error) {
        /* 隐私模式下忽略 */
      }
    });
  }

  /* ── 2. 呼号一键复制 ─────────────────────────────────── */

  const copyButton = document.getElementById("copy-call-btn");
  const copyToast = document.getElementById("copy-toast");
  if (copyButton) {
    const copied = copyButton.dataset.copied || "Copied!";
    let toastTimer = null;
    const fallbackCopy = (text) => {
      try {
        const area = document.createElement("textarea");
        area.value = text;
        area.setAttribute("readonly", "");
        area.style.position = "fixed";
        area.style.left = "-9999px";
        document.body.appendChild(area);
        area.select();
        const ok = document.execCommand("copy");
        document.body.removeChild(area);
        return ok;
      } catch (error) {
        return false;
      }
    };
    const copiedFeedback = () => {
      if (!copyToast) return;
      copyToast.textContent = copied;
      copyToast.classList.add("is-visible");
      if (toastTimer) clearTimeout(toastTimer);
      toastTimer = setTimeout(() => {
        copyToast.classList.remove("is-visible");
        copyToast.textContent = "";
      }, 1400);
    };
    const copy = () => {
      const text = copyButton.dataset.call || "";
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard
          .writeText(text)
          .then(copiedFeedback)
          .catch(() => {
            if (fallbackCopy(text)) copiedFeedback();
          });
      } else if (fallbackCopy(text)) {
        copiedFeedback();
      }
    };
    copyButton.addEventListener("click", copy);
  }

  /* ── 3. 今日 / 累计独立访客（Abacus + localStorage） ── */

  const counterMeta = document.querySelector('meta[name="site-counter"]');
  const siteHostMeta = document.querySelector('meta[name="site-host"]');
  if (counterMeta && counterMeta.content) {
    const [namespace, key] = counterMeta.content.split("/");
    const visitBox = document.getElementById("site-visits");
    const todayBox = document.getElementById("site-visits-today");
    const totalBox = document.getElementById("site-visits-total");
    const production = siteHostMeta && location.hostname === siteHostMeta.content;

    /* 北京时间（UTC+8，无夏令时）的日期，过零点后 key 自动换新 */
    const beijing = new Date(Date.now() + 8 * 60 * 60 * 1000);
    const today = beijing.toISOString().slice(0, 10);
    const storageKey = "bg5hlc-uv-" + today;

    /* 同一浏览器同一天只 hit 一次；刷新只 get。 */
    let seen = false;
    let remember = true;
    try {
      seen = localStorage.getItem(storageKey) === "1";
    } catch (error) {
      remember = false;
    }
    const mode = production && !seen && remember ? "hit" : "get";
    const base = "https://abacus.jasoncameron.dev";

    const read = (suffix) =>
      fetch(`${base}/${mode}/${namespace}/${key}-${suffix}`, { cache: "no-store" })
        .then((response) => {
          if (response.status === 404) return { value: 0 };
          return response.ok ? response.json() : null;
        })
        .catch(() => null);

    Promise.all([read("d-" + today), read("total")])
      .then(([daily, total]) => {
        if (!daily && !total) return;
        if (production && mode === "hit" && daily && total) {
          try {
            localStorage.setItem(storageKey, "1");
          } catch (error) {
            /* 隐私模式下忽略 */
          }
        }
        if (todayBox) todayBox.textContent = daily ? daily.value.toLocaleString() : "—";
        if (totalBox) totalBox.textContent = total ? total.value.toLocaleString() : "—";
        if (visitBox) visitBox.style.display = "inline";
      })
      .catch(() => {});
  }

  /* ── 4. QSL / SSTV 灯箱 ──────────────────────────────── */

  const lightbox = document.getElementById("lightbox-v2");
  if (lightbox) {
    const image = document.getElementById("lightbox-v2-img");
    const caption = document.getElementById("lightbox-v2-cap");
    const closeButton = lightbox.querySelector(".lightbox-v2-close");
    let opener = null;

    const open = (anchor) => {
      opener = anchor;
      image.src = anchor.getAttribute("href") || "";
      const thumb = anchor.querySelector("img");
      image.alt = thumb ? thumb.alt : "";
      if (caption) caption.textContent = anchor.dataset.caption || "";
      lightbox.hidden = false;
      document.documentElement.classList.add("is-locked");
      if (closeButton) closeButton.focus();
    };

    const close = () => {
      lightbox.hidden = true;
      document.documentElement.classList.remove("is-locked");
      image.removeAttribute("src");
      if (opener) {
        opener.focus();
        opener = null;
      }
    };

    document.addEventListener("click", (event) => {
      const anchor = event.target.closest("[data-lightbox]");
      if (anchor) {
        event.preventDefault();
        open(anchor);
        return;
      }
      if (lightbox.hidden) return;
      if (event.target === lightbox || event.target.closest(".lightbox-v2-close")) close();
    });

    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape" && !lightbox.hidden) close();
    });
  }

  /* ── 5. QSL / SSTV 年份筛选 ──────────────────────────── */

  const yearSelect = document.getElementById("gallery-year");
  if (yearSelect) {
    const groups = Array.from(document.querySelectorAll(".year-group"));
    const countLabel = document.getElementById("gallery-count");
    const tools = document.querySelector(".filter-bar");
    const template = (tools && tools.dataset.count) || "{n}";

    yearSelect.addEventListener("change", () => {
      const year = yearSelect.value;
      let shown = 0;
      groups.forEach((group) => {
        const match = !year || group.dataset.year === year;
        group.hidden = !match;
        if (match) shown += group.querySelectorAll(".qsl-card, .sstv-card").length;
      });
      if (countLabel) countLabel.textContent = template.replace("{n}", shown);
    });
  }

  /* ── 6. 通联筛选与排序 ───────────────────────────────── */

  const qsoGrid = document.getElementById("qso-grid");
  if (qsoGrid) {
    const cards = Array.from(qsoGrid.querySelectorAll(".qso-card"));
    const search = document.getElementById("qso-search");
    const band = document.getElementById("qso-band");
    const mode = document.getElementById("qso-mode");
    const sort = document.getElementById("qso-sort");
    const count = document.getElementById("qso-count");
    const tools = document.querySelector(".filter-bar");
    const template = (tools && tools.dataset.count) || "{n} / {total}";
    const total = cards.length;

    const applyFilters = () => {
      const query = (search ? search.value : "").trim().toLowerCase();
      const wantBand = band ? band.value : "";
      const wantMode = mode ? mode.value : "";
      let shown = 0;

      cards.forEach((card) => {
        const text = card.dataset.search || "";
        const match =
          (!query || text.includes(query)) &&
          (!wantBand || card.dataset.band === wantBand) &&
          (!wantMode || card.dataset.mode === wantMode);
        card.hidden = !match;
        if (match) shown += 1;
      });

      if (count) {
        count.textContent = template
          .replace("{n}", shown)
          .replace("{total}", total);
      }
    };

    const sortCards = () => {
      if (!sort) return;
      const value = sort.value || "date-desc";
      const sorted = cards.slice().sort((a, b) => {
        if (value === "call") {
          return (a.dataset.call || "").localeCompare(b.dataset.call || "", "zh-CN", {
            numeric: true,
          });
        }
        const left = `${a.dataset.date || ""} ${a.dataset.time || ""}`;
        const right = `${b.dataset.date || ""} ${b.dataset.time || ""}`;
        const result = left.localeCompare(right, "zh-CN", { numeric: true });
        return value === "date-asc" ? result : -result;
      });
      sorted.forEach((card) => qsoGrid.appendChild(card));
      applyFilters();
    };

    if (search) search.addEventListener("input", applyFilters);
    if (band) band.addEventListener("change", applyFilters);
    if (mode) mode.addEventListener("change", applyFilters);
    if (sort) sort.addEventListener("change", sortCards);

    applyFilters();
  }
})();
