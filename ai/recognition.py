import numpy as np
from core.config import THRESHOLD

# ==========================================
# نظام الذاكرة المؤقتة (Cache) لتسريع البحث
# ==========================================
_cached_db_hash = None
_names_list = []
_embs_matrix = None

def recognize(embedding, db):
    global _cached_db_hash, _names_list, _embs_matrix

    # لو قاعدة البيانات فارغة
    if not db:
        return "Unknown", 0.0

    # إنشاء بصمة فريدة (Hash) لقاعدة البيانات لمعرفة إذا تم إضافة/حذف أشخاص
    current_db_hash = hash(frozenset(db.keys()))

    # إذا تغيرت قاعدة البيانات (أو عند أول تشغيل)، نُحدّث مصفوفة الذكاء الاصطناعي
    if _cached_db_hash != current_db_hash:
        _names_list = list(db.keys())
        raw_embs = np.array(list(db.values()))
        
        # إجراء عملية التطبيع (Normalization) لجميع الوجوه في قاعدة البيانات دفعة واحدة!
        _embs_matrix = raw_embs / np.linalg.norm(raw_embs, axis=1, keepdims=True)
        _cached_db_hash = current_db_hash

    # تطبيع وجه الشخص الذي التقطته الكاميرا حالياً
    target_emb = embedding / np.linalg.norm(embedding)

    # 🚀 سحر الـ Vectorization 🚀
    # ضرب المصفوفات: تقارن الوجه بكل الوجوه الموجودة في الشركة في خطوة رياضية واحدة (بدون For Loop)
    scores = np.dot(_embs_matrix, target_emb)

    # الحصول على فهرس أعلى نسبة تطابق
    best_idx = np.argmax(scores)
    best_score = scores[best_idx]

    # تحويل النسبة إلى مئوية لتبدو بشكل جيد في واجهة المستخدم (مثل 85.5%)
    score_percent = max(0.0, float(best_score * 100))

    # التحقق مما إذا كانت النسبة قد تخطت الحد الأدنى (THRESHOLD) الموجود في config.py
    if best_score > THRESHOLD:
        return _names_list[best_idx], score_percent
    
    return "Unknown", score_percent