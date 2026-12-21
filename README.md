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

