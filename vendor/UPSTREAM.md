# Source provenance / scope

CM4Stack hardware is taken from M5Stack's `modules/m5stack-cm4/m5stack-cm4-overlay.dts`:
https://github.com/m5stack/m5stack-linux-dtoverlays/blob/main/modules/m5stack-cm4/m5stack-cm4-overlay.dts
Git blob SHA: `5f96ab3d5d3c1ab4195f66453774503b8012b920` (read September 27, 2026).
The original full DTS is **not** bundled; consult the source above. Hardware facts and LCD parameters only are carried forward, with the old FBTFT display node replaced by a standard DRM panel node.

`tools/notro/mipi-dbi-cmd` is an **unmodified verbatim copy** from:
https://github.com/notro/panel-mipi-dbi/blob/main/mipi-dbi-cmd
Git blob SHA: `9f15a5003ca425b1d1564a01b6ea38909b658935`.
License: `CC0-1.0` (upstream SPDX declaration and attribution retained). `tools/verify_notro.py` checks the Git blob hash before every build.

Cardputer Zero's `modules/st7789v-1.0` has different wiring, backlight and geometry: its DTS / firmware / out-of-tree modules are **not** used.
