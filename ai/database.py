import os
import cv2
import numpy as np

def get_embedding(app, img):
    faces = app.get(img)
    if not faces:
        return None
    emb = faces[0].embedding
    return emb / np.linalg.norm(emb)


def load_db(app):
    db = {}

    base_path = "data/known_faces"

    if not os.path.exists(base_path):
        return db

    for person in os.listdir(base_path):
        embs = []

        person_path = os.path.join(base_path, person)

        for img_name in os.listdir(person_path):
            img = cv2.imread(os.path.join(person_path, img_name))
            if img is None:
                continue

            emb = get_embedding(app, img)
            if emb is not None:
                embs.append(emb)

        if embs:
            db[person] = np.mean(embs, axis=0)

    return db