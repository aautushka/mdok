# Terminal Image Rendering Showcase

`mdok` renders Markdown images (`![alt](src)`) using a **dual terminal strategy** that works seamlessly across **iTerm2 on macOS**, **GNOME Terminal on Ubuntu**, `less -R`, and **Neovim / Vim**:

1. **24-bit Truecolor Half-Block (`▀`) Figure Card** — renders two vertical pixels per terminal row using foreground and background RGB colors inside a bordered figure frame.
2. **Interactive `[🖼️ Alt Text]` Link Badge** — place your cursor on the figure caption in `nvim`/`vim` and press `gf` (or `Enter`) to open the full-resolution image in your native desktop viewer (`open` on macOS Preview, `xdg-open` on Ubuntu), or Cmd/Ctrl-click the OSC 8 hyperlink in your terminal.

> [!TIP]
> If you are running `mdok --no-pager` directly in **iTerm2** and want pixel-exact inline images via OSC 1337, set `MDOK_IMAGE_PROTOCOL=iterm`.

---

## 1. Event Horizon Telescope — M87* Black Hole (CC BY 4.0)

The first direct image of a supermassive black hole at the core of galaxy Messier 87, captured by the Event Horizon Telescope Collaboration (Wikimedia Commons, CC BY 4.0):

![M87 Supermassive Black Hole](images/m87_black_hole.jpg "Event Horizon Telescope (CC BY 4.0)")

---

## 2. Tux the Linux Penguin — Transparent RGBA PNG (CC0)

Transparent PNG images are automatically alpha-composited against the dark document canvas (`#2e3440`) so curved edges remain smooth without halo artifacts:

![Tux the Linux Mascot](images/tux.png "Larry Ewing, Simon Budig, Anja Gerwinski (CC0)")

---

## 3. The Great Wave off Kanagawa — Landscape Aspect Ratio (Public Domain)

Wide woodblock print by Katsushika Hokusai (c. 1831), demonstrating proportional aspect-ratio scaling inside the document column:

![The Great Wave off Kanagawa](images/great_wave.jpg "Katsushika Hokusai, Metropolitan Museum of Art (Public Domain)")

---

## 4. Missing Image Fallback & Inline Table Badges

When an image file is missing on disk, `mdok` displays a compact warning placeholder card instead of failing:

![Missing Schematic Diagram](images/missing_schematic.png)

When images appear inside Markdown table cells, they render as compact interactive `[🖼️ ...]` badges to preserve clean Booktabs column layout:

| Subject | Format | License | Image Link Badge |
| :--- | :---: | :--- | :--- |
| **M87\* Black Hole** | `JPEG` | CC BY 4.0 (EHT Collaboration) | ![M87 Black Hole](images/m87_black_hole.jpg) |
| **Tux Mascot** | `RGBA PNG` | CC0 / Free Use (Larry Ewing) | ![Tux Penguin](images/tux.png) |
| **The Great Wave** | `JPEG` | Public Domain (Hokusai) | ![Great Wave](images/great_wave.jpg) |
