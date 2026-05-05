<<<<<<< HEAD
import logging
from ai.model import load_model
from ai.database import load_db
from services.storage.sheet_storage import SheetStorage
from services.attendance_service import AttendanceService
from ui.ui_main import start_ui

# إعداد الـ Logging عشان لو في رسائل خطأ تظهر بوضوح
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

print("🚀 =======================================")
print("🚀 STARTING SMART ATTENDANCE SYSTEM...")
print("🚀 =======================================\n")

# 1. تحميل موديل الذكاء الاصطناعي
print("⏳ [1/4] Loading AI Model onto GPU...")
app = load_model()
print("✅ [1/4] AI Model Loaded successfully!\n")

# 2. تحميل قاعدة بيانات الوجوه
print("⏳ [2/4] Loading Database and Extracting Faces...")
db = load_db(app)
print(f"✅ [2/4] Database Loaded! Found {len(db)} persons.\n")

# 3. تجهيز خدمات التسجيل
print("⏳ [3/4] Initializing Cloud Storage and Attendance Service...")
cloud_storage = SheetStorage() # جوجل شيت
attendance = AttendanceService(cloud_storage) # بنمرر جوجل شيت بس، وهو بيشغل الإكسيل المحلي من جواه
print("✅ [3/4] Services Initialized!\n")

# 4. تشغيل الكاميرات والواجهة
print("⏳ [4/4] Starting User Interface and connecting to Cameras...")
start_ui(app, db, attendance)

print("\n🛑 PROGRAM EXITED.")
=======
import cv2
import numpy as np
import threading
from insightface.app import FaceAnalysis
import os
from queue import Queue
import time

# ================== FIX FFmpeg CRASH ==================
cv2.setNumThreads(1)

os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
    "rtsp_transport;tcp|"
    "fflags;nobuffer|"
    "flags;low_delay|"
    "max_delay;500000"
)

# ================== MODEL ==================
app = FaceAnalysis(
    name="buffalo_l",
    providers=['CUDAExecutionProvider', 'CPUExecutionProvider']
)
app.prepare(ctx_id=0, det_size=(640, 640))

# ================== CAMERA ==================
rtsp_url = "rtsp://AbdullahMohamed:19821982@192.168.1.9:554/stream1"

def create_capture():
    cap = cv2.VideoCapture(rtsp_url, cv2.CAP_FFMPEG)
    #cap = cv2.VideoCapture(0)
    cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
    cap.set(cv2.CAP_PROP_FPS, 15)
    return cap

cap = create_capture()

# ================== QUEUE ==================
frame_queue = Queue(maxsize=3)
processed_frame = None
lock = threading.Lock()

# ================== CAMERA THREAD ==================
def camera_loop():
    global cap

    while True:
        try:
            if cap is None or not cap.isOpened():
                print("[INFO] Reconnecting camera...")
                time.sleep(1)
                cap = create_capture()
                continue

            ret, frame = cap.read()

            if not ret or frame is None:
                print("[WARNING] Frame lost → reconnecting gently...")
                time.sleep(0.5)
                try:
                    cap.release()
                except:
                    pass
                cap = create_capture()
                continue

            if frame_queue.full():
                try:
                    frame_queue.get_nowait()
                except:
                    pass

            frame_queue.put(frame)

        except Exception as e:
            print("[ERROR] Camera crashed:", e)
            time.sleep(1)
            try:
                cap.release()
            except:
                pass
            cap = create_capture()

threading.Thread(target=camera_loop, daemon=True).start()

# ================== DB ==================
def get_embedding(img):
    faces = app.get(img)
    if len(faces) == 0:
        return None
    return faces[0].embedding

db = {}

for person in os.listdir("known_faces"):
    folder = f"known_faces/{person}"
    embeddings = []

    for img_name in os.listdir(folder):
        img = cv2.imread(f"{folder}/{img_name}")
        emb = get_embedding(img)
        if emb is not None:
            embeddings.append(emb)

    if embeddings:
        db[person] = np.mean(embeddings, axis=0)

print("[INFO] DB loaded:", list(db.keys()))

def cosine(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

# ================== AI THREAD ==================
def ai_loop():
    global processed_frame

    last_faces = []
    last_labels = []
    last_time = 0

    while True:
        try:
            if frame_queue.empty():
                time.sleep(0.002)
                continue

            frame = frame_queue.get()

            # 🔥 AI كل ثانية
            if time.time() - last_time > 1:
                last_time = time.time()

                faces = app.get(frame)

                last_faces = []
                last_labels = []

                for face in faces:
                    x1, y1, x2, y2 = face.bbox.astype(int)

                    name = "Unknown"
                    best = 0.4

                    for person, emb in db.items():
                        score = cosine(face.embedding, emb)
                        if score > best:
                            best = score
                            name = person

                    last_faces.append((x1, y1, x2, y2))
                    last_labels.append((name, best))

            # رسم
            for (bbox, label) in zip(last_faces, last_labels):
                x1, y1, x2, y2 = bbox
                name, score = label

                cv2.rectangle(frame, (x1, y1), (x2, y2), (0, 255, 0), 2)
                cv2.putText(
                    frame,
                    f"{name} {score * 100:.0f}%",
                    (x1, y1 - 10),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.8,
                    (0, 255, 0),
                    2
                )

            with lock:
                processed_frame = frame

        except Exception as e:
            print("[ERROR] AI crashed:", e)
            time.sleep(0.01)

threading.Thread(target=ai_loop, daemon=True).start()

# ================== DISPLAY ==================
window_scale = 1.0

while True:
    try:
        with lock:
            if processed_frame is None:
                continue
            frame = processed_frame.copy()

        h, w = frame.shape[:2]
        frame = cv2.resize(frame, (int(w * window_scale), int(h * window_scale)))

        cv2.imshow("Face Recognition", frame)

        key = cv2.waitKey(1)

        if key == 27:
            break
        elif key == ord('+'):
            window_scale += 0.1
        elif key == ord('-'):
            window_scale = max(0.3, window_scale - 0.1)

    except Exception as e:
        print("[ERROR] Display crashed:", e)

cap.release()
cv2.destroyAllWindows()
>>>>>>> faf8377c9fa93239d8313bd572043e8a9ef104ee
