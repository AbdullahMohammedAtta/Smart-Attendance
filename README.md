# 🧠 Real-Time Face Recognition System (RTSP + InsightFace)

A real-time face recognition system using **OpenCV**, **InsightFace**, and **multi-threading**, designed to work with **RTSP IP cameras** and a local face database.

---

# 🚀 Features

- 🎥 Live RTSP IP camera streaming
- 🧠 Face detection + recognition (InsightFace buffalo_l)
- ⚡ Multi-threaded pipeline (camera / AI / display)
- 🔁 Auto camera reconnect on failure
- 📦 Face embeddings database from local images
- 📊 Cosine similarity matching
- 🖥️ Real-time bounding boxes + confidence score
- 🎛️ Zoom in/out controls (+ / - keys)
- 🔧 Low-latency optimized frame handling

---

# 🏗️ Project Structure
project/
│
├── main.py
├── known_faces/
│ ├── person1/
│ │ ├── img1.jpg
│ │ ├── img2.jpg
│ │
│ ├── person2/
│ ├── img1.jpg
│
└── README.md

---

# 📦 Installation

## 1. Create virtual environment (recommended)

```bash
python -m venv venv
venv\Scripts\activate   # Windows
```

2. Install dependencies
Basic version:
pip install opencv-python numpy insightface onnxruntime pandas openpyxl
GPU version (recommended if you have NVIDIA GPU):
pip install onnxruntime-gpu
⚙️ Configuration
📷 RTSP Camera Setup

Edit this line in main.py:

rtsp_url = "rtsp://username:password@192.168.1.9:554/stream1"
📁 Known Faces Dataset

Structure your dataset like this:

known_faces/
   ├── Ahmed/
   │     ├── 1.jpg
   │     ├── 2.jpg
   │
   ├── Mohamed/
   │     ├── 1.jpg
   │
   ├── Sara/
         ├── 1.jpg

👉 Folder name = Person name in recognition

▶️ How It Works
1. Model Loading
Uses InsightFace buffalo_l
Generates 512-d face embeddings
2. Database Creation
Reads images from known_faces
Extracts embeddings
Averages them per person
3. Real-Time Pipeline
Camera Thread → Frame Queue → AI Thread → Display Thread
4. Face Recognition Logic

Uses cosine similarity:

similarity = dot(a, b) / (||a|| * ||b||)
Threshold:
if score > 0.4:
    face is recognized
🧵 System Architecture
RTSP Camera
    ↓
Camera Thread
    ↓
Frame Queue (buffer size = 3)
    ↓
AI Thread (runs every 1 second)
    ↓
Recognition + Drawing
    ↓
Display Window
🎮 Controls
Key	Action
ESC	Exit program
+	Zoom in
-	Zoom out
⚡ Performance Optimization
Uses threading for smooth FPS
Frame queue prevents lag
AI runs every 1 second (balanced accuracy + speed)
OpenCV buffer minimized
FFmpeg tuned for low latency:
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
    "rtsp_transport;tcp|"
    "fflags;nobuffer|"
    "flags;low_delay|"
    "max_delay;500000"
)
🧠 Matching Algorithm
Face embeddings extracted using InsightFace
Compared using cosine similarity
Best match selected per face
📊 Possible Improvements
🔥 Attendance System
Save recognized person + time
Export to Excel / SQLite
📸 Snapshot Logging
Save image when face is detected
🌐 API Integration
Flask/FastAPI for remote access
📱 Mobile Dashboard
Live attendance view
🔔 Notifications
Telegram / WhatsApp alerts
⚠️ Notes
First run downloads InsightFace model (~300MB)
Good lighting improves accuracy
Stable RTSP stream improves performance
GPU recommended for real-time speed
👨‍💻 Author

Built for:

Smart attendance systems
Real-time AI surveillance
Face recognition research projects
