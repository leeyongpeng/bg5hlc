/* BG5HLC · v3 皮肤交互
   主题切换、呼号复制、16 帧短波传播 ASCII 动画、灯箱、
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

  /* ── 3. 16 帧电离层短波传播 ASCII 动画 ───────────────── */

const FRAMES = [
    {
      label: "01/16 · STANDBY · 7.030 MHz CW",
      swr: "SWR 1.1:1 · RX",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\                                                     /\   ",
        "  /||\                                                   /||\  ",
        "   ||                                                     ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | S0 [....]|   O                 |[....] S0 |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]                          _|__|_ ",
        "  PM00 · HANGZHOU                                 TOKYO · PM95 ",
        "  BG5HLC (100W DIPOLE)                           JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "02/16 · KEY DOWN · CQ DE BG5HLC",
      swr: "SWR 1.2:1 · TX 100W",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\  ))                                                 /\   ",
        "  /||\ )))                                               /||\  ",
        "   ||  ))    -·-· --·-  (CQ)                              ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | TX [||||]|   O_                |[....] S0 |  |____| ",
        "  |  |   '----------'  /|  [*]            '----------'   |  |  ",
        " _|__|_               _/ \_[=]                          _|__|_ ",
        "  PM00 · HANGZHOU                                 TOKYO · PM95 ",
        "  BG5HLC (100W DIPOLE)                           JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "03/16 · SKY-WAVE ASCENT · 18° TAKEOFF",
      swr: "SWR 1.2:1 · TX 100W",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *   .        ·   .     *     .      *      '.     ",
        "   /\  )))   .//                                          /\   ",
        "  /||\ )))) .//   CQ CQ DE BG5HLC                        /||\  ",
        "   ||  ))) //                                             ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | TX [||||]|   O_                |[....] S0 |  |____| ",
        "  |  |   '----------'  /|  [*]            '----------'   |  |  ",
        " _|__|_               _/ \_[=]                          _|__|_ ",
        "  PM00 · HANGZHOU                                 TOKYO · PM95 ",
        "  BG5HLC (100W DIPOLE)                           JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "04/16 · F2 LAYER REFRACTION · EAST CHINA SEA",
      swr: "SWR 1.2:1 · TX 100W",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *   .  *===* ·   .     *     .      *      '.     ",
        "   /\          .////'    '\\.                             /\   ",
        "  /||\       .//'   CQ CQ DE BG5HLC K                    /||\  ",
        "   ||      .//'                                           ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | TX [||||]|   O_                |[....] S1 |  |____| ",
        "  |  |   '----------'  /|  [*]            '----------'   |  |  ",
        " _|__|_               _/ \_[=]                          _|__|_ ",
        "  PM00 · HANGZHOU                                 TOKYO · PM95 ",
        "  BG5HLC (100W DIPOLE)                           JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "05/16 · DOWNLINK ARRIVAL · JA1KWF RX",
      swr: "SWR 1.1:1 · RX S9",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *   .  *===* ·   .     *     .      *      '.     ",
        "   /\          .////'    '\\.                         ((( /\   ",
        "  /||\       .//'            '\\.   CQ DE BG5HLC K   ((((/||\  ",
        "   ||      .//'                  '\\.                 ((( ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | RX [....]|   O                 |[||||] S9 |  |____| ",
        "  |  |   '----------'  /|\  _           !  '----------'   |  |  ",
        " _|__|_               _/ \_[=]          \O/              _|__|_ ",
        "  PM00 · HANGZHOU                                 TOKYO · PM95 ",
        "  BG5HLC (100W DIPOLE)                           JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "06/16 · DECODED · JA1KWF PREPARING REPLY",
      swr: "SWR 1.1:1 · RX",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\                                                     /\   ",
        "  /||\                         [ DECODE: BG5HLC ]        /||\  ",
        "   ||                                                     ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | RX [....]|   O                 |[||..] S5 |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _  _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]/|\          TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "07/16 · JA1KWF KEYING · BG5HLC DE JA1KWF",
      swr: "SWR 1.1:1 · RX",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\                                                 ((  /\   ",
        "  /||\                                               ((( /||\  ",
        "   ||                              ·--- ·- ·---- (JA1) (( ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | RX [....]|   O                 |[||||] TX |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]           [*] _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]  |\         TOKYO ",
        "  BG5HLC (100W DIPOLE)                       / \ JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "08/16 · RETURN PATH · RST 599 SENT",
      swr: "SWR 1.1:1 · RX S7",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   *===* *     .      *      '.     ",
        "   /\                       .//'  '\\.                ((( /\   ",
        "  /||\      BG5HLC DE JA1KWF UR 599 599 K            ((((/||\  ",
        "   ||                                                 ((( ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | RX [||..]|   O                 |[||||] TX |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]           [*] _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]  |\         TOKYO ",
        "  BG5HLC (100W DIPOLE)                       / \ JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "09/16 · STRONG SIGNAL · S9+10dB IN HANGZHOU",
      swr: "SWR 1.1:1 · RX S9+",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   *===* *     .      *      '.     ",
        "   /\ )))                   .//'  '\\.                    /\   ",
        "  /||\))))   BG5HLC DE JA1KWF UR 599 599 K               /||\  ",
        "   || )))  .//'                      '\\.                 ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | RX [||||]|  !O                 |[....] S0 |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _  _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]/|\          TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "10/16 · REPORT EXCHANGE · R 599 TU",
      swr: "SWR 1.2:1 · TX 100W",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\  )))   .//                                          /\   ",
        "  /||\ )))) .//   JA1KWF DE BG5HLC R 599 599 QSL?        /||\  ",
        "   ||  ))) //                                             ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | TX [||||]|   O_                |[....] S2 |  |____| ",
        "  |  |   '----------'  /|  [*]            '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _  _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]/|\          TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "11/16 · FULL DUPLEX PATH · 1,850 KM",
      swr: "SWR 1.2:1 · TX 100W",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *   .  *===* ·   .     *     .      *      '.     ",
        "   /\          .////'    '\\.                         ((( /\   ",
        "  /||\       .//'  R 599 599 QSL?   '\\.             ((((/||\  ",
        "   ||      .//'                          '\\.         ((( ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | TX [||||]|   O_                |[||||] S9 |  |____| ",
        "  |  |   '----------'  /|  [*]            '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _  _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]/|\          TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "12/16 · QSL VIA BUREAU CONFIRMED",
      swr: "SWR 1.1:1 · RX S9",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   *===* *     .      *      '.     ",
        "   /\ )))                   .//'  '\\.                ((( /\   ",
        "  /||\))))       R QSL SURE VIA BUREAU · 73!         ((((/||\  ",
        "   || )))  .//'                      '\\.             ((( ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | RX [||||]|   O                 |[||||] TX |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]           [*] _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]  |\         TOKYO ",
        "  BG5HLC (100W DIPOLE)                       / \ JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "13/16 · FINAL 73 · --··· ···--",
      swr: "SWR 1.2:1 · TX 100W",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    . * 73 * ·   * 73 *     .      *      '.     ",
        "   /\  )))                                            ((( /\   ",
        "  /||\ ))))       TU FER QSO · 73 DE BG5HLC SK       ((((/||\  ",
        "   ||  )))         --···  ···--  ···-·-               ((( ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | TX [||||]|  \O/                |[||||] S9 |  |____| ",
        "  |  |   '----------'   |   _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _ \O/          _|__|_ ",
        "  PM00 · HANGZHOU                        [=] |           TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "14/16 · QSO LOGGED · ADIF SAVED",
      swr: "LOGGED · 599/599",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\                                                     /\   ",
        "  /||\         [ QSO LOGGED: JA1KWF · 40m CW ]           /||\  ",
        "   ||            [ RST: 599 / 599 · QSL: YES ]            ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | OK [====]|  \O/                |[====] OK |  |____| ",
        "  |  |   '----------'   |   _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _ \O/          _|__|_ ",
        "  PM00 · HANGZHOU                        [=] |           TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "15/16 · QSL CARD DISPATCHED",
      swr: "QSL · BUREAU",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\                                                     /\   ",
        "  /||\            .-----------------------.              /||\  ",
        "   ||             | QSL · BG5HLC -> JA1KWF|               ||   ",
        "   ||             '-----------------------'               ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | S0 [....]|   O                 |[....] S0 |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _  _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]/|\          TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    },
    {
      label: "16/16 · QRZ? · LISTENING ON 40M",
      swr: "SWR 1.1:1 · QRV",
      lines: [
        "       . - ~ ~ ~ ~ [ F2 IONOSPHERE · 320km ] ~ ~ ~ ~ - .       ",
        "     .'   .  *    .       ·   .     *     .      *      '.     ",
        "   /\                                                     /\   ",
        "  /||\                  QRZ? DE BG5HLC                   /||\  ",
        "   ||                                                     ||   ",
        "   ||                                                     ||   ",
        "  _||_    .--------.                       .--------.    _||_  ",
        " |TXRX|  | 7.030MHz |                     | 7.030MHz |  |TXRX| ",
        " |____|  | S0 [....]|   O                 |[....] S0 |  |____| ",
        "  |  |   '----------'  /|\  _             '----------'   |  |  ",
        " _|__|_               _/ \_[=]            _  _O          _|__|_ ",
        "  PM00 · HANGZHOU                        [=]/|\          TOKYO ",
        "  BG5HLC (100W DIPOLE)                      / \  JA1KWF (100W) ",
        " ------------------------------------------------------------- "
      ]
    }
  ];

  const canvas = document.getElementById("ascii-canvas");
  const statusEl = document.getElementById("ascii-status");
  const swrEl = document.getElementById("ascii-swr");
  const pauseButton = document.getElementById("ascii-pause");
  const stepButton = document.getElementById("ascii-step");
  const speedButton = document.getElementById("ascii-speed");

  if (canvas) {
    const reduceMotion =
      window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const pauseLabel = (pauseButton && pauseButton.dataset.pause) || "Pause";
    const playLabel = (pauseButton && pauseButton.dataset.play) || "Play";

    let index = 0;
    let playing = !reduceMotion;
    let fast = false;
    let timer = null;

    const renderFrame = () => {
      const frame = FRAMES[index % FRAMES.length];
      canvas.innerHTML = frame.lines
        .map((line) =>
          line
            .replace(/(\)\)\)\)|\)\)\)|\)\)|\(\(\(\(|\(\(\(|\(\(|\*===\*|\* 73 \*|\[\*\])/g, '<span class="c-wave">$1</span>')
            .replace(/(CQ CQ DE BG5HLC K|CQ CQ DE BG5HLC|CQ DE BG5HLC K|BG5HLC DE JA1KWF UR 599 599 K|JA1KWF DE BG5HLC R 599 599 QSL\?|R 599 599 QSL\?|R QSL SURE VIA BUREAU · 73!|TU FER QSO · 73 DE BG5HLC SK|\[ QSO LOGGED: JA1KWF · 40m CW \]|\[ RST: 599 \/ 599 · QSL: YES \]|QRZ\? DE BG5HLC|\[ DECODE: BG5HLC \])/g, '<span class="c-msg">$1</span>')
            .replace(/(\[ F2 IONOSPHERE · 320km \])/g, '<span class="c-sky">$1</span>')
            .replace(/(BG5HLC|JA1KWF|PM00 · HANGZHOU|TOKYO · PM95)/g, '<span class="c-call">$1</span>')
            .replace(/(\[\|\|\|\|\]|\[\|\|\.\.\]|\[====\]|7\.030MHz)/g, '<span class="c-meter">$1</span>')
        )
        .join("\n");
      if (statusEl) {
        statusEl.textContent = frame.label;
        statusEl.title = frame.label;
      }
      if (swrEl) swrEl.textContent = frame.swr;
    };

    const startTimer = () => {
      if (timer) clearInterval(timer);
      if (reduceMotion) return;
      timer = setInterval(() => {
        if (!playing) return;
        index += 1;
        renderFrame();
      }, fast ? 300 : 600);
    };

    if (pauseButton) {
      pauseButton.textContent = playing ? pauseLabel : playLabel;
      pauseButton.addEventListener("click", () => {
        playing = !playing;
        pauseButton.textContent = playing ? pauseLabel : playLabel;
      });
    }

    if (stepButton) {
      stepButton.addEventListener("click", () => {
        index += 1;
        renderFrame();
      });
    }

    if (speedButton) {
      const slow = speedButton.dataset.slow || "1.0x";
      const quick = speedButton.dataset.fast || "2.0x";
      speedButton.addEventListener("click", () => {
        fast = !fast;
        speedButton.textContent = fast ? quick : slow;
        startTimer();
      });
    }

    renderFrame();
    startTimer();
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
