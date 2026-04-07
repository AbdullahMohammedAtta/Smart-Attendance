from insightface.app import FaceAnalysis

def load_model():
    app = FaceAnalysis(
        name="buffalo_l",
        providers=['DmlExecutionProvider', 'CUDAExecutionProvider', 'CPUExecutionProvider']
    )
    app.prepare(ctx_id=0, det_size=(640, 640))
    return app