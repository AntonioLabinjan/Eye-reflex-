import cv2


class Camera:
    def __init__(self, index: int = 0, width: int = 1280, height: int = 720):
        self._cap = cv2.VideoCapture(index)
        self._cap.set(cv2.CAP_PROP_FRAME_WIDTH, width)
        self._cap.set(cv2.CAP_PROP_FRAME_HEIGHT, height)
        self._cap.set(cv2.CAP_PROP_FPS, 60)
        self._cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

    @property
    def is_open(self) -> bool:
        return self._cap.isOpened()

    def read(self):
        ret, frame = self._cap.read()
        if not ret:
            return None
        return cv2.flip(frame, 1)

    def release(self):
        self._cap.release()
