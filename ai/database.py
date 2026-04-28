import os
import cv2
import numpy as np
import logging

def get_embedding(app, img):
    # 1. حماية ضد انهيار كارت الشاشة (DirectML) بتصغير الصور الضخمة
    h, w = img.shape[:2]
    max_size = 640
    if max(h, w) > max_size:
        scale = max_size / max(h, w)
        img = cv2.resize(img, (int(w * scale), int(h * scale)))

    # استخراج الوجوه
    faces = app.get(img)
    if not faces:
        return None
        
    # استخراج بصمة أول وجه (الأساسي)
    emb = faces[0].embedding
    return emb / np.linalg.norm(emb)


def load_db(app):
    db = {}
    base_path = os.path.join("data", "known_faces")

    if not os.path.exists(base_path):
        logging.warning(f"Database folder not found at: {base_path}")
        return db

    for person in os.listdir(base_path):
        person_path = os.path.join(base_path, person)
        
        # التأكد من أنه مجلد وليس ملفاً عادياً
        if not os.path.isdir(person_path):
            continue

        embs = []
        for img_name in os.listdir(person_path):
            img_path = os.path.join(person_path, img_name)
            img = cv2.imread(img_path)
            
            if img is None:
                logging.warning(f"Could not read or corrupt image: {img_path}")
                continue

            try:
                emb = get_embedding(app, img)
                if emb is not None:
                    embs.append(emb)
                else:
                    logging.warning(f"No face detected in image: {img_path}")
            except Exception as e:
                logging.error(f"Error processing {img_path}: {e}")

        if embs:
            # 2. حساب المتوسط لكل الصور لزيادة دقة التعرف
            mean_emb = np.mean(embs, axis=0)
            
            # 3. إعادة التطبيع (Normalization) ضرورية جداً بعد حساب المتوسط
            db[person] = mean_emb / np.linalg.norm(mean_emb)

    logging.info(f"Successfully loaded {len(db)} persons into the database.")
    return db