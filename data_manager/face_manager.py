import os
import shutil
import cv2

class FaceManager:

    def __init__(self, base_path="data/known_faces"):
        self.base_path = base_path
        os.makedirs(self.base_path, exist_ok=True)

    # ================== ADD PERSON ==================
    def add_person(self, name):
        path = os.path.join(self.base_path, name)
        os.makedirs(path, exist_ok=True)

    # ================== DELETE PERSON ==================
    def delete_person(self, name):
        path = os.path.join(self.base_path, name)
        if os.path.exists(path):
            shutil.rmtree(path)

    # ================== ADD IMAGE ==================
    def add_image(self, name, image):
        path = os.path.join(self.base_path, name)
        os.makedirs(path, exist_ok=True)

        count = len(os.listdir(path))
        cv2.imwrite(f"{path}/{count+1}.jpg", image)

    # ================== LIST PEOPLE ==================
    def list_people(self):
        return os.listdir(self.base_path)