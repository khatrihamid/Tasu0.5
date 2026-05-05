from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QPixmap, QWheelEvent, QMouseEvent, QBrush, QPen, QColor, QFont
from PyQt6.QtCore import Qt, QPoint, QRect, QPointF

class ViewerWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._pixmap = None
        self._scale = 1.0
        self._pan_offset = QPointF(0, 0)
        self._last_mouse_pos = QPoint()
        
        # G-Code Animation Data
        self._gcode_points = [] 
        self._anim_index = 0
        self._point_radius = 2 # Fixed small dot radius
        self._mm_to_px = 1.0 
        self._spacing = 0.5
        
        # State for "Live" Printing
        self._punched_dots = [] # List of QPointF in image space
        self._is_impacting = False
        
        self.setMouseTracking(True)
        self.setStyleSheet("background-color: #ffffff; border: 1px solid #d1d1d6; border-radius: 8px;")

    def setPixmap(self, pixmap):
        self._pixmap = pixmap
        self.reset_view()
        self.update()

    def setGCodeData(self, points, index, spacing=0.5):
        self._spacing = spacing
        self._mm_to_px = 1.0 / spacing if spacing > 0 else 1.0
        
        # If index is 0, reset punched dots
        if index == 0:
            self._punched_dots = []
            self._is_impacting = False
        
        # Update punched dots list
        if index > self._anim_index and index <= len(points):
            for i in range(self._anim_index, index):
                pt = points[i]
                if pt['type'] == 'punch':
                    px = pt['x'] * self._mm_to_px
                    py = pt['y'] * self._mm_to_px
                    self._punched_dots.append(QPointF(px, py))
                    self._is_impacting = True
                else:
                    self._is_impacting = False
        
        self._gcode_points = points
        self._anim_index = index
        self.update()

    def reset_view(self):
        if self._pixmap:
            w, h = self.width(), self.height()
            pw, ph = self._pixmap.width(), self._pixmap.height()
            if pw > 0 and ph > 0:
                self._scale = min((w - 40) / pw, (h - 40) / ph) * 0.95
                self._pan_offset = QPointF((w - pw * self._scale) / 2, (h - ph * self._scale) / 2)
        else:
            self._scale = 1.0
            self._pan_offset = QPointF(20, 20)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        # --- Draw Ruler (Fixed to Screen) ---
        self.draw_rulers(painter)
        
        # --- Draw Content (Transformed) ---
        painter.save()
        painter.translate(self._pan_offset)
        painter.scale(self._scale, self._scale)
        
        if self._pixmap:
            painter.setOpacity(0.15) # Very faint ghost image
            painter.drawPixmap(0, 0, self._pixmap)
            painter.setOpacity(1.0)
            
        # Draw all permanent black dots
        if self._punched_dots:
            painter.setBrush(QBrush(Qt.GlobalColor.black))
            painter.setPen(Qt.PenStyle.NoPen)
            r = self._point_radius / self._scale
            for dot in self._punched_dots:
                painter.drawEllipse(dot, r, r)
        
        # Draw tool head and impact
        if self._gcode_points and self._anim_index > 0:
            pt = self._gcode_points[min(self._anim_index - 1, len(self._gcode_points)-1)]
            curr_px = pt['x'] * self._mm_to_px
            curr_py = pt['y'] * self._mm_to_px
            pos = QPointF(curr_px, curr_py)
            
            # Impact Flash (Vibrant Red)
            if self._is_impacting:
                painter.setBrush(QBrush(QColor(255, 0, 0, 180)))
                r_flash = 6 / self._scale
                painter.drawEllipse(pos, r_flash, r_flash)
            
            # Tool Head
            painter.setBrush(QBrush(QColor(0, 122, 255)))
            painter.setPen(QPen(Qt.GlobalColor.white, 2.0 / self._scale))
            r_head = 8 / self._scale
            painter.drawEllipse(pos, r_head, r_head)
            
            # Tool Center Cross
            painter.setPen(QPen(Qt.GlobalColor.white, 1.0 / self._scale))
            painter.drawLine(QPointF(pos.x()-r_head, pos.y()), QPointF(pos.x()+r_head, pos.y()))
            painter.drawLine(QPointF(pos.x(), pos.y()-r_head), QPointF(pos.x(), pos.y()+r_head))
            
        painter.restore()

    def draw_rulers(self, painter):
        w, h = self.width(), self.height()
        painter.setPen(QPen(QColor(142, 142, 147), 1))
        painter.setFont(QFont("Segoe UI", 8))
        
        # Top Ruler
        painter.drawLine(0, 20, w, 20)
        # Left Ruler
        painter.drawLine(20, 0, 20, h)
        
        # Calculate intervals based on scale
        # 10mm = 1cm
        # px_per_mm = self._scale * self._mm_to_px (Wait, mm is the base unit in G-code)
        # So 1mm in job = self._scale * self._mm_to_px pixels on screen?
        # No, image pixel = mm / spacing. 
        # So 1mm in job = 1.0 * self._mm_to_px pixels in image space.
        # 1mm on screen = 1.0 * self._mm_to_px * self._scale
        
        mm_px = self._mm_to_px * self._scale
        if mm_px <= 0: return
        
        # Start from offset
        start_x = self._pan_offset.x()
        start_y = self._pan_offset.y()
        
        # Draw X marks (mm and cm)
        for i in range(-500, 2000, 10): # step 10mm = 1cm
            x = start_x + i * mm_px
            if 20 < x < w:
                painter.drawLine(int(x), 20, int(x), 10)
                if i % 50 == 0: # Every 5cm
                    painter.drawText(int(x) + 2, 15, f"{i//10}cm")
                    
        # Draw Y marks
        for i in range(-500, 2000, 10):
            y = start_y + i * mm_px
            if 20 < y < h:
                painter.drawLine(20, int(y), 10, int(y))
                if i % 50 == 0:
                    painter.drawText(2, int(y) - 2, f"{i//10}")

    def wheelEvent(self, event: QWheelEvent):
        zoom_factor = 1.15
        if event.angleDelta().y() < 0: zoom_factor = 1.0 / zoom_factor
        old_scale = self._scale
        self._scale *= zoom_factor
        mouse_pos = event.position()
        rel_pos = (mouse_pos - self._pan_offset) / old_scale
        self._pan_offset = mouse_pos - rel_pos * self._scale
        self.update()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.MouseButton.LeftButton: self._last_mouse_pos = event.pos()

    def mouseMoveEvent(self, event: QMouseEvent):
        if event.buttons() & Qt.MouseButton.LeftButton:
            delta = event.pos() - self._last_mouse_pos
            self._pan_offset += QPointF(delta)
            self._last_mouse_pos = event.pos()
            self.update()

    def clear(self):
        self._pixmap = None
        self._gcode_points = []
        self._punched_dots = []
        self._anim_index = 0
        self.update()
