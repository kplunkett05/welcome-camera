import os
import pickle

import cv2
import dlib
import numpy as np

ENCODINGS_PATH = os.path.join("data", "faces", "encodings.pkl")
MODELS_DIR = os.path.join("data", "models")
SHAPE_PREDICTOR_PATH = os.path.join(MODELS_DIR, "shape_predictor_68_face_landmarks.dat")
FACE_REC_MODEL_PATH = os.path.join(MODELS_DIR, "dlib_face_recognition_resnet_model_v1.dat")

# Lazy-loaded dlib models (initialized on first use)
_detector = None
_shape_predictor = None
_face_rec_model = None


def _init_models():
    global _detector, _shape_predictor, _face_rec_model
    if _detector is not None:
        return

    if not os.path.exists(SHAPE_PREDICTOR_PATH):
        raise FileNotFoundError(
            f"Model not found: {SHAPE_PREDICTOR_PATH}\n"
            "Download it:\n"
            "  curl -L -o data/models/shape_predictor_68_face_landmarks.dat.bz2 "
            "http://dlib.net/files/shape_predictor_68_face_landmarks.dat.bz2\n"
            "  bunzip2 data/models/shape_predictor_68_face_landmarks.dat.bz2"
        )
    if not os.path.exists(FACE_REC_MODEL_PATH):
        raise FileNotFoundError(
            f"Model not found: {FACE_REC_MODEL_PATH}\n"
            "Download it:\n"
            "  curl -L -o data/models/dlib_face_recognition_resnet_model_v1.dat.bz2 "
            "http://dlib.net/files/dlib_face_recognition_resnet_model_v1.dat.bz2\n"
            "  bunzip2 data/models/dlib_face_recognition_resnet_model_v1.dat.bz2"
        )

    _detector = dlib.get_frontal_face_detector()
    _shape_predictor = dlib.shape_predictor(SHAPE_PREDICTOR_PATH)
    _face_rec_model = dlib.face_recognition_model_v1(FACE_REC_MODEL_PATH)


def get_face_encodings(rgb_image: np.ndarray) -> list[np.ndarray]:
    """Detect faces and return 128-d encodings for each."""
    _init_models()
    detections = _detector(rgb_image, 1)
    encodings = []
    for det in detections:
        shape = _shape_predictor(rgb_image, det)
        encoding = np.array(_face_rec_model.compute_face_descriptor(rgb_image, shape))
        encodings.append(encoding)
    return encodings


def detect_faces(rgb_image: np.ndarray) -> list:
    """Detect face locations. Returns list of dlib rectangles."""
    _init_models()
    return _detector(rgb_image, 1)


def load_encodings(path: str = ENCODINGS_PATH) -> dict[str, list[np.ndarray]]:
    if not os.path.exists(path):
        print(f"[recognition] No encodings file found at {path}")
        print("[recognition] Run enroll.py to register faces first.")
        return {}
    with open(path, "rb") as f:
        return pickle.load(f)


def identify_faces(
    frame: np.ndarray,
    known_encodings: dict[str, list[np.ndarray]],
    resize_factor: float = 0.25,
    tolerance: float = 0.5,
) -> list[str]:
    if not known_encodings:
        return []

    # Resize for speed
    small = cv2.resize(frame, (0, 0), fx=resize_factor, fy=resize_factor)
    rgb_small = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)

    face_encs = get_face_encodings(rgb_small)

    # Flatten known encodings into parallel lists for comparison
    known_names = []
    known_encs = []
    for name, encs in known_encodings.items():
        for enc in encs:
            known_names.append(name)
            known_encs.append(enc)

    known_encs_array = np.array(known_encs)

    results = []
    for face_enc in face_encs:
        distances = np.linalg.norm(known_encs_array - face_enc, axis=1)
        best_idx = np.argmin(distances)
        if distances[best_idx] <= tolerance:
            results.append(known_names[best_idx])
        else:
            results.append("unknown")

    return results


if __name__ == "__main__":
    encodings = load_encodings()
    if not encodings:
        print("No encodings loaded. Run enroll.py first.")
        exit(1)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Cannot open camera")
        exit(1)

    print(f"Loaded encodings for: {list(encodings.keys())}")
    print("Running face recognition. Press Ctrl+C to stop.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
            names = identify_faces(frame, encodings)
            if names:
                print(f"Detected: {names}")
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        print("Stopped.")
