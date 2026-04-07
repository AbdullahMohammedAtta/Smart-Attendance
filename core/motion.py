import cv2
import numpy as np
from core.config import MOTION_THRESHOLD

prev_frames = {}

def has_motion(cam_name, frame):
    gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    gray = cv2.GaussianBlur(gray, (21, 21), 0)

    if cam_name not in prev_frames:
        prev_frames[cam_name] = gray
        return False

    diff = cv2.absdiff(prev_frames[cam_name], gray)
    prev_frames[cam_name] = gray

    return np.sum(diff) > MOTION_THRESHOLD