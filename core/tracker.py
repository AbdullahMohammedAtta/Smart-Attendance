import cv2
import logging

class FaceTracker:
    def __init__(self):
        self.trackers = {}
        self.failures = {}  # عشان نمسح المتتبع لو ضيع الوجه أكثر من مرة

    def create_tracker(self, face_id, frame, bbox):
        """
        bbox من الذكاء الاصطناعي بيكون: (x1, y1, x2, y2)
        لكن OpenCV Tracker بيحتاج: (x, y, width, height)
        """
        x1, y1, x2, y2 = bbox
        w = int(x2 - x1)
        h = int(y2 - y1)
        cv_bbox = (int(x1), int(y1), w, h)

        # نستخدم KCF لأنه سريع جداً ومناسب للـ Real-time
        # حطيت Try-Except عشان اختلاف إصدارات OpenCV
        try:
            tracker = cv2.TrackerKCF_create()
        except AttributeError:
            # لو إصدار OpenCV بيستخدم نظام الـ legacy
            tracker = cv2.legacy.TrackerKCF_create()

        tracker.init(frame, cv_bbox)
        
        self.trackers[face_id] = tracker
        self.failures[face_id] = 0

    def update(self, frame):
        """تحديث أماكن كل الوجوه في الفريم الحالي"""
        results = {}

        for face_id, tracker in list(self.trackers.items()):
            success, box = tracker.update(frame)

            if success:
                # تحويل النتيجة مرة تانية لصيغة (x1, y1, x2, y2) عشان الرسم
                x, y, w, h = [int(v) for v in box]
                results[face_id] = (x, y, x + w, y + h)
                self.failures[face_id] = 0  # تصفير عداد الفشل
            else:
                self.failures[face_id] += 1
                # لو فشل يتابع الوجه لـ 3 فريمات متتالية، امسحه عشان مايرسمش مربع في الهوا
                if self.failures[face_id] > 3:
                    del self.trackers[face_id]
                    del self.failures[face_id]

        return results

    def clear(self):
        """تنظيف المتتبعات (نستخدمها لما الـ AI يشتغل عشان يجدد الوجوه)"""
        self.trackers.clear()
        self.failures.clear()