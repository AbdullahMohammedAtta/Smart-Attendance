import os
import cv2
import numpy as np

def get_embedding(app, img):
    print("      [AI] Resizing image if needed...")
    h, w = img.shape[:2]
    max_size = 640
    if max(h, w) > max_size:
        scale = max_size / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)))

    print("      [AI] Extracting face embedding...")
    faces = app.get(img)
    
    if not faces:
        return None
        
    emb = faces[0].embedding
    return emb / np.linalg.norm(emb)

import os
import cv2
import numpy as np

def load_db(app_model):
    db = {}
    base_path = os.path.join("data", "known_faces")
    
    if not os.path.exists(base_path):
        return db
        
    for person in os.listdir(base_path):
        person_path = os.path.join(base_path, person)
        if not os.path.isdir(person_path):
            continue
            
        embeddings = [] 
        
        for file in os.listdir(person_path):
            if not file.lower().endswith(('.png', '.jpg', '.jpeg')):
                continue
                
            img_path = os.path.join(person_path, file)
            
            img_array = np.fromfile(img_path, np.uint8)
            if len(img_array) == 0:
                continue
            img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
            
            if img is None:
                continue
                
            # 🛡️ درع الحماية: لو الصورة عملت مشكلة للذكاء الاصطناعي، هيتخطاها
            try:
                faces = app_model.get(img)
                if faces:
                    embeddings.append(faces[0].embedding)
            except Exception as e:
                print(f"⚠️ Warning: Skipped corrupted/unclear image '{file}' for '{person}'.")
                continue # تخطي هذه الصورة وإكمال العمل
        
        if embeddings:
            avg_embedding = np.mean(embeddings, axis=0)
            db[person] = avg_embedding / np.linalg.norm(avg_embedding)
            print(f"✅ Loaded {len(embeddings)} valid images for {person} (Super Embedding created)")
            
    return db


def add_person_to_memory(app_model, db, person_name):
    """بتحسب البصمة للشخص الجديد بس وتضيفه في الذاكرة فوراً"""
    person_path = os.path.join("data", "known_faces", person_name)
    if not os.path.exists(person_path):
        return
        
    embeddings = [] 
    for file in os.listdir(person_path):
        if not file.lower().endswith(('.png', '.jpg', '.jpeg')):
            continue
            
        img_path = os.path.join(person_path, file)
        img_array = np.fromfile(img_path, np.uint8)
        if len(img_array) == 0: continue
        img = cv2.imdecode(img_array, cv2.IMREAD_COLOR)
        if img is None: continue
            
        try:
            faces = app_model.get(img)
            if faces:
                embeddings.append(faces[0].embedding)
        except:
            continue
    
    if embeddings:
        avg_embedding = np.mean(embeddings, axis=0)
        db[person_name] = avg_embedding / np.linalg.norm(avg_embedding)
        print(f"🔄 AI Memory Updated: Added '{person_name}' instantly!")

def remove_person_from_memory(db, person_name):
    """بتمسح بصمة الشخص من الذاكرة فوراً"""
    if person_name in db:
        del db[person_name]
        print(f"🗑️ AI Memory Updated: Removed '{person_name}' instantly!")