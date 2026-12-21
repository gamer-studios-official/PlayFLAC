from collections import deque
import io
import json
import os
import platform
import random
import re
import shutil
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, simpledialog

import mutagen
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageTk
import sounddevice as sd
import soundfile as sf


SUPPORTED_EXTENSIONS = {
    ".flac", ".wav", ".wave", ".aif", ".aiff", ".aifc",
    ".mp3", ".ogg", ".oga", ".opus",
    ".m4a", ".aac", ".mp4", ".wma", ".wv",
    ".ac3", ".eac3", ".ec3", ".dts", ".dtshd", ".thd", ".mka", ".mp2",
}

SOUNDFILE_NATIVE_EXTS = {".flac", ".wav", ".wave", ".aif", ".aiff", ".aifc", ".ogg", ".oga"}

EQ_FREQS = (31, 62, 125, 250, 500, 1000, 2000, 4000, 8000, 16000)

EQ_PRESETS = {
    "Flat": [0.0] * 10,
    "Hi-Fi Warmth": [2.5, 2.0, 1.0, 0.0, -0.5, 0.0, 0.8, 1.2, 1.5, 1.0],
    "Bass Boost": [6.0, 4.8, 3.2, 1.2, 0.0, 0.0, 0.0, 0.5, 1.0, 1.2],
    "Vocal Clarity": [-1.5, -0.5, 0.5, 2.0, 3.5, 4.0, 3.2, 1.8, 1.0, 0.5],
}

THEMES = {
    "Midnight": {
        "bg_root": "#090D14",
        "bg_bar": "#111925",
        "bg_panel": "#111925",
        "bg_header": "#192536",
        "bg_btn": "#192536",
        "bg_btn_hover": "#223249",
        "bg_art_empty": "#192536",
        "border": "#1F2E43",
        "primary": "#35D6C5",
        "primary_hover": "#28B7A8",
        "accent": "#35D6C5",
        "accent_hover": "#28B7A8",
        "secondary": "#65AFFF",
        "tertiary": "#B69AFF",
        "fg_bright": "#F2F5F9",
        "fg_main": "#A5B1C2",
        "fg_muted": "#A5B1C2",
        "fg_dim": "#68778A",
        "fg_dark": "#090D14",
    },
    "Amethyst": {
        "bg_root": "#17121F",
        "bg_bar": "#21192E",
        "bg_panel": "#21192E",
        "bg_header": "#2D223F",
        "bg_btn": "#2D223F",
        "bg_btn_hover": "#3B2D52",
        "bg_art_empty": "#2D223F",
        "border": "#3F3058",
        "primary": "#B69AFF",
        "primary_hover": "#9E7DF2",
        "accent": "#B69AFF",
        "accent_hover": "#9E7DF2",
        "secondary": "#65AFFF",
        "tertiary": "#35D6C5",
        "fg_bright": "#F5F2FA",
        "fg_main": "#B9AFC9",
        "fg_muted": "#B9AFC9",
        "fg_dim": "#7D7194",
        "fg_dark": "#17121F",
    },
    "Daylight": {
        "bg_root": "#EEF2F6",
        "bg_bar": "#F8FAFC",
        "bg_panel": "#F8FAFC",
        "bg_header": "#E3E9F0",
        "bg_btn": "#E3E9F0",
        "bg_btn_hover": "#D3DCE6",
        "bg_art_empty": "#E3E9F0",
        "border": "#CBD5E1",
        "primary": "#0F8A82",
        "primary_hover": "#0B6E68",
        "accent": "#0F8A82",
        "accent_hover": "#0B6E68",
        "secondary": "#2563EB",
        "tertiary": "#7C3AED",
        "fg_bright": "#0F172A",
        "fg_main": "#334155",
        "fg_muted": "#475569",
        "fg_dim": "#64748B",
        "fg_dark": "#F8FAFC",
    },
    "Cyberpunk Neon": {
        "bg_root": "#0A0914",
        "bg_bar": "#131024",
        "bg_panel": "#131024",
        "bg_header": "#1E1838",
        "bg_btn": "#1E1838",
        "bg_btn_hover": "#2B224E",
        "bg_art_empty": "#1E1838",
        "border": "#362A61",
        "primary": "#FF2E93",
        "primary_hover": "#E01E7C",
        "accent": "#00F0FF",
        "accent_hover": "#00C8D6",
        "secondary": "#FFE600",
        "tertiary": "#B55CFF",
        "fg_bright": "#F8F7FF",
        "fg_main": "#B9B2D9",
        "fg_muted": "#B9B2D9",
        "fg_dim": "#7B72A3",
        "fg_dark": "#0A0914",
    },
    "Nordic Frost": {
        "bg_root": "#161B22",
        "bg_bar": "#1F2630",
        "bg_panel": "#1F2630",
        "bg_header": "#2A3340",
        "bg_btn": "#2A3340",
        "bg_btn_hover": "#364252",
        "bg_art_empty": "#2A3340",
        "border": "#3B4758",
        "primary": "#88C0D0",
        "primary_hover": "#6FAAB9",
        "accent": "#81A1C1",
        "accent_hover": "#6889AB",
        "secondary": "#A3BE8C",
        "tertiary": "#B48EAD",
        "fg_bright": "#ECEFF4",
        "fg_main": "#C5CDD9",
        "fg_muted": "#C5CDD9",
        "fg_dim": "#7E8B9E",
        "fg_dark": "#161B22",
    },
    "Sakura Dusk": {
        "bg_root": "#1A1118",
        "bg_bar": "#261823",
        "bg_panel": "#261823",
        "bg_header": "#362231",
        "bg_btn": "#362231",
        "bg_btn_hover": "#472E41",
        "bg_art_empty": "#362231",
        "border": "#52354B",
        "primary": "#FF8FB1",
        "primary_hover": "#E87297",
        "accent": "#FFC2D4",
        "accent_hover": "#F2A5BD",
        "secondary": "#C39BFF",
        "tertiary": "#8BE9FD",
        "fg_bright": "#FFF4F8",
        "fg_main": "#D4B6C7",
        "fg_muted": "#D4B6C7",
        "fg_dim": "#967588",
        "fg_dark": "#1A1118",
    },
    "Solarized Amber": {
        "bg_root": "#14100C",
        "bg_bar": "#1E1712",
        "bg_panel": "#1E1712",
        "bg_header": "#2C221A",
        "bg_btn": "#2C221A",
        "bg_btn_hover": "#3B2E23",
        "bg_art_empty": "#2C221A",
        "border": "#4A3A2C",
        "primary": "#F4A236",
        "primary_hover": "#DB8B20",
        "accent": "#FFB84D",
        "accent_hover": "#E89F33",
        "secondary": "#E76F51",
        "tertiary": "#E9C46A",
        "fg_bright": "#FDF6EC",
        "fg_main": "#D6C5B1",
        "fg_muted": "#D6C5B1",
        "fg_dim": "#94816B",
        "fg_dark": "#14100C",
    },
    "Emerald Forest": {
        "bg_root": "#0A1410",
        "bg_bar": "#11211B",
        "bg_panel": "#11211B",
        "bg_header": "#193027",
        "bg_btn": "#193027",
        "bg_btn_hover": "#224034",
        "bg_art_empty": "#193027",
        "border": "#2B5243",
        "primary": "#2EE59D",
        "primary_hover": "#1EC885",
        "accent": "#68F0B8",
        "accent_hover": "#4CD89E",
        "secondary": "#56CFE1",
        "tertiary": "#C7F9CC",
        "fg_bright": "#EFFBF5",
        "fg_main": "#A8CBB9",
        "fg_muted": "#A8CBB9",
        "fg_dim": "#638A76",
        "fg_dark": "#0A1410",
    },
    "Velvet Rose": {
        "bg_root": "#190E14",
        "bg_bar": "#24151E",
        "bg_panel": "#24151E",
        "bg_header": "#341F2C",
        "bg_btn": "#341F2C",
        "bg_btn_hover": "#45293B",
        "bg_art_empty": "#341F2C",
        "border": "#57334A",
        "primary": "#F25C88",
        "primary_hover": "#D94370",
        "accent": "#FF85A8",
        "accent_hover": "#EC6B90",
        "secondary": "#F7B267",
        "tertiary": "#C77DFF",
        "fg_bright": "#FFF2F6",
        "fg_main": "#D4B3C3",
        "fg_muted": "#D4B3C3",
        "fg_dim": "#947183",
        "fg_dark": "#190E14",
    },
    "Ocean Abyss": {
        "bg_root": "#07111A",
        "bg_bar": "#0D1C2B",
        "bg_panel": "#0D1C2B",
        "bg_header": "#152B40",
        "bg_btn": "#152B40",
        "bg_btn_hover": "#1D3B57",
        "bg_art_empty": "#152B40",
        "border": "#264C6E",
        "primary": "#29B6F6",
        "primary_hover": "#129FE0",
        "accent": "#4DD0E1",
        "accent_hover": "#26B8CC",
        "secondary": "#7986CB",
        "tertiary": "#80CBC4",
        "fg_bright": "#EEF7FF",
        "fg_main": "#A4C2DC",
        "fg_muted": "#A4C2DC",
        "fg_dim": "#5E7F9C",
        "fg_dark": "#07111A",
    },
    "Espresso Roast": {
        "bg_root": "#120D0A",
        "bg_bar": "#1C1410",
        "bg_panel": "#1C1410",
        "bg_header": "#2B1F19",
        "bg_btn": "#2B1F19",
        "bg_btn_hover": "#3B2B23",
        "bg_art_empty": "#2B1F19",
        "border": "#4D382E",
        "primary": "#D49A6A",
        "primary_hover": "#BD8252",
        "accent": "#E6B88A",
        "accent_hover": "#CF9F6F",
        "secondary": "#E07A5F",
        "tertiary": "#F2CC8F",
        "fg_bright": "#FBF5F0",
        "fg_main": "#CEB9AA",
        "fg_muted": "#CEB9AA",
        "fg_dim": "#8C7667",
        "fg_dark": "#120D0A",
    },
    "Synthwave Sunset": {
        "bg_root": "#150B21",
        "bg_bar": "#211133",
        "bg_panel": "#211133",
        "bg_header": "#32194D",
        "bg_btn": "#32194D",
        "bg_btn_hover": "#442269",
        "bg_art_empty": "#32194D",
        "border": "#5A2D8A",
        "primary": "#FF6B4A",
        "primary_hover": "#E65232",
        "accent": "#FF9E44",
        "accent_hover": "#E8852B",
        "secondary": "#D946EF",
        "tertiary": "#38BDF8",
        "fg_bright": "#FDF4FF",
        "fg_main": "#D1B5E3",
        "fg_muted": "#D1B5E3",
        "fg_dim": "#8E70A3",
        "fg_dark": "#150B21",
    },
    "Matcha Latte": {
        "bg_root": "#F2F5EC",
        "bg_bar": "#F9FBF5",
        "bg_panel": "#F9FBF5",
        "bg_header": "#E5ECDA",
        "bg_btn": "#E5ECDA",
        "bg_btn_hover": "#D5E0C5",
        "bg_art_empty": "#E5ECDA",
        "border": "#C5D3B2",
        "primary": "#5C8D46",
        "primary_hover": "#497436",
        "accent": "#76A85B",
        "accent_hover": "#5E8E45",
        "secondary": "#C68B59",
        "tertiary": "#3D7A74",
        "fg_bright": "#1D2818",
        "fg_main": "#3B4A34",
        "fg_muted": "#4F6147",
        "fg_dim": "#6E8065",
        "fg_dark": "#F9FBF5",
    },
    "Lavender Mist": {
        "bg_root": "#F3F1FA",
        "bg_bar": "#FAF9FE",
        "bg_panel": "#FAF9FE",
        "bg_header": "#E6E1F5",
        "bg_btn": "#E6E1F5",
        "bg_btn_hover": "#D6CEE9",
        "bg_art_empty": "#E6E1F5",
        "border": "#C4B9DE",
        "primary": "#7C5DFA",
        "primary_hover": "#6544E5",
        "accent": "#957BFF",
        "accent_hover": "#7B5DF0",
        "secondary": "#E06D9A",
        "tertiary": "#38A3A5",
        "fg_bright": "#1E1833",
        "fg_main": "#3D3559",
        "fg_muted": "#524973",
        "fg_dim": "#726894",
        "fg_dark": "#FAF9FE",
    },
    "Peach Sorbet": {
        "bg_root": "#FDF2EC",
        "bg_bar": "#FFF9F6",
        "bg_panel": "#FFF9F6",
        "bg_header": "#F8E2D6",
        "bg_btn": "#F8E2D6",
        "bg_btn_hover": "#F0CFC0",
        "bg_art_empty": "#F8E2D6",
        "border": "#E3B8A4",
        "primary": "#E86F52",
        "primary_hover": "#CF583C",
        "accent": "#F28D6B",
        "accent_hover": "#D97352",
        "secondary": "#5E60CE",
        "tertiary": "#2A9D8F",
        "fg_bright": "#2B1812",
        "fg_main": "#4D3128",
        "fg_muted": "#66453A",
        "fg_dim": "#8A6356",
        "fg_dark": "#FFF9F6",
    },
    "Monochrome Noir": {
        "bg_root": "#080808",
        "bg_bar": "#121212",
        "bg_panel": "#121212",
        "bg_header": "#1E1E1E",
        "bg_btn": "#1E1E1E",
        "bg_btn_hover": "#2B2B2B",
        "bg_art_empty": "#1E1E1E",
        "border": "#363636",
        "primary": "#FFFFFF",
        "primary_hover": "#D4D4D4",
        "accent": "#E5E5E5",
        "accent_hover": "#BDBDBD",
        "secondary": "#A3A3A3",
        "tertiary": "#737373",
        "fg_bright": "#FFFFFF",
        "fg_main": "#C2C2C2",
        "fg_muted": "#C2C2C2",
        "fg_dim": "#7A7A7A",
        "fg_dark": "#080808",
    },
    "Paper & Ink": {
        "bg_root": "#F4EFE6",
        "bg_bar": "#FBF8F3",
        "bg_panel": "#FBF8F3",
        "bg_header": "#EAE2D3",
        "bg_btn": "#EAE2D3",
        "bg_btn_hover": "#DDD2BE",
        "bg_art_empty": "#EAE2D3",
        "border": "#C9BBA3",
        "primary": "#1C1917",
        "primary_hover": "#38322E",
        "accent": "#B45309",
        "accent_hover": "#92400E",
        "secondary": "#1D4ED8",
        "tertiary": "#047857",
        "fg_bright": "#181512",
        "fg_main": "#36302A",
        "fg_muted": "#4F463E",
        "fg_dim": "#73675C",
        "fg_dark": "#FBF8F3",
    },
    "Aurora Borealis": {
        "bg_root": "#071318",
        "bg_bar": "#0E2028",
        "bg_panel": "#0E2028",
        "bg_header": "#16323E",
        "bg_btn": "#16323E",
        "bg_btn_hover": "#1F4554",
        "bg_art_empty": "#16323E",
        "border": "#295B6E",
        "primary": "#00E5A8",
        "primary_hover": "#00C48F",
        "accent": "#5CE1E6",
        "accent_hover": "#3FC6CC",
        "secondary": "#9D4EDD",
        "tertiary": "#80ED99",
        "fg_bright": "#EFFCFA",
        "fg_main": "#A7CDD6",
        "fg_muted": "#A7CDD6",
        "fg_dim": "#608A96",
        "fg_dark": "#071318",
    },
    "Crimson Eclipse": {
        "bg_root": "#14080B",
        "bg_bar": "#210E13",
        "bg_panel": "#210E13",
        "bg_header": "#33151D",
        "bg_btn": "#33151D",
        "bg_btn_hover": "#471D28",
        "bg_art_empty": "#33151D",
        "border": "#612535",
        "primary": "#FF3B5C",
        "primary_hover": "#E02444",
        "accent": "#FF758F",
        "accent_hover": "#EB5773",
        "secondary": "#FF9F1C",
        "tertiary": "#C77DFF",
        "fg_bright": "#FFF2F5",
        "fg_main": "#D6B0B9",
        "fg_muted": "#D6B0B9",
        "fg_dim": "#946C76",
        "fg_dark": "#14080B",
    },
    "Cobalt Studio": {
        "bg_root": "#090E1A",
        "bg_bar": "#10182C",
        "bg_panel": "#10182C",
        "bg_header": "#182442",
        "bg_btn": "#182442",
        "bg_btn_hover": "#21325C",
        "bg_art_empty": "#182442",
        "border": "#2E457A",
        "primary": "#4D88FF",
        "primary_hover": "#3370EB",
        "accent": "#7AA6FF",
        "accent_hover": "#5B8DF2",
        "secondary": "#38BDF8",
        "tertiary": "#A78BFA",
        "fg_bright": "#F2F6FF",
        "fg_main": "#A9B8D9",
        "fg_muted": "#A9B8D9",
        "fg_dim": "#65769C",
        "fg_dark": "#090E1A",
    },
    "Terracotta Clay": {
        "bg_root": "#1A100C",
        "bg_bar": "#261812",
        "bg_panel": "#261812",
        "bg_header": "#38231A",
        "bg_btn": "#38231A",
        "bg_btn_hover": "#4B2F23",
        "bg_art_empty": "#38231A",
        "border": "#664030",
        "primary": "#E07A5F",
        "primary_hover": "#C76247",
        "accent": "#F29E85",
        "accent_hover": "#D98268",
        "secondary": "#F2CC8F",
        "tertiary": "#81B29A",
        "fg_bright": "#FDF5F2",
        "fg_main": "#D6BAB0",
        "fg_muted": "#D6BAB0",
        "fg_dim": "#94766B",
        "fg_dark": "#1A100C",
    },
    "Mint Breeze": {
        "bg_root": "#EDF7F5",
        "bg_bar": "#F7FCFB",
        "bg_panel": "#F7FCFB",
        "bg_header": "#DDF0EC",
        "bg_btn": "#DDF0EC",
        "bg_btn_hover": "#C9E5DF",
        "bg_art_empty": "#DDF0EC",
        "border": "#B2D6CE",
        "primary": "#149E88",
        "primary_hover": "#0D826F",
        "accent": "#22B8A0",
        "accent_hover": "#149C86",
        "secondary": "#3A86FF",
        "tertiary": "#8338EC",
        "fg_bright": "#112925",
        "fg_main": "#2D4D48",
        "fg_muted": "#3F635D",
        "fg_dim": "#5E827C",
        "fg_dark": "#F7FCFB",
    },
    "Glacier Blue": {
        "bg_root": "#ECF3F9",
        "bg_bar": "#F7FAFD",
        "bg_panel": "#F7FAFD",
        "bg_header": "#DCE8F3",
        "bg_btn": "#DCE8F3",
        "bg_btn_hover": "#C8DAEA",
        "bg_art_empty": "#DCE8F3",
        "border": "#B0C9E0",
        "primary": "#1D6FD8",
        "primary_hover": "#1559B3",
        "accent": "#3B8BF0",
        "accent_hover": "#2572D6",
        "secondary": "#0EA5E9",
        "tertiary": "#6366F1",
        "fg_bright": "#102136",
        "fg_main": "#2B4361",
        "fg_muted": "#3E5B7D",
        "fg_dim": "#5E799C",
        "fg_dark": "#F7FAFD",
    },
}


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


def find_ffmpeg_exe(app_dir):
    bundled = find_asset_file(app_dir, ["ffmpeg.exe", "ffmpeg"])
    if bundled:
        return bundled
    try:
        import imageio_ffmpeg
        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and os.path.exists(exe):
            return exe
    except Exception:
        pass
    return shutil.which("ffmpeg")


def find_ffprobe_exe(app_dir, ffmpeg_exe=None):
    bundled = find_asset_file(app_dir, ["ffprobe.exe", "ffprobe"])
    if bundled:
        return bundled
    if ffmpeg_exe:
        f_dir = os.path.dirname(os.path.abspath(ffmpeg_exe))
        for candidate in ("ffprobe.exe", "ffprobe"):
            p = os.path.join(f_dir, candidate)
            if os.path.exists(p):
                return p
    return shutil.which("ffprobe")


def parse_rg_db(raw_val):
    if not raw_val:
        return None
    m = re.search(r"([+-]?\d+(?:\.\d+)?)", str(raw_val))
    if not m:
        return None
    try:
        val = float(m.group(1))
        return max(-24.0, min(18.0, val))
    except Exception:
        return None


def probe_with_ffprobe(path, ffprobe_exe):
    info = {}
    if not ffprobe_exe or not os.path.exists(path):
        return info
    cmd = [
        ffprobe_exe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_streams",
        "-show_format",
        path,
    ]
    creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            creationflags=creationflags,
        )
        if proc.returncode != 0 or not proc.stdout:
            return info
        data = json.loads(proc.stdout)
        streams = data.get("streams", [])
        fmt = data.get("format", {})
        audio_st = next((s for s in streams if s.get("codec_type") == "audio"), None)

        if audio_st:
            info["codec_name"] = audio_st.get("codec_name") or ""
            info["codec_long_name"] = audio_st.get("codec_long_name") or ""
            info["profile"] = audio_st.get("profile") or ""
            info["channel_layout"] = audio_st.get("channel_layout") or ""
            if audio_st.get("sample_rate"):
                info["sample_rate"] = int(float(audio_st["sample_rate"]))
            if audio_st.get("channels"):
                info["channels"] = int(audio_st["channels"])
            bps = audio_st.get("bits_per_raw_sample") or audio_st.get("bits_per_sample")
            if bps and str(bps).isdigit() and int(bps) > 0:
                info["bits_per_sample"] = int(bps)
            br = audio_st.get("bit_rate") or fmt.get("bit_rate")
            if br and str(br).isdigit() and int(br) > 0:
                info["bitrate"] = int(br)
        if fmt.get("duration"):
            try:
                info["duration"] = float(fmt["duration"])
            except Exception:
                pass
        if fmt.get("format_long_name"):
            info["container_desc"] = fmt["format_long_name"]

        fmt_tags = fmt.get("tags") or {}
        if fmt_tags and isinstance(fmt_tags, dict):
            info["extra_tags"] = [(str(k), str(v)) for k, v in fmt_tags.items()]
    except Exception:
        pass
    return info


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
    if vals is None:
        return ""
    if isinstance(vals, str):
        parts = vals.splitlines()
        if len(parts) >= 2 and all(len(p) == 1 for p in parts):
            return "".join(parts)
        return vals

    raw_list = list(vals) if hasattr(vals, "__iter__") and not isinstance(vals, (bytes, bytearray)) else [vals]
    items = [str(getattr(x, "text", x)) for x in raw_list]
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


def extract_media_meta(path, app_dir=None, ffmpeg_exe=None):
    ext = os.path.splitext(path)[1].lstrip(".").upper() or "AUDIO"
    meta = {
        "title": os.path.basename(path),
        "artist": "Unknown Artist",
        "album": "",
        "duration": 0.0,
        "sample_rate": 0,
        "bits_per_sample": 0,
        "channels": 0,
        "channel_layout": "",
        "bitrate": 0,
        "codec_desc": ext,
        "codec_detail": "",
        "container_desc": "",
        "artwork_bytes": None,
        "lyrics_raw": "",
        "rg_track_db": None,
        "rg_album_db": None,
        "tags": [],
        "vendor": "N/A",
    }

    audio = None
    try:
        audio = mutagen.File(path, easy=False)
    except Exception:
        audio = None

    if audio is not None:
        meta["codec_desc"] = f"{type(audio).__name__} ({ext})"
        info = getattr(audio, "info", None)
        if info is not None:
            meta["duration"] = float(getattr(info, "length", 0.0) or 0.0)
            meta["sample_rate"] = int(getattr(info, "sample_rate", 0) or 0)
            meta["bits_per_sample"] = int(getattr(info, "bits_per_sample", 0) or 0)
            meta["channels"] = int(getattr(info, "channels", 0) or 0)
            meta["bitrate"] = int(getattr(info, "bitrate", 0) or 0)

            details = []
            for attr in ("codec", "codec_description", "encoder_info", "bitrate_mode", "layer", "version", "mode"):
                val = getattr(info, attr, None)
                if val not in (None, "", 0):
                    details.append(f"{attr}={val}")
            if details:
                meta["codec_detail"] = ", ".join(details)

        if hasattr(audio, "pictures") and audio.pictures:
            meta["artwork_bytes"] = audio.pictures[0].data

        tags = getattr(audio, "tags", None)
        if tags is not None:
            meta["vendor"] = str(getattr(tags, "vendor", None) or getattr(info, "vendor", None) or "N/A")

            if hasattr(tags, "getall"):
                for frame in tags.getall("APIC"):
                    if getattr(frame, "data", None):
                        meta["artwork_bytes"] = frame.data
                        break
                for frame in tags.getall("USLT"):
                    txt = str(getattr(frame, "text", "") or "").strip()
                    if txt and not meta["lyrics_raw"]:
                        meta["lyrics_raw"] = txt
                for frame in tags.getall("SYLT"):
                    syl_list = getattr(frame, "text", None)
                    if syl_list and not meta["lyrics_raw"]:
                        parts = []
                        for s_txt, ms in syl_list:
                            tot_s = max(0.0, float(ms) / 1000.0)
                            mm = int(tot_s // 60)
                            ss = tot_s % 60.0
                            parts.append(f"[{mm:02d}:{ss:05.2f}]{s_txt}")
                        meta["lyrics_raw"] = "\n".join(parts)

            if meta["artwork_bytes"] is None and not hasattr(tags, "vendor"):
                try:
                    if "\xa9cov" in tags:
                        covs = tags["\xa9cov"]
                        if covs:
                            meta["artwork_bytes"] = bytes(covs[0])
                except Exception:
                    pass

            title_keys = ("title", "TIT2", "\xa9nam")
            artist_keys = ("artist", "TPE1", "\xa9ART")
            album_keys = ("album", "TALB", "\xa9alb")
            lyrics_keys = ("lyrics", "unsyncedlyrics", "syncedlyrics", "USLT", "\xa9lyr")

            norm_map = {}
            for k, v in tags.items():
                sk = str(k)
                norm_map[sk] = v
                norm_map[sk.lower()] = v
                norm_map[sk.upper()] = v

            for tk in title_keys:
                if tk in norm_map:
                    val = join_tag_values(norm_map[tk]).strip()
                    if val:
                        meta["title"] = val
                        break

            for ak in artist_keys:
                if ak in norm_map:
                    val = join_tag_values(norm_map[ak]).strip()
                    if val:
                        meta["artist"] = val
                        break

            for alk in album_keys:
                if alk in norm_map:
                    val = join_tag_values(norm_map[alk]).strip()
                    if val:
                        meta["album"] = val
                        break

            if not meta["lyrics_raw"]:
                for lk in lyrics_keys:
                    if lk in norm_map:
                        val = join_tag_values(norm_map[lk]).strip()
                        if val:
                            meta["lyrics_raw"] = val
                            break

            for rg_key in ("replaygain_track_gain", "txxx:replaygain_track_gain", "----:com.apple.itunes:replaygain_track_gain"):
                if rg_key in norm_map:
                    parsed = parse_rg_db(join_tag_values(norm_map[rg_key]))
                    if parsed is not None:
                        meta["rg_track_db"] = parsed
                        break

            for rg_key in ("replaygain_album_gain", "txxx:replaygain_album_gain", "----:com.apple.itunes:replaygain_album_gain"):
                if rg_key in norm_map:
                    parsed = parse_rg_db(join_tag_values(norm_map[rg_key]))
                    if parsed is not None:
                        meta["rg_album_db"] = parsed
                        break

            for k, v in tags.items():
                sk = str(k)
                if sk.upper() in {"LYRICS", "UNSYNCEDLYRICS", "SYNCEDLYRICS", "USLT", "SYLT", "APIC", "\xa9LYR", "\xa9COV"}:
                    continue
                meta["tags"].append((sk, join_tag_values(v)))

    base_dir = app_dir or get_app_dir()
    ffprobe_exe = find_ffprobe_exe(base_dir, ffmpeg_exe)
    probe = probe_with_ffprobe(path, ffprobe_exe)
    if probe:
        if probe.get("codec_long_name") or probe.get("codec_name"):
            cname = probe.get("codec_long_name") or probe.get("codec_name")
            prof = f" ({probe['profile']})" if probe.get("profile") and probe["profile"] != "unknown" else ""
            probe_str = f"{cname}{prof}"
            meta["codec_detail"] = f"{meta['codec_detail']} | {probe_str}" if meta["codec_detail"] else probe_str
            if audio is None:
                meta["codec_desc"] = f"{probe.get('codec_name', ext).upper()} ({ext})"
        if probe.get("container_desc"):
            meta["container_desc"] = probe["container_desc"]
        if not meta["duration"] and probe.get("duration"):
            meta["duration"] = probe["duration"]
        if not meta["sample_rate"] and probe.get("sample_rate"):
            meta["sample_rate"] = probe["sample_rate"]
        if not meta["bits_per_sample"] and probe.get("bits_per_sample"):
            meta["bits_per_sample"] = probe["bits_per_sample"]
        if not meta["channels"] and probe.get("channels"):
            meta["channels"] = probe["channels"]
        if probe.get("channel_layout"):
            meta["channel_layout"] = probe["channel_layout"]
        if not meta["bitrate"] and probe.get("bitrate"):
            meta["bitrate"] = probe["bitrate"]
        if probe.get("extra_tags"):
            for k, v in probe["extra_tags"]:
                lk = k.lower()
                if lk == "replaygain_track_gain" and meta["rg_track_db"] is None:
                    meta["rg_track_db"] = parse_rg_db(v)
                elif lk == "replaygain_album_gain" and meta["rg_album_db"] is None:
                    meta["rg_album_db"] = parse_rg_db(v)
                if not meta["tags"]:
                    if lk == "title" and meta["title"] == os.path.basename(path):
                        meta["title"] = v
                    elif lk == "artist" and meta["artist"] == "Unknown Artist":
                        meta["artist"] = v
                    elif lk == "album" and not meta["album"]:
                        meta["album"] = v
                    meta["tags"].append((k, v))

    return meta


class FfmpegPcmReader:
    def __init__(self, path, ffmpeg_exe, start_sec=0.0):
        self.path = path
        self.ffmpeg_exe = ffmpeg_exe
        self.samplerate = 48000
        self.channels = 2
        self._pos_frames = max(0, int(start_sec * self.samplerate))
        self._buf = bytearray()
        self._closed = False

        cmd = [
            self.ffmpeg_exe,
            "-v", "error",
        ]
        if start_sec > 0.0:
            cmd.extend(["-ss", f"{start_sec:.3f}"])
        cmd.extend([
            "-i", self.path,
            "-vn",
            "-ac", str(self.channels),
            "-ar", str(self.samplerate),
            "-f", "f32le",
            "-",
        ])

        creationflags = subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0
        self.proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            creationflags=creationflags,
        )

    def read(self, frames, dtype="float32", always_2d=True):
        if self._closed or self.proc.stdout is None:
            return np.zeros((0, self.channels), dtype=np.float32)

        bytes_per_frame = self.channels * 4
        target_bytes = frames * bytes_per_frame

        while len(self._buf) < target_bytes:
            chunk = self.proc.stdout.read(max(4096, target_bytes - len(self._buf)))
            if not chunk:
                break
            self._buf.extend(chunk)

        usable_bytes = (len(self._buf) // bytes_per_frame) * bytes_per_frame
        if usable_bytes == 0:
            return np.zeros((0, self.channels), dtype=np.float32)

        take_bytes = min(usable_bytes, target_bytes)
        raw = bytes(self._buf[:take_bytes])
        del self._buf[:take_bytes]

        arr = np.frombuffer(raw, dtype=np.float32).reshape(-1, self.channels)
        self._pos_frames += len(arr)
        return arr

    def tell(self):
        return self._pos_frames

    def close(self):
        self._closed = True
        if self.proc is not None:
            try:
                if self.proc.stdout:
                    self.proc.stdout.close()
            except Exception:
                pass
            try:
                self.proc.terminate()
                self.proc.wait(timeout=1.0)
            except Exception:
                try:
                    self.proc.kill()
                except Exception:
                    pass
            self.proc = None


class PredecodedBufferReader:
    def __init__(self, path, samplerate, channels, chunks, max_frames=None):
        self.path = path
        self.samplerate = int(samplerate)
        self.channels = int(channels)
        self._chunks = deque(chunks)
        self._rem = np.zeros((0, self.channels), dtype=np.float32)
        self._pos_frames = 0
        self._max_frames = max_frames

    def read(self, frames, dtype="float32", always_2d=True):
        if self._max_frames is not None and self._pos_frames >= self._max_frames:
            return np.zeros((0, self.channels), dtype=np.float32)

        need = frames
        if self._max_frames is not None:
            need = min(need, self._max_frames - self._pos_frames)

        parts = []
        got = 0

        if len(self._rem) > 0:
            take = min(len(self._rem), need)
            parts.append(self._rem[:take])
            self._rem = self._rem[take:]
            got += take

        while got < need and self._chunks:
            blk = self._chunks.popleft()
            if len(blk) == 0:
                continue
            rem_need = need - got
            if len(blk) <= rem_need:
                parts.append(blk)
                got += len(blk)
            else:
                parts.append(blk[:rem_need])
                self._rem = blk[rem_need:]
                got += rem_need

        if not parts:
            return np.zeros((0, self.channels), dtype=np.float32)

        out = np.vstack(parts).astype(np.float32, copy=False)
        self._pos_frames += len(out)
        return out

    def tell(self):
        return self._pos_frames

    def close(self):
        self._chunks.clear()
        self._rem = np.zeros((0, self.channels), dtype=np.float32)


class AnimIconButton(tk.Canvas):
    def __init__(
        self,
        parent,
        pil_image=None,
        fallback_text="",
        command=None,
        size=44,
        bg="#111925",
        ring_color="",
        accent=False,
        fg_main="#A5B1C2",
        fg_bright="#F2F5F9",
        fg_dark="#090D14",
        bg_btn="#192536",
        bg_btn_hover="#223249",
        accent_bg="#35D6C5",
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

    def apply_palette(self, bg, fg_main, fg_bright, fg_dark, bg_btn, bg_btn_hover, accent_bg):
        self.bg = bg
        self.fg_main = fg_main
        self.fg_bright = fg_bright
        self.fg_dark = fg_dark
        self.bg_btn = bg_btn
        self.bg_btn_hover = bg_btn_hover
        self.accent_bg = accent_bg
        self.configure(bg=bg)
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
            scale = 0.90
        elif self._hover:
            scale = 1.04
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


class SleekSlider(tk.Canvas):
    def __init__(
        self,
        parent,
        min_val=0.0,
        max_val=100.0,
        value=0.0,
        width=140,
        height=24,
        track_h=5,
        bg="#111925",
        trough_color="#192536",
        fill_color="#35D6C5",
        thumb_color="#F2F5F9",
        thumb_ring="#35D6C5",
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

    def apply_palette(self, bg, trough_color, fill_color, thumb_color, thumb_ring):
        self.trough_color = trough_color
        self.fill_color = fill_color
        self.thumb_color = thumb_color
        self.thumb_ring = thumb_ring
        self.configure(bg=bg)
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

        r = 6 if (self._hover or self._dragging) else 4
        self.create_oval(
            thumb_x - r,
            cy - r,
            thumb_x + r,
            cy + r,
            fill=self.thumb_color,
            outline=self.thumb_ring if (self._hover or self._dragging) else self.fill_color,
            width=2,
        )


class MiniModePopup(tk.Toplevel):
    def __init__(self, player):
        super().__init__(player.root)
        self.player = player
        self._drag_x = 0
        self._drag_y = 0

        t = player.THEME
        self.overrideredirect(True)
        try:
            self.attributes("-topmost", True)
        except Exception:
            pass
        self.geometry("360x76")
        self.configure(bg=t["border"])

        self.outer = tk.Frame(self, bg=t["bg_panel"], padx=10, pady=8)
        self.outer.pack(fill=tk.BOTH, expand=True, padx=1, pady=1)

        self.title_lbl = tk.Label(
            self.outer,
            text="No track loaded",
            font=("Segoe UI", 10, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_panel"],
            anchor="w",
        )
        self.title_lbl.pack(fill=tk.X, pady=(0, 6))

        self.btn_row = tk.Frame(self.outer, bg=t["bg_panel"])
        self.btn_row.pack(fill=tk.X)

        self.prev_btn = self._make_btn(self.btn_row, "Prev", player.prev_track)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.play_btn = self._make_btn(self.btn_row, "Play", player.toggle_play, accent=True)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.next_btn = self._make_btn(self.btn_row, "Next", lambda: player.next_track(auto=False))
        self.next_btn.pack(side=tk.LEFT)

        self.pop_in_btn = self._make_btn(self.btn_row, "Pop In", player.exit_mini_mode_popup)
        self.pop_in_btn.pack(side=tk.RIGHT)

        for w in (self, self.outer, self.title_lbl, self.btn_row):
            w.bind("<ButtonPress-1>", self._start_drag)
            w.bind("<B1-Motion>", self._on_drag)

    def _make_btn(self, parent, text, cmd, accent=False):
        t = self.player.THEME
        return tk.Button(
            parent,
            text=text,
            command=cmd,
            bg=t["primary"] if accent else t["bg_btn"],
            fg=t["fg_dark"] if accent else t["fg_main"],
            activebackground=t["primary_hover"] if accent else t["bg_btn_hover"],
            activeforeground=t["fg_dark"] if accent else t["fg_bright"],
            relief=tk.FLAT,
            bd=0,
            padx=10,
            pady=4,
            font=("Segoe UI", 9, "bold" if accent else "normal"),
            cursor="hand2",
        )

    def apply_theme(self, t):
        self.configure(bg=t["border"])
        self.outer.configure(bg=t["bg_panel"])
        self.title_lbl.configure(bg=t["bg_panel"], fg=t["fg_bright"])
        self.btn_row.configure(bg=t["bg_panel"])
        for b, acc in ((self.prev_btn, False), (self.play_btn, True), (self.next_btn, False), (self.pop_in_btn, False)):
            b.configure(
                bg=t["primary"] if acc else t["bg_btn"],
                fg=t["fg_dark"] if acc else t["fg_main"],
                activebackground=t["primary_hover"] if acc else t["bg_btn_hover"],
                activeforeground=t["fg_dark"] if acc else t["fg_bright"],
            )

    def sync_state(self, title, is_playing):
        self.title_lbl.config(text=title or "No track loaded")
        self.play_btn.config(text="Pause" if is_playing else "Play")

    def _start_drag(self, e):
        self._drag_x = e.x_root - self.winfo_x()
        self._drag_y = e.y_root - self.winfo_y()

    def _on_drag(self, e):
        self.geometry(f"+{e.x_root - self._drag_x}+{e.y_root - self._drag_y}")


class PlayFLAC:
    ART_SIZE = 236
    ROUND_BTN_SIZE = 42
    MENU_BTN_SIZE = 38
    MODE_CYCLE = ("shuffle", "repeat_one", "repeat_all")
    LYRIC_MODES = ("Standard", "Karaoke", "Immersive")
    VIS_MODES = ("Spectrum", "Waveform", "Off")
    LIBRARY_VIEWS = ("Queue", "Albums", "Artists")
    REPLAYGAIN_MODES = ("Off", "Track", "Album")
    PREDECODE_MAX_SEC = 18.0

    def __init__(self, root):
        self.root = root
        self.app_dir = get_app_dir()
        self.ffmpeg_exe = find_ffmpeg_exe(self.app_dir)
        self.ffprobe_exe = find_ffprobe_exe(self.app_dir, self.ffmpeg_exe)
        self.state_path = os.path.join(self.app_dir, "playflac_state.json")

        self.theme_name = "Midnight"
        self.THEME = dict(THEMES[self.theme_name])

        self.root.title("PlayFLAC")
        self.root.geometry("1080x780")
        self.root.minsize(820, 600)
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
        self.decoder_name = "—"
        self.ended = False
        self.output_device = None
        self._gapless_pending_idx = None

        self.replaygain_mode = "Off"
        self.current_rg_lin = 1.0

        self.sleep_mode = "Off"
        self.sleep_deadline = None
        self._sleep_fade_mul = 1.0

        self.eq_gains_db = [0.0] * len(EQ_FREQS)
        self.eq_preset_name = "Flat"
        self.custom_eq_profiles = {}
        self.eq_win = None
        self._eq_sliders = []
        self._eq_val_labels = []
        self._eq_preset_var = None
        self._eq_custom_bar = None

        self.vis_mode = "Spectrum"
        self._vis_bars = np.zeros(28, dtype=np.float32)
        self._vis_wave = np.zeros(64, dtype=np.float32)

        self.tracks = []
        self.visible_indices = []
        self.library_view = "Queue"
        self._group_map = {}
        self._lib_tab_btns = {}
        self.meta_cache = {}
        self.full_meta_cache = {}
        self._predecoded_next = None
        self._predecode_lock = threading.Lock()
        self._drag_start_track_idx = None
        self._preread_thread = None
        self._preread_stop = threading.Event()
        self.search_var = tk.StringVar()
        self.search_history = []
        self._search_hist_timer = None

        self.idx = -1
        self.current_meta = None
        self.paused = False
        self.playing = False
        self.duration = 0.0
        self.pos = 0.0
        self.loop_a = None
        self.loop_b = None
        self.playback_mode = "shuffle"
        self.shuffle = True
        self.repeat = "all"
        self.volume = 80
        self.scrubbing = False
        self.art_img = None
        self._raw_art_bytes = None
        self._immersive_bg_img = None
        self._immersive_bg_id = None
        self.drawer_open = True
        self.mini_mode = False
        self.mini_popup = None

        self.pil_icons = {}
        self.menu_pil = None
        self.play_btn = None
        self.mode_btn = None
        self._round_btns = []

        self.lyric_mode = "Standard"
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
        self.bind_shortcuts()
        self.load_state()
        self.schedule_preread()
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

    def update_replaygain_linear(self, meta):
        db = None
        if meta:
            if self.replaygain_mode == "Track":
                db = meta.get("rg_track_db")
                if db is None:
                    db = meta.get("rg_album_db")
            elif self.replaygain_mode == "Album":
                db = meta.get("rg_album_db")
                if db is None:
                    db = meta.get("rg_track_db")
        lin = float(10.0 ** (db / 20.0)) if db is not None else 1.0
        lin = max(0.1, min(3.0, lin))
        with self.lock:
            self.current_rg_lin = lin

    def set_replaygain_mode(self, mode):
        if mode not in self.REPLAYGAIN_MODES:
            return
        self.replaygain_mode = mode
        self.update_replaygain_linear(self.current_meta)
        self.save_state()
        self.refresh_inspector(force=True)

    def set_sleep_timer(self, minutes=None, end_of_track=False):
        if end_of_track:
            self.sleep_mode = "End of Track"
            self.sleep_deadline = None
            with self.lock:
                self._sleep_fade_mul = 1.0
        elif minutes and minutes > 0:
            self.sleep_mode = f"{minutes}m"
            self.sleep_deadline = time.time() + (minutes * 60.0)
            with self.lock:
                self._sleep_fade_mul = 1.0
        else:
            self.sleep_mode = "Off"
            self.sleep_deadline = None
            with self.lock:
                self._sleep_fade_mul = 1.0
        self.update_sleep_badge()

    def update_sleep_badge(self):
        if not hasattr(self, "sleep_badge"):
            return
        if self.sleep_mode == "End of Track":
            self.sleep_badge.config(text="SLEEP: EOT", fg=self.THEME["secondary"])
        elif self.sleep_deadline is not None:
            rem = max(0.0, self.sleep_deadline - time.time())
            self.sleep_badge.config(text=f"SLEEP {format_seconds(rem)}", fg=self.THEME["secondary"])
        else:
            self.sleep_badge.config(text="", fg=self.THEME["fg_dim"])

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
        btn = AnimIconButton(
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
        self._round_btns.append((btn, accent, bg is not None))
        return btn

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
        self.sync_mini_popup()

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
            b.bind("<Enter>", lambda _e, w=b: w.configure(bg=self.THEME["primary_hover"]))
            b.bind("<Leave>", lambda _e, w=b: w.configure(bg=self.THEME["primary"]))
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
        b.bind("<Enter>", lambda _e, w=b: w.configure(bg=self.THEME["bg_btn_hover"]))
        b.bind("<Leave>", lambda _e, w=b: w.configure(bg=self.THEME["bg_btn"]))
        return b

    def get_cached_meta(self, path):
        with self.lock:
            cached = self.full_meta_cache.get(path)
        if cached is not None:
            return cached
        meta = extract_media_meta(path, app_dir=self.app_dir, ffmpeg_exe=self.ffmpeg_exe)
        with self.lock:
            self.full_meta_cache[path] = meta
        return meta

    def _predict_next_index(self):
        if not self.tracks:
            return -1
        if self.repeat == "one" and 0 <= self.idx < len(self.tracks):
            return self.idx
        if self.shuffle:
            if len(self.tracks) == 1:
                return 0
            return -1
        if self.idx + 1 < len(self.tracks):
            return self.idx + 1
        if self.repeat == "all":
            return 0
        return -1

    def _predecode_track_head(self, path):
        ext = os.path.splitext(path)[1].lower()
        chunks = []
        sr = 48000
        ch = 2
        total_frames = 0
        max_frames = int(self.PREDECODE_MAX_SEC * 48000)

        if ext in SOUNDFILE_NATIVE_EXTS:
            try:
                with sf.SoundFile(path, mode="r") as f_snd:
                    sr = int(f_snd.samplerate)
                    ch = int(f_snd.channels)
                    cap = int(self.PREDECODE_MAX_SEC * sr)
                    while total_frames < cap:
                        blk = f_snd.read(4096, dtype="float32", always_2d=True)
                        if len(blk) == 0:
                            break
                        take = blk[: max(0, cap - total_frames)]
                        chunks.append(take.copy())
                        total_frames += len(take)
                if chunks:
                    return {
                        "path": path,
                        "sr": sr,
                        "ch": ch,
                        "chunks": chunks,
                        "frames": total_frames,
                    }
            except Exception:
                pass

        if self.ffmpeg_exe and os.path.exists(self.ffmpeg_exe):
            reader = FfmpegPcmReader(path, self.ffmpeg_exe, start_sec=0.0)
            try:
                while total_frames < max_frames:
                    blk = reader.read(4096, dtype="float32", always_2d=True)
                    if len(blk) == 0:
                        break
                    take = blk[: max(0, max_frames - total_frames)]
                    chunks.append(take.copy())
                    total_frames += len(take)
            finally:
                reader.close()
            if chunks:
                return {
                    "path": path,
                    "sr": reader.samplerate,
                    "ch": reader.channels,
                    "chunks": chunks,
                    "frames": total_frames,
                }
        return None

    def schedule_preread(self):
        snapshot = list(self.tracks)
        cur_i = self.idx
        next_i = self._predict_next_index()
        next_path = snapshot[next_i] if 0 <= next_i < len(snapshot) else None

        if not snapshot:
            return

        ordered = []
        if 0 <= cur_i < len(snapshot):
            ordered.extend(snapshot[cur_i + 1:])
            ordered.extend(snapshot[:cur_i])
        else:
            ordered.extend(snapshot)

        pending = [p for p in ordered if p not in self.full_meta_cache]

        def _worker():
            if next_path and os.path.exists(next_path):
                with self._predecode_lock:
                    already = self._predecoded_next is not None and self._predecoded_next.get("path") == next_path
                if not already:
                    buf_data = self._predecode_track_head(next_path)
                    if buf_data is not None and not self._preread_stop.is_set():
                        buf_data["track_idx"] = next_i
                        with self._predecode_lock:
                            self._predecoded_next = buf_data

            for p in pending:
                if self._preread_stop.is_set() or p not in self.tracks:
                    break
                try:
                    meta = extract_media_meta(p, app_dir=self.app_dir, ffmpeg_exe=self.ffmpeg_exe)
                    with self.lock:
                        self.full_meta_cache[p] = meta
                    t_line = (meta.get("title") or os.path.basename(p)).splitlines()[0]
                    a_line = (meta.get("artist") or "Unknown Artist").splitlines()[0]
                    al_line = (meta.get("album") or "Unknown Album").splitlines()[0]
                    self.meta_cache[p] = (t_line, a_line, al_line)
                except Exception:
                    pass

        self._preread_thread = threading.Thread(target=_worker, daemon=True)
        self._preread_thread.start()

    def get_queue_label(self, path):
        cached = self.meta_cache.get(path)
        if cached is None or len(cached) < 3:
            title = os.path.splitext(os.path.basename(path))[0]
            artist = ""
            album = ""
            try:
                audio = mutagen.File(path, easy=True)
                if audio and audio.tags:
                    t_val = audio.tags.get("title")
                    a_val = audio.tags.get("artist")
                    al_val = audio.tags.get("album")
                    if t_val:
                        title = str(t_val[0]).strip() or title
                    if a_val:
                        artist = str(a_val[0]).strip()
                    if al_val:
                        album = str(al_val[0]).strip()
            except Exception:
                pass
            cached = (title, artist, album or "Unknown Album")
            self.meta_cache[path] = cached
        return cached

    def set_library_view(self, view_name):
        if view_name not in self.LIBRARY_VIEWS:
            return
        self.library_view = view_name
        self.sync_library_tab_visuals()
        self.refresh_listbox_rows()

    def sync_library_tab_visuals(self):
        t = self.THEME
        for name, btn in self._lib_tab_btns.items():
            if name == self.library_view:
                btn.configure(bg=t["primary"], fg=t["fg_dark"], font=("Segoe UI", 8, "bold"))
            else:
                btn.configure(bg=t["bg_btn"], fg=t["fg_main"], font=("Segoe UI", 8))

    def _on_search_changed(self, *_args):
        self.refresh_listbox_rows()
        if self._search_hist_timer is not None:
            try:
                self.root.after_cancel(self._search_hist_timer)
            except Exception:
                pass
        self._search_hist_timer = self.root.after(900, self._record_search_history)

    def _record_search_history(self):
        self._search_hist_timer = None
        term = self.search_var.get().strip()
        if len(term) < 2:
            return
        if term in self.search_history:
            self.search_history.remove(term)
        self.search_history.insert(0, term)
        self.search_history = self.search_history[:6]
        self.rebuild_search_history_bar()

    def apply_search_term(self, term):
        self.search_var.set(term)
        self.refresh_listbox_rows()

    def clear_search_filter(self):
        self.search_var.set("")
        self.refresh_listbox_rows()

    def rebuild_search_history_bar(self):
        if not hasattr(self, "search_hist_bar") or not self.search_hist_bar.winfo_exists():
            return
        for child in self.search_hist_bar.winfo_children():
            child.destroy()
        t = self.THEME
        if not self.search_history:
            return
        for term in self.search_history[:4]:
            b = tk.Button(
                self.search_hist_bar,
                text=term,
                command=lambda q=term: self.apply_search_term(q),
                bg=t["bg_header"],
                fg=t["fg_muted"],
                activebackground=t["bg_btn_hover"],
                activeforeground=t["accent"],
                relief=tk.FLAT,
                bd=0,
                padx=6,
                pady=2,
                font=("Segoe UI", 8),
                cursor="hand2",
            )
            b.pack(side=tk.LEFT, padx=(0, 4), pady=(0, 2))

    def refresh_listbox_rows(self):
        query = self.search_var.get().strip().lower() if hasattr(self, "search_var") else ""
        self.listbox.delete(0, tk.END)
        self.visible_indices = []
        self._group_map = {}

        if self.library_view in ("Albums", "Artists"):
            groups = {}
            for i, p in enumerate(self.tracks):
                _title, artist, album = self.get_queue_label(p)
                key = album if self.library_view == "Albums" else (artist or "Unknown Artist")
                if query and query not in key.lower():
                    continue
                groups.setdefault(key, []).append(i)

            for row_pos, key in enumerate(sorted(groups.keys(), key=lambda x: x.lower())):
                idxs = groups[key]
                self._group_map[row_pos] = idxs
                count = len(idxs)
                suffix = "track" if count == 1 else "tracks"
                self.listbox.insert(tk.END, f"  {key}  ({count} {suffix})")
                if self.idx in idxs:
                    self.listbox.itemconfig(row_pos, fg=self.THEME["accent"], bg=self.THEME["bg_header"])
                else:
                    self.listbox.itemconfig(row_pos, fg=self.THEME["fg_main"], bg=self.THEME["bg_panel"])
            return

        for i, p in enumerate(self.tracks):
            title, artist, album = self.get_queue_label(p)
            haystack = f"{title} {artist} {album} {os.path.basename(p)}".lower()
            if query and query not in haystack:
                continue
            self.visible_indices.append(i)
            prefix = "▸ " if i == self.idx else "  "
            label = f"{prefix}{title} — {artist}" if artist else f"{prefix}{title}"
            self.listbox.insert(tk.END, label)
            row_pos = len(self.visible_indices) - 1
            if i == self.idx:
                self.listbox.itemconfig(row_pos, fg=self.THEME["accent"], bg=self.THEME["bg_header"])
            else:
                self.listbox.itemconfig(row_pos, fg=self.THEME["fg_main"], bg=self.THEME["bg_panel"])

    def on_queue_press(self, event):
        if self.library_view != "Queue":
            self._drag_start_track_idx = None
            return
        row = self.listbox.nearest(event.y)
        if 0 <= row < len(self.visible_indices):
            self._drag_start_track_idx = self.visible_indices[row]
        else:
            self._drag_start_track_idx = None

    def on_queue_drag(self, event):
        if self.library_view != "Queue" or self._drag_start_track_idx is None:
            return
        if self.search_var.get().strip():
            return
        target_row = self.listbox.nearest(event.y)
        if not (0 <= target_row < len(self.tracks)):
            return
        cur_pos = self._drag_start_track_idx
        if cur_pos == target_row or not (0 <= cur_pos < len(self.tracks)):
            return
        item = self.tracks.pop(cur_pos)
        self.tracks.insert(target_row, item)
        if self.idx == cur_pos:
            self.idx = target_row
        elif cur_pos < self.idx <= target_row:
            self.idx -= 1
        elif target_row <= self.idx < cur_pos:
            self.idx += 1
        self._drag_start_track_idx = target_row
        self.refresh_listbox_rows()
        if 0 <= target_row < len(self.visible_indices):
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(target_row)

    def on_queue_release(self, _event):
        if self._drag_start_track_idx is not None:
            self._drag_start_track_idx = None
            self.save_state()
            self.schedule_preread()

    def set_loop_a(self):
        if self.idx < 0 or self.duration <= 0:
            return
        with self.lock:
            cur = self.pos
        self.loop_a = max(0.0, min(cur, self.loop_b - 0.2 if self.loop_b is not None else self.duration))
        self.update_loop_badge()
        self.refresh_inspector(force=True)

    def set_loop_b(self):
        if self.idx < 0 or self.duration <= 0:
            return
        with self.lock:
            cur = self.pos
        start_floor = (self.loop_a + 0.2) if self.loop_a is not None else 0.2
        self.loop_b = max(start_floor, min(cur, self.duration))
        self.update_loop_badge()
        self.refresh_inspector(force=True)

    def clear_loop(self):
        self.loop_a = None
        self.loop_b = None
        self.update_loop_badge()
        self.refresh_inspector(force=True)

    def update_loop_badge(self):
        if not hasattr(self, "loop_lbl"):
            return
        if self.loop_a is not None and self.loop_b is not None:
            self.loop_lbl.config(
                text=f"A-B LOOP  {format_seconds(self.loop_a)} → {format_seconds(self.loop_b)}",
                fg=self.THEME["accent"],
            )
        elif self.loop_a is not None:
            self.loop_lbl.config(text=f"LOOP A  {format_seconds(self.loop_a)}", fg=self.THEME["secondary"])
        else:
            self.loop_lbl.config(text="", fg=self.THEME["fg_dim"])

    def cycle_vis_mode(self):
        nxt = self.VIS_MODES[(self.VIS_MODES.index(self.vis_mode) + 1) % len(self.VIS_MODES)]
        self.vis_mode = nxt
        if hasattr(self, "vis_btn"):
            self.vis_btn.config(text=f"Vis: {self.vis_mode}")
        if self.vis_mode == "Off":
            self._vis_bars.fill(0.0)
            self._vis_wave.fill(0.0)
        self.redraw_visualiser()
        self.save_state()

    def redraw_visualiser(self):
        if not hasattr(self, "vis_canvas") or not self.vis_canvas.winfo_exists():
            return
        t = self.THEME
        c = self.vis_canvas
        c.delete("all")
        w = max(40, c.winfo_width())
        h = max(16, c.winfo_height())

        if self.vis_mode == "Off":
            c.create_line(10, h / 2.0, w - 10, h / 2.0, fill=t["bg_btn"], width=1)
            return

        active = self.playing and not self.paused
        with self.lock:
            bars = self._vis_bars.copy()
            wave = self._vis_wave.copy()

        if not active:
            bars *= 0.85
            wave *= 0.85
            with self.lock:
                self._vis_bars[:] = bars
                self._vis_wave[:] = wave

        if self.vis_mode == "Waveform":
            mid = h / 2.0
            pts = []
            n = len(wave)
            for i, val in enumerate(wave):
                x = 8 + (i / max(1, n - 1)) * (w - 16)
                y = mid + float(np.clip(val, -1.0, 1.0)) * (h * 0.42)
                pts.extend([x, y])
            if len(pts) >= 4:
                c.create_line(pts, fill=t["accent"], width=2, smooth=True)
            else:
                c.create_line(8, mid, w - 8, mid, fill=t["bg_btn"], width=2)
            return

        n_bars = len(bars)
        gap = 3
        total_gap = gap * (n_bars + 1)
        bar_w = max(2.0, (w - total_gap) / float(n_bars))
        for i, amp in enumerate(bars):
            clamped = max(0.03, min(1.0, float(amp)))
            bh = max(3.0, clamped * (h - 6))
            x0 = gap + i * (bar_w + gap)
            x1 = x0 + bar_w
            y1 = h - 3
            y0 = y1 - bh
            col = t["accent"] if clamped > 0.55 else t["secondary"]
            c.create_rectangle(x0, y0, x1, y1, fill=col, outline="")

    def set_eq_band(self, band_idx, val_db):
        if not (0 <= band_idx < len(self.eq_gains_db)):
            return
        snapped = round(float(val_db), 1)
        with self.lock:
            self.eq_gains_db[band_idx] = snapped
        self.eq_preset_name = "Custom"
        if self._eq_preset_var is not None:
            self._eq_preset_var.set("Custom")
        if band_idx < len(self._eq_val_labels) and self._eq_val_labels[band_idx].winfo_exists():
            sign = "+" if snapped > 0 else ""
            self._eq_val_labels[band_idx].config(text=f"{sign}{snapped:.1f}")
        self.save_state()

    def apply_eq_preset(self, preset_name):
        gains = EQ_PRESETS.get(preset_name)
        if gains is None:
            gains = self.custom_eq_profiles.get(preset_name)
        if gains is None:
            return
        self.eq_preset_name = preset_name
        with self.lock:
            self.eq_gains_db = [float(g) for g in gains]
        if self._eq_preset_var is not None:
            self._eq_preset_var.set(preset_name)
        for i, g in enumerate(gains):
            if i < len(self._eq_sliders) and self._eq_sliders[i].winfo_exists():
                self._eq_sliders[i].set(g)
            if i < len(self._eq_val_labels) and self._eq_val_labels[i].winfo_exists():
                sign = "+" if g > 0 else ""
                self._eq_val_labels[i].config(text=f"{sign}{g:.1f}")
        self.save_state()

    def save_custom_eq_profile(self):
        name = simpledialog.askstring("Save EQ Profile", "Enter a name for this profile:", parent=self.eq_win or self.root)
        if not name:
            return
        clean = name.strip()
        if not clean:
            return
        with self.lock:
            self.custom_eq_profiles[clean] = [float(g) for g in self.eq_gains_db]
        self.eq_preset_name = clean
        self.rebuild_eq_custom_bar()
        self.save_state()

    def delete_custom_eq_profile(self, name):
        if name not in self.custom_eq_profiles:
            return
        del self.custom_eq_profiles[name]
        if self.eq_preset_name == name:
            self.apply_eq_preset("Flat")
        self.rebuild_eq_custom_bar()
        self.save_state()

    def rebuild_eq_custom_bar(self):
        if self._eq_custom_bar is None or not self._eq_custom_bar.winfo_exists():
            return
        for child in self._eq_custom_bar.winfo_children():
            child.destroy()
        t = self.THEME
        tk.Label(
            self._eq_custom_bar,
            text="SAVED",
            font=("Segoe UI", 8, "bold"),
            fg=t["fg_dim"],
            bg=t["bg_panel"],
        ).pack(side=tk.LEFT, padx=(0, 8))
        if not self.custom_eq_profiles:
            tk.Label(
                self._eq_custom_bar,
                text="None yet",
                font=("Segoe UI", 8),
                fg=t["fg_dim"],
                bg=t["bg_panel"],
            ).pack(side=tk.LEFT)
            return
        for p_name in list(self.custom_eq_profiles.keys()):
            self.make_btn(
                self._eq_custom_bar,
                p_name,
                lambda name=p_name: self.apply_eq_preset(name),
                compact=True,
            ).pack(side=tk.LEFT, padx=(0, 4))
            self.make_btn(
                self._eq_custom_bar,
                "×",
                lambda name=p_name: self.delete_custom_eq_profile(name),
                compact=True,
            ).pack(side=tk.LEFT, padx=(0, 8))

    def open_eq_window(self):
        t = self.THEME
        if self.eq_win is not None and self.eq_win.winfo_exists():
            self.eq_win.lift()
            self.eq_win.focus_force()
            self.rebuild_eq_custom_bar()
            return

        win = tk.Toplevel(self.root)
        win.title("PlayFLAC — 10-Band Equalizer")
        win.geometry("680x380")
        win.configure(bg=t["bg_root"])
        self.eq_win = win

        hdr = tk.Frame(win, bg=t["bg_bar"], padx=14, pady=10)
        hdr.pack(fill=tk.X)

        tk.Label(
            hdr,
            text="10-Band Equalizer (dB)",
            font=("Segoe UI", 11, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_bar"],
        ).pack(side=tk.LEFT)

        self.make_btn(hdr, "Reset Flat", lambda: self.apply_eq_preset("Flat"), compact=True).pack(side=tk.RIGHT, padx=(6, 0))
        self.make_btn(hdr, "Save Profile", self.save_custom_eq_profile, compact=True).pack(side=tk.RIGHT)

        preset_bar = tk.Frame(win, bg=t["bg_panel"], padx=14, pady=8)
        preset_bar.pack(fill=tk.X, padx=12, pady=(10, 0))

        tk.Label(
            preset_bar,
            text="PRESET",
            font=("Segoe UI", 9, "bold"),
            fg=t["fg_dim"],
            bg=t["bg_panel"],
        ).pack(side=tk.LEFT, padx=(0, 8))

        self._eq_preset_var = tk.StringVar(value=self.eq_preset_name)
        for p_name in EQ_PRESETS.keys():
            self.make_btn(
                preset_bar,
                p_name,
                lambda name=p_name: self.apply_eq_preset(name),
                compact=True,
            ).pack(side=tk.LEFT, padx=(0, 6))

        custom_bar = tk.Frame(win, bg=t["bg_panel"], padx=14, pady=4)
        custom_bar.pack(fill=tk.X, padx=12)
        self._eq_custom_bar = custom_bar
        self.rebuild_eq_custom_bar()

        bands_wrap = tk.Frame(win, bg=t["bg_panel"], padx=12, pady=12)
        bands_wrap.pack(fill=tk.BOTH, expand=True, padx=12, pady=10)

        self._eq_sliders = []
        self._eq_val_labels = []

        with self.lock:
            cur_gains = list(self.eq_gains_db)

        for idx_b, freq in enumerate(EQ_FREQS):
            col = tk.Frame(bands_wrap, bg=t["bg_panel"])
            col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=2)

            g_val = cur_gains[idx_b] if idx_b < len(cur_gains) else 0.0
            sign = "+" if g_val > 0 else ""
            v_lbl = tk.Label(
                col,
                text=f"{sign}{g_val:.1f}",
                font=("Segoe UI", 8, "bold"),
                fg=t["accent"],
                bg=t["bg_panel"],
            )
            v_lbl.pack(side=tk.TOP)
            self._eq_val_labels.append(v_lbl)

            sc = tk.Scale(
                col,
                from_=12.0,
                to=-12.0,
                resolution=0.5,
                orient=tk.VERTICAL,
                showvalue=0,
                bg=t["bg_panel"],
                fg=t["fg_main"],
                troughcolor=t["bg_btn"],
                activebackground=t["accent"],
                highlightthickness=0,
                bd=0,
                command=lambda v, b_i=idx_b: self.set_eq_band(b_i, float(v)),
            )
            sc.set(g_val)
            sc.pack(side=tk.TOP, fill=tk.Y, expand=True, pady=4)
            self._eq_sliders.append(sc)

            lbl_txt = f"{freq // 1000}k" if freq >= 1000 else str(freq)
            tk.Label(
                col,
                text=lbl_txt,
                font=("Segoe UI", 8),
                fg=t["fg_dim"],
                bg=t["bg_panel"],
            ).pack(side=tk.BOTTOM)

    def _apply_eq_to_chunk(self, chunk, sr):
        if chunk.size == 0:
            return chunk
        gains = self.eq_gains_db
        if all(abs(g) < 0.05 for g in gains):
            return chunk

        n_frames, n_ch = chunk.shape
        if n_frames < 8:
            return chunk

        freqs = np.fft.rfftfreq(n_frames, d=1.0 / max(1, sr))
        band_centers = np.array(EQ_FREQS, dtype=np.float32)
        log_freqs = np.log2(np.maximum(freqs, 16.0))
        log_centers = np.log2(band_centers)

        band_gains = np.array(gains, dtype=np.float32)
        curve_db = np.interp(log_freqs, log_centers, band_gains)
        curve_lin = np.power(10.0, curve_db / 20.0).astype(np.float32)

        out = np.empty_like(chunk)
        for ch_i in range(n_ch):
            spec = np.fft.rfft(chunk[:, ch_i])
            spec = spec * curve_lin
            out[:, ch_i] = np.fft.irfft(spec, n=n_frames).astype(np.float32)
        return out

    def toggle_mini_mode(self):
        if self.mini_mode:
            self.exit_mini_mode_popup()
            return

        if self.mini_popup is None or not self.mini_popup.winfo_exists():
            self.mini_popup = MiniModePopup(self)
        self.mini_popup.apply_theme(self.THEME)
        self.mini_mode = True
        self.sync_mini_popup()

        self.root.update_idletasks()
        rx = self.root.winfo_x()
        ry = self.root.winfo_y()
        rw = self.root.winfo_width()
        rh = self.root.winfo_height()
        px = max(20, rx + rw - 360)
        py = max(20, ry + rh - 96)
        self.mini_popup.geometry(f"360x76+{px}+{py}")
        self.mini_popup.deiconify()
        self.mini_popup.lift()
        self.root.withdraw()

    def exit_mini_mode_popup(self):
        self.mini_mode = False
        if self.mini_popup is not None and self.mini_popup.winfo_exists():
            self.mini_popup.withdraw()
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()

    def sync_mini_popup(self):
        if self.mini_popup is None or not self.mini_popup.winfo_exists():
            return
        title_txt = self.title_lbl.cget("text") if hasattr(self, "title_lbl") else "PlayFLAC"
        is_now_playing = self.playing and not self.paused
        self.mini_popup.sync_state(title_txt, is_now_playing)

    def sort_queue(self, key_mode):
        if len(self.tracks) < 2:
            return
        cur_path = self.tracks[self.idx] if 0 <= self.idx < len(self.tracks) else None
        if key_mode == "title":
            self.tracks.sort(key=lambda p: self.get_queue_label(p)[0].lower())
        elif key_mode == "artist":
            self.tracks.sort(key=lambda p: (self.get_queue_label(p)[1].lower(), self.get_queue_label(p)[0].lower()))
        self.idx = self.tracks.index(cur_path) if cur_path in self.tracks else -1
        with self._predecode_lock:
            self._predecoded_next = None
        self.refresh_listbox_rows()
        self.save_state()
        self.schedule_preread()

    def prune_queue(self):
        before = len(self.tracks)
        cur_path = self.tracks[self.idx] if 0 <= self.idx < len(self.tracks) else None
        seen = set()
        cleaned = []
        for p in self.tracks:
            ap = os.path.abspath(p)
            if ap not in seen and os.path.exists(ap):
                seen.add(ap)
                cleaned.append(ap)
        self.tracks = cleaned
        self.idx = self.tracks.index(cur_path) if cur_path in self.tracks else -1
        with self._predecode_lock:
            self._predecoded_next = None
        self.refresh_listbox_rows()
        self.save_state()
        removed = before - len(self.tracks)
        messagebox.showinfo("Queue Cleanup", f"Removed {removed} missing or duplicate entry/entries.")

    def select_output_device(self, dev_index):
        self.output_device = dev_index
        was_playing = self.playing and not self.paused
        cur_pos = self.pos
        if 0 <= self.idx < len(self.tracks):
            self.play_at(self.idx, start_sec=cur_pos)
            if not was_playing:
                with self.lock:
                    self.paused = True
                self.sync_play_button_visual(False)
        self.save_state()
        self.refresh_inspector(force=True)

    def export_m3u8(self):
        if not self.tracks:
            messagebox.showinfo("Empty Queue", "Add tracks to the queue before exporting a playlist.")
            return
        out_path = filedialog.asksaveasfilename(
            title="Export M3U8 Playlist",
            defaultextension=".m3u8",
            filetypes=[("M3U8 Playlist", "*.m3u8"), ("M3U Playlist", "*.m3u")],
        )
        if not out_path:
            return
        base = os.path.dirname(os.path.abspath(out_path))
        lines = ["#EXTM3U"]
        for p in self.tracks:
            title, artist, _album = self.get_queue_label(p)
            disp = f"{artist} - {title}" if artist else title
            lines.append(f"#EXTINF:-1,{disp}")
            lines.append(make_portable_path(p, base))
        with open(out_path, "w", encoding="utf-8") as fp:
            fp.write("\n".join(lines) + "\n")
        messagebox.showinfo("Exported", f"Saved {len(self.tracks)} tracks to:\n{out_path}")

    def import_m3u8(self):
        in_path = filedialog.askopenfilename(
            title="Import Playlist",
            filetypes=[("Playlist Files", "*.m3u8 *.m3u"), ("All Files", "*.*")],
        )
        if not in_path:
            return
        base = os.path.dirname(os.path.abspath(in_path))
        added = 0
        with open(in_path, "r", encoding="utf-8", errors="replace") as fp:
            for raw_line in fp:
                line = raw_line.strip()
                if not line or line.startswith("#"):
                    continue
                resolved = resolve_portable_path(line, base)
                ext = os.path.splitext(resolved)[1].lower()
                if ext in SUPPORTED_EXTENSIONS and os.path.exists(resolved) and resolved not in self.tracks:
                    self.tracks.append(resolved)
                    added += 1
        self.refresh_listbox_rows()
        self.save_state()
        self.schedule_preread()
        messagebox.showinfo("Imported", f"Added {added} track(s) from playlist.")

    def open_queue_menu(self, anchor_widget):
        t = self.THEME
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=t["bg_header"],
            fg=t["fg_bright"],
            activebackground=t["primary"],
            activeforeground=t["fg_dark"],
            bd=0,
        )
        menu.add_command(label="Add Files", command=self.add_files)
        menu.add_command(label="Add Folder", command=self.add_folder)
        menu.add_command(label="Import M3U8", command=self.import_m3u8)
        menu.add_command(label="Export M3U8", command=self.export_m3u8)
        menu.add_command(label="Save Queue", command=self.save_state)
        menu.add_separator()
        menu.add_command(label="Equalizer (10-Band)", command=self.open_eq_window)

        rg_menu = tk.Menu(
            menu,
            tearoff=0,
            bg=t["bg_header"],
            fg=t["fg_bright"],
            activebackground=t["primary"],
            activeforeground=t["fg_dark"],
            bd=0,
        )
        rg_var = tk.StringVar(value=self.replaygain_mode)
        for rg_m in self.REPLAYGAIN_MODES:
            rg_menu.add_radiobutton(
                label=rg_m,
                value=rg_m,
                variable=rg_var,
                command=lambda m=rg_m: self.set_replaygain_mode(m),
            )
        menu.add_cascade(label="ReplayGain", menu=rg_menu)

        sleep_menu = tk.Menu(
            menu,
            tearoff=0,
            bg=t["bg_header"],
            fg=t["fg_bright"],
            activebackground=t["primary"],
            activeforeground=t["fg_dark"],
            bd=0,
        )
        sleep_menu.add_command(label="Off", command=lambda: self.set_sleep_timer(None))
        sleep_menu.add_command(label="15 minutes", command=lambda: self.set_sleep_timer(15))
        sleep_menu.add_command(label="30 minutes", command=lambda: self.set_sleep_timer(30))
        sleep_menu.add_command(label="60 minutes", command=lambda: self.set_sleep_timer(60))
        sleep_menu.add_command(label="End of Track", command=lambda: self.set_sleep_timer(end_of_track=True))
        menu.add_cascade(label="Sleep Timer", menu=sleep_menu)

        menu.add_separator()
        menu.add_command(label="Sort by Title", command=lambda: self.sort_queue("title"))
        menu.add_command(label="Sort by Artist", command=lambda: self.sort_queue("artist"))
        menu.add_command(label="Prune Missing / Duplicates", command=self.prune_queue)

        dev_menu = tk.Menu(
            menu,
            tearoff=0,
            bg=t["bg_header"],
            fg=t["fg_bright"],
            activebackground=t["primary"],
            activeforeground=t["fg_dark"],
            bd=0,
        )
        dev_var = tk.IntVar(value=-1 if self.output_device is None else int(self.output_device))
        dev_menu.add_radiobutton(
            label="System Default",
            value=-1,
            variable=dev_var,
            command=lambda: self.select_output_device(None),
        )
        try:
            for i, d in enumerate(sd.query_devices()):
                if d.get("max_output_channels", 0) > 0:
                    d_name = str(d.get("name", f"Device {i}"))
                    dev_menu.add_radiobutton(
                        label=f"[{i}] {d_name}",
                        value=i,
                        variable=dev_var,
                        command=lambda idx=i: self.select_output_device(idx),
                    )
        except Exception:
            pass
        menu.add_cascade(label="Output Device", menu=dev_menu)

        menu.add_separator()
        menu.add_command(label="Clear Queue", command=self.clear_list)
        x = anchor_widget.winfo_rootx()
        y = anchor_widget.winfo_rooty() + anchor_widget.winfo_height()
        menu.tk_popup(x, y)

    def on_queue_context_menu(self, event):
        if self.library_view != "Queue":
            return
        row = self.listbox.nearest(event.y)
        if row < 0 or row >= len(self.visible_indices):
            return
        self.listbox.selection_clear(0, tk.END)
        self.listbox.selection_set(row)
        self.listbox.activate(row)
        track_idx = self.visible_indices[row]

        t = self.THEME
        menu = tk.Menu(
            self.root,
            tearoff=0,
            bg=t["bg_header"],
            fg=t["fg_bright"],
            activebackground=t["primary"],
            activeforeground=t["fg_dark"],
            bd=0,
        )
        menu.add_command(label="Play Now", command=lambda idx=track_idx: self.play_at(idx))
        menu.add_command(label="Move Up", command=lambda idx=track_idx: self.move_track(idx, -1))
        menu.add_command(label="Move Down", command=lambda idx=track_idx: self.move_track(idx, 1))
        menu.add_separator()
        menu.add_command(label="Remove from Queue", command=lambda idx=track_idx: self.remove_track(idx))
        menu.tk_popup(event.x_root, event.y_root)

    def move_track(self, index, delta):
        target = index + delta
        if not (0 <= index < len(self.tracks)) or not (0 <= target < len(self.tracks)):
            return
        self.tracks[index], self.tracks[target] = self.tracks[target], self.tracks[index]
        if self.idx == index:
            self.idx = target
        elif self.idx == target:
            self.idx = index
        with self._predecode_lock:
            self._predecoded_next = None
        self.refresh_listbox_rows()
        self.save_state()
        self.schedule_preread()

    def remove_track(self, index):
        if not (0 <= index < len(self.tracks)):
            return
        is_current = index == self.idx
        self.tracks.pop(index)
        if is_current:
            self.stop_track()
            self.idx = -1
        elif index < self.idx:
            self.idx -= 1
        with self._predecode_lock:
            self._predecoded_next = None
        self.refresh_listbox_rows()
        self.save_state()
        self.schedule_preread()

    def cycle_theme(self):
        names = list(THEMES.keys())
        next_name = names[(names.index(self.theme_name) + 1) % len(names)]
        self.apply_theme(next_name)
        self.save_state()

    def apply_theme(self, name):
        if name not in THEMES:
            return
        self.theme_name = name
        self.THEME = dict(THEMES[name])
        t = self.THEME

        self.root.configure(bg=t["bg_root"])
        if hasattr(self, "topbar"):
            self.topbar.configure(bg=t["bg_bar"])
            self.brand_lbl.configure(bg=t["bg_bar"], fg=t["fg_bright"])
            self.spec_lbl.configure(bg=t["bg_bar"], fg=t["accent"])
            self.vol_wrap.configure(bg=t["bg_bar"])
            self.vol_lbl.configure(bg=t["bg_bar"], fg=t["fg_dim"])
            self.sleep_badge.configure(bg=t["bg_bar"])
            self.theme_badge.configure(bg=t["bg_header"], fg=t["accent"], text=self.theme_name.upper())
            self.theme_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            self.eq_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            if hasattr(self, "lib_toggle_btn"):
                self.lib_toggle_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            self.mini_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            self.vol_slider.apply_palette(t["bg_bar"], t["bg_header"], t["primary"], t["fg_bright"], t["accent"])

        if hasattr(self, "body"):
            self.body.configure(bg=t["bg_root"])
            self.drawer_frame.configure(bg=t["bg_panel"])
            self.q_top.configure(bg=t["bg_header"])
            self.q_title_lbl.configure(bg=t["bg_header"], fg=t["fg_bright"])
            self.more_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            self.lib_tabs_bar.configure(bg=t["bg_panel"])
            self.sync_library_tab_visuals()
            self.search_wrap.configure(bg=t["bg_panel"])
            self.search_entry.configure(bg=t["bg_header"], fg=t["fg_bright"], insertbackground=t["accent"])
            self.search_clear_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            self.search_hist_bar.configure(bg=t["bg_panel"])
            self.rebuild_search_history_bar()
            self.list_box_wrap.configure(bg=t["bg_panel"])
            self.listbox.configure(bg=t["bg_panel"], fg=t["fg_main"], selectbackground=t["bg_header"], selectforeground=t["accent"])

            self.stage.configure(bg=t["bg_root"])
            self.hero.configure(bg=t["bg_panel"])
            self.art_canvas.configure(bg=t["bg_art_empty"])
            self.meta_frame.configure(bg=t["bg_panel"])
            self.title_lbl.configure(bg=t["bg_panel"], fg=t["fg_bright"])
            self.sub_lbl.configure(bg=t["bg_panel"], fg=t["fg_muted"])
            self.hifi_lbl.configure(bg=t["bg_panel"], fg=t["fg_dim"])
            self.time_row.configure(bg=t["bg_panel"])
            self.loop_lbl.configure(bg=t["bg_panel"])
            self.time_lbl.configure(bg=t["bg_panel"], fg=t["fg_dim"])
            self.seek.apply_palette(t["bg_panel"], t["bg_btn"], t["primary"], t["fg_bright"], t["accent"])
            self.ctrl_row.configure(bg=t["bg_panel"])
            self.round_group.configure(bg=t["bg_panel"])

            self.vis_strip.configure(bg=t["bg_panel"])
            self.vis_canvas.configure(bg=t["bg_panel"])
            self.vis_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])

            self.lyrics_card.configure(bg=t["bg_panel"])
            self.lyr_header.configure(bg=t["bg_panel"])
            self.lyr_title_lbl.configure(bg=t["bg_panel"], fg=t["fg_dim"])
            self.lyr_mode_btn.configure(bg=t["bg_btn"], fg=t["fg_main"], activebackground=t["bg_btn_hover"], activeforeground=t["fg_bright"])
            self.lyr_badge.configure(bg=t["bg_header"])
            self.lyr_canvas.configure(bg=t["bg_panel"])
            self.lyr_inner.configure(bg=t["bg_panel"])

        if self.mini_popup is not None and self.mini_popup.winfo_exists():
            self.mini_popup.apply_theme(t)

        if hasattr(self, "drawer_btn"):
            self.drawer_btn.apply_palette(t["bg_bar"], t["fg_main"], t["fg_bright"], t["fg_dark"], t["bg_btn"], t["bg_btn_hover"], t["accent"])

        for btn, is_accent, custom_bg in self._round_btns:
            btn.apply_palette(
                t["bg_bar"] if custom_bg else t["bg_panel"],
                t["fg_main"],
                t["fg_bright"],
                t["fg_dark"],
                t["bg_btn"],
                t["bg_btn_hover"],
                t["accent"] if is_accent else t["accent"],
            )

        if self.art_img is None and hasattr(self, "art_canvas"):
            self.draw_empty_art()

        self.update_immersive_backdrop()
        self.update_sleep_badge()
        self.update_loop_badge()
        self.redraw_visualiser()
        self.refresh_listbox_rows()
        if self.current_meta is not None:
            cur_active = self.active_lyric_idx
            self.load_lyrics_from_meta(self.current_meta)
            if cur_active >= 0:
                self.active_lyric_idx = -1
                self.highlight_lyric_at(self.pos)

    def bind_shortcuts(self):
        self.root.bind("<space>", self._on_key_space)
        self.root.bind("<Left>", lambda _e: self.seek_relative(-10.0))
        self.root.bind("<Right>", lambda _e: self.seek_relative(10.0))
        self.root.bind("<Up>", lambda e: self._on_key_volume(e, 5))
        self.root.bind("<Down>", lambda e: self._on_key_volume(e, -5))
        self.root.bind("n", lambda _e: self.next_track())
        self.root.bind("N", lambda _e: self.next_track())
        self.root.bind("p", lambda _e: self.prev_track())
        self.root.bind("P", lambda _e: self.prev_track())
        self.root.bind("a", lambda e: self._on_key_action(e, self.set_loop_a))
        self.root.bind("A", lambda e: self._on_key_action(e, self.set_loop_a))
        self.root.bind("b", lambda e: self._on_key_action(e, self.set_loop_b))
        self.root.bind("B", lambda e: self._on_key_action(e, self.set_loop_b))
        self.root.bind("c", lambda e: self._on_key_action(e, self.clear_loop))
        self.root.bind("C", lambda e: self._on_key_action(e, self.clear_loop))
        self.root.bind("m", lambda e: self._on_key_action(e, self.toggle_mini_mode))
        self.root.bind("M", lambda e: self._on_key_action(e, self.toggle_mini_mode))
        self.root.bind("e", lambda e: self._on_key_action(e, self.open_eq_window))
        self.root.bind("E", lambda e: self._on_key_action(e, self.open_eq_window))

    def _on_key_action(self, event, fn):
        if isinstance(event.widget, (tk.Entry, tk.Text)):
            return
        fn()
        return "break"

    def _on_key_space(self, event):
        if isinstance(event.widget, (tk.Entry, tk.Text)):
            return
        self.toggle_play()
        return "break"

    def _on_key_volume(self, event, delta):
        if isinstance(event.widget, (tk.Entry, tk.Text)):
            return
        new_vol = max(0, min(100, self.volume + delta))
        self.volume = new_vol
        self.vol_slider.set(new_vol)
        return "break"

    def build_ui(self):
        t = self.THEME

        self.topbar = tk.Frame(self.root, bg=t["bg_bar"], padx=18, pady=10)
        self.topbar.pack(fill=tk.X)

        self.drawer_btn = AnimIconButton(
            self.topbar,
            pil_image=self.menu_pil,
            fallback_text="Menu",
            command=lambda: self.open_queue_menu(self.drawer_btn),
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

        self.brand_lbl = tk.Label(
            self.topbar,
            text="PlayFLAC",
            font=("Segoe UI", 12, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_bar"],
        )
        self.brand_lbl.pack(side=tk.LEFT, padx=(0, 14))

        self.spec_lbl = tk.Label(
            self.topbar,
            text="LOSSLESS / AUDIO  •  -- bit / -- kHz",
            font=("Segoe UI", 10),
            fg=t["accent"],
            bg=t["bg_bar"],
            cursor="hand2",
        )
        self.spec_lbl.pack(side=tk.LEFT)
        self.spec_lbl.bind("<Button-1>", lambda _e: self.open_inspector())
        self.spec_lbl.bind("<Enter>", lambda _e: self.spec_lbl.configure(fg=self.THEME["fg_bright"]))
        self.spec_lbl.bind("<Leave>", lambda _e: self.spec_lbl.configure(fg=self.THEME["accent"]))

        self.vol_wrap = tk.Frame(self.topbar, bg=t["bg_bar"])
        self.vol_wrap.pack(side=tk.RIGHT)

        self.sleep_badge = tk.Label(
            self.vol_wrap,
            text="",
            font=("Segoe UI", 8, "bold"),
            fg=t["secondary"],
            bg=t["bg_bar"],
        )
        self.sleep_badge.pack(side=tk.LEFT, padx=(0, 8))

        self.theme_badge = tk.Label(
            self.vol_wrap,
            text=self.theme_name.upper(),
            font=("Segoe UI", 8, "bold"),
            fg=t["accent"],
            bg=t["bg_header"],
            padx=8,
            pady=3,
        )
        self.theme_badge.pack(side=tk.LEFT, padx=(0, 6))

        self.theme_btn = self.make_btn(self.vol_wrap, "Switch Theme", self.cycle_theme, compact=True)
        self.theme_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.eq_btn = self.make_btn(self.vol_wrap, "EQ", self.open_eq_window, compact=True)
        self.eq_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.lib_toggle_btn = self.make_btn(self.vol_wrap, "Hide Library", self.toggle_drawer, compact=True)
        self.lib_toggle_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.mini_btn = self.make_btn(self.vol_wrap, "Mini Mode", self.toggle_mini_mode, compact=True)
        self.mini_btn.pack(side=tk.LEFT, padx=(0, 14))

        self.vol_lbl = tk.Label(
            self.vol_wrap,
            text="VOL",
            fg=t["fg_dim"],
            bg=t["bg_bar"],
            font=("Segoe UI", 9, "bold"),
        )
        self.vol_lbl.pack(side=tk.LEFT, padx=(0, 8))

        self.vol_slider = SleekSlider(
            self.vol_wrap,
            min_val=0,
            max_val=100,
            value=self.volume,
            width=124,
            height=22,
            track_h=4,
            bg=t["bg_bar"],
            trough_color=t["bg_header"],
            fill_color=t["primary"],
            thumb_color=t["fg_bright"],
            thumb_ring=t["accent"],
            on_change=self.set_volume,
        )
        self.vol_slider.pack(side=tk.LEFT)

        self.body = tk.Frame(self.root, bg=t["bg_root"])
        self.body.pack(fill=tk.BOTH, expand=True, padx=16, pady=14)

        self.drawer_frame = tk.Frame(
            self.body,
            bg=t["bg_panel"],
            width=304,
        )
        self.drawer_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 16))
        self.drawer_frame.pack_propagate(False)

        self.q_top = tk.Frame(self.drawer_frame, bg=t["bg_header"], padx=12, pady=10)
        self.q_top.pack(fill=tk.X)
        self.q_title_lbl = tk.Label(
            self.q_top,
            text="LIBRARY",
            font=("Segoe UI", 10, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_header"],
        )
        self.q_title_lbl.pack(side=tk.LEFT)

        self.more_btn = self.make_btn(self.q_top, "⋯", self.toggle_drawer, compact=True)
        self.more_btn.pack(side=tk.RIGHT)

        self.lib_tabs_bar = tk.Frame(self.drawer_frame, bg=t["bg_panel"], padx=10, pady=6)
        self.lib_tabs_bar.pack(fill=tk.X)
        for v_name in self.LIBRARY_VIEWS:
            tb = tk.Button(
                self.lib_tabs_bar,
                text=v_name,
                command=lambda vn=v_name: self.set_library_view(vn),
                bg=t["bg_btn"],
                fg=t["fg_main"],
                activebackground=t["primary_hover"],
                activeforeground=t["fg_dark"],
                relief=tk.FLAT,
                bd=0,
                padx=8,
                pady=4,
                cursor="hand2",
            )
            tb.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4 if v_name != self.LIBRARY_VIEWS[-1] else 0))
            self._lib_tab_btns[v_name] = tb
        self.sync_library_tab_visuals()

        self.search_wrap = tk.Frame(self.drawer_frame, bg=t["bg_panel"], padx=10, pady=6)
        self.search_wrap.pack(fill=tk.X, pady=(2, 4))
        self.search_entry = tk.Entry(
            self.search_wrap,
            textvariable=self.search_var,
            bg=t["bg_header"],
            fg=t["fg_bright"],
            insertbackground=t["accent"],
            relief=tk.FLAT,
            bd=6,
            font=("Segoe UI", 9),
        )
        self.search_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 4))
        self.search_clear_btn = self.make_btn(self.search_wrap, "×", self.clear_search_filter, compact=True)
        self.search_clear_btn.pack(side=tk.RIGHT)
        self.search_var.trace_add("write", self._on_search_changed)

        self.search_hist_bar = tk.Frame(self.drawer_frame, bg=t["bg_panel"], padx=10, pady=2)
        self.search_hist_bar.pack(fill=tk.X)

        self.list_box_wrap = tk.Frame(self.drawer_frame, bg=t["bg_panel"], padx=8, pady=6)
        self.list_box_wrap.pack(fill=tk.BOTH, expand=True)

        sb = tk.Scrollbar(self.list_box_wrap, bg=t["bg_btn"], troughcolor=t["bg_panel"])
        sb.pack(side=tk.RIGHT, fill=tk.Y)

        self.listbox = tk.Listbox(
            self.list_box_wrap,
            bg=t["bg_panel"],
            fg=t["fg_main"],
            selectbackground=t["bg_header"],
            selectforeground=t["accent"],
            activestyle="none",
            relief=tk.FLAT,
            bd=0,
            highlightthickness=0,
            font=("Segoe UI", 10),
            yscrollcommand=sb.set,
        )
        self.listbox.pack(fill=tk.BOTH, expand=True)
        self.listbox.bind("<ButtonPress-1>", self.on_queue_press)
        self.listbox.bind("<B1-Motion>", self.on_queue_drag)
        self.listbox.bind("<ButtonRelease-1>", self.on_queue_release)
        self.listbox.bind("<Double-1>", self.on_pick)
        self.listbox.bind("<Button-3>", self.on_queue_context_menu)
        sb.config(command=self.listbox.yview)

        self.stage = tk.Frame(self.body, bg=t["bg_root"])
        self.stage.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.hero = tk.Frame(
            self.stage,
            bg=t["bg_panel"],
            padx=22,
            pady=18,
        )
        self.hero.pack(fill=tk.X, pady=(0, 10))

        self.art_canvas = tk.Canvas(
            self.hero,
            width=self.ART_SIZE,
            height=self.ART_SIZE,
            bg=t["bg_art_empty"],
            highlightthickness=0,
            bd=0,
        )
        self.art_canvas.pack(side=tk.LEFT, padx=(0, 24))
        self.draw_empty_art()

        self.meta_frame = tk.Frame(self.hero, bg=t["bg_panel"])
        self.meta_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.title_lbl = tk.Label(
            self.meta_frame,
            text="No track loaded",
            font=("Segoe UI", 24, "bold"),
            fg=t["fg_bright"],
            bg=t["bg_panel"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=460,
        )
        self.title_lbl.pack(fill=tk.X, pady=(2, 0))

        self.sub_lbl = tk.Label(
            self.meta_frame,
            text="Select audio files or a folder from the library",
            font=("Segoe UI", 11),
            fg=t["fg_muted"],
            bg=t["bg_panel"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=460,
        )
        self.sub_lbl.pack(fill=tk.X, pady=(4, 4))

        self.hifi_lbl = tk.Label(
            self.meta_frame,
            text="",
            font=("Segoe UI", 9),
            fg=t["fg_dim"],
            bg=t["bg_panel"],
            anchor="w",
            justify=tk.LEFT,
            wraplength=460,
        )
        self.hifi_lbl.pack(fill=tk.X, pady=(0, 10))

        self.time_row = tk.Frame(self.meta_frame, bg=t["bg_panel"])
        self.time_row.pack(fill=tk.X)

        self.loop_lbl = tk.Label(
            self.time_row,
            text="",
            font=("Segoe UI", 9, "bold"),
            fg=t["accent"],
            bg=t["bg_panel"],
        )
        self.loop_lbl.pack(side=tk.LEFT)

        self.time_lbl = tk.Label(
            self.time_row,
            text="00:00 / 00:00",
            font=("Segoe UI", 10),
            fg=t["fg_dim"],
            bg=t["bg_panel"],
        )
        self.time_lbl.pack(side=tk.RIGHT)

        self.seek = SleekSlider(
            self.meta_frame,
            min_val=0,
            max_val=100,
            value=0,
            width=420,
            height=24,
            track_h=5,
            bg=t["bg_panel"],
            trough_color=t["bg_btn"],
            fill_color=t["primary"],
            thumb_color=t["fg_bright"],
            thumb_ring=t["accent"],
            on_press=self.on_seek_press,
            on_change=self.on_seek_drag,
            on_release=self.on_seek_release,
        )
        self.seek.pack(fill=tk.X, pady=(6, 12))

        self.ctrl_row = tk.Frame(self.meta_frame, bg=t["bg_panel"])
        self.ctrl_row.pack(fill=tk.X)

        self.round_group = tk.Frame(self.ctrl_row, bg=t["bg_panel"])
        self.round_group.pack(side=tk.LEFT)

        self.prev_btn = self.make_round_btn(self.round_group, "prev", "Prev", self.prev_track)
        self.prev_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.rew10_btn = self.make_round_btn(self.round_group, "rew10", "-10s", lambda: self.seek_relative(-10.0))
        self.rew10_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.play_btn = self.make_round_btn(self.round_group, "play", "Play", self.toggle_play, accent=True)
        self.play_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.fwd10_btn = self.make_round_btn(self.round_group, "fwd10", "+10s", lambda: self.seek_relative(10.0))
        self.fwd10_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.next_btn = self.make_round_btn(self.round_group, "next", "Next", self.next_track)
        self.next_btn.pack(side=tk.LEFT, padx=(0, 6))

        self.stop_btn = self.make_round_btn(self.round_group, "stop", "Stop", self.stop_track)
        self.stop_btn.pack(side=tk.LEFT)

        self.mode_btn = self.make_round_btn(self.ctrl_row, self.playback_mode, "Mode", self.cycle_playback_mode)
        self.mode_btn.pack(side=tk.RIGHT)
        self.sync_mode_button_visual()

        self.vis_strip = tk.Frame(self.stage, bg=t["bg_panel"], padx=14, pady=6)
        self.vis_strip.pack(fill=tk.X, pady=(0, 10))

        self.vis_btn = self.make_btn(self.vis_strip, f"Vis: {self.vis_mode}", self.cycle_vis_mode, compact=True)
        self.vis_btn.pack(side=tk.RIGHT, padx=(10, 0))

        self.vis_canvas = tk.Canvas(
            self.vis_strip,
            height=34,
            bg=t["bg_panel"],
            highlightthickness=0,
            bd=0,
        )
        self.vis_canvas.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.vis_canvas.bind("<Configure>", lambda _e: self.redraw_visualiser())

        self.lyrics_card = tk.Frame(
            self.stage,
            bg=t["bg_panel"],
        )
        self.lyrics_card.pack(fill=tk.BOTH, expand=True)

        self.lyr_header = tk.Frame(self.lyrics_card, bg=t["bg_panel"], padx=24)
        self.lyr_header.pack(fill=tk.X, pady=(12, 4))
        self.lyr_title_lbl = tk.Label(
            self.lyr_header,
            text="LYRICS",
            font=("Segoe UI", 9, "bold"),
            fg=t["fg_dim"],
            bg=t["bg_panel"],
        )
        self.lyr_title_lbl.pack(side=tk.LEFT)

        self.lyr_badge = tk.Label(
            self.lyr_header,
            text="NO LYRICS",
            font=("Segoe UI", 8, "bold"),
            fg=t["fg_dim"],
            bg=t["bg_header"],
            padx=8,
            pady=2,
        )
        self.lyr_badge.pack(side=tk.RIGHT)

        self.lyr_mode_btn = self.make_btn(
            self.lyr_header,
            f"Mode: {self.lyric_mode}",
            self.cycle_lyric_mode,
            compact=True,
        )
        self.lyr_mode_btn.pack(side=tk.RIGHT, padx=(0, 8))

        self.lyr_canvas = tk.Canvas(
            self.lyrics_card,
            bg=t["bg_panel"],
            highlightthickness=0,
            bd=0,
        )
        lyr_sb = tk.Scrollbar(self.lyrics_card, bg=t["bg_btn"], troughcolor=t["bg_panel"], command=self.on_scrollbar_cmd)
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

    def update_immersive_backdrop(self):
        if not hasattr(self, "lyr_canvas") or not self.lyr_canvas.winfo_exists():
            return
        if self._immersive_bg_id is not None:
            try:
                self.lyr_canvas.delete(self._immersive_bg_id)
            except Exception:
                pass
            self._immersive_bg_id = None
        self._immersive_bg_img = None

        if self.lyric_mode != "Immersive" or not self._raw_art_bytes:
            return
        w = max(120, self.lyr_canvas.winfo_width())
        h = max(120, self.lyr_canvas.winfo_height())
        try:
            im = Image.open(io.BytesIO(self._raw_art_bytes)).convert("RGB")
            im = im.resize((w, h), Image.Resampling.BILINEAR)
            im = im.filter(ImageFilter.GaussianBlur(radius=22))
            im = ImageEnhance.Brightness(im).enhance(0.28)
            self._immersive_bg_img = ImageTk.PhotoImage(im)
            self._immersive_bg_id = self.lyr_canvas.create_image(0, 0, anchor="nw", image=self._immersive_bg_img)
            self.lyr_canvas.tag_lower(self._immersive_bg_id)
        except Exception:
            self._immersive_bg_img = None
            self._immersive_bg_id = None

    def cycle_lyric_mode(self):
        self.lyric_mode = self.LYRIC_MODES[(self.LYRIC_MODES.index(self.lyric_mode) + 1) % len(self.LYRIC_MODES)]
        if hasattr(self, "lyr_mode_btn"):
            self.lyr_mode_btn.config(text=f"Mode: {self.lyric_mode}")
        self.update_immersive_backdrop()
        if self.current_meta is not None:
            cur_active = self.active_lyric_idx
            self.load_lyrics_from_meta(self.current_meta)
            if cur_active >= 0:
                self.active_lyric_idx = -1
                self.highlight_lyric_at(self.pos)
        self.save_state()

    def toggle_drawer(self):
        if self.drawer_open:
            self.drawer_frame.pack_forget()
            self.drawer_open = False
            if hasattr(self, "lib_toggle_btn"):
                self.lib_toggle_btn.config(text="Show Library")
        else:
            self.drawer_frame.pack(side=tk.LEFT, fill=tk.Y, padx=(0, 16), before=self.stage)
            self.drawer_open = True
            if hasattr(self, "lib_toggle_btn"):
                self.lib_toggle_btn.config(text="Hide Library")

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
        if self.lyric_mode == "Immersive":
            self.update_immersive_backdrop()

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
        if hasattr(self, "lyr_badge"):
            self.lyr_badge.config(text="NO LYRICS", fg=self.THEME["fg_dim"])

    def _bind_wheel_recursive(self, widget):
        widget.bind("<MouseWheel>", self.on_lyrics_wheel)
        widget.bind("<Button-4>", self.on_lyrics_wheel)
        widget.bind("<Button-5>", self.on_lyrics_wheel)
        for child in widget.winfo_children():
            self._bind_wheel_recursive(child)

    def _lyric_font_size(self, is_active=False):
        if self.lyric_mode == "Karaoke":
            return 20 if is_active else 15
        if self.lyric_mode == "Immersive":
            return 22 if is_active else 16
        return 17 if is_active else 14

    def _lyric_anchor(self):
        return "center" if self.lyric_mode == "Immersive" else "w"

    def _lyric_justify(self):
        return tk.CENTER if self.lyric_mode == "Immersive" else tk.LEFT

    def load_lyrics_from_meta(self, meta):
        t = self.THEME
        self.clear_lyrics_ui()
        raw_lyrics = (meta or {}).get("lyrics_raw", "")
        if not raw_lyrics:
            return

        cues = parse_synced_lyrics(raw_lyrics)
        anchor = self._lyric_anchor()
        justify = self._lyric_justify()
        if not cues:
            self.lyr_badge.config(text="UNSYNCED", fg=t["fg_muted"])
            lbl = tk.Label(
                self.lyr_inner,
                text=clean_word_tags(raw_lyrics.strip()),
                font=("Segoe UI", 14 if self.lyric_mode == "Immersive" else 13),
                fg=t["fg_muted"],
                bg=t["bg_panel"],
                justify=justify,
                anchor=anchor,
                wraplength=max(200, self.lyr_canvas.winfo_width() - 56),
                padx=24,
                pady=14,
            )
            lbl.pack(fill=tk.X, anchor=anchor)
            self.lyric_labels.append(lbl)
            self._bind_wheel_recursive(self.lyr_inner)
            self.lyr_inner.update_idletasks()
            self.lyr_canvas.configure(scrollregion=self.lyr_canvas.bbox("all"))
            return

        self.lyric_cues = cues
        badge_txt = "KARAOKE (LINE)" if self.lyric_mode == "Karaoke" else ("IMMERSIVE" if self.lyric_mode == "Immersive" else "SYNCED")
        self.lyr_badge.config(text=badge_txt, fg=t["accent"])

        tk.Frame(self.lyr_inner, height=70, bg=t["bg_panel"]).pack(fill=tk.X)

        wrap_w = max(200, self.lyr_canvas.winfo_width() - 56)
        base_sz = self._lyric_font_size(is_active=False)
        for sec, text in cues:
            row = tk.Frame(self.lyr_inner, bg=t["bg_panel"], padx=24, pady=7 if self.lyric_mode == "Immersive" else 6)
            row.pack(fill=tk.X, anchor=anchor)

            lbl = tk.Label(
                row,
                text=text,
                font=("Segoe UI", base_sz, "bold"),
                fg=t["fg_dim"],
                bg=t["bg_panel"],
                justify=justify,
                anchor=anchor,
                wraplength=wrap_w,
                cursor="hand2",
            )
            lbl.pack(fill=tk.X, anchor=anchor)
            lbl.bind("<Button-1>", lambda _e, ts=sec: self.jump_to_seconds(ts))
            row.bind("<Button-1>", lambda _e, ts=sec: self.jump_to_seconds(ts))

            self.lyric_rows.append(row)
            self.lyric_labels.append(lbl)

        tk.Frame(self.lyr_inner, height=120, bg=t["bg_panel"]).pack(fill=tk.X)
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
        self.play_at(self.idx, start_sec=clamped, keep_loop=True)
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
        active_sz = self._lyric_font_size(is_active=True)
        idle_sz = self._lyric_font_size(is_active=False)

        for i, lbl in enumerate(self.lyric_labels):
            if i == new_idx:
                lbl.configure(font=("Segoe UI", active_sz, "bold"), fg=t["accent"])
            elif i < new_idx:
                lbl.configure(font=("Segoe UI", idle_sz, "bold"), fg=t["fg_dim"])
            else:
                lbl.configure(font=("Segoe UI", idle_sz, "bold"), fg=t["fg_muted"])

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
        self.art_canvas.create_text(
            s // 2,
            s // 2,
            text="NO ARTWORK",
            fill=t["fg_dim"],
            font=("Segoe UI", 11, "bold"),
        )

    def load_art_from_meta(self, meta):
        raw_bytes = (meta or {}).get("artwork_bytes")
        self._raw_art_bytes = raw_bytes
        if raw_bytes:
            try:
                im = Image.open(io.BytesIO(raw_bytes))
                im = im.resize((self.ART_SIZE, self.ART_SIZE), Image.Resampling.LANCZOS)
                self.art_img = ImageTk.PhotoImage(im)
                self.art_canvas.delete("all")
                self.art_canvas.create_image(0, 0, anchor="nw", image=self.art_img)
                self.update_immersive_backdrop()
                return
            except Exception:
                pass
        self.art_img = None
        self.draw_empty_art()
        self.update_immersive_backdrop()

    def stop_stream(self):
        with self.lock:
            st = self.stream
            reader = self.snd
            self.stream = None
            self.snd = None
            self.playing = False
            self.paused = False
            self.ended = False
            self._gapless_pending_idx = None
            self.stream_sr = 0
            self.stream_ch = 0
            self.decoder_name = "—"
            self._vis_bars.fill(0.0)
            self._vis_wave.fill(0.0)

        if st is not None:
            try:
                st.stop()
                st.close()
            except Exception:
                pass
        if reader is not None:
            try:
                reader.close()
            except Exception:
                pass

    def _try_gapless_swap_locked(self, outdata, start_offset, remaining_frames):
        if self.sleep_mode == "End of Track":
            return False
        if not self.tracks or self.loop_a is not None or self.loop_b is not None:
            return False
        next_i = self._predict_next_index()
        if not (0 <= next_i < len(self.tracks)):
            return False
        next_path = self.tracks[next_i]
        with self._predecode_lock:
            pre = self._predecoded_next
            if pre is None or pre.get("path") != next_path:
                return False
            if int(pre.get("sr", 0)) != self.stream_sr or int(pre.get("ch", 0)) != self.stream_ch:
                return False
            self._predecoded_next = None

        old_reader = self.snd
        new_reader = PredecodedBufferReader(
            path=next_path,
            samplerate=pre["sr"],
            channels=pre["ch"],
            chunks=pre["chunks"],
        )
        self.snd = new_reader
        self.decoder_name = "Gapless Pre-Decoded PCM"
        self._gapless_pending_idx = next_i
        next_meta = self.full_meta_cache.get(next_path)
        if next_meta:
            db = next_meta.get("rg_track_db") if self.replaygain_mode == "Track" else (next_meta.get("rg_album_db") if self.replaygain_mode == "Album" else None)
            if db is not None:
                self.current_rg_lin = max(0.1, min(3.0, float(10.0 ** (db / 20.0))))
            elif self.replaygain_mode != "Off":
                self.current_rg_lin = 1.0

        tail = new_reader.read(remaining_frames, dtype="float32", always_2d=True)
        if len(tail) > 0:
            eq_tail = self._apply_eq_to_chunk(tail, self.stream_sr or 48000)
            gain = (self.volume / 100.0) * self.current_rg_lin * self._sleep_fade_mul
            outdata[start_offset:start_offset + len(tail)] = eq_tail * gain
            if start_offset + len(tail) < len(outdata):
                outdata[start_offset + len(tail):].fill(0)
            self.pos = new_reader.tell() / new_reader.samplerate
        else:
            outdata[start_offset:].fill(0)
            self.pos = 0.0

        if old_reader is not None:
            try:
                old_reader.close()
            except Exception:
                pass
        return True

    def audio_cb(self, outdata, frames, _time_info, _status):
        with self.lock:
            if self.snd is None or self.paused or not self.playing:
                outdata.fill(0)
                return

            chunk = self.snd.read(frames, dtype="float32", always_2d=True)
            n = len(chunk)

            if n > 0:
                eq_chunk = self._apply_eq_to_chunk(chunk, self.stream_sr or 48000)
                gain = (self.volume / 100.0) * self.current_rg_lin * self._sleep_fade_mul
                outdata[:n] = eq_chunk * gain
                self.pos = self.snd.tell() / self.snd.samplerate

                mono = np.mean(eq_chunk, axis=1)
                if len(mono) >= 8:
                    spec = np.abs(np.fft.rfft(mono))
                    bins = np.array_split(spec, len(self._vis_bars))
                    new_bars = np.array([float(np.mean(b)) if len(b) > 0 else 0.0 for b in bins], dtype=np.float32)
                    norm_bars = np.clip(new_bars / (np.max(new_bars) + 1e-4) * min(1.0, float(np.sqrt(np.mean(mono ** 2))) * 5.0), 0.0, 1.0)
                    self._vis_bars = np.maximum(self._vis_bars * 0.72, norm_bars)

                    w_len = len(self._vis_wave)
                    idx_samp = np.linspace(0, len(mono) - 1, w_len).astype(int)
                    self._vis_wave = mono[idx_samp].astype(np.float32)

            if n < frames:
                if self._try_gapless_swap_locked(outdata, n, frames - n):
                    return
                outdata[n:].fill(0)
                self.playing = False
                self.ended = True
                raise sd.CallbackStop()

    def _open_reader(self, path, start_sec=0.0):
        if start_sec <= 0.0:
            with self._predecode_lock:
                pre = self._predecoded_next
                if pre is not None and pre.get("path") == path:
                    self._predecoded_next = None
                    reader = PredecodedBufferReader(
                        path=path,
                        samplerate=pre["sr"],
                        channels=pre["ch"],
                        chunks=pre["chunks"],
                    )
                    return reader, pre["sr"], pre["ch"], "Pre-Decoded PCM Buffer"

        ext = os.path.splitext(path)[1].lower()
        if ext in SOUNDFILE_NATIVE_EXTS:
            try:
                snd = sf.SoundFile(path, mode="r")
                sr = int(snd.samplerate)
                ch = int(snd.channels)
                frame_pos = max(0, min(int(start_sec * sr), max(0, len(snd) - 1)))
                if frame_pos > 0:
                    snd.seek(frame_pos)
                return snd, sr, ch, "libsndfile (soundfile)"
            except Exception:
                if not self.ffmpeg_exe:
                    raise

        if not self.ffmpeg_exe:
            raise RuntimeError(f"Unsupported format '{ext}' without FFmpeg installed.")

        reader = FfmpegPcmReader(path, self.ffmpeg_exe, start_sec=start_sec)
        return reader, reader.samplerate, reader.channels, "FFmpeg PCM decoder"

    def start_stream(self, path, start_sec=0.0):
        self.stop_stream()

        reader, sr, ch, dec_label = self._open_reader(path, start_sec=start_sec)
        pos_sec = reader.tell() / sr if sr > 0 else float(start_sec)

        with self.lock:
            self.snd = reader
            self.stream_sr = sr
            self.stream_ch = ch
            self.decoder_name = dec_label
            self.pos = pos_sec
            self.playing = True
            self.paused = False
            self.ended = False

        st = sd.OutputStream(
            samplerate=sr,
            channels=ch,
            device=self.output_device,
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
        out.append(self._kv_row("FFmpeg Engine", self.ffmpeg_exe or "Not found (libsndfile formats only)"))
        out.append(self._kv_row("FFprobe Tool", self.ffprobe_exe or "Not found"))
        out.append(self._kv_row("Application Folder", self.app_dir))
        state_status = "Present" if os.path.exists(self.state_path) else "Not Found"
        out.append(self._kv_row("State File", f"{self.state_path} ({state_status})"))

        out.append(self._section_heading("Stream & Playback Status"))
        with self.lock:
            sr = self.stream_sr
            ch = self.stream_ch
            dec = self.decoder_name
            playing = self.playing
            paused = self.paused
            pos = self.pos
            rg_lin = self.current_rg_lin
            active = self.stream is not None and self.stream.active
            eq_snap = list(self.eq_gains_db)
            cached_count = len(self.full_meta_cache)

        with self._predecode_lock:
            pre_path = self._predecoded_next.get("path") if self._predecoded_next else None
            pre_frames = self._predecoded_next.get("frames", 0) if self._predecoded_next else 0
            pre_sr = self._predecoded_next.get("sr", 48000) if self._predecoded_next else 48000

        pre_desc = f"{os.path.basename(pre_path)} ({pre_frames / max(1, pre_sr):.1f}s)" if pre_path else "Idle"

        out.append(self._kv_row("Active Decoder", dec))
        out.append(self._kv_row("Next Track Buffer", pre_desc))
        out.append(self._kv_row("Output Backend", "PortAudio (sounddevice) -> float32 PCM"))
        out.append(self._kv_row("Selected Device", "System Default" if self.output_device is None else f"[{self.output_device}]"))
        out.append(self._kv_row("ReplayGain", f"{self.replaygain_mode} (linear x{rg_lin:.3f})"))
        out.append(self._kv_row("Sleep Timer", self.sleep_mode))
        state = "Paused" if paused else ("Playing" if playing else "Stopped")
        out.append(self._kv_row("Stream Status", f"{'Active' if active else 'Inactive'} — {state}"))
        out.append(self._kv_row("Sample Rate", f"{sr:,} Hz ({sr / 1000:.1f} kHz)" if sr > 0 else "—"))
        out.append(self._kv_row("Channels", str(ch) if ch > 0 else "—"))
        out.append(self._kv_row("Elapsed / Duration", f"{format_seconds(pos)} / {format_seconds(self.duration)} ({pos:.2f}s / {self.duration:.2f}s)"))
        loop_desc = (
            f"{format_seconds(self.loop_a)} -> {format_seconds(self.loop_b)}"
            if self.loop_a is not None and self.loop_b is not None
            else (f"A={format_seconds(self.loop_a)}" if self.loop_a is not None else "Inactive")
        )
        out.append(self._kv_row("A-B Loop", loop_desc))
        out.append(self._kv_row("EQ Preset / Bands", f"{self.eq_preset_name} ({', '.join(f'{g:+.1f}' for g in eq_snap)})"))
        out.append(self._kv_row("Custom EQ Profiles", str(len(self.custom_eq_profiles))))
        out.append(self._kv_row("Pre-Read Cache", f"{cached_count}/{len(self.tracks)} tracks"))
        out.append(self._kv_row("Visualiser / Lyrics", f"{self.vis_mode} / {self.lyric_mode}"))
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
                    role = "Active" if self.output_device == i else ("Default" if i == default_out else "—")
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
            meta = self.current_meta or self.get_cached_meta(p)
            out.append(self._kv_row("File Path", p))
            try:
                sz = os.path.getsize(p)
                out.append(self._kv_row("File Size", f"{sz:,} bytes ({sz / (1024 * 1024):.2f} MiB)"))
            except Exception as e:
                out.append(self._kv_row("File Size", f"Unavailable ({e})"))

            out.append(self._kv_row("Format / Parser", meta.get("codec_desc", "—")))
            if meta.get("container_desc"):
                out.append(self._kv_row("Container", meta["container_desc"]))
            if meta.get("codec_detail"):
                out.append(self._kv_row("Codec Details", meta["codec_detail"]))
            if meta.get("sample_rate", 0) > 0:
                sr_m = meta["sample_rate"]
                out.append(self._kv_row("Sample Rate", f"{sr_m:,} Hz ({sr_m / 1000:.1f} kHz)"))
            else:
                out.append(self._kv_row("Sample Rate", "Unknown"))
            if meta.get("bits_per_sample", 0) > 0:
                out.append(self._kv_row("Bit Depth", f"{meta['bits_per_sample']}-bit"))
            if meta.get("channels", 0) > 0:
                ch_txt = f"{meta['channels']} ({meta['channel_layout']})" if meta.get("channel_layout") else str(meta["channels"])
                out.append(self._kv_row("Channels", ch_txt))
            else:
                out.append(self._kv_row("Channels", "Unknown"))
            if meta.get("duration", 0.0) > 0:
                out.append(self._kv_row("Track Length", f"{meta['duration']:.3f}s"))
            if meta.get("bitrate", 0) > 0:
                br = meta["bitrate"]
                out.append(self._kv_row("Bitrate", f"{br / 1000:.1f} kbps ({br:,} bps)"))
            if meta.get("rg_track_db") is not None:
                out.append(self._kv_row("RG Track Gain", f"{meta['rg_track_db']:+.2f} dB"))
            if meta.get("rg_album_db") is not None:
                out.append(self._kv_row("RG Album Gain", f"{meta['rg_album_db']:+.2f} dB"))
            out.append(self._kv_row("Vendor", str(meta.get("vendor", "N/A"))))
            out.append(self._kv_row("Embedded Artwork", "Yes" if meta.get("artwork_bytes") else "No"))

            out.append("\n  Metadata Tags")
            out.append(f"  {'─' * 52}")
            tags = meta.get("tags", [])
            if tags:
                for k, val in tags:
                    tag_label = str(k).upper()
                    if "\n" in val:
                        out.append(f"  {tag_label:<18} :")
                        for line in val.splitlines():
                            out.append(f"    • {line}")
                    else:
                        out.append(f"  {tag_label:<18} : {val}")
            else:
                out.append("  No standard metadata tags present.")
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
        win.title("PlayFLAC — Inspector")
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
        ext = os.path.splitext(path)[1].lstrip(".").upper() or "AUDIO"
        try:
            meta = self.get_cached_meta(path)
            self.current_meta = meta
            self.update_replaygain_linear(meta)
            self.duration = float(meta.get("duration", 0.0) or 0.0)
            khz = (meta.get("sample_rate", 0) or 0) / 1000.0
            bps = meta.get("bits_per_sample", 0) or 0
            ch = meta.get("channels", 0) or 0
            br = meta.get("bitrate", 0) or 0

            title_line = (meta.get("title") or fallback).splitlines()[0]
            artist_line = (meta.get("artist") or "Unknown Artist").splitlines()[0]
            album_line = (meta.get("album") or "").splitlines()[0] if meta.get("album") else ""
            self.meta_cache[path] = (title_line, artist_line, album_line or "Unknown Album")

            self.title_lbl.config(text=title_line)
            self.sub_lbl.config(text=f"{artist_line}  •  {album_line}" if album_line else artist_line)
            if bps > 0 and khz > 0:
                self.spec_lbl.config(text=f"{ext}  •  {bps}-bit / {khz:.1f} kHz")
            elif khz > 0:
                self.spec_lbl.config(text=f"{ext}  •  {khz:.1f} kHz")
            else:
                self.spec_lbl.config(text=ext)

            hifi_parts = []
            if ch == 2:
                hifi_parts.append("Stereo")
            elif ch > 0:
                hifi_parts.append(f"{ch} ch")
            if br > 0:
                hifi_parts.append(f"{br / 1000:.0f} kbps")
            self.hifi_lbl.config(text="  •  ".join(hifi_parts))

            self.time_lbl.config(text=f"00:00 / {format_seconds(self.duration)}")
            self.seek.set_range(0, max(1, int(self.duration)))
            self.seek.set(0)
            self.load_art_from_meta(meta)
            self.load_lyrics_from_meta(meta)
        except Exception:
            self.current_meta = None
            self.update_replaygain_linear(None)
            self.duration = 0.0
            self.title_lbl.config(text=fallback)
            self.sub_lbl.config(text="Metadata unavailable")
            self.hifi_lbl.config(text="")
            self.spec_lbl.config(text=ext)
            self.time_lbl.config(text="00:00 / 00:00")
            self.seek.set_range(0, 1)
            self.seek.set(0)
            self._raw_art_bytes = None
            self.art_img = None
            self.draw_empty_art()
            self.update_immersive_backdrop()
            self.clear_lyrics_ui()

        self.sync_mini_popup()
        self.refresh_listbox_rows()
        if select and self.library_view == "Queue" and self.idx in self.visible_indices:
            vis_pos = self.visible_indices.index(self.idx)
            self.listbox.selection_clear(0, tk.END)
            self.listbox.selection_set(vis_pos)
            self.listbox.activate(vis_pos)
            self.listbox.see(vis_pos)

        self.refresh_inspector(force=True)

    def add_files(self):
        ext_pattern = " ".join(f"*{e}" for e in sorted(SUPPORTED_EXTENSIONS))
        files = filedialog.askopenfilenames(
            title="Select Audio Files",
            filetypes=[
                ("Supported Audio", ext_pattern),
                ("FLAC Audio", "*.flac"),
                ("All Files", "*.*"),
            ],
        )
        for p in files:
            ap = os.path.abspath(p)
            if ap not in self.tracks:
                self.tracks.append(ap)
        self.refresh_listbox_rows()
        self.save_state()
        self.schedule_preread()

    def add_folder(self):
        folder = filedialog.askdirectory(title="Select Folder with Audio Files")
        if not folder:
            return
        added = 0
        for cur_root, _, names in os.walk(folder):
            for name in sorted(names):
                ext = os.path.splitext(name)[1].lower()
                if ext in SUPPORTED_EXTENSIONS:
                    fp = os.path.abspath(os.path.join(cur_root, name))
                    if fp not in self.tracks:
                        self.tracks.append(fp)
                        added += 1
        if added == 0:
            messagebox.showinfo("No Supported Audio", "No supported audio files found in that folder.")
        else:
            self.refresh_listbox_rows()
            self.save_state()
            self.schedule_preread()

    def clear_list(self):
        self.stop_track()
        self.clear_loop()
        with self._predecode_lock:
            self._predecoded_next = None
        self.tracks.clear()
        self.visible_indices.clear()
        self._group_map.clear()
        self.listbox.delete(0, tk.END)
        self.idx = -1
        self.current_meta = None
        self.update_replaygain_linear(None)
        self.duration = 0.0
        self.pos = 0.0
        self._raw_art_bytes = None
        self.art_img = None
        self.draw_empty_art()
        self.update_immersive_backdrop()
        self.clear_lyrics_ui()
        self.title_lbl.config(text="No track loaded")
        self.sub_lbl.config(text="Select audio files or a folder from the library")
        self.hifi_lbl.config(text="")
        self.spec_lbl.config(text="LOSSLESS / AUDIO  •  -- bit / -- kHz")
        self.time_lbl.config(text="00:00 / 00:00")
        self.seek.set_range(0, 1)
        self.seek.set(0)
        self.sync_play_button_visual(False)
        self.save_state()
        self.refresh_inspector(force=True)

    def on_pick(self, _e):
        sel = self.listbox.curselection()
        if not sel:
            return
        row_pos = sel[0]
        if self.library_view in ("Albums", "Artists"):
            idxs = self._group_map.get(row_pos)
            if idxs:
                self.play_at(idxs[0])
            return
        if 0 <= row_pos < len(self.visible_indices):
            self.play_at(self.visible_indices[row_pos])

    def play_at(self, i, start_sec=0.0, keep_loop=False):
        if not (0 <= i < len(self.tracks)):
            return
        if not keep_loop:
            self.clear_loop()
        self.idx = i
        p = self.tracks[i]
        self.show_track_meta(p)
        try:
            self.start_stream(p, start_sec=start_sec)
            self.sync_play_button_visual(True)
            self.save_state()
            self.schedule_preread()
            self.refresh_inspector(force=True)
        except Exception as e:
            self.stop_stream()
            self.sync_play_button_visual(False)
            messagebox.showerror("Playback Error", f"Could not play:\n{p}\n\n{e}")

    def toggle_play(self):
        with self.lock:
            has_stream = self.stream is not None
            is_paused = self.paused
            is_playing = self.playing

        if has_stream and not is_paused and is_playing:
            with self.lock:
                self.paused = True
            self.sync_play_button_visual(False)
            self.refresh_inspector(force=True)
            return

        if has_stream and is_paused:
            with self.lock:
                self.paused = False
                self.playing = True
            self.sync_play_button_visual(True)
            self.refresh_inspector(force=True)
            return

        if self.tracks:
            target = self.idx if 0 <= self.idx < len(self.tracks) else 0
            self.play_at(target)
        else:
            self.add_files()

    def stop_track(self):
        self.stop_stream()
        with self.lock:
            self.pos = 0.0
        self.seek.set(0)
        self.time_lbl.config(text=f"00:00 / {format_seconds(self.duration)}")
        self.highlight_lyric_at(0.0)
        self.sync_play_button_visual(False)
        self.refresh_inspector(force=True)

    def next_track(self, auto=False):
        if not self.tracks:
            return
        if auto and self.repeat == "one" and 0 <= self.idx < len(self.tracks):
            self.play_at(self.idx)
            return
        if self.shuffle:
            if len(self.tracks) == 1:
                nxt = 0
            else:
                pool = [k for k in range(len(self.tracks)) if k != self.idx]
                nxt = random.choice(pool)
        else:
            if self.idx + 1 < len(self.tracks):
                nxt = self.idx + 1
            elif self.repeat == "all":
                nxt = 0
            else:
                self.stop_track()
                return
        self.play_at(nxt)

    def prev_track(self):
        if not self.tracks:
            return
        if self.shuffle:
            if len(self.tracks) == 1:
                prv = 0
            else:
                pool = [k for k in range(len(self.tracks)) if k != self.idx]
                prv = random.choice(pool)
        else:
            prv = (self.idx - 1) % len(self.tracks) if self.idx >= 0 else 0
        self.play_at(prv)

    def cycle_playback_mode(self):
        nxt_mode = self.MODE_CYCLE[(self.MODE_CYCLE.index(self.playback_mode) + 1) % len(self.MODE_CYCLE)]
        self.apply_playback_mode(nxt_mode)
        with self._predecode_lock:
            self._predecoded_next = None
        self.sync_mode_button_visual()
        self.save_state()
        self.schedule_preread()
        self.refresh_inspector(force=True)

    def set_volume(self, val):
        self.volume = int(float(val))
        self.save_state()

    def on_seek_press(self, _e):
        self.scrubbing = True

    def on_seek_drag(self, val):
        if self.duration > 0:
            self.time_lbl.config(text=f"{format_seconds(float(val))} / {format_seconds(self.duration)}")

    def on_seek_release(self, _e):
        target = float(self.seek.get())
        self.scrubbing = False
        if self.idx < 0 or self.duration <= 0:
            return
        was_paused = self.paused
        self.play_at(self.idx, start_sec=target, keep_loop=True)
        if was_paused:
            with self.lock:
                self.paused = True
            self.sync_play_button_visual(False)

    def poll(self):
        with self.lock:
            pos = self.pos
            ended = self.ended
            playing = self.playing
            paused = self.paused
            gapless_idx = self._gapless_pending_idx
            if gapless_idx is not None:
                self._gapless_pending_idx = None

        if gapless_idx is not None and 0 <= gapless_idx < len(self.tracks):
            self.idx = gapless_idx
            self.show_track_meta(self.tracks[gapless_idx])
            self.save_state()
            self.schedule_preread()

        if self.sleep_deadline is not None:
            rem = self.sleep_deadline - time.time()
            if rem <= 0:
                self.sleep_mode = "Off"
                self.sleep_deadline = None
                with self.lock:
                    self._sleep_fade_mul = 1.0
                    self.paused = True
                self.sync_play_button_visual(False)
                self.update_sleep_badge()
            else:
                if rem < 10.0:
                    with self.lock:
                        self._sleep_fade_mul = max(0.0, rem / 10.0)
                else:
                    with self.lock:
                        self._sleep_fade_mul = 1.0
                self.update_sleep_badge()

        if (
            playing
            and not paused
            and not ended
            and self.loop_a is not None
            and self.loop_b is not None
            and pos >= self.loop_b
        ):
            self.play_at(self.idx, start_sec=self.loop_a, keep_loop=True)
            self.root.after(120, self.poll)
            return

        if not self.scrubbing and self.duration > 0:
            clamped = min(pos, self.duration)
            self.seek.set(clamped)
            self.time_lbl.config(text=f"{format_seconds(clamped)} / {format_seconds(self.duration)}")
            self.highlight_lyric_at(clamped)

        self.redraw_visualiser()

        if ended:
            if self.sleep_mode == "End of Track":
                self.sleep_mode = "Off"
                self.update_sleep_badge()
                self.stop_track()
            else:
                self.next_track(auto=True)
        else:
            self.refresh_inspector(force=False)

        self.root.after(120, self.poll)

    def save_state(self):
        data = {
            "tracks": [make_portable_path(p, self.app_dir) for p in self.tracks],
            "idx": self.idx,
            "volume": self.volume,
            "playback_mode": self.playback_mode,
            "shuffle": self.shuffle,
            "repeat": self.repeat,
            "drawer_open": self.drawer_open,
            "theme": self.theme_name,
            "output_device": self.output_device,
            "replaygain_mode": self.replaygain_mode,
            "eq_gains_db": list(self.eq_gains_db),
            "eq_preset_name": self.eq_preset_name,
            "custom_eq_profiles": dict(self.custom_eq_profiles),
            "vis_mode": self.vis_mode,
            "lyric_mode": self.lyric_mode,
            "search_history": list(self.search_history),
        }
        try:
            with open(self.state_path, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2)
        except Exception:
            pass

    def load_state(self):
        if not os.path.exists(self.state_path):
            self.apply_theme("Midnight")
            self.apply_playback_mode("shuffle")
            self.sync_mode_button_visual()
            return
        try:
            with open(self.state_path, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            self.apply_theme("Midnight")
            self.apply_playback_mode("shuffle")
            self.sync_mode_button_visual()
            return

        saved_theme = data.get("theme", "Midnight")
        self.apply_theme(saved_theme if saved_theme in THEMES else "Midnight")

        rg = data.get("replaygain_mode", "Off")
        self.replaygain_mode = rg if rg in self.REPLAYGAIN_MODES else "Off"

        self.vis_mode = data.get("vis_mode", "Spectrum") if data.get("vis_mode") in self.VIS_MODES else "Spectrum"
        if hasattr(self, "vis_btn"):
            self.vis_btn.config(text=f"Vis: {self.vis_mode}")

        self.lyric_mode = data.get("lyric_mode", "Standard") if data.get("lyric_mode") in self.LYRIC_MODES else "Standard"
        if hasattr(self, "lyr_mode_btn"):
            self.lyr_mode_btn.config(text=f"Mode: {self.lyric_mode}")

        raw_hist = data.get("search_history")
        if isinstance(raw_hist, list):
            self.search_history = [str(x).strip() for x in raw_hist if str(x).strip()][:6]
            self.rebuild_search_history_bar()

        saved_eq = data.get("eq_gains_db")
        if isinstance(saved_eq, list) and len(saved_eq) == len(EQ_FREQS):
            with self.lock:
                self.eq_gains_db = [float(x) for x in saved_eq]
        self.eq_preset_name = str(data.get("eq_preset_name", "Flat"))

        raw_custom = data.get("custom_eq_profiles")
        if isinstance(raw_custom, dict):
            cleaned_profiles = {}
            for k, v in raw_custom.items():
                if isinstance(v, list) and len(v) == len(EQ_FREQS):
                    cleaned_profiles[str(k)] = [float(x) for x in v]
            self.custom_eq_profiles = cleaned_profiles

        raw_tracks = data.get("tracks", [])
        self.tracks = []
        for p in raw_tracks:
            rp = resolve_portable_path(p, self.app_dir)
            if os.path.exists(rp) and rp not in self.tracks:
                self.tracks.append(rp)

        self.refresh_listbox_rows()

        self.volume = int(data.get("volume", 80))
        self.vol_slider.set(self.volume)

        saved_mode = data.get("playback_mode")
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

        out_dev = data.get("output_device", None)
        if out_dev is not None:
            try:
                devs = sd.query_devices()
                if 0 <= int(out_dev) < len(devs) and devs[int(out_dev)].get("max_output_channels", 0) > 0:
                    self.output_device = int(out_dev)
            except Exception:
                self.output_device = None

        want_open = bool(data.get("drawer_open", True))
        if not want_open and self.drawer_open:
            self.toggle_drawer()

        saved_idx = int(data.get("idx", -1))
        if 0 <= saved_idx < len(self.tracks):
            self.idx = saved_idx
            self.show_track_meta(self.tracks[saved_idx])

    def on_close(self):
        self._preread_stop.set()
        self.save_state()
        self.stop_stream()
        if self.mini_popup is not None and self.mini_popup.winfo_exists():
            try:
                self.mini_popup.destroy()
            except Exception:
                pass
        self.root.destroy()


def main():
    root = tk.Tk()
    PlayFLAC(root)
    root.mainloop()


if __name__ == "__main__":
    main()