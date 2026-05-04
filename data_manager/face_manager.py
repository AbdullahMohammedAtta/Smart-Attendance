import os
import shutil
import json
import logging
from data_manager.excel_manager import ExcelDirectoryManager # 👈 استدعاء ملف الإكسيل

class FaceManager:
    def __init__(self):
        self.base_path = os.path.join("data", "known_faces")
        os.makedirs(self.base_path, exist_ok=True)
        
        # 👈 تهيئة مدير الإكسيل
        self.excel_manager = ExcelDirectoryManager() 

    def add_person(self, name, job=""):
        folder_name = name.strip()
        person_path = os.path.join(self.base_path, folder_name)
        os.makedirs(person_path, exist_ok=True)
        
        meta_path = os.path.join(person_path, "info.json")
        data = {"name": folder_name, "job": job}
        
        try:
            with open(meta_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=4)
        except Exception as e:
            logging.error(f"Failed to save metadata for {name}: {e}")
            
        # 👈 تحديث الإكسيل أوتوماتيك بعد الإضافة
        self.update_excel()

    def delete_person(self, folder_name):
        person_path = os.path.join(self.base_path, folder_name)
        if os.path.exists(person_path):
            shutil.rmtree(person_path)
            
        # 👈 تحديث الإكسيل أوتوماتيك بعد المسح
        self.update_excel()

    def update_excel(self):
        """دالة منفصلة لتحديث الإكسيل عشان نقدر نناديها من أي مكان في الواجهة"""
        try:
            self.excel_manager.generate_directory()
        except Exception as e:
            logging.error(f"Failed to update Excel sheet: {e}")

    def list_people(self):
        people = []
        for folder in os.listdir(self.base_path):
            person_path = os.path.join(self.base_path, folder)
            if os.path.isdir(person_path):
                display_name = folder
                meta_path = os.path.join(person_path, "info.json")
                if os.path.exists(meta_path):
                    try:
                        with open(meta_path, "r", encoding="utf-8") as f:
                            data = json.load(f)
                            job = data.get("job", "")
                            if job:
                                display_name = f"{folder} - {job}"
                    except Exception:
                        pass
                
                people.append({
                    "folder_name": folder,
                    "display_name": display_name
                })
        return people