from insightface.app import FaceAnalysis
import logging

def load_model():
    logging.info("Loading AI Model...")

    app = FaceAnalysis(
        name="buffalo_l",
        providers=['DmlExecutionProvider','CPUExecutionProvider' ]
    )

    app.prepare(ctx_id=0, det_size=(640, 640))

    logging.info("AI Model loaded successfully.")
    
    return app