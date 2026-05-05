from PyQt6.QtCore import QObject, pyqtSignal
from image_processor import process_image
from gcode_generator import generate_gcode

class Worker(QObject):
    finished = pyqtSignal(str, object)  # gcode_path, processed_array
    error = pyqtSignal(str)
    progress = pyqtSignal(int)

    def __init__(self, image_path, spacing, threshold=128, settings=None):
        super().__init__()
        self.image_path = image_path
        self.spacing = spacing
        self.threshold = threshold
        self.settings = settings or {}

    def run(self):
        try:
            bw = process_image(self.image_path, self.threshold)
            
            # Add progress callback to settings
            settings = self.settings.copy()
            settings['progress_callback'] = self.progress.emit
            
            gcode_path = generate_gcode(bw, self.image_path, self.spacing, **settings)
            self.finished.emit(gcode_path, bw)
        except Exception as e:
            self.error.emit(str(e))
