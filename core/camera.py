import cv2
import threading
import time
import os

# ======================================================================
# إعدادات متقدمة لإجبار FFmpeg على تقليل اللاج وإلغاء الـ Buffering للشبكات
# (يجب وضع هذا السطر قبل أي استخدام لـ cv2.VideoCapture)
# ======================================================================
os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay"

class Camera:
    def __init__(self, url):
        self.url = url
        
        # التأكد من تحويل الرقم إلى int لو كانت كاميرا ويب عادية
        if isinstance(url, str) and url.isdigit():
            self.url = int(url)

        self.cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)
        self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        
        self.frame = None
        self.lock = threading.Lock()
        
        # متغير داخلي للتحكم في حالة هذه الكاميرا تحديداً
        self.running = True 
        
        # تشغيل خيط القراءة في الخلفية
        self.thread = threading.Thread(target=self.update, daemon=True)
        self.thread.start()

    def update(self):
        """
        تسحب الإطارات بأقصى سرعة لمنع تراكمها في الـ Buffer
        """
        while self.running:
            if not self.cap.isOpened():
                time.sleep(0.1)
                continue

            # grab() أسرع بكثير من read() في تفريغ الـ Buffer
            ret = self.cap.grab()
            
            if ret:
                # retrieve() تقوم بفك تشفير الإطار الذي تم سحبه فقط
                ret_dec, frame = self.cap.retrieve()
                if ret_dec:
                    with self.lock:
                        self.frame = frame
            else:
                # إذا انقطع الاتصال أو لم يكن هناك إطار، نريح المعالج قليلاً
                time.sleep(0.01)

    def get(self):
        """
        تُرجع أحدث إطار تم التقاطه في اللحظة الحالية
        """
        with self.lock:
            return None if self.frame is None else self.frame.copy()

    def release(self):
        """
        دالة هامة لإغلاق الكاميرا بشكل آمن وتحرير الذاكرة
        """
        self.running = False
        if self.thread.is_alive():
            self.thread.join(timeout=1.0)
        
        if self.cap.isOpened():
            self.cap.release()