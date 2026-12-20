# v1.1 – JPEG Support and More

## 1.0 – New CLI Arguments (Including SVG Conversion)
- `--quality QUALITY` – Output quality (especially for JPEG/JPG).
- `--width WIDTH` – Output width.
- `--height HEIGHT` – Output height.
- `--sampling SAMPLING` – Resampling algorithm used for resizing.
- `--colormode COLORMODE` – Color mode for SVG conversion.
- `--mode MODE` – Mode for SVG conversion.
- `--filter_speckle FILTER_SPECKLE` – Speckle filter threshold for SVG.
- `--color_precision COLOR_PRECISION` – Color precision for SVG.
- `--layer_difference LAYER_DIFFERENCE` – Layer difference threshold for SVG.
- `--corner_threshold CORNER_THRESHOLD` – Corner threshold for SVG.
- `--hierarchical HIERARCHICAL` – Hierarchical mode for SVG.
- `--compress_raw`, `--no-compress_raw` – Toggle compression for DNG/RAW output.

> **Note:** Resizing currently does not work with SVG outputs.

## 1.1 – RAW Support (Beta)
- Added experimental RAW input/output support for beta testing.

## 1.2 – Refurbished Packaging
- Reworked package layout and build configuration for easier installation via `uv`.

## 1.3 – Testing Suite
- Added a test file/suite for verifying conversions.

---

Contributions and ideas are always welcome — feel free to open an issue or PR 😃