from ai.model import load_model
from ai.database import load_db
from services.storage.sheet_storage import SheetStorage
from services.attendance_service import AttendanceService
from ui.ui_main import start_ui

print("🚀 START")

app = load_model()
db = load_db(app)

storage = SheetStorage()
attendance = AttendanceService(storage)

start_ui(app, db, attendance)