import cv2

class FaceTracker:
    def __init__(self):
        self.trackers = {}

    def create_tracker(self, face_id, frame, bbox):
        tracker = cv2.TrackerCSRT_create()
        tracker.init(frame, bbox)
        self.trackers[face_id] = tracker

    def update(self, frame):
        results = {}

        for face_id, tracker in list(self.trackers.items()):
            success, box = tracker.update(frame)

            if success:
                results[face_id] = box
            else:
                del self.trackers[face_id]

        return results