# Stochology Design Ecosystem (`editors/`)

Complete visual identity extending Stochology's `700 nm–360 nm` OKLCH spectrum and Nuclear Triad across **Zed** and the **rendered web book**:

- [`zed/`](./zed/README.md) — Borderless/frameless **16-theme `Arrow` color extension** (`Arrow 666nm Light/Dark (default)` + 7 bold spectral palettes in Light & Dark) and **2 `Stochology Icons` themes** (264 chamfered 16×16 SVGs).
- [`fonts/`](./fonts/README.md) — Custom **`Telos Stochs`** (UI, proportional) and **`Skopos Stochs`** (Code, fixed-pitch `540` UPM) typefaces:
  - **16 static `666 nm` `.ttf` fonts** for Zed (Latin, PT-BR/IAST diacritics, Greek + tonic/polytonic, Russian/Slavic Cyrillic, Lean 4/math, box drawing, PUA emblems, `calt` ligatures).
  - **3 Spectral Variable Fonts** (`Telos Stochs Spectral` upright & italic + `Skopos Stochs Spectral`) with continuous **`SPEC` (`360..700 nm`, default `666`) × `wght` (`300..700`)** morphing wired live to the web book's spectrum slider, paired with warm/cool multi-script adaptation for Arabic, Devanagari, Simplified Chinese, and Japanese.
- [`install-local.sh`](./install-local.sh) — Installs the 16 static `666 nm` `.ttf` fonts into `~/.local/share/fonts/stochology/` and runs `fc-cache -f`.

## Quick Install (Zed)

```bash
./editors/install-local.sh
```

In Zed: open the Command Palette → `zed: install dev extension` → select `editors/zed/`.
Then configure `~/.config/zed/settings.json`:

```json
{
  "theme": {
    "mode": "system",
    "light": "Arrow 666nm Light (default)",
    "dark": "Arrow 666nm Dark (default)"
  },
  "icon_theme": {
    "mode": "system",
    "light": "Stochology Icons (Light)",
    "dark": "Stochology Icons (Dark)"
  },
  "ui_font_family": "Telos Stochs",
  "ui_font_size": 16,
  "ui_font_weight": 300,
  "buffer_font_family": "Skopos Stochs",
  "buffer_font_size": 15,
  "buffer_font_weight": 300,
  "buffer_font_features": { "calt": true, "zero": true }
}
```
