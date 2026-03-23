import cv2
import numpy as np


class MotionDetector:
    def __init__(self, threshold: int = 5000, history: int = 500):
        self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
            history=history, varThreshold=50, detectShadows=False
        )
        self.threshold = threshold
        self._kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))

    def detect(self, frame: np.ndarray) -> bool:
        fg_mask = self.bg_subtractor.apply(frame)
        # Morphological open to reduce noise
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, self._kernel)
        contours, _ = cv2.findContours(
            fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE
        )
        return any(cv2.contourArea(c) > self.threshold for c in contours)


if __name__ == "__main__":
    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("Error: Cannot open camera")
        exit(1)

    detector = MotionDetector()
    print("Motion detector running. Press Ctrl+C to stop.")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                continue
            if detector.detect(frame):
                print("Motion detected!")
    except KeyboardInterrupt:
        pass
    finally:
        cap.release()
        print("Stopped.")
