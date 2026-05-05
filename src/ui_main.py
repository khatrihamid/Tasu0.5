from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QPushButton, QLabel, QFileDialog,
    QVBoxLayout, QMessageBox, QHBoxLayout, QLineEdit, QSlider,
    QProgressBar, QTextEdit, QGroupBox, QFormLayout, QTabWidget,
    QFrame
)
from PyQt6.QtGui import QPixmap, QImage, QFont, QIcon
from PyQt6.QtCore import QThread, QTimer, Qt, QPointF
import numpy as np
import os
from datetime import datetime

from worker import Worker
from viewer_widget import ViewerWidget
from gcode_parser import GCodeParser

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("Dot Puncher Studio v3.0")
        self.setMinimumSize(1200, 850)
        
        # --- Light Modern Theme ---
        self.setStyleSheet("""
            QMainWindow { background-color: #f5f5f7; }
            QWidget { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif; }
            QTabWidget::pane { border: 1px solid #d1d1d6; background: white; border-radius: 8px; }
            QTabBar::tab { background: #e5e5ea; padding: 12px 30px; margin-right: 2px; border-top-left-radius: 8px; border-top-right-radius: 8px; color: #3a3a3c; }
            QTabBar::tab:selected { background: white; border: 1px solid #d1d1d6; border-bottom: none; font-weight: bold; color: #007aff; }
            QGroupBox { font-weight: bold; border: 1px solid #d1d1d6; border-radius: 8px; margin-top: 15px; padding: 15px; background: #fafafa; }
            QLabel { color: #1c1c1e; }
            QLineEdit { border: 1px solid #d1d1d6; border-radius: 4px; padding: 6px; background: white; }
            QPushButton { background-color: #007aff; color: white; border: none; border-radius: 6px; padding: 10px 20px; font-weight: bold; }
            QPushButton:hover { background-color: #0062cc; }
            QPushButton:disabled { background-color: #c7c7cc; }
            QSlider::handle:horizontal { background: #007aff; border-radius: 10px; width: 20px; height: 20px; }
            QProgressBar { border: 1px solid #d1d1d6; border-radius: 5px; text-align: center; background: #e5e5ea; }
            QProgressBar::chunk { background-color: #34c759; border-radius: 4px; }
            QTextEdit { background: white; border: 1px solid #d1d1d6; border-radius: 8px; font-family: 'Consolas', monospace; }
        """)

        self.image_path = None
        self.gcode_points = []
        
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)

        # --- Header ---
        header = QHBoxLayout()
        title_lbl = QLabel("Dot Puncher Studio")
        title_lbl.setStyleSheet("font-size: 24px; font-weight: bold; color: #007aff;")
        
        self.status_lbl = QLabel("Ready")
        self.status_lbl.setStyleSheet("color: #8e8e93;")
        
        header.addWidget(title_lbl)
        header.addStretch()
        header.addWidget(self.status_lbl)
        layout.addLayout(header)

        # --- Tabs ---
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs)

        self.setup_tab = QWidget()
        self.init_setup_tab()
        self.tabs.addTab(self.setup_tab, "1. Configure Setup")

        self.visualizer_tab = QWidget()
        self.init_visualizer_tab()
        self.tabs.addTab(self.visualizer_tab, "2. Live Printing Simulation")

        self.gcode_tab = QWidget()
        self.init_gcode_tab()
        self.tabs.addTab(self.gcode_tab, "3. Exported G-Code")

        # --- Bottom Progress ---
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedHeight(8)
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # Animation State
        self._timer = QTimer()
        self._timer.timeout.connect(self._animation_step)
        self._anim_index = 0
        self.original_img = None
        self._processed_array = None

    def init_setup_tab(self):
        main_l = QHBoxLayout(self.setup_tab)
        
        # Left Panel: Controls
        ctrl_panel = QVBoxLayout()
        ctrl_panel.setContentsMargins(10, 10, 10, 10)
        
        # 1. Action Group
        action_box = QGroupBox("Project Actions")
        action_layout = QVBoxLayout()
        self.load_btn = QPushButton("📂 Open Image...")
        self.load_btn.setStyleSheet("background-color: #5856d6;")
        self.load_btn.clicked.connect(self.load_image)
        
        self.generate_btn = QPushButton("⚙️ Generate G-Code")
        self.generate_btn.clicked.connect(self.start_conversion)
        
        action_layout.addWidget(self.load_btn)
        action_layout.addWidget(self.generate_btn)
        action_box.setLayout(action_layout)
        ctrl_panel.addWidget(action_box)

        # 2. Parameters Group
        proc_box = QGroupBox("Processing Parameters")
        form = QFormLayout()
        self.spacing_in = QLineEdit("0.50")
        self.thresh_sld = QSlider(Qt.Orientation.Horizontal)
        self.thresh_sld.setRange(0, 255)
        self.thresh_sld.setValue(128)
        self.thresh_lbl = QLabel("128")
        self.thresh_sld.valueChanged.connect(self.update_threshold_preview)
        
        form.addRow("Dot Spacing (mm):", self.spacing_in)
        form.addRow("B/W Threshold:", self.thresh_sld)
        form.addRow("", self.thresh_lbl)
        proc_box.setLayout(form)
        ctrl_panel.addWidget(proc_box)

        # 3. Machine Group
        cnc_box = QGroupBox("Machine Configuration")
        form2 = QFormLayout()
        self.start_m = QLineEdit("M3")
        self.punch_m = QLineEdit("M5")
        self.p_delay = QLineEdit("100")
        self.r_delay = QLineEdit("100")
        self.f_rate = QLineEdit("1200")
        
        form2.addRow("Init Command:", self.start_m)
        form2.addRow("Punch Command:", self.punch_m)
        form2.addRow("Punch Wait (ms):", self.p_delay)
        form2.addRow("Retract Wait (ms):", self.r_delay)
        form2.addRow("Feed Rate (mm/m):", self.f_rate)
        cnc_box.setLayout(form2)
        ctrl_panel.addWidget(cnc_box)

        # 4. Analytics Group
        stats_box = QGroupBox("Job Analytics")
        vbox = QVBoxLayout()
        self.dots_lbl = QLabel("Total Dots: 0")
        self.time_lbl = QLabel("Estimated Time: 0:00")
        vbox.addWidget(self.dots_lbl)
        vbox.addWidget(self.time_lbl)
        stats_box.setLayout(vbox)
        ctrl_panel.addWidget(stats_box)
        
        ctrl_panel.addStretch()
        main_l.addLayout(ctrl_panel, 1)
        
        # Right Panel: Image Preview
        self.preview_box = QGroupBox("Image Preview")
        vbox_p = QVBoxLayout()
        self.img_lbl = QLabel("Load an image to see preview")
        self.img_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.img_lbl.setStyleSheet("border: 2px dashed #d1d1d6; border-radius: 10px; background: white;")
        self.img_lbl.setScaledContents(True)
        vbox_p.addWidget(self.img_lbl)
        self.preview_box.setLayout(vbox_p)
        main_l.addWidget(self.preview_box, 2)

        # Real-time updates
        for w in [self.spacing_in, self.p_delay, self.r_delay, self.f_rate]:
            w.textChanged.connect(self.refresh_analytics)
        self.spacing_in.textChanged.connect(self.on_spacing_changed)

    def init_visualizer_tab(self):
        layout = QVBoxLayout(self.visualizer_tab)
        layout.setContentsMargins(15, 15, 15, 15)
        
        top = QHBoxLayout()
        
        self.open_gcode_btn = QPushButton("📑 Open G-Code")
        self.open_gcode_btn.setStyleSheet("background-color: #ff9500;")
        self.open_gcode_btn.clicked.connect(self.load_existing_gcode)
        
        self.play_b = QPushButton("▶ Start Simulate")
        self.play_b.clicked.connect(self.start_animation)
        
        self.pause_b = QPushButton("⏸ Pause")
        self.pause_b.clicked.connect(self.pause_animation)
        
        self.stop_b = QPushButton("⏹ Reset")
        self.stop_b.clicked.connect(self.stop_animation)
        
        self.fit_btn = QPushButton("🔍 Fit to View")
        self.fit_btn.setStyleSheet("background-color: #8e8e93;")
        self.fit_btn.clicked.connect(lambda: self.viewer.reset_view())
        
        self.speed_sld = QSlider(Qt.Orientation.Horizontal)
        self.speed_sld.setRange(1, 200)
        self.speed_sld.setValue(100)
        
        top.addWidget(self.open_gcode_btn)
        top.addWidget(self.play_b)
        top.addWidget(self.pause_b)
        top.addWidget(self.stop_b)
        top.addStretch()
        top.addWidget(self.fit_btn)
        top.addWidget(QLabel("Speed:"))
        top.addWidget(self.speed_sld)
        layout.addLayout(top)
        
        self.viewer = ViewerWidget()
        layout.addWidget(self.viewer)

    def init_gcode_tab(self):
        layout = QVBoxLayout(self.gcode_tab)
        layout.setContentsMargins(15, 15, 15, 15)
        self.g_text = QTextEdit()
        self.g_text.setReadOnly(True)
        layout.addWidget(self.g_text)

    # --------------------------- LOGIC ---------------------------
    def on_spacing_changed(self):
        try:
            sp = float(self.spacing_in.text())
            if sp > 0:
                self.viewer.setGCodeData(self.gcode_points, self._anim_index, sp)
        except: pass
        self.refresh_analytics()

    def load_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Image", "", "Images (*.png *.jpg *.jpeg *.bmp)")
        if path:
            self.image_path = path
            pix = QPixmap(path)
            self.img_lbl.setPixmap(pix)
            from PIL import Image
            self.original_img = Image.open(path).convert("L")
            self.update_threshold_preview()
            self.status_lbl.setText(f"Image Loaded: {os.path.basename(path)}")

    def load_existing_gcode(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open G-Code", "", "G-Code (*.gcode *.nc *.txt)")
        if path:
            with open(path, 'r') as f:
                content = f.read()
                self.g_text.setText(content)
            
            parser = GCodeParser(content)
            self.gcode_points = parser.get_points()
            
            try:
                sp = float(self.spacing_in.text())
                self.viewer.setGCodeData(self.gcode_points, 0, sp)
            except: pass
            
            self.status_lbl.setText(f"G-Code Loaded: {os.path.basename(path)}")
            QMessageBox.information(self, "Simulation Ready", "G-Code loaded. Press 'Start Simulate' to begin.")

    def update_threshold_preview(self):
        if self.original_img is None: return
        val = self.thresh_sld.value()
        self.thresh_lbl.setText(str(val))
        
        arr = np.array(self.original_img)
        self._processed_array = (arr < val).astype(int)
        
        h, w = self._processed_array.shape
        rgb = np.zeros((h, w, 3), dtype=np.uint8)
        rgb[self._processed_array == 1] = [200, 200, 200]
        qimg = QImage(rgb.data, w, h, 3*w, QImage.Format.Format_RGB888)
        self.viewer.setPixmap(QPixmap.fromImage(qimg))
        
        self.refresh_analytics()

    def refresh_analytics(self):
        if self._processed_array is None: return
        dots = int(np.sum(self._processed_array))
        self.dots_lbl.setText(f"Total Dots: {dots:,}")
        
        try:
            pd = float(self.p_delay.text())
            rd = float(self.r_delay.text())
            fr = float(self.f_rate.text())
            sp = float(self.spacing_in.text())
            
            p_t = dots * (pd + rd) / 1000.0
            t_t = (dots * sp / fr) * 60.0
            total = p_t + t_t
            self.time_lbl.setText(f"Estimated Time: {int(total//60)}m {int(total%60):02d}s")
        except: pass

    def start_conversion(self):
        if not self.image_path:
            QMessageBox.warning(self, "Warning", "Please open an image first.")
            return
        
        try:
            spacing = float(self.spacing_in.text())
            settings = {
                "start_m": self.start_m.text(),
                "punch_m": self.punch_m.text(),
                "punch_delay": float(self.p_delay.text()),
                "retract_delay": float(self.r_delay.text()),
                "feed_rate": float(self.f_rate.text())
            }
        except Exception as e:
            QMessageBox.critical(self, "Validation Error", f"Please check your settings: {e}")
            return

        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)
        self.generate_btn.setEnabled(False)
        
        self.thread = QThread()
        self.worker = Worker(self.image_path, spacing, self.thresh_sld.value(), settings)
        self.worker.moveToThread(self.thread)
        
        self.thread.started.connect(self.worker.run)
        self.worker.finished.connect(self.on_success)
        self.worker.progress.connect(self.progress_bar.setValue)
        
        self.worker.finished.connect(self.thread.quit)
        self.worker.finished.connect(self.worker.deleteLater)
        self.thread.finished.connect(self.thread.deleteLater)
        self.thread.start()

    def on_success(self, g_path, _):
        self.progress_bar.setVisible(False)
        self.generate_btn.setEnabled(True)
        self.status_lbl.setText(f"Generated: {datetime.now().strftime('%H:%M:%S')}")
        
        with open(g_path, 'r') as f:
            content = f.read()
            self.g_text.setText(content)
            
        parser = GCodeParser(content)
        self.gcode_points = parser.get_points()
        
        try:
            sp = float(self.spacing_in.text())
            self.viewer.setGCodeData(self.gcode_points, 0, sp)
        except: pass
        
        self.tabs.setCurrentIndex(1) 
        QMessageBox.information(self, "Success", f"G-Code successfully generated.\nSaved to: {g_path}")

    # --- Animation ---
    def start_animation(self):
        if not self.gcode_points:
            QMessageBox.warning(self, "Warning", "No G-Code loaded to simulate.")
            return
        self._timer.start(int(200 / (self.speed_sld.value() / 50)))
        self.play_b.setEnabled(False)

    def pause_animation(self):
        self._timer.stop()
        self.play_b.setEnabled(True)

    def stop_animation(self):
        self._timer.stop()
        self._anim_index = 0
        self.viewer.setGCodeData(self.gcode_points, 0)
        self.play_b.setEnabled(True)

    def _animation_step(self):
        if self._anim_index >= len(self.gcode_points):
            self.stop_animation()
            return
        self._anim_index += 1
        try:
            sp = float(self.spacing_in.text())
            self.viewer.setGCodeData(self.gcode_points, self._anim_index, sp)
        except: pass
