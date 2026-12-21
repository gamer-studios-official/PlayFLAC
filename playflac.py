import io
import json
import os
import platform
import random
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox

from mutagen.flac import FLAC
from PIL import Image, ImageTk
import sounddevice as sd
import soundfile as sf


def get_app_dir():
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def get_search_dirs(app_dir):
    dirs = [
        app_dir,
        os.path.dirname(os.path.abspath(__file__)),
    ]
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        dirs.insert(0, sys._MEIPASS)
    deduped = []
    for d in dirs:
        ap = os.path.abspath(d)
        if ap not in deduped:
            deduped.append(ap)
    return deduped


def find_asset_file(app_dir, candidates):
    for d in get_search_dirs(app_dir):
        for name in candidates:
            p = os.path.join(d, name)
            if os.path.exists(p):
                return p
    return None


def find_icon_path(app_dir):
    return find_asset_file(app_dir, ["playflac.ico"])


def make_portable_path(target, base_dir):
    try:
        if os.path.splitdrive(target)[0].lower() == os.path.splitdrive(base_dir)[0].lower():
            rel = os.path.relpath(target, base_dir)
            if not rel.startswith(".."):
                return rel
    except Exception:
        pass
    return os.path.abspath(target)


def resolve_portable_path(stored, base_dir):
    if os.path.isabs(stored):
        return stored
    return os.path.abspath(os.path.join(base_dir, stored))


def format_seconds(sec):
    total = max(0, int(sec))
    m, s = divmod(total, 60)
    return f"{m:02d}:{s:02d}"


def join_tag_values(vals):
    if isinstance(vals, str):
        parts = vals.splitlines()
        if len(parts) >= 2 and all(len(p) == 1 for p in parts):
            return "".join(parts)
        return vals

    items = [str(x) for x in vals]
    if len(items) >= 2 and all(len(s) == 1 for s in items):
        return "".join(items)

    joined = "\n".join(items)
    lines = joined.splitlines()
    if len(lines) >= 2 and all(len(line) == 1 for line in lines):
        return "".join(lines)
    return joined


def clean_word_tags(text):
    cleaned = re.sub(r"<\d+:\d+(?:\.\d+)?\>", " ", text)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return cleaned


def parse_synced_lyrics(raw_text):
    if not raw_text:
        return []

    lines = []
    ts_pattern = re.compile(r"\[(\d+):(\d+(?:\.\d+)?)\]")

    for raw_line in raw_text.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        matches = list(ts_pattern.finditer(line))
        if not matches:
            continue

        text = ts_pattern.sub("", line).strip()
        if not text:
            continue

        if text.startswith("x-romaji:") or text.startswith(": x-romaji:"):
            continue

        if text.startswith("]"):
            text = text[1:].strip()
        if text.startswith(":"):
            text = text[1:].strip()

        text = clean_word_tags(text)
        if not text:
            continue

        for m in matches:
            mins = int(m.group(1))
            secs = float(m.group(2))
            t_sec = mins * 60.0 + secs
            lines.append((t_sec, text))

    lines.sort(key=lambda item: item[0])
    return lines


class AnimIconButton(tk.Canvas):
    def __init__(
        self,
        parent,
        pil_image=None,
        fallback_text="",
        command=None,
        size=44,
        bg="#F2FBFF",
        ring_color="",
        accent=False,
        fg_main="#0F678C",
        fg_bright="#09455E",
        fg_dark="#F2FBFF",
        bg_btn="#D9EFF9",
        bg_btn_hover="#C2E4F4",
        accent_bg="#E3668C",
    ):
        pad = 4
        total = size + pad * 2
        super().__init__(
            parent,
            width=total,
            height=total,
            bg=bg,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.pil_image = pil_image
        self.fallback_text = fallback_text
        self.command = command
        self.size = size
        self.pad = pad
        self.total = total
        self.bg = bg
        self.ring_color = ring_color
        self.accent = accent
        self.fg_main = fg_main
        self.fg_bright = fg_bright
        self.fg_dark = fg_dark
        self.bg_btn = bg_btn
        self.bg_btn_hover = bg_btn_hover
        self.accent_bg = accent_bg

        self._hover = False
        self._pressed = False
        self._photo_cache = {}

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.redraw()

    def set_pil_image(self, pil_image):
        self.pil_image = pil_image
        self._photo_cache.clear()
        self.redraw()

    def set_ring(self, ring_color):
        self.ring_color = ring_color or ""
        self.redraw()

    def _get_scaled_photo(self, px_size):
        px_size = max(12, int(px_size))
        if px_size not in self._photo_cache:
            resample = Image.Resampling.LANCZOS if abs(px_size - self.size) <= 2 else Image.Resampling.BILINEAR
            resized = self.pil_image.resize((px_size, px_size), resample)
            self._photo_cache[px_size] = ImageTk.PhotoImage(resized)
        return self._photo_cache[px_size]

    def _on_enter(self, _e):
        self._hover = True
        self.redraw()

    def _on_leave(self, _e):
        self._hover = False
        self._pressed = False
        self.redraw()

    def _on_press(self, _e):
        self._pressed = True
        self.redraw()

    def _on_release(self, e):
        was_pressed = self._pressed
        self._pressed = False
        inside = 0 <= e.x <= self.total and 0 <= e.y <= self.total
        self.redraw()
        if was_pressed and inside and self.command:
            self.after(45, self.command)

    def redraw(self):
        self.delete("all")
        cx = self.total / 2.0
        cy = self.total / 2.0

        if self._pressed:
            scale = 0.88
        elif self._hover:
            scale = 1.05
        else:
            scale = 1.0

        cur_size = max(16, int(round(self.size * scale)))
        half = cur_size / 2.0

        if self.ring_color:
            ring_r = (self.size / 2.0) + 2.0
            self.create_oval(
                cx - ring_r,
                cy - ring_r,
                cx + ring_r,
                cy + ring_r,
                outline=self.ring_color,
                width=2,
            )

        if self.pil_image is not None:
            photo = self._get_scaled_photo(cur_size)
            self.create_image(cx, cy, image=photo)
        else:
            fill = self.accent_bg if self.accent else (self.bg_btn_hover if (self._hover or self._pressed) else self.bg_btn)
            fg = self.fg_dark if self.accent else (self.fg_bright if (self._hover or self._pressed) else self.fg_main)
            self.create_oval(cx - half, cy - half, cx + half, cy + half, fill=fill, outline="")
            self.create_text(
                cx,
                cy,
                text=self.fallback_text,
                fill=fg,
                font=("Segoe UI", 8, "bold" if self.accent else "normal"),
            )


class BoxIconButton(tk.Canvas):
    def __init__(
        self,
        parent,
        pil_image=None,
        fallback_text="",
        command=None,
        width=76,
        height=32,
        bg="#F2FBFF",
        fg_main="#0F678C",
        fg_bright="#09455E",
        bg_btn="#D9EFF9",
        bg_btn_hover="#BEE2F2",
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.pil_image = pil_image
        self.fallback_text = fallback_text
        self.command = command
        self.base_w = int(width)
        self.base_h = int(height)
        self.bg = bg
        self.fg_main = fg_main
        self.fg_bright = fg_bright
        self.bg_btn = bg_btn
        self.bg_btn_hover = bg_btn_hover

        self._hover = False
        self._pressed = False
        self._photo_cache = {}

        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.redraw()

    def _get_scaled_box_photo(self, w_px, h_px):
        key = (max(12, int(w_px)), max(12, int(h_px)))
        if key not in self._photo_cache:
            resample = (
                Image.Resampling.LANCZOS
                if abs(key[0] - self.base_w) <= 2 and abs(key[1] - self.base_h) <= 2
                else Image.Resampling.BILINEAR
            )
            resized = self.pil_image.resize(key, resample)
            self._photo_cache[key] = ImageTk.PhotoImage(resized)
        return self._photo_cache[key]

    def _on_enter(self, _e):
        self._hover = True
        self.redraw()

    def _on_leave(self, _e):
        self._hover = False
        self._pressed = False
        self.redraw()

    def _on_press(self, _e):
        self._pressed = True
        self.redraw()

    def _on_release(self, e):
        was_pressed = self._pressed
        self._pressed = False
        inside = 0 <= e.x <= self.base_w and 0 <= e.y <= self.base_h
        self.redraw()
        if was_pressed and inside and self.command:
            self.after(45, self.command)

    def redraw(self):
        self.delete("all")
        cx = self.base_w / 2.0
        cy = self.base_h / 2.0

        if self._pressed:
            scale = 0.92
        elif self._hover:
            scale = 1.04
        else:
            scale = 1.0

        if self.pil_image is not None:
            target_h = max(16, int(round((self.base_h - 2) * scale)))
            ratio = self.pil_image.width / max(1, self.pil_image.height)
            target_w = max(16, int(round(target_h * ratio)))
            if target_w > self.base_w:
                target_w = self.base_w
                target_h = max(14, int(round(target_w / max(0.1, ratio))))
            photo = self._get_scaled_box_photo(target_w, target_h)
            self.create_image(cx, cy, image=photo)
        else:
            fill = self.bg_btn_hover if (self._hover or self._pressed) else self.bg_btn
            fg = self.fg_bright if (self._hover or self._pressed) else self.fg_main
            self.create_rectangle(1, 2, self.base_w - 1, self.base_h - 2, fill=fill, outline="")
            self.create_text(
                cx,
                cy,
                text=self.fallback_text,
                fill=fg,
                font=("Segoe UI", 9, "bold"),
            )


class SleekSlider(tk.Canvas):
    def __init__(
        self,
        parent,
        min_val=0.0,
        max_val=100.0,
        value=0.0,
        width=140,
        height=24,
        track_h=6,
        bg="#F2FBFF",
        trough_color="#D4ECF7",
        fill_color="#66BEE3",
        thumb_color="#0F678C",
        thumb_ring="#E3668C",
        on_press=None,
        on_change=None,
        on_release=None,
    ):
        super().__init__(
            parent,
            width=width,
            height=height,
            bg=bg,
            bd=0,
            highlightthickness=0,
            cursor="hand2",
        )
        self.min_val = float(min_val)
        self.max_val = max(self.min_val + 1e-6, float(max_val))
        self.value = float(value)
        self.track_h = int(track_h)
        self.trough_color = trough_color
        self.fill_color = fill_color
        self.thumb_color = thumb_color
        self.thumb_ring = thumb_ring
        self.on_press = on_press
        self.on_change = on_change
        self.on_release = on_release

        self._dragging = False
        self._hover = False
        self._pad_x = 9

        self.bind("<Configure>", lambda _e: self.redraw())
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<B1-Motion>", self._on_drag)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.redraw()

    def set_range(self, min_val, max_val):
        self.min_val = float(min_val)
        self.max_val = max(self.min_val + 1e-6, float(max_val))
        self.value = max(self.min_val, min(self.max_val, self.value))
        self.redraw()

    def set(self, val):
        self.value = max(self.min_val, min(self.max_val, float(val)))
        self.redraw()

    def get(self):
        return self.value

    def _x_to_val(self, x):
        w = max(1, self.winfo_width())
        left = self._pad_x
        right = max(left + 1, w - self._pad_x)
        ratio = (float(x) - left) / float(right - left)
        ratio = max(0.0, min(1.0, ratio))
        return self.min_val + ratio * (self.max_val - self.min_val)

    def _on_enter(self, _e):
        self._hover = True
        self.redraw()

    def _on_leave(self, _e):
        self._hover = False
        self._dragging = False
        self.redraw()

    def _on_press(self, e):
        self._dragging = True
        if self.on_press:
            self.on_press(e)
        self.value = self._x_to_val(e.x)
        self.redraw()
        if self.on_change:
            self.on_change(self.value)

    def _on_drag(self, e):
        if not self._dragging:
            return
        self.value = self._x_to_val(e.x)
        self.redraw()
        if self.on_change:
            self.on_change(self.value)

    def _on_release(self, e):
        if not self._dragging:
            return
        self.value = self._x_to_val(e.x)
        self._dragging = False
        self.redraw()
        if self.on_change:
            self.on_change(self.value)
        if self.on_release:
            self.on_release(e)

    def redraw(self):
        self.delete("all")
        w = max(20, self.winfo_width())
        h = max(12, self.winfo_height())
        cy = h / 2.0
        left = self._pad_x
        right = max(left + 2, w - self._pad_x)
        span = right - left

        ratio = (self.value - self.min_val) / (self.max_val - self.min_val)
        ratio = max(0.0, min(1.0, ratio))
        thumb_x = left + ratio * span

        half_t = self.track_h / 2.0
        self.create_rectangle(
            left,
            cy - half_t,
            right,
            cy + half_t,
            fill=self.trough_color,
            outline="",
        )
        if thumb_x > left:
            self.create_rectangle(
                left,
                cy - half_t,
                thumb_x,
                cy + half_t,
                fill=self.fill_color,
                outline="",
            )

        r = 7 if (self._hover or self._dragging) else 5
        self.create_oval(
            thumb_x - r,
            cy - r,
            thumb_x + r,
            cy + r,
            fill=self.thumb_color,
            outline=self.thumb_ring if (self._hover or self._dragging) else self.fill_color,
            width=2,
        )


class PlayFlac:
    ART_SIZE = 240
    ROUND_BTN_SIZE = 47
    MENU_BTN_SIZE = 49
    MODE_CYCLE = ("shuffle", "repeat_one", "repeat_all")
    HIDDEN_INSPECTOR_TAGS = {"LYRICS", "UNSYNCEDLYRICS", "SYNCEDLYRICS"}

    THEME = {
        "bg_root": "#E6F5FC",
        "bg_bar": "#D8EFFA",
        "bg_panel": "#F2FBFF",
        "bg_header": "#CBE9F7",
        "bg_btn": "#D9EFF9",
        "bg_btn_hover": "#BEE2F2",
        "bg_art_empty": "#DDF2FC",
        "border": "#A8D6EB",
        "primary": "#66BEE3",
        "primary_hover": "#4BAED9",
        "accent": "#E3668C",
        "accent_hover": "#D14E76",
        "fg_bright": "#09455E",
        "fg_main": "#0F678C",
        "fg_muted": "#2D7FA1",
        "fg_dim": "#6FA7BF",
        "fg_dark": "#F2FBFF",
    }

    def __init__(self, root):
        self.root = root
        self.app_dir = get_app_dir()
        self.state_path = os.path.join(self.app_dir, "playflac_state.json")

        self.root.title("PlayFlac")
        self.root.geometry("980x700")
        self.root.minsize(760, 560)
        self.root.configure(bg=self.THEME["bg_root"])

        ico = find_icon_path(self.app_dir)
        if ico:
            try:
                self.root.iconbitmap(ico)
            except Exception:
                pass

        self.lock = threading.Lock()
        self.snd = None
        self.stream = None
        self.stream_sr = 0
        self.stream_ch = 0
        self.ended = False

        self.tracks = []
        self.idx = -1
        self.paused = False
        self.playing = False
        self.duration = 0.0
        self.pos = 0.0
        self.playback_mode = "shuffle"
        self.shuffle = True
        self.repeat = "all"
        self.volume = 80
        self.scrubbing = False
        self.art_img = None
        self.drawer_open = True

        self.pil_icons = {}
        self.menu_pil = None
        self.play_btn = None
        self.mode_btn = None

        self.lyric_cues = []
        self.active_lyric_idx = -1
        self.lyric_labels = []
        self.lyric_rows = []
        self.user_scrolled_lyrics = False
        self._scroll_reset_timer = None
        self._scroll_anim_job = None

        self.inspector_win = None
        self.inspector_box = None
        self._last_report = ""

        self.load_button_images()
        self.build_ui()
        self.load_state()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.poll()

    def load_pil_icon(self, candidates):
        path = find_asset_file(self.app_dir, candidates)
        if not path:
            return None
        try:
            return Image.open(path).convert("RGBA")
        except Exception:
            return None

    def load_button_images(self):
        self.menu_pil = self.load_pil_icon(["ic_dewaani_menu.png"])
        self.pil_icons["play"] = self.load_pil_icon(["ic_dewaani_play.png"])
        self.pil_icons["pause"] = self.load_pil_icon(["ic_dewaani_pause.png"])
        self.pil_icons["prev"] = self.load_pil_icon(["ic_dewaani_prev.png"])
        self.pil_icons["next"] = self.load_pil_icon(["ic_dewaani_next.png"])
        self.pil_icons["rew10"] = self.load_pil_icon(["ic_dewaani_rewind10.png"])
        self.pil_icons["fwd10"] = self.load_pil_icon(["ic_dewaani_forward10.png"])
        self.pil_icons["stop"] = self.load_pil_icon(["ic_dewaani_stop.png"])
        self.pil_icons["shuffle"] = self.load_pil_icon(["ic_dewaani_shuffle.png"])
        self.pil_icons["repeat_one"] = self.load_pil_icon(["ic_dewaani_repeat.png"])
        self.pil_icons["repeat_all"] = self.load_pil_icon(["ic_dewaani_repeat_all.png"])
        self.pil_icons["file"] = self.load_pil_icon(["ic_dewaani_file.png", "ic_dewaani_add_file.png"])
        self.pil_icons["folder"] = self.load_pil_icon(["ic_dewaani_folder.png", "ic_dewaani_add_folder.png"])
        self.pil_icons["save"] = self.load_pil_icon(["ic_dewaani_save.png"])

    def apply_playback_mode(self, mode):
        if mode not in self.MODE_CYCLE:
            mode = "repeat_all"
        self.playback_mode = mode
        if mode == "shuffle":
            self.shuffle = True
            self.repeat = "all"
        elif mode == "repeat_one":
            self.shuffle = False
            self.repeat = "one"
        else:
            self.shuffle = False
            self.repeat = "all"

    def make_round_btn(self, parent, icon_key, fallback_text, cmd, accent=False, bg=None):
        t = self.THEME
        return AnimIconButton(
            parent,
            pil_image=self.pil_icons.get(icon_key),
            fallback_text=fallback_text,
            command=cmd,
            size=self.ROUND_BTN_SIZE,
            bg=bg or t["bg_panel"],
            accent=accent,
            fg_main=t["fg_main"],
            fg_bright=t["fg_bright"],
            fg_dark=t["fg_dark"],
            bg_btn=t["bg_btn"],
            bg_btn_hover=t["bg_btn_hover"],
            accent_bg=t["accent"],
        )

    def make_box_btn(self, parent, icon_key, fallback_text, cmd, width=78, height=32):
        t = self.THEME
        return BoxIconButton(
            parent,
            pil_image=self.pil_icons.get(icon_key),
            fallback_text=fallback_text,
            command=cmd,
            width=width,
            height=height,
            bg=t["bg_panel"],
            fg_main=t["fg_main"],
            fg_bright=t["fg_bright"],
            bg_btn=t["bg_btn"],
            bg_btn_hover=t["bg_btn_hover"],
        )

    def sync_play_button_visual(self, is_playing_now):
        if self.play_btn is None:
            return
        if is_playing_now:
            pil = self.pil_icons.get("pause") or self.pil_icons.get("play")
            self.play_btn.set_pil_image(pil)
            if pil is None:
                self.play_btn.fallback_text = "Pause"
                self.play_btn.redraw()
        else:
            pil = self.pil_icons.get("play")
            self.play_btn.set_pil_image(pil)
            if pil is None:
                self.play_btn.fallback_text = "Play"
                self.play_btn.redraw()

    def sync_mode_button_visual(self):
        mode = self.playback_mode
        text_map = {
            "shuffle": "Shuffle",
            "repeat_one": "Repeat 1",
            "repeat_all": "Repeat All",
        }
        if self.mode_btn is not None:
            self.mode_btn.set_ring("")
            pil = self.pil_icons.get(mode)
            if pil is not None:
                self.mode_btn.set_pil_image(pil)
            else:
                self.mode_btn.fallback_text = text_map.get(mode, "Mode")
                self.mode_btn.redraw()

    def make_btn(self, parent, text, cmd, accent=False, compact=False):
        t = self.THEME
        pad_x = 10 if compact else 14
        pad_y = 5 if compact else 7
        font_sz = 9 if compact else 10

        if accent:
            b = tk.Button(
                parent,
                text=text,
                command=cmd,
                bg=t["primary"],
                fg=t["fg_dark"],
                activebackground=t["primary_hover"],
                activeforeground=t["fg_dark"],
                relief=tk.FLAT,
                bd=0,
                padx=pad_x,
                pady=pad_y,
                font=("Segoe UI", font_sz, "bold"),
                cursor="hand2",
            )
            b.bind("<Enter>", lambda _e, w=b: w.configure(bg=t["primary_hover"]))
            b.bind("<Leave>", lambda _e, w=b: w.configure(bg=t["primary"]))
            return b

        b = tk.Button(
            parent,
            text=text,
            command=cmd,
            bg=t["bg_btn"],
            fg=t["fg_main"],
            activebackground=t["bg_btn_hover"],
            activeforeground=t["fg_bright"],
            relief=tk.FLAT,
            bd=0,
            padx=pad_x,
            pady=pad_y,
            font=("Segoe UI", font_sz),
            cursor="hand2",
        )
        b.bind("<Enter>", lambda _e, w=b: w.configure(bg=t["bg_btn_hover"]))
        b.bind("<Leave>", lambda _e, w=b: w.configure(bg=t["bg_btn"]))
        return b

    def build_ui(self):
        t = self.THEME

        topbar = tk.Frame(self.root, bg=t["bg_bar"], padx=16, pady=8)
        topbar.pack(fill=tk.X)

        self.drawer_btn = AnimIconButton(
            topbar,
            pil_image=self.menu_pil,
            fallback_text="Menu",
            command=self.toggle_drawer,
            size=self.MENU_BTN_SIZE,
            bg=t["bg_bar"],
            fg_main=t["fg_main"],
            fg_bright=t["fg_bright"],
            fg_dark=t["fg_dark"],
            bg_btn=t["bg_btn"],
            bg_btn_hover=t["bg_btn_hover"],
            accent_bg=t["accent"],
        )
        self.drawer_btn.pack(side=tk.LEFT, padx=(0, 12))

        self.spec_lbl = tk.Label(
            topbar,
            text="FLAC | -- bit / -- kHz",
            font=("Consolas", 10, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_bar"],
            cursor="hand2",
        )
        self.spec_lbl.pack(side=tk.LEFT)
        self.spec_lbl.bind("<Button-1>", lambda _e: self.open_inspector())
        self.spec_lbl.bind("<Enter>", lambda _e: self.spec_lbl.configure(fg=t["accent"]))
        self.spec_lbl.bind("<Leave>", lambda _e: self.spec_lbl.configure(fg=t["fg_bright"]))

        vol_wrap = tk.Frame(topbar, bg=t["bg_bar"])
        vol_wrap.pack(side=tk.RIGHT)
        tk.Label(
            vol_wrap,
            text="VOL",
            fg=t["fg_muted"],
            bg=t["bg_bar"],
            font=("Consolas", 9, "bold"),
        ).pack(side=tk.LEFT, padx=(0, 6))

        self.vol_slider = SleekSlider(
            vol_wrap,
            min_val=0,
            max_val=100,
            value=self.volume,
            width=120,
            height=22,
            track_h=5,
            bg=t["bg_bar"],
            trough_color=t["bg_header"],
            fill_color=t["primary"],
            thumb_color=t["fg_bright"],
            thumb_ring=t["accent"],
            on_change=self.set_volume,
        )
        self.vol_slider.pack(side=tk.LEFT)

        body = tk.Frame(self.root, bg=t["bg_root"])
        body.pack(fill=tk.BOTH, expand=True, padx=14, pady=12)

        self.drawer_frame = tk.Frame(
            body,
            bg=t["bg_panel"],
            width=280,
            highlightbackground=t["border"],
            highlightthickness=1,
        )
        self.drawer_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14))
        self.drawer_frame.pack_propagate(False)

        q_top = tk.Frame(self.drawer_frame, bg=t["bg_header"], padx=10, pady=8)
        q_top.pack(fill=tk.X)
        tk.Label(
            q_top,
            text="PLAYLIST QUEUE",
            font=("Consolas", 9, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_header"],
        ).pack(side=tk.LEFT)

        self.make_btn(q_top, "Clear", self.clear_list, compact=True).pack(side=tk.RIGHT)

        q_actions = tk.Frame(self.drawer_frame, bg=t["bg_panel"], padx=8, pady=8)
        q_actions.pack(fill=tk.X)
        self.make_box_btn(q_actions, "file", "+ Files", self.add_files, width=82, height=32).pack(side=tk.LEFT, padx=(0, 6))
        self.make_box_btn(q_actions, "folder", "+ Folder", self.add_folder, width=86, height=32).pack(side=tk.LEFT)
        self.make_box_btn(q_actions, "save", "Save", self.save_state, width=72, height=32).pack(side=tk.RIGHT)

        list_box_wrap = tk.Frame(self.drawer_frame, bg=t["bg_panel"], padx=6, pady=4)
        list_box_wrap.pack(fill=tk.BOTH, expand=True)

        sb = tk.Scrollbar(list_box_wrap, bg=t["bg_btn"], troughcolor=t["bg_panel"])
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            list_box_wrap,
            bg=t["bg_panel"],
            fg=t["fg_main"],
            selectbackground=t["primary"],
            selectforeground=t["fg_dark"],
            activestyle="none",
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 9),
            yscrollcommand=sb.set,
        )
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.listbox.bind("<Double-1>", self.on_pick)
        sb.config(command=self.listbox.yview)

        stage = tk.Frame(body, bg=t["bg_root"])
        stage.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        hero = tk.Frame(
            stage,
            bg=t["bg_panel"],
            padx=18,
            pady=16,
            highlightbackground=t["border"],
            highlightthickness=1,
        )
        hero.pack(fill=tk.X, pady=(0, 12))

        self.art_canvas = tk.Canvas(
            hero,
            width=self.ART_SIZE,
            height=self.ART_SIZE,
            bg=t["bg_art_empty"],
            highlightthickness=1,
            highlightbackground=t["border"],
            bd=0,
        )
        self.art_canvas.pack(side=tk.LEFT, padx=(0, 20))
        self.draw_empty_art()

        meta = tk.Frame(hero, bg=t["bg_panel"])
        meta.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.title_lbl = tk.Label(
            meta,
            text="No track loaded",
            font=("Segoe UI", 20, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_panel"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=420,
        )
        self.title_lbl.pack(fill=tk.X, pady=(2, 0))

        self.sub_lbl = tk.Label(
            meta,
            text="Open queue to load FLAC files or a folder",
            font=("Segoe UI", 10),
            fg=t["fg_muted"],
            bg=t["bg_panel"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=420,
        )
        self.sub_lbl.pack(fill=tk.X, pady=(4, 14))

        time_row = tk.Frame(meta, bg=t["bg_panel"])
        time_row.pack(fill=tk.X)

        self.time_lbl = tk.Label(
            time_row,
            text="00:00 / 00:00",
            font=("Consolas", 10),
            fg=t["fg_main"],
            bg=t["bg_panel"],
        )
        self.time_lbl.pack(side=tk.RIGHT)

        self.seek = SleekSlider(
            meta,
            min_val=0,
            max_val=100,
            value=0,
            width=400,
            height=24,
            track_h=6,
            bg=t["bg_panel"],
            trough_color=t["bg_btn"],
            fill_color=t["primary"],
            thumb_color=t["fg_bright"],
            thumb_ring=t["accent"],
            on_press=self.on_seek_press,
            on_change=self.on_seek_drag,
            on_release=self.on_seek_release,
        )
        self.seek.pack(fill=tk.X, pady=(8, 12))

        ctrl_row = tk.Frame(meta, bg=t["bg_panel"])
        ctrl_row.pack(fill=tk.X)

        round_group = tk.Frame(ctrl_row, bg=t["bg_panel"])
        round_group.pack(side=tk.LEFT)

        self.prev_btn = self.make_round_btn(round_group, "prev", "Prev", self.prev_track)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.rew10_btn = self.make_round_btn(round_group, "rew10", "-10s", lambda: self.seek_relative(-10.0))
        self.rew10_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.play_btn = self.make_round_btn(round_group, "play", "Play", self.toggle_play, accent=True)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.fwd10_btn = self.make_round_btn(round_group, "fwd10", "+10s", lambda: self.seek_relative(10.0))
        self.fwd10_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.next_btn = self.make_round_btn(round_group, "next", "Next", self.next_track)
        self.next_btn.pack(side=tk.LEFT, padx=(0, 4))

        self.stop_btn = self.make_round_btn(round_group, "stop", "Stop", self.stop_track)
        self.stop_btn.pack(side=tk.LEFT)

        self.mode_btn = self.make_round_btn(ctrl_row, self.playback_mode, "Mode", self.cycle_playback_mode)
        self.mode_btn.pack(side=tk.RIGHT)
        self.sync_mode_button_visual()

        lyrics_card = tk.Frame(
            stage,
            bg=t["bg_panel"],
            highlightbackground=t["border"],
            highlightthickness=1,
        )
        lyrics_card.pack(fill=tk.BOTH, expand=True)

        self.lyr_canvas = tk.Canvas(
            lyrics_card,
            bg=t["bg_panel"],
            highlightthickness=0,
            bd=0,
        )
        lyr_sb = tk.Scrollbar(lyrics_card, bg=t["bg_btn"], troughcolor=t["bg_panel"], command=self.on_scrollbar_cmd)
        self.lyr_canvas.configure(yscrollcommand=lyr_sb.set)

        lyr_sb.pack(side=tk.RIGHT, fill=tk.Y)
        self.lyr_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.lyr_inner = tk.Frame(self.lyr_canvas, bg=t["bg_panel"])
        self.lyr_win_id = self.lyr_canvas.create_window((0, 0), window=self.lyr_inner, anchor="nw")

        self.lyr_inner.bind("<Configure>", self.on_lyrics_configure)
        self.lyr_canvas.bind("<Configure>", self.on_lyrics_canvas_resize)

        for target in (self.lyr_canvas, self.lyr_inner):
            target.bind("<MouseWheel>", self.on_lyrics_wheel)
            target.bind("<Button-4>", self.on_lyrics_wheel)
            target.bind("<Button-5>", self.on_lyrics_wheel)

    def toggle_drawer(self):
        if self.drawer_open:
            self.drawer_frame.pack_forget()
            self.drawer_open = False
        else:
            self.drawer_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 14), before=self.drawer_frame.master.winfo_children()[1])
            self.drawer_open = True

    def on_scrollbar_cmd(self, *args):
        self._cancel_scroll_anim()
        self.user_scrolled_lyrics = True
        if self._scroll_reset_timer is not None:
            try:
                self.root.after_cancel(self._scroll_reset_timer)
            except Exception:
                pass
        self._scroll_reset_timer = self.root.after(4500, self.resume_auto_lyrics)
        self.lyr_canvas.yview(*args)

    def on_lyrics_configure(self, _event):
        self.lyr_canvas.configure(scrollregion=self.lyr_canvas.bbox("all"))

    def on_lyrics_canvas_resize(self, event):
        self.lyr_canvas.itemconfig(self.lyr_win_id, width=event.width)
        wrap_w = max(180, event.width - 56)
        for lbl in self.lyric_labels:
            lbl.configure(wraplength=wrap_w)
        self.lyr_inner.update_idletasks()
        self.lyr_canvas.configure(scrollregion=self.lyr_canvas.bbox("all"))

    def on_lyrics_wheel(self, event):
        if getattr(event, "num", None) == 4:
            steps = -3
        elif getattr(event, "num", None) == 5:
            steps = 3
        else:
            delta = int(event.delta)
            if delta == 0:
                return "break"
            raw_units = -delta / 40.0
            steps = int(raw_units)
            if steps == 0:
                steps = -1 if delta > 0 else 1
            steps = max(-6, min(6, steps))

        self._cancel_scroll_anim()
        self.lyr_canvas.yview_scroll(steps, "units")
        self.user_scrolled_lyrics = True
        if self._scroll_reset_timer is not None:
            try:
                self.root.after_cancel(self._scroll_reset_timer)
            except Exception:
                pass
        self._scroll_reset_timer = self.root.after(4500, self.resume_auto_lyrics)
        return "break"

    def _cancel_scroll_anim(self):
        if self._scroll_anim_job is not None:
            try:
                self.root.after_cancel(self._scroll_anim_job)
            except Exception:
                pass
            self._scroll_anim_job = None

    def resume_auto_lyrics(self):
        self.user_scrolled_lyrics = False
        self._scroll_reset_timer = None
        if self.active_lyric_idx >= 0:
            self.scroll_to_lyric(self.active_lyric_idx)

    def clear_lyrics_ui(self):
        self._cancel_scroll_anim()
        if self._scroll_reset_timer is not None:
            try:
                self.root.after_cancel(self._scroll_reset_timer)
            except Exception:
                pass
            self._scroll_reset_timer = None
        for child in self.lyr_inner.winfo_children():
            child.destroy()
        self.lyric_cues = []
        self.active_lyric_idx = -1
        self.lyric_labels = []
        self.lyric_rows = []
        self.user_scrolled_lyrics = False
        self.lyr_canvas.yview_moveto(0.0)
        self.lyr_canvas.configure(scrollregion=(0, 0, 0, 0))

    def _bind_wheel_recursive(self, widget):
        widget.bind("<MouseWheel>", self.on_lyrics_wheel)
        widget.bind("<Button-4>", self.on_lyrics_wheel)
        widget.bind("<Button-5>", self.on_lyrics_wheel)
        for child in widget.winfo_children():
            self._bind_wheel_recursive(child)

    def load_lyrics_from_flac(self, flac_obj):
        t = self.THEME
        self.clear_lyrics_ui()
        if not flac_obj.tags:
            return

        raw_lyrics = None
        for key in ("LYRICS", "UNSYNCEDLYRICS", "SYNCEDLYRICS"):
            if key in flac_obj.tags:
                raw_lyrics = join_tag_values(flac_obj.tags[key])
                if raw_lyrics.strip():
                    break

        if not raw_lyrics:
            return

        cues = parse_synced_lyrics(raw_lyrics)
        if not cues:
            lbl = tk.Label(
                self.lyr_inner,
                text=clean_word_tags(raw_lyrics.strip()),
                font=("Segoe UI", 11),
                fg=t["fg_muted"],
                bg=t["bg_panel"],
                justify=tk.LEFT,
                anchor="w",
                wraplength=max(200, self.lyr_canvas.winfo_width() - 56),
                padx=24,
                pady=18,
            )
            lbl.pack(fill=tk.X, anchor="w")
            self.lyric_labels.append(lbl)
            self._bind_wheel_recursive(self.lyr_inner)
            self.lyr_inner.update_idletasks()
            self.lyr_canvas.configure(scrollregion=self.lyr_canvas.bbox("all"))
            return

        self.lyric_cues = cues

        tk.Frame(self.lyr_inner, height=80, bg=t["bg_panel"]).pack(fill=tk.X)

        wrap_w = max(200, self.lyr_canvas.winfo_width() - 56)
        for sec, text in cues:
            row = tk.Frame(self.lyr_inner, bg=t["bg_panel"], padx=24, pady=6)
            row.pack(fill=tk.X, anchor="w")

            lbl = tk.Label(
                row,
                text=text,
                font=("Segoe UI", 12, "bold"),
                fg=t["fg_dim"],
                bg=t["bg_panel"],
                justify=tk.LEFT,
                anchor="w",
                wraplength=wrap_w,
                cursor="hand2",
            )
            lbl.pack(fill=tk.X, anchor="w")
            lbl.bind("<Button-1>", lambda _e, ts=sec: self.jump_to_seconds(ts))
            row.bind("<Button-1>", lambda _e, ts=sec: self.jump_to_seconds(ts))

            self.lyric_rows.append(row)
            self.lyric_labels.append(lbl)

        tk.Frame(self.lyr_inner, height=130, bg=t["bg_panel"]).pack(fill=tk.X)
        self._bind_wheel_recursive(self.lyr_inner)
        self.lyr_inner.update_idletasks()
        self.lyr_canvas.configure(scrollregion=self.lyr_canvas.bbox("all"))
        self.highlight_lyric_at(0.0)

    def jump_to_seconds(self, sec):
        if self.idx < 0 or self.duration <= 0:
            return
        clamped = max(0.0, min(float(sec), max(0.0, self.duration - 0.2)))
        was_paused = self.paused
        self.user_scrolled_lyrics = False
        self.play_at(self.idx, start_sec=clamped)
        if was_paused:
            with self.lock:
                self.paused = True
            self.sync_play_button_visual(False)

    def seek_relative(self, delta_sec):
        if self.idx < 0 or self.duration <= 0:
            return
        with self.lock:
            cur = self.pos
        target = max(0.0, min(cur + float(delta_sec), max(0.0, self.duration - 0.2)))
        self.jump_to_seconds(target)

    def highlight_lyric_at(self, cur_sec):
        t = self.THEME
        if not self.lyric_cues or not self.lyric_labels:
            return

        new_idx = -1
        for i, (sec, _txt) in enumerate(self.lyric_cues):
            if cur_sec + 0.12 >= sec:
                new_idx = i
            else:
                break

        if new_idx == self.active_lyric_idx:
            return

        self.active_lyric_idx = new_idx

        for i, lbl in enumerate(self.lyric_labels):
            if i == new_idx:
                lbl.configure(font=("Segoe UI", 15, "bold"), fg=t["accent"])
            elif i < new_idx:
                lbl.configure(font=("Segoe UI", 12, "bold"), fg=t["fg_dim"])
            else:
                lbl.configure(font=("Segoe UI", 12, "bold"), fg=t["fg_muted"])

        self.lyr_inner.update_idletasks()
        self.lyr_canvas.configure(scrollregion=self.lyr_canvas.bbox("all"))

        if 0 <= new_idx and not self.user_scrolled_lyrics:
            self.scroll_to_lyric(new_idx)

    def scroll_to_lyric(self, index):
        if self.user_scrolled_lyrics or not (0 <= index < len(self.lyric_rows)):
            return
        self.lyr_inner.update_idletasks()
        total_h = self.lyr_inner.winfo_reqheight()
        view_h = self.lyr_canvas.winfo_height()
        if total_h <= view_h or total_h <= 0 or view_h <= 0:
            return

        row = self.lyric_rows[index]
        row_center = row.winfo_y() + (row.winfo_reqheight() / 2.0)
        target_top = row_center - (view_h * 0.36)
        max_top = max(1.0, total_h - view_h)
        target_frac = max(0.0, min(1.0, target_top / max_top))

        cur_frac = self.lyr_canvas.yview()[0]
        if abs(target_frac - cur_frac) < 0.002:
            return

        self._cancel_scroll_anim()
        steps = 6
        step_n = 0

        def _step():
            nonlocal step_n
            if self.user_scrolled_lyrics:
                self._scroll_anim_job = None
                return
            step_n += 1
            t_ease = step_n / float(steps)
            next_frac = cur_frac + (target_frac - cur_frac) * t_ease
            self.lyr_canvas.yview_moveto(next_frac)
            if step_n < steps:
                self._scroll_anim_job = self.root.after(22, _step)
            else:
                self._scroll_anim_job = None

        _step()

    def draw_empty_art(self):
        t = self.THEME
        self.art_canvas.delete("all")
        s = self.ART_SIZE
        self.art_canvas.create_rectangle(14, 14, s - 14, s - 14, outline=t["border"], width=1)
        self.art_canvas.create_text(
            s // 2,
            s // 2,
            text="NO ART",
            fill=t["fg_dim"],
            font=("Consolas", 11, "bold"),
        )

    def load_art(self, flac_obj):
        if flac_obj.pictures:
            try:
                im = Image.open(io.BytesIO(flac_obj.pictures[0].data))
                im = im.resize((self.ART_SIZE, self.ART_SIZE), Image.Resampling.LANCZOS)
                self.art_img = ImageTk.PhotoImage(im)
                self.art_canvas.delete("all")
                self.art_canvas.create_image(0, 0, anchor="nw", image=self.art_img)
                return
            except Exception:
                pass
        self.art_img = None
        self.draw_empty_art()

    def stop_stream(self):
        with self.lock:
            st = self.stream
            sf_obj = self.snd
            self.stream = None
            self.snd = None
            self.playing = False
            self.paused = False
            self.ended = False
            self.stream_sr = 0
            self.stream_ch = 0

        if st is not None:
            try:
                st.stop()
                st.close()
            except Exception:
                pass
        if sf_obj is not None:
            try:
                sf_obj.close()
            except Exception:
                pass

    def audio_cb(self, outdata, frames, _time_info, _status):
        with self.lock:
            if self.snd is None or self.paused or not self.playing:
                outdata.fill(0)
                return

            chunk = self.snd.read(frames, dtype="float32", always_2d=True)
            gain = self.volume / 100.0
            n = len(chunk)

            if n > 0:
                outdata[:n] = chunk * gain
                self.pos = self.snd.tell() / self.snd.samplerate

            if n < frames:
                outdata[n:].fill(0)
                self.playing = False
                self.ended = True
                raise sd.CallbackStop()

    def start_stream(self, path, start_sec=0.0):
        self.stop_stream()

        snd = sf.SoundFile(path, mode="r")
        sr = int(snd.samplerate)
        ch = int(snd.channels)

        frame_pos = max(0, min(int(start_sec * sr), max(0, len(snd) - 1)))
        if frame_pos > 0:
            snd.seek(frame_pos)

        with self.lock:
            self.snd = snd
            self.stream_sr = sr
            self.stream_ch = ch
            self.pos = snd.tell() / sr if sr > 0 else 0.0
            self.playing = True
            self.paused = False
            self.ended = False

        st = sd.OutputStream(
            samplerate=sr,
            channels=ch,
            dtype="float32",
            blocksize=1024,
            callback=self.audio_cb,
        )
        st.start()
        with self.lock:
            self.stream = st

    @staticmethod
    def _section_heading(title):
        line = "─" * 56
        return f"\n{title.upper()}\n{line}"

    @staticmethod
    def _kv_row(label, value, width=22):
        return f"  {label:<{width}} : {value}"

    def build_inspector_report(self):
        out = [
            "PLAYFLAC — INSPECTOR REPORT",
            "═" * 56,
        ]

        out.append(self._section_heading("System & Environment"))
        out.append(self._kv_row("Operating System", f"{platform.system()} {platform.release()} ({platform.version()})"))
        out.append(self._kv_row("Architecture", platform.machine()))
        out.append(self._kv_row("Runtime Mode", f"{'Executable' if getattr(sys, 'frozen', False) else 'Script'} • Python {platform.python_version()}"))
        out.append(self._kv_row("Application Folder", self.app_dir))
        state_status = "Present" if os.path.exists(self.state_path) else "Not Found"
        out.append(self._kv_row("State File", f"{self.state_path} ({state_status})"))

        out.append(self._section_heading("Stream & Playback Status"))
        out.append(self._kv_row("Audio Pipeline", "libsndfile (soundfile) -> float32 PCM -> PortAudio (sounddevice)"))
        with self.lock:
            sr = self.stream_sr
            ch = self.stream_ch
            playing = self.playing
            paused = self.paused
            pos = self.pos
            active = self.stream is not None and self.stream.active

        state = "Paused" if paused else ("Playing" if playing else "Stopped")
        out.append(self._kv_row("Stream Status", f"{'Active' if active else 'Inactive'} — {state}"))
        out.append(self._kv_row("Sample Rate", f"{sr:,} Hz ({sr / 1000:.1f} kHz)" if sr > 0 else "—"))
        out.append(self._kv_row("Channels", str(ch) if ch > 0 else "—"))
        out.append(self._kv_row("Buffer Format", "32-bit float PCM (lossless decode)"))
        out.append(self._kv_row("Elapsed / Duration", f"{format_seconds(pos)} / {format_seconds(self.duration)} ({pos:.2f}s / {self.duration:.2f}s)"))
        out.append(self._kv_row("Volume Level", f"{self.volume}%"))
        out.append(self._kv_row("Playback Mode", f"{self.playback_mode} (shuffle={self.shuffle}, repeat={self.repeat})"))
        out.append(self._kv_row("Playlist Queue", f"{len(self.tracks)} tracks (active index: {self.idx})"))

        out.append(self._section_heading("Audio Output Devices"))
        try:
            devs = sd.query_devices()
            _, default_out = sd.default.device
            out.append(f"  {'ID':<4}  {'Device Name':<44}  {'Ch':>2}  {'Rate':>10}  {'Role'}")
            out.append(f"  {'─' * 4}  {'─' * 44}  {'─' * 2}  {'─' * 10}  {'─' * 8}")
            for i, d in enumerate(devs):
                if d.get("max_output_channels", 0) > 0:
                    role = "Default" if i == default_out else "—"
                    d_name = str(d["name"])
                    if len(d_name) > 44:
                        d_name = d_name[:41] + "..."
                    out.append(
                        f"  [{i:<2}]  {d_name:<44}  {d['max_output_channels']:>2}  {d['default_samplerate']:>7.0f} Hz  {role}"
                    )
        except Exception as e:
            out.append(f"  Unable to enumerate output devices: {e}")

        out.append(self._section_heading("Current Track Details"))
        if 0 <= self.idx < len(self.tracks):
            p = self.tracks[self.idx]
            out.append(self._kv_row("File Path", p))
            try:
                sz = os.path.getsize(p)
                out.append(self._kv_row("File Size", f"{sz:,} bytes ({sz / (1024 * 1024):.2f} MiB)"))
            except Exception as e:
                out.append(self._kv_row("File Size", f"Unavailable ({e})"))

            try:
                f = FLAC(p)
                info = f.info
                out.append(self._kv_row("Sample Rate", f"{info.sample_rate:,} Hz ({info.sample_rate / 1000:.1f} kHz)"))
                out.append(self._kv_row("Bit Depth", f"{info.bits_per_sample}-bit"))
                out.append(self._kv_row("Channels", str(info.channels)))
                out.append(self._kv_row("Total Samples", f"{info.total_samples:,}"))
                out.append(self._kv_row("Track Length", f"{info.length:.3f}s"))
                out.append(self._kv_row("Bitrate", f"{info.bitrate / 1000:.1f} kbps ({info.bitrate:,} bps)"))

                md5_num = getattr(info, "md5_signature", 0) or 0
                md5_str = f"{md5_num:032x}" if md5_num else "N/A"
                vendor = (
                    getattr(f.tags, "vendor", None)
                    or getattr(info, "vendor", None)
                    or "N/A"
                )
                out.append(self._kv_row("MD5 Checksum", md5_str))
                out.append(self._kv_row("Encoder / Vendor", str(vendor)))
                out.append(self._kv_row("Embedded Artwork", f"{len(f.pictures)} image(s)"))

                out.append("\n  Metadata Tags")
                out.append(f"  {'─' * 52}")
                if f.tags:
                    for k, vals in f.tags:
                        if str(k).upper() in self.HIDDEN_INSPECTOR_TAGS:
                            continue
                        joined = join_tag_values(vals)
                        tag_label = str(k).upper()
                        if "\n" in joined:
                            out.append(f"  {tag_label:<18} :")
                            for line in joined.splitlines():
                                out.append(f"    • {line}")
                        else:
                            out.append(f"  {tag_label:<18} : {joined}")
                else:
                    out.append("  No metadata tags present.")
            except Exception as e:
                out.append(self._kv_row("FLAC Inspection Error", str(e)))
        else:
            out.append("  No track currently selected in queue.")

        return "\n".join(out)

    def open_inspector(self):
        t = self.THEME
        if self.inspector_win is not None and self.inspector_win.winfo_exists():
            self.inspector_win.lift()
            self.inspector_win.focus_force()
            self.refresh_inspector(force=True)
            return

        win = tk.Toplevel(self.root)
        win.title("PlayFlac — Inspector")
        win.geometry("740x580")
        win.configure(bg=t["bg_root"])
        self.inspector_win = win

        bar = tk.Frame(win, bg=t["bg_bar"], padx=12, pady=8)
        bar.pack(fill=tk.X)

        tk.Label(
            bar,
            text="Inspector",
            font=("Segoe UI", 11, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_bar"],
        ).pack(side=tk.LEFT)

        self.make_btn(bar, "Refresh", lambda: self.refresh_inspector(force=True), compact=True).pack(side=tk.RIGHT, padx=(6, 0))
        self.make_btn(bar, "Copy", self.copy_inspector_report, compact=True).pack(side=tk.RIGHT)

        box_wrap = tk.Frame(win, bg=t["bg_panel"], padx=6, pady=6)
        box_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=12)

        sb = tk.Scrollbar(box_wrap, bg=t["bg_btn"], troughcolor=t["bg_panel"])
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        box = tk.Text(
            box_wrap,
            bg=t["bg_panel"],
            fg=t["fg_main"],
            insertbackground=t["accent"],
            relief=tk.FLAT,
            bd=0,
            font=("Consolas", 10),
            wrap=tk.WORD,
            yscrollcommand=sb.set,
        )
        box.pack(fill=tk.BOTH, expand=True)
        sb.config(command=box.yview)
        self.inspector_box = box
        self._last_report = ""

        self.refresh_inspector(force=True)

    def refresh_inspector(self, force=False):
        if self.inspector_box is not None and self.inspector_box.winfo_exists():
            txt = self.build_inspector_report()
            if not force and txt == self._last_report:
                return
            self._last_report = txt
            y_top, _ = self.inspector_box.yview()
            self.inspector_box.configure(state=tk.NORMAL)
            self.inspector_box.delete("1.0", tk.END)
            self.inspector_box.insert("1.0", txt)
            self.inspector_box.configure(state=tk.DISABLED)
            self.inspector_box.yview_moveto(y_top)

    def copy_inspector_report(self):
        txt = self.build_inspector_report()
        self.root.clipboard_clear()
        self.root.clipboard_append(txt)
        messagebox.showinfo("Copied", "Inspector report copied to clipboard.")

    def show_track_meta(self, path, select=True):
        fallback = os.path.basename(path)
        try:
            f = FLAC(path)
            title = join_tag_values(f["title"]) if "title" in f else fallback
            artist = join_tag_values(f["artist"]) if "artist" in f else "Unknown Artist"
            album = join_tag_values(f["album"]) if "album" in f else ""
            khz = f.info.sample_rate / 1000.0
            bps = f.info.bits_per_sample
            self.duration = float(f.info.length)

            self.title_lbl.config(text=title.splitlines()[0] if title else fallback)
            sub_line = f"{artist.splitlines()[0]}  •  {album.splitlines()[0]}" if album else artist.splitlines()[0]
            self.sub_lbl.config(text=sub_line)
            self.spec_lbl.config(text=f"FLAC | {bps}-bit / {khz:.1f} kHz")
            self.time_lbl.config(text=f"00:00 / {format_seconds(self.duration)}")
            self.seek.set_range(0, max(1, int(self.duration)))
            self.seek.set(0)
            self.load_art(f)
            self.load_lyrics_from_flac(f)
        except Exception:
            self.duration = 0.0
            self.title_lbl.config(text=fallback)
            self.sub_lbl.config(text="Metadata unavailable")
            self.spec_lbl.config(text="FLAC")
            self.time_lbl.config(text="00:00 / 00:00")
            self.seek.set_range(0, 1)
            self.seek.set(0)
            self.art_img = None
            self.draw_empty_art()
            self.clear_lyrics_ui()

        if select and self.idx >= 0:
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(self.idx)
            self.listbox.activate(self.idx)
            self.listbox.see(self.idx)

        self.refresh_inspector(force=True)

    def add_files(self):
        files = filedialog.askopenfilenames(
            title="Select FLAC Files",
            filetypes=[("FLAC Audio", "*.flac"), ("All Files", "*.*")],
        )
        for p in files:
            ap = os.path.abspath(p)
            if ap not in self.tracks:
                self.tracks.append(ap)
                self.listbox.insert(tk.END, f"  {os.path.basename(ap)}")
        self.save_state()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select Folder with FLAC Files")
        if not folder:
            return
        added = 0
        for cur_root, _, names in os.walk(folder):
            for name in sorted(names):
                if name.lower().endswith(".flac"):
                    fp = os.path.abspath(os.path.join(cur_root, name))
                    if fp not in self.tracks:
                        self.tracks.append(fp)
                        self.listbox.insert(tk.END, f"  {name}")
                        added += 1
        if added == 0:
            messagebox.showinfo("No FLAC Files", "No .flac files found in that folder.")
        else:
            self.save_state()

    def clear_list(self):
        self.stop_track()
        self.tracks.clear()
        self.listbox.delete(0, tk.END)
        self.idx = -1
        self.duration = 0.0
        self.pos = 0.0
        self.art_img = None
        self.draw_empty_art()
        self.clear_lyrics_ui()
        self.title_lbl.config(text="No track loaded")
        self.sub_lbl.config(text="Open queue to load FLAC files or a folder")
        self.spec_lbl.config(text="FLAC | -- bit / -- kHz")
        self.time_lbl.config(text="00:00 / 00:00")
        self.seek.set(0)
        self.sync_play_button_visual(False)
        self.save_state()
        self.refresh_inspector(force=True)

    def play_at(self, index, start_sec=0.0):
        if not (0 <= index < len(self.tracks)):
            return

        self.idx = index
        path = self.tracks[index]
        self.show_track_meta(path)

        try:
            self.start_stream(path, start_sec=start_sec)
            if start_sec > 0.0:
                self.pos = start_sec
                self.seek.set(int(start_sec))
                self.time_lbl.config(text=f"{format_seconds(start_sec)} / {format_seconds(self.duration)}")
                self.highlight_lyric_at(start_sec)
            self.sync_play_button_visual(True)
            self.save_state()
            self.refresh_inspector(force=True)
        except Exception as e:
            self.stop_stream()
            messagebox.showerror("Playback Error", f"Could not play file:\n{e}")

    def on_pick(self, _event):
        sel = self.listbox.curselection()
        if sel:
            self.play_at(sel[0])

    def toggle_play(self):
        if not self.tracks:
            return

        with self.lock:
            is_pl = self.playing
            is_pa = self.paused
            has_st = self.stream is not None

        if has_st and is_pl and not is_pa:
            with self.lock:
                self.paused = True
            self.sync_play_button_visual(False)
        elif has_st and is_pa:
            with self.lock:
                self.paused = False
                self.playing = True
            if not self.stream.active:
                try:
                    self.stream.start()
                except Exception:
                    pass
            self.sync_play_button_visual(True)
        else:
            sel = self.listbox.curselection()
            target = sel[0] if sel else (self.idx if self.idx >= 0 else 0)
            self.play_at(target)
        self.refresh_inspector(force=True)

    def stop_track(self):
        self.stop_stream()
        self.pos = 0.0
        self.sync_play_button_visual(False)
        self.seek.set(0)
        if self.duration > 0:
            self.time_lbl.config(text=f"00:00 / {format_seconds(self.duration)}")
        self.refresh_inspector(force=True)

    def next_index(self):
        if self.shuffle and len(self.tracks) > 1:
            pool = [i for i in range(len(self.tracks)) if i != self.idx]
            return random.choice(pool)
        return (self.idx + 1) % len(self.tracks)

    def next_track(self):
        if self.tracks:
            self.play_at(self.next_index())

    def prev_track(self):
        if self.tracks:
            self.play_at((self.idx - 1) % len(self.tracks))

    def cycle_playback_mode(self):
        cur_i = self.MODE_CYCLE.index(self.playback_mode) if self.playback_mode in self.MODE_CYCLE else 0
        next_mode = self.MODE_CYCLE[(cur_i + 1) % len(self.MODE_CYCLE)]
        self.apply_playback_mode(next_mode)
        self.sync_mode_button_visual()
        self.save_state()
        self.refresh_inspector(force=True)

    def set_volume(self, val):
        self.volume = int(float(val))

    def on_seek_press(self, _event):
        self.scrubbing = True

    def on_seek_drag(self, val):
        if self.scrubbing and self.duration > 0:
            t = float(val)
            self.time_lbl.config(text=f"{format_seconds(t)} / {format_seconds(self.duration)}")
            self.highlight_lyric_at(t)

    def on_seek_release(self, _event):
        target = float(self.seek.get())
        self.scrubbing = False
        if self.idx >= 0 and self.duration > 0:
            was_paused = self.paused
            self.play_at(self.idx, start_sec=target)
            if was_paused:
                with self.lock:
                    self.paused = True
                self.sync_play_button_visual(False)

    def save_state(self):
        payload = {
            "volume": self.volume,
            "mode": self.playback_mode,
            "shuffle": self.shuffle,
            "repeat": self.repeat,
            "index": self.idx,
            "tracks": [make_portable_path(p, self.app_dir) for p in self.tracks],
        }
        try:
            with open(self.state_path, "w", encoding="utf-8") as fp:
                json.dump(payload, fp, indent=2)
        except Exception:
            pass

    def load_state(self):
        if not os.path.exists(self.state_path):
            return
        try:
            with open(self.state_path, "r", encoding="utf-8") as fp:
                data = json.load(fp)
        except Exception:
            return

        self.volume = int(data.get("volume", 80))
        self.vol_slider.set(self.volume)

        saved_mode = data.get("mode")
        if saved_mode in self.MODE_CYCLE:
            self.apply_playback_mode(saved_mode)
        else:
            shuf = bool(data.get("shuffle", False))
            rep = data.get("repeat", "all")
            if shuf:
                self.apply_playback_mode("shuffle")
            elif rep == "one":
                self.apply_playback_mode("repeat_one")
            else:
                self.apply_playback_mode("repeat_all")
        self.sync_mode_button_visual()

        for raw in data.get("tracks", []):
            full = resolve_portable_path(raw, self.app_dir)
            if os.path.exists(full) and full not in self.tracks:
                self.tracks.append(full)
                self.listbox.insert(tk.END, f"  {os.path.basename(full)}")

        saved_idx = data.get("index", -1)
        if 0 <= saved_idx < len(self.tracks):
            self.idx = saved_idx
            self.show_track_meta(self.tracks[saved_idx])

    def on_close(self):
        self.save_state()
        self.stop_stream()
        self._cancel_scroll_anim()
        if self._scroll_reset_timer is not None:
            try:
                self.root.after_cancel(self._scroll_reset_timer)
            except Exception:
                pass
        if self.inspector_win is not None and self.inspector_win.winfo_exists():
            self.inspector_win.destroy()
        self.root.destroy()

    def poll(self):
        with self.lock:
            ended = self.ended
            playing = self.playing
            paused = self.paused
            cur_pos = self.pos

        if self.idx >= 0 and not paused and not self.scrubbing:
            if playing:
                shown = min(cur_pos, self.duration) if self.duration > 0 else cur_pos
                self.seek.set(int(shown))
                self.time_lbl.config(text=f"{format_seconds(shown)} / {format_seconds(self.duration)}")
                self.highlight_lyric_at(shown)
            elif ended and self.duration > 0:
                if self.repeat == "one":
                    self.play_at(self.idx)
                elif self.idx + 1 < len(self.tracks) or self.repeat == "all":
                    self.next_track()
                else:
                    self.stop_stream()
                    self.seek.set(0)
                    self.time_lbl.config(text=f"00:00 / {format_seconds(self.duration)}")
                    self.sync_play_button_visual(False)

        self.refresh_inspector()
        self.root.after(150, self.poll)


if __name__ == "__main__":
    root = tk.Tk()
    app = PlayFlac(root)
    root.mainloop()