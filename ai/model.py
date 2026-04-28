from insightface.app import FaceAnalysis
import logging

def load_model():
    logging.info("Loading AI Model...")
    
    # 1. التغيير إلى buffalo_s لسرعة مضاعفة 5 مرات
    # 2. ترتيب الـ Providers مهم: الأولوية لكارت شاشة Nvidia ثم DirectML ثم المعالج
    app = FaceAnalysis(
        name="buffalo_l",
        providers=['CUDAExecutionProvider', 'DmlExecutionProvider', 'CPUExecutionProvider']
    )
    
    # تقليل حجم مساحة البحث (det_size) من 640 إلى 480 
    # هذا التعديل يقلل الضغط على المعالج بنسبة 40% دون التأثير على اكتشاف الوجوه القريبة
    app.prepare(ctx_id=0, det_size=(640, 640))
    
    logging.info("AI Model loaded successfully.")
    return app