# Stochology Zed Extension (`editors/zed/`)

Version `1.1.0` — **borderless / frameless tonal elevation** with **16 spectral `Arrow` themes** and **264 chamfered SVG icons**.

## Color Themes (`themes/stochology.json`)

All 31 structural divider/border/guide keys are set to `#00000000` so panels, tabs, titlebar, and editor separate purely through calm tonal elevation. All 16 themes pass WCAG 2.1 AA/AAA text contrast checks.

| Theme Pair | Wavelength | Primary / Companion Palette |
| :--- | :--- | :--- |
| `Arrow 666nm Light/Dark (default)` | `666 nm` (T7) | Canonical Stochology triad (exact `theme/tokens.css` parity) |
| `Arrow 700nm (Red) Light/Dark` | `700 nm` | Cinnabar & Verdigris |
| `Arrow 635nm (Orange) Light/Dark` | `635 nm` | Terracotta & Cerulean |
| `Arrow 575nm (Yellow) Light/Dark` | `575 nm` | Byzantine Gold & Lapis |
| `Arrow 525nm (Green) Light/Dark` | `525 nm` | Malachite & Living Coral |
| `Arrow 455nm (Blue) Light/Dark` | `455 nm` | Electric Cobalt & Tangerine |
| `Arrow 415nm (Indigo) Light/Dark` | `415 nm` | Nocturne Indigo & Marigold |
| `Arrow 360nm (Violet) Light/Dark` | `360 nm` | Ultraviolet Orchid & Cherenkov |

## Icon Themes (`icon_themes/stochology-icons.json`)

- `Stochology Icons (Dark)` & `Stochology Icons (Light)` (schema `v0.3.0`)
- 73 file classes, 84 named directories, 63 exact file stems, 125 suffixes
- 264 XML-validated 16×16 chamfered SVGs under `icons/dark/` and `icons/light/`

## Rebuild & Verify

```bash
python3 editors/zed/scripts/build_zed_extension.py --verify --no-specimen
```

Visual sheets live in `specimens/` (`icons-contact-sheet.png`, `arrow-palettes-showcase.png`).
