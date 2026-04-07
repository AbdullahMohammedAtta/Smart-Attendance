import numpy as np
from core.config import THRESHOLD

def cosine(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

def recognize(embedding, db):
    embedding = embedding / np.linalg.norm(embedding)

    best_name = "Unknown"
    best_score = THRESHOLD

    for name, emb in db.items():
        score = cosine(embedding, emb)
        if score > best_score:
            best_score = score
            best_name = name

    return best_name, best_score