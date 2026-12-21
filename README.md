\# PlayFlac



A portable lossless FLAC desktop audio player built with Python, `soundfile`, `sounddevice`, `mutagen`, and `Pillow`.



\## Features

\- Lossless `float32` PCM playback via `libsndfile` and `PortAudio`

\- Synchronized and plain embedded lyrics with click-to-seek and auto-scroll that pauses during manual scrolling

\- Queue management for individual `.flac` files and folders, with state persistence in `playflac\_state.json`

\- Inspector report showing system details, stream status, audio output devices, FLAC file specs, and metadata tags

\- Collapsible queue drawer, cover art display, and playback modes (`shuffle`, `repeat\_one`, `repeat\_all`)



\## Setup

```bash

pip install mutagen pillow sounddevice soundfile

python playflac.py

# PlayFLAC v2.0.0

A minimalist, lossless desktop audio player built with Python and Tkinter by **GameR Studios Official**.

## Features
- **Lossless Audio Playback:** Built for FLAC and standard audio formats with smooth playback controls (play, pause, stop, previous, next, rewind/forward 10s, shuffle, repeat).
- **23 Aesthetic Themes:** Switch themes on the fly from the **Switch Theme** menu.
- **Custom Relief Icons:** Includes carved white-marble style button icons (`ic_dewaani_*.png`).
- **System Inspector:** Built-in environment and version reporting (`v2.0.0`).
- **State Persistence:** Automatically saves preferences, theme choice, and app version in `playflac_state.json`.

## Project Structure
- `playflac.py` — Main application source code
- `version_info.txt` — Windows executable version metadata (`2.0.0.0`)
- `PlayFlac.iss` — Inno Setup installer script
- `playflac.ico` — Application icon
- `ic_dewaani_*.png` — UI button icon assets

## Running from Source
```powershell
python playflac.py
