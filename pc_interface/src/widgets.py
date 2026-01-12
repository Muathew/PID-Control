from PyQt6.QtWidgets import QWidget, QGraphicsDropShadowEffect
from PyQt6.QtCore import Qt, QPoint, pyqtSignal
from PyQt6.QtGui import QPainter, QPen, QPolygon, QFont, QColor
import config as cfg

class CyberButton(QWidget):
    """ Custom painted button with angled corners and hover glow. """
    clicked = pyqtSignal()

    def __init__(self, text, color=cfg.C_ACCENT_1, height=40):
        super().__init__()
        self.text = text
        self.base_color = color
        self.setFixedHeight(height)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.hovered = False
        
        # Glow effect
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(15)
        shadow.setColor(QColor(color.red(), color.green(), color.blue(), 100))
        shadow.setOffset(0,0)
        self.setGraphicsEffect(shadow)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        bg_col = self.base_color if self.hovered else QColor(30, 30, 30)
        txt_col = QColor("#000") if self.hovered else self.base_color
        border_col = self.base_color

        rect = self.rect()
        cut = 12
        w, h = rect.width(), rect.height()
        
        points = [
            QPoint(0, 0), QPoint(w, 0),
            QPoint(w, h - cut), QPoint(w - cut, h),
            QPoint(0, h)
        ]
        poly = QPolygon(points)

        painter.setPen(QPen(border_col, 2))
        painter.setBrush(bg_col)
        painter.drawPolygon(poly)

        painter.setPen(txt_col)
        font = QFont("Consolas", 10, QFont.Weight.Bold)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self.text)

        if not self.hovered:
            painter.fillRect(5, 10, 2, h-20, border_col)

    def enterEvent(self, event):
        self.hovered = True
        self.update()

    def leaveEvent(self, event):
        self.hovered = False
        self.update()

    def mousePressEvent(self, event):
        self.clicked.emit()


class WaveformEditor(QWidget):
    """ Custom widget for drawing the waveform """
    def __init__(self):
        super().__init__()
        self.setFixedHeight(150)
        self.data = [0.0] * cfg.WAVE_RES
        self.last_pos = None
        self.cursor_x = 0
        self.setStyleSheet("background-color: #050505; border: 1px solid #333;")

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()

        #grid
        painter.setPen(QPen(QColor(30,30,30), 1))
        #vertical grid lines
        for x in range(0, w, 40): painter.drawLine(x, 0, x, self.height())
        #horizontal grid lines
        for y in range(0, self.height(), 40): painter.drawLine(0, y, w, y)

        #wave
        painter.setPen(QPen(cfg.C_ACCENT_2, 2))
        step_x = w / len(self.data)
        
        #optimize: create QPolygon for the wave
        points = []
        h = self.height()
        for i, val in enumerate(self.data):
            px = i * step_x
            py = h - (val * h)
            points.append(QPoint(int(px), int(py)))
        
        painter.drawPolyline(QPolygon(points))

        #playhead cursor
        cx = int(self.cursor_x * step_x)
        painter.setPen(QPen(cfg.C_ACCENT_1, 2))
        painter.drawLine(cx, 0, cx, h)

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self._interp_draw(event.pos())
            self.update()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._interp_draw(event.pos())
            self.update()
            self.last_pos = event.pos()

    def mouseReleaseEvent(self, event):
        self.last_pos = None

    def _interp_draw(self, pos):
        w = self.width()
        h = self.height()
        idx = int((pos.x() / w) * len(self.data))
        val = 1.0 - (pos.y() / h)
        val = max(0.0, min(1.0, val))

        if 0 <= idx < len(self.data):
            #brush size of 5 pixels (approx)
            for i in range(-2, 3):
                if 0 <= idx+i < len(self.data):
                    self.data[idx+i] = val