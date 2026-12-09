# Smart Attendance

Face-recognition attendance for IP cameras: it watches the entrances, recognises people,
and logs entry and exit times to Excel and Google Sheets.

**Demo video:** ADD YOUR DEMO VIDEO LINK HERE

**Screenshots:** ADD YOUR SCREENSHOTS HERE (for example `docs/screens/dashboard.png`)

## Features

- Four RTSP cameras in one window: ENTRY_IN, ENTRY_OUT, EXIT_IN, EXIT_OUT
- Face detection and recognition with InsightFace (`buffalo_l`) and cosine similarity matching
- Known-faces database built from `data/known_faces/<name>/`, several photos per person,
  averaged into one embedding
- Entry and exit state per person, with a cooldown so one pass is not counted twice
- Motion check, so empty frames skip the AI step
- Attendance log written to a local Excel file and synced to a Google Sheet
- Job title per person, read from `data/known_faces/<name>/info.json`
- Automatic camera reconnect when a stream drops
- Desktop UI in PyQt6 with a live preview and a camera editor

## Tech stack

Python 3.11, PyQt6, OpenCV, InsightFace with onnxruntime (GPU or CPU), NumPy,
openpyxl, gspread, threading with a frame queue.

Thresholds and timings live in `core/config.py`: similarity threshold, cooldown,
AI interval, motion threshold.

## How to run

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

1. Copy `cameras.example.json` to `cameras.json` and put your own camera URLs in it.
   The four keys are the camera names: ENTRY_IN, ENTRY_OUT, EXIT_IN, EXIT_OUT.
   `cameras.json` is git-ignored, so your own camera addresses and passwords stay on
   your machine and are never committed.
2. Add one folder per person in `data/known_faces/`, with a few clear photos each.
   You can add an `info.json` with the job title.
3. For Google Sheets, add the service account credentials the code expects.
4. Start the app:

```bash
python main.py
```

A GPU is recommended. On CPU, lower the AI frequency in `core/config.py`.

## Cameras and credentials

The app reads the camera list from `cameras.json` in the project root. That file is not
in the repo: `cameras.example.json` shows the format, and you point the app at your own
cameras. Keep the real file local, and do not commit it.

## Project structure

```
main.py          startup: model, face database, services, UI
ai/              model loading, embeddings, recognition
core/            camera capture, config, motion, tracker
services/        attendance logic, Excel and Google Sheets storage
data_manager/    face and Excel helpers
ui/              PyQt6 window and camera editor
data/known_faces one folder per person
```
