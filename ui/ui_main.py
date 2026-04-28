import sys
import json
import os
import cv2
import logging
import shutil
import uuid
import numpy as np

from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

# استيراد الوحدات الخاصة بك
from core.config import CONFIG_FILE, DETECT_INTERVAL
from core.camera import Camera
from core.motion import has_motion
from ai.recognition import recognize
from data_manager.face_manager import FaceManager

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ================== LOAD / SAVE ==================
def load_cameras() -> dict:
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r") as f:
                return json.load(f)
        except json.JSONDecodeError:
            logging.error("Failed to parse config file. Returning empty configuration.")
    return {}

def save_cameras(data: dict):
    try:
        os.makedirs(os.path.dirname(CONFIG_FILE), exist_ok=True)
        with open(CONFIG_FILE, "w") as f:
            json.dump(data, f, indent=4)
    except Exception as e:
        logging.error(f"Failed to save cameras: {e}")


# ============================================================
# CAMERA WORKER (مسار معالجة مستقل لكل كاميرا للقضاء على اللاج)
# ============================================================
import cv2
import logging
import numpy as np
from PyQt6.QtWidgets import *
from PyQt6.QtGui import *
from PyQt6.QtCore import *

class CameraWorker(QThread):
    frame_processed = pyqtSignal(str, QImage)
    error_occurred = pyqtSignal(str, str)

    def __init__(self, name, url, app_model, db, attendance, ai_lock, target_size):
        super().__init__()
        self.name = name
        self.url = url
        self.app_model = app_model
        self.db = db
        self.attendance = attendance
        self.ai_lock = ai_lock  
        self.target_size = target_size
        
        self.running = True
        self.is_visible = True  # مفتاح إيقاف المعالجة الرسومية لو الكاميرا مخفية
        self.frame_count = 0
        
        # ذاكرة حفظ الوجوه (بديل المتتبع الثقيل)
        self.last_detected_faces = []

    def run(self):
        try:
            cam = Camera(self.url)
        except Exception as e:
            self.error_occurred.emit(self.name, f"Initialization Error: {e}")
            return

        while self.running:
            frame = cam.get()
            if frame is None:
                self.msleep(10)
                continue

            if has_motion(self.name, frame):
                self.frame_count += 1

                # تشغيل الـ AI كل فترة زمنية (DETECT_INTERVAL)
                if self.frame_count % DETECT_INTERVAL == 0:
                    if self.ai_lock.tryLock():
                        try:
                            self._process_faces_with_ai(frame)
                        except Exception as e:
                            logging.error(f"AI Error on {self.name}: {e}")
                        finally:
                            self.ai_lock.unlock()

            # رسم المربعات المحفوظة وعرض الصورة (فقط لو الكاميرا ظاهرة)
            if self.is_visible:
                self._draw_overlays(frame)
                self._emit_frame(frame)
                
            self.msleep(30)

        if hasattr(cam, 'release'):
            cam.release()

    def stop(self):
        self.running = False
        self.wait()

    def _process_faces_with_ai(self, frame):
        """الذكاء الاصطناعي يكتشف الوجوه ويحفظها في الذاكرة ببساطة"""
        small = cv2.resize(frame, (960, 720))
        faces = self.app_model.get(small)
        
        sx, sy = frame.shape[1] / 960, frame.shape[0] / 720
        
        # تفريغ الذاكرة القديمة
        current_faces = []
        
        for face in faces:
            x1, y1, x2, y2 = (face.bbox * [sx, sy, sx, sy]).astype(int)
            person, score = recognize(face.embedding, self.db)
            
            if person != "Unknown":
                self.attendance.process(person, self.name)
            
            # حفظ بيانات الوجه لترسمها دالة الرسم لاحقاً
            current_faces.append({
                "bbox": (x1, y1, x2, y2),
                "name": person,
                "score": score
            })
            
        # تحديث القائمة الرئيسية
        self.last_detected_faces = current_faces

    def _draw_overlays(self, frame):
        """رسم الوجوه بناءً على آخر إحداثيات معروفة (0% استهلاك معالج)"""
        for info in self.last_detected_faces:
            x1, y1, x2, y2 = info["bbox"]
            name_str = info["name"]
            score_val = info["score"]
            
            color = (255, 210, 0) if name_str != "Unknown" else (50, 50, 255)
            
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
            
            label = f"{name_str} ({score_val:.1f}%)"
            (w, h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 0.6, 1)
            cv2.rectangle(frame, (x1, y1 - 25), (x1 + w, y1), color, -1)
            
            cv2.putText(frame, label, (x1, y1 - 7), 
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)

    def _emit_frame(self, frame):
        ts = self.target_size
        if ts[0] <= 0 or ts[1] <= 0:
            ts = (480, 360)
            
        display_frame = cv2.resize(frame, ts)
        rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
        h, w, ch = rgb.shape
        
        img = QImage(rgb.data, w, h, ch * w, QImage.Format.Format_RGB888).copy()
        self.frame_processed.emit(self.name, img)
# ============================================================
# GALLERY MANAGER DIALOG
# ============================================================
class GalleryDialog(QDialog):
    def __init__(self, person_name, parent=None):
        super().__init__(parent)
        self.person_name = person_name
        self.path = os.path.join("data", "known_faces", self.person_name)
        os.makedirs(self.path, exist_ok=True)
        
        self.setWindowTitle(f"Gallery Manager: {self.person_name}")
        self.resize(850, 600)
        if parent:
            self.setStyleSheet(parent.styleSheet())
            
        self.layout = QVBoxLayout(self)
        
        top_layout = QHBoxLayout()
        self.add_btn = QPushButton("+ Add New Images")
        self.add_btn.setObjectName("actionBtn")
        self.add_btn.setFixedWidth(200)
        self.add_btn.clicked.connect(self.add_images)
        top_layout.addWidget(self.add_btn)
        top_layout.addStretch()
        self.layout.addLayout(top_layout)
        
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.container = QWidget()
        self.grid = QGridLayout(self.container)
        self.grid.setSpacing(15)
        self.scroll.setWidget(self.container)
        
        self.layout.addWidget(self.scroll)
        self.load_images()

    def load_images(self):
        for i in reversed(range(self.grid.count())): 
            widget = self.grid.itemAt(i).widget()
            if widget: widget.setParent(None)
                
        row, col = 0, 0
        for f in os.listdir(self.path):
            img_path = os.path.join(self.path, f)
            if not os.path.isfile(img_path): continue
            
            card = QFrame()
            card.setStyleSheet("background: #141426; border: 1px solid #2d2d44; border-radius: 8px;")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(8, 8, 8, 8)
            card_layout.setSpacing(8)
            
            img = cv2.imread(img_path)
            if img is None: continue
            img = cv2.resize(cv2.cvtColor(img, cv2.COLOR_BGR2RGB), (150, 150))
            qimg = QImage(img.data, 150, 150, 3 * 150, QImage.Format.Format_RGB888)
            
            lbl = QLabel()
            lbl.setPixmap(QPixmap.fromImage(qimg))
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setStyleSheet("border: none;")
            
            del_btn = QPushButton("Delete")
            del_btn.setObjectName("dangerBtn")
            del_btn.clicked.connect(lambda checked, p=img_path: self.delete_image(p))
            
            card_layout.addWidget(lbl)
            card_layout.addWidget(del_btn)
            
            self.grid.addWidget(card, row, col)
            col += 1
            if col > 4: 
                col = 0
                row += 1

    def add_images(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select Images", "", "Images (*.png *.jpg *.jpeg)")
        if files:
            for file in files:
                filename = os.path.basename(file)
                dst = os.path.join(self.path, filename)
                if os.path.exists(dst):
                    base, ext = os.path.splitext(filename)
                    unique_id = uuid.uuid4().hex[:6]
                    dst = os.path.join(self.path, f"{base}_{unique_id}{ext}")
                shutil.copy(file, dst)
            self.load_images() 

    def delete_image(self, img_path):
        reply = QMessageBox.question(self, 'Confirm Deletion', 'Are you sure you want to delete this image?', 
                                     QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
        if reply == QMessageBox.StandardButton.Yes:
            try:
                os.remove(img_path)
                self.load_images()
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Failed to delete image: {e}")


# ============================================================
# MAIN UI
# ============================================================
class CameraUI(QWidget):
    def __init__(self, app_model, db, attendance):
        super().__init__()
        self.app_model = app_model
        self.db = db
        self.attendance = attendance
        self.face_manager = FaceManager()
        
        self.workers = {} # قاموس لحفظ مسارات الكاميرات
        self.ai_lock = QMutex() # قفل أمان الذكاء الاصطناعي
        self.selected_person = None

        self._init_window()
        self._init_ui()

    def _init_window(self):
        screen = QApplication.primaryScreen().availableGeometry()
        self.resize(int(screen.width() * 0.9), int(screen.height() * 0.9))
        self.setWindowTitle("VisionGuard Pro | Advanced Attendance System")
        self.set_style()

    def set_style(self):
        self.setStyleSheet("""
            QWidget { background-color: #0a0a12; color: #e1e1e1; font-family: 'Segoe UI', Arial, sans-serif; }
            #sidebar { background-color: #141426; border-radius: 12px; }
            #header { font-size: 18px; font-weight: bold; color: #00d2ff; padding: 5px; }
            #camTitle { font-size: 12px; color: #a5a5b5; font-weight: bold; background: #1c1c33; padding: 4px; border-radius: 4px; }
            QGroupBox { border: 1px solid #2d2d44; border-radius: 6px; margin-top: 15px; font-weight: bold; color: #a5a5b5; }
            QGroupBox::title { subcontrol-origin: margin; left: 10px; padding: 0 5px 0 5px; }
            QLineEdit { background: #0a0a12; border: 1px solid #2d2d44; border-radius: 4px; padding: 6px; color: #fff; }
            QLineEdit:focus { border: 1px solid #00d2ff; }
            QPushButton { background: #2d2d44; border-radius: 4px; padding: 8px; font-weight: bold; color: #fff; }
            QPushButton:hover { background: #3f3f5a; }
            #runBtn { background: #00d2ff; color: #000; font-size: 14px; }
            #runBtn:hover { background: #33dbff; }
            #runBtn:disabled { background: #555; color: #888; }
            #dangerBtn { background: #ff4757; }
            #dangerBtn:hover { background: #ff6b81; }
            #actionBtn { background: #5352ed; }
            #actionBtn:hover { background: #70a1ff; }
            #camContainer { background: #141426; border: 1px solid #2d2d44; border-radius: 10px; }
            #peopleList { background: #0a0a12; border: 1px solid #2d2d44; border-radius: 6px; padding: 5px; }
            #peopleList::item:selected { background: #00d2ff; color: #000; border-radius: 3px; }
            QScrollBar:vertical { background: #0a0a12; width: 10px; }
            QScrollBar::handle:vertical { background: #2d2d44; border-radius: 5px; }
        """)

    def _init_ui(self):
        self.root = QHBoxLayout(self)
        self.root.setContentsMargins(15, 15, 15, 15)
        self.root.setSpacing(15)

        self._setup_sidebar()
        self._setup_camera_grid()
        
        self.root.addWidget(self.sidebar)
        self.root.addWidget(self.grid_widget, 1)

        self.update_visibility()
        self.refresh_people()

    def _setup_sidebar(self):
        self.sidebar = QFrame()
        self.sidebar.setObjectName("sidebar")
        self.sidebar.setFixedWidth(300)
        self.sidebar_layout = QVBoxLayout(self.sidebar)
        self.sidebar_layout.setContentsMargins(15, 15, 15, 15)
        self.sidebar_layout.setSpacing(12)

        header = QLabel("DASHBOARD")
        header.setObjectName("header")
        header.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.sidebar_layout.addWidget(header)

        cam_group = QGroupBox("VIDEO SOURCES")
        cam_group_layout = QVBoxLayout(cam_group)
        
        self.inputs = {}
        self.checkboxes = {}
        saved_cams = load_cameras()
        names = ["ENTRY_IN", "ENTRY_OUT", "EXIT_IN", "EXIT_OUT"]

        for name in names:
            row = QHBoxLayout()
            chk = QCheckBox(name.replace("_", " "))
            chk.setChecked(True)
            chk.stateChanged.connect(self.update_visibility)

            inp = QLineEdit()
            inp.setPlaceholderText(f"URL/Path for {name}")
            inp.setText(saved_cams.get(name, ""))
            
            self.inputs[name] = inp
            self.checkboxes[name] = chk

            row.addWidget(chk)
            row.addWidget(inp, 1)
            cam_group_layout.addLayout(row)

        self.sidebar_layout.addWidget(cam_group)

        self.run_btn = QPushButton("RUN SYSTEM")
        self.run_btn.setObjectName("runBtn")
        self.run_btn.setFixedHeight(45)
        self.run_btn.clicked.connect(self.toggle_system)
        self.sidebar_layout.addWidget(self.run_btn)

        self.sidebar_layout.addSpacing(10)

        people_group = QGroupBox("PERSONNEL")
        people_layout = QVBoxLayout(people_group)
        
        self.people_list = QListWidget()
        self.people_list.setObjectName("peopleList")
        self.people_list.itemClicked.connect(self.select_person)
        people_layout.addWidget(self.people_list)

        add_person_layout = QHBoxLayout()
        self.name_input = QLineEdit()
        self.name_input.setPlaceholderText("Enter new name...")
        self.add_btn = QPushButton("+ Add")
        self.add_btn.clicked.connect(self.add_person)
        add_person_layout.addWidget(self.name_input)
        add_person_layout.addWidget(self.add_btn)
        people_layout.addLayout(add_person_layout)

        btn_row = QHBoxLayout()
        self.del_btn = QPushButton("Delete")
        self.del_btn.setObjectName("dangerBtn")
        self.del_btn.clicked.connect(self.delete_person)
        
        self.view_btn = QPushButton("Gallery Manager")
        self.view_btn.setObjectName("actionBtn")
        self.view_btn.clicked.connect(self.open_person_gallery)
        
        btn_row.addWidget(self.del_btn)
        btn_row.addWidget(self.view_btn)
        people_layout.addLayout(btn_row)

        self.sidebar_layout.addWidget(people_group)

    def _setup_camera_grid(self):
        self.grid_widget = QWidget()
        self.grid = QGridLayout(self.grid_widget)
        self.grid.setSpacing(15)
        self.grid.setContentsMargins(0, 0, 0, 0)

        self.labels = {}
        self.cam_widgets = {}
        names = ["ENTRY_IN", "ENTRY_OUT", "EXIT_IN", "EXIT_OUT"]

        for name in names:
            container = QFrame()
            container.setObjectName("camContainer")
            v_layout = QVBoxLayout(container)
            v_layout.setContentsMargins(8, 8, 8, 8)
            v_layout.setSpacing(5)

            title = QLabel(name.replace("_", " "))
            title.setObjectName("camTitle")
            title.setAlignment(Qt.AlignmentFlag.AlignCenter)
            
            lbl = QLabel()
            lbl.setMinimumSize(480, 360)
            lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
            lbl.setStyleSheet("background: #000; border-radius: 6px;")
            lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
            lbl.setText("NO SIGNAL")

            v_layout.addWidget(title)
            v_layout.addWidget(lbl, 1)
            
            self.labels[name] = lbl
            self.cam_widgets[name] = container

    def update_visibility(self):
        for i in reversed(range(self.grid.count())): 
            item = self.grid.itemAt(i)
            if item.widget(): item.widget().setParent(None)
                
        visible_cams = [name for name in self.cam_widgets if self.checkboxes[name].isChecked()]
        if not visible_cams: return

        cols = 2 if len(visible_cams) > 1 else 1
        for i, name in enumerate(visible_cams):
            row, col = divmod(i, cols)
            self.grid.addWidget(self.cam_widgets[name], row, col)
            self.cam_widgets[name].show()
            
        for name, widget in self.cam_widgets.items():
            if not self.checkboxes[name].isChecked(): widget.hide()

    def select_person(self, item): 
        self.selected_person = item.text()

    def refresh_people(self):
        self.people_list.clear()
        try:
            self.people_list.addItems(self.face_manager.list_people())
        except Exception as e:
            logging.error(f"Error loading people list: {e}")

    def add_person(self):
        name = self.name_input.text().strip()
        if name: 
            self.face_manager.add_person(name)
            self.name_input.clear()
            self.refresh_people()

    def delete_person(self):
        if self.selected_person: 
            reply = QMessageBox.question(self, 'Confirm Deletion', 
                                         f"Are you sure you want to delete {self.selected_person}?",
                                         QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No)
            if reply == QMessageBox.StandardButton.Yes:
                self.face_manager.delete_person(self.selected_person)
                self.selected_person = None
                self.refresh_people()

    def open_person_gallery(self):
        if not self.selected_person: 
            QMessageBox.warning(self, "Warning", "Please select a person from the list first.")
            return
            
        dialog = GalleryDialog(self.selected_person, self)
        dialog.exec()
        
    def toggle_system(self):
        if self.workers:
            self._stop_system()
        else:
            self._start_system()

    def _start_system(self):
        urls = {k: v.text() for k, v in self.inputs.items() if v.text().strip() != ""}
        
        if not urls:
            QMessageBox.warning(self, "Warning", "Please enter at least one valid video source URL.")
            return

        save_cameras({k: v.text() for k, v in self.inputs.items()})

        # تشغيل مسار (Thread) مستقل لكل كاميرا
        for name, url in urls.items():
            target_size = (self.labels[name].width(), self.labels[name].height())
            worker = CameraWorker(name, url, self.app_model, self.db, self.attendance, self.ai_lock, target_size)
            worker.frame_processed.connect(self.update_frame_ui)
            worker.error_occurred.connect(self.handle_engine_error)
            worker.start()
            self.workers[name] = worker

        self.run_btn.setText("STOP SYSTEM")
        self.run_btn.setStyleSheet("background: #ff4757; color: #fff;")
        for inp in self.inputs.values(): inp.setEnabled(False)

    def _stop_system(self):
        # إيقاف جميع مسارات الكاميرات
        for name, worker in self.workers.items():
            worker.stop()
        self.workers.clear()
            
        self.run_btn.setText("RUN SYSTEM")
        self.run_btn.setStyleSheet("") 
        
        for inp in self.inputs.values(): inp.setEnabled(True)
        for lbl in self.labels.values():
            lbl.clear()
            lbl.setText("NO SIGNAL")

    @pyqtSlot(str, QImage)
    def update_frame_ui(self, name, img):
        if name in self.labels and self.checkboxes[name].isChecked():
            self.labels[name].setPixmap(QPixmap.fromImage(img))

    @pyqtSlot(str, str)
    def handle_engine_error(self, name, err_msg):
        logging.error(f"Error in {name}: {err_msg}")
        # هنا من الأفضل عرض تحذير بدلاً من إيقاف النظام بالكامل لو كاميرا واحدة فصلت

    def closeEvent(self, event):
        self._stop_system()
        event.accept()

def start_ui(app, db, attendance):
    qt = QApplication(sys.argv)
    qt.setStyle("Fusion") 
    win = CameraUI(app, db, attendance)
    win.show()
    sys.exit(qt.exec())