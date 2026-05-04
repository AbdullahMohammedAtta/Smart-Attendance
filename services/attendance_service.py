import os
import json
from collections import defaultdict
from datetime import datetime

# استدعاء ملف التخزين المحلي اللي عملناه
from services.storage.local_storage import LocalAttendanceManager 

class AttendanceService:
    def __init__(self, storage):
        self.storage = storage # دا التخزين الأصلي بتاعك (جوجل شيت) ملمسناهوش
        
        # ضفنا التخزين المحلي هنا عشان ميأثرش على طريقة تشغيل الكلاس
        self.local_storage = LocalAttendanceManager() 
        self.base_faces_path = os.path.join("data", "known_faces")
        
        self.entry_state = defaultdict(lambda: False)
        self.exit_state = defaultdict(lambda: False)

    def get_job_title(self, name):
        """دالة صغيرة لاستخراج المسمى الوظيفي لملف الإكسيل المحلي"""
        meta_path = os.path.join(self.base_faces_path, name, "info.json")
        if os.path.exists(meta_path):
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    return data.get("job", "Not Specified")
            except Exception:
                pass
        return "Not Specified"

    def process(self, name, cam):
        now = datetime.now()
        date = now.strftime("%Y-%m-%d")
        time = now.strftime("%H:%M:%S")

        if cam == "ENTRY_OUT":
            self.entry_state[name] = True

        elif cam == "ENTRY_IN":
            if self.entry_state[name]:
                # 1. كودك الأصلي (زي ما هو بالظبط)
                self.storage.save(name, date, time, "Check-in")
                
                # 2. الإضافة الجديدة: التسجيل المحلي
                job = self.get_job_title(name)
                self.local_storage.log_attendance(name, job, "ENTRY")
                
                print("✅ CHECK-IN:", name)
                self.entry_state[name] = False

        if cam == "EXIT_IN":
            self.exit_state[name] = True

        elif cam == "EXIT_OUT":
            if self.exit_state[name]:
                # 1. كودك الأصلي (زي ما هو بالظبط)
                self.storage.save(name, date, time, "Check-out")
                
                # 2. الإضافة الجديدة: التسجيل المحلي
                job = self.get_job_title(name)
                self.local_storage.log_attendance(name, job, "EXIT")
                
                print("🚪 CHECK-OUT:", name)
                self.exit_state[name] = False