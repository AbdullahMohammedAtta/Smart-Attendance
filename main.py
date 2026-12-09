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
