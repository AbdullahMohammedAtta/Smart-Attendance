import sys
import json
import os
import cv2

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

from core.config import CONFIG_FILE, DETECT_INTERVAL
from core.camera import Camera
from core.motion import has_motion
from ai.recognition import recognize
from data_manager.face_manager import FaceManager


# ================== LOAD / SAVE ==================
def load_cameras():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, "r") as f:
            return json.load(f)
    return {}

def save_cameras(data):
    with open(CONFIG_FILE, "w") as f:
        json.dump(data, f, indent=4)


# ============================================================
# MAIN UI
# ============================================================
class CameraUI(QWidget):

    def __init__(self, app_model, db, attendance):
        super().__init__()

        self.app = app_model
        self.db = db
        self.attendance = attendance
        self.face_manager = FaceManager()

        self.cams = {}
        self.frame_count = 0
        self.selected_person = None
        self.selected_images = []
        
        # مخزن لحفظ بيانات الوجوه لكل كاميرا لضمان استقرار الرسم
        self.last_detected_faces = {
            "ENTRY_IN": [], "ENTRY_OUT": [], "EXIT_IN": [], "EXIT_OUT": []
        }

        # ================= WINDOW SETTINGS =================
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(int(screen.width()*0.9), int(screen.height()*0.9))
        self.setWindowTitle("VisionGuard Pro | Advanced Attendance System")
        self.set_style()

        self.root = QHBoxLayout(self)
        self.root.setContentsMargins(10, 10, 10, 10)
        self.root.setSpacing(10)

        # ================= SIDEBAR =================
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(280)
        self.sidebar_layout = QVBoxLayout(self.sidebar)

        header = QLabel("DASHBOARD")
        header.setObjectName("header")
        self.sidebar_layout.addWidget(header)

        cam_group = QGroupBox("SOURCES")
        cam_group_layout = QVBoxLayout(cam_group)
        
        self.inputs = {}
        self.checkboxes = {}
        self.cam_widgets = {}
        
        saved = load_cameras()
        names = ["ENTRY_IN", "ENTRY_OUT", "EXIT_IN", "EXIT_OUT"]

        for name in names:
            row = QVBoxLayout()
            chk = QCheckBox(name.replace("_", " "))
            chk.setChecked(True)
            chk.stateChanged.connect(self.update_visibility)

            inp = QLineEdit()
            inp.setPlaceholderText(f"URL: {name}")
            inp.setText(saved.get(name, ""))
            inp.setFixedHeight(25)

            self.inputs[name] = inp
            self.checkboxes[name] = chk

            row.addWidget(chk)
            row.addWidget(inp)
            cam_group_layout.addLayout(row)

        self.sidebar_layout.addWidget(cam_group)

        self.run_btn = QPushButton("RUN SYSTEM")
        self.run_btn.setObjectName("runBtn")
        self.run_btn.setFixedHeight(45)
        self.run_btn.clicked.connect(self.start_system)
        self.sidebar_layout.addWidget(self.run_btn)

        self.sidebar_layout.addSpacing(15)

        self.people_list = QListWidget()
        self.people_list.setObjectName("peopleList")
        self.people_list.itemClicked.connect(self.select_person)
        self.sidebar_layout.addWidget(self.people_list)

        add_person_layout = QHBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Name...")
        self.add_btn = QPushButton("+")
        self.add_btn.setFixedWidth(30)
        self.add_btn.clicked.connect(self.add_person)
        add_person_layout.addWidget(self.name_input)
        add_person_layout.addWidget(self.add_btn)
        self.sidebar_layout.addLayout(add_person_layout)

        btn_row = QHBoxLayout()
        self.del_btn = QPushButton("Delete")
        self.del_btn.setObjectName("dangerBtn")
        self.view_btn = QPushButton("Images")
        self.view_btn.setObjectName("actionBtn")
        self.del_btn.clicked.connect(self.delete_person)
        self.view_btn.clicked.connect(self.open_person_gallery)
        
        btn_row.addWidget(self.del_btn)
        btn_row.addWidget(self.view_btn)
        self.sidebar_layout.addLayout(btn_row)

        self.sidebar_layout.addStretch()
        self.root.addWidget(self.sidebar)

        # ================= CAMERA GRID =================
        self.grid_widget = QWidget()
        self.grid = QGridLayout(self.grid_widget)
        self.grid.setSpacing(10)

        self.labels = {}
        for name in names:
            container = QFrame()
            container.setObjectName("camContainer")
            v_layout = QVBoxLayout(container)
            v_layout.setContentsMargins(4, 4, 4, 4)

            title = QLabel(name)
            title.setObjectName("camTitle")
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            lbl = QLabel()
            lbl.setMinimumSize(450, 320)
            lbl.setStyleSheet("background: #000; border-radius: 4px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)

            v_layout.addWidget(title)
            v_layout.addWidget(lbl)
            
            self.labels[name] = lbl
            self.cam_widgets[name] = container

        self.root.addWidget(self.grid_widget, 1)

        self.timer = QTimer()
        self.timer.timeout.connect(self.update_frames)
        self.update_visibility()
        self.refresh_people()

    def set_style(self):
        self.setStyleSheet("""
            QWidget { background-color: #0a0a12; color: #e1e1e1; font-family: 'Segoe UI'; }
            #sidebar { background-color: #141426; border-radius: 12px; }
            #header { font-size: 16px; font-weight: bold; color: #00d2ff; }
            #camTitle { font-size: 10px; color: #5c5c7d; font-weight: bold; }
            QGroupBox { border: 1px solid #2d2d44; border-radius: 6px; margin-top: 10px; font-weight: bold; }
            QLineEdit { background: #0a0a12; border: 1px solid #2d2d44; border-radius: 4px; padding: 5px; color: #fff; }
            QPushButton { background: #2d2d44; border-radius: 4px; padding: 6px; font-weight: bold; }
            #runBtn { background: #00d2ff; color: #000; }
            #dangerBtn { background: #ff4757; }
            #actionBtn { background: #5352ed; }
            #camContainer { background: #141426; border: 1px solid #2d2d44; border-radius: 10px; }
            #peopleList { background: #0a0a12; border: 1px solid #2d2d44; border-radius: 6px; }
        """)

    def update_visibility(self):
        for i in reversed(range(self.grid.count())): 
            self.grid.itemAt(i).widget().setParent(None)
        visible_cams = [name for name in self.cam_widgets if self.checkboxes[name].isChecked()]
        cols = 2 if len(visible_cams) > 1 else 1
        for i, name in enumerate(visible_cams):
            row, col = divmod(i, cols)
            self.grid.addWidget(self.cam_widgets[name], row, col)
            self.cam_widgets[name].show()
        for name, widget in self.cam_widgets.items():
            if not self.checkboxes[name].isChecked(): widget.hide()

    def select_person(self, item): self.selected_person = item.text()
    def refresh_people(self):
        self.people_list.clear()
        for p in self.face_manager.list_people(): self.people_list.addItem(p)

    def add_person(self):
        name = self.name_input.text().strip()
        if name: self.face_manager.add_person(name); self.name_input.clear(); self.refresh_people()

    def delete_person(self):
        if self.selected_person: self.face_manager.delete_person(self.selected_person); self.refresh_people()

    def open_person_gallery(self):
        if not self.selected_person: return
        person = self.selected_person
        path = f"data/known_faces/{person}"
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Gallery: {person}")
        dialog.resize(800, 500)
        layout = QVBoxLayout(dialog)
        scroll = QScrollArea()
        container = QWidget()
        grid = QGridLayout(container)
        if os.path.exists(path):
            for i, f in enumerate(os.listdir(path)):
                img_path = os.path.join(path, f)
                img = cv2.imread(img_path)
                if img is None: continue
                img = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (120, 120))
                btn = QPushButton()
                btn.setIcon(QIcon(QPixmap.fromImage(QImage(img.data, 120, 120, 360, QImage.Format.Format_RGB888))))
                btn.setIconSize(QSize(120, 120))
                grid.addWidget(btn, i // 4, i % 4)
        scroll.setWidget(container)
        layout.addWidget(scroll)
        dialog.exec()

    # ============================================================
    # SYSTEM ENGINE
    # ============================================================
    def start_system(self):
        urls = {k: v.text() for k, v in self.inputs.items() if self.checkboxes[k].isChecked()}
        save_cameras(urls)
        self.cams = {k: Camera(v) for k, v in urls.items()}
        self.timer.start(30)
        self.run_btn.setText("ACTIVE")
        self.run_btn.setEnabled(False)

    def update_frames(self):
        self.frame_count += 1
        for name, cam in self.cams.items():
            if not self.checkboxes[name].isChecked(): continue
            
            frame = cam.get()
            if frame is None: continue
            if not has_motion(name, frame): continue

            # --- الخطوة 1: تحديث بيانات التعرف فقط عند الفاصل الزمني المحدد ---
            if self.frame_count % DETECT_INTERVAL == 0:
                small = cv2.resize(frame, (960, 720))
                faces = self.app.get(small)
                
                # تفريغ النتائج السابقة لهذه الكاميرا
                self.last_detected_faces[name] = []
                
                sx, sy = frame.shape[1]/960, frame.shape[0]/720
                for face in faces:
                    x1, y1, x2, y2 = (face.bbox * [sx, sy, sx, sy]).astype(int)
                    person, score = recognize(face.embedding, self.db)
                    
                    if person != "Unknown":
                        self.attendance.process(person, name)
                    
                    # حفظ البيانات لعرضها في الإطارات القادمة
                    self.last_detected_faces[name].append({
                        "bbox": (x1, y1, x2, y2),
                        "name": person,
                        "score": score
                    })

            # --- الخطوة 2: رسم المربعات والبيانات (تحدث في كل إطار 30fps) ---
            for face_data in self.last_detected_faces[name]:
                x1, y1, x2, y2 = face_data["bbox"]
                name_str = face_data["name"]
                score_val = face_data["score"]
                
                # لون المربع (أزرق فاتح للتعرف، أحمر لغير المعروف)
                color = (255, 210, 0) if name_str != "Unknown" else (50, 50, 255)
                
                # رسم المربع الرئيسي
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                
                # خلفية النص العلوية (لجعل النص واضحاً)
                label = f"{name_str} ({score_val:.1f}%)"
                (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
                cv2.rectangle(frame, (x1, y1 - 25), (x1 + w, y1), color, -1)
                
                # كتابة الاسم والنسبة
                cv2.putText(frame, label, (x1, y1 - 7), 
                            cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)

            # --- الخطوة 3: العرض في الواجهة ---
            target_w = self.labels[name].width()
            target_h = self.labels[name].height()
            if target_w > 0 and target_h > 0:
                display_frame = cv2.resize(frame, (target_w, target_h))
                rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb.shape
                img = QImage(rgb.data, w, h, ch*w, QImage.Format.Format_RGB888)
                self.labels[name].setPixmap(QPixmap.fromImage(img))

def start_ui(app, db, attendance):
    qt = QApplication(sys.argv)
    win = CameraUI(app, db, attendance)
    win.show()
    sys.exit(qt.exec())