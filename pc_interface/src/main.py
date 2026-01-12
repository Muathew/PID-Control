import sys
import time
import math
import random
import collections
import csv
import serial.tools.list_ports
from datetime import datetime

from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, 
                             QHBoxLayout, QLabel, QLineEdit, QComboBox, QFrame, 
                             QSlider, QFileDialog)
from PyQt6.QtCore import Qt, QTimer, QPoint
from PyQt6.QtGui import QFont

import pyqtgraph as pg
import pyqtgraph.exporters

#local imports
import config as cfg
from comms import SerialWorker
from widgets import CyberButton, WaveformEditor

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("NEURAL LINK V5.0")
        self.resize(1100, 750)
        
        self.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)

        self.worker = SerialWorker()
        self.worker.data_received.connect(self.on_data_rx)
        
        self.playing = False
        self.play_cursor = 0
        self.pv_hist = collections.deque([0]*cfg.MAX_HISTORY, maxlen=cfg.MAX_HISTORY)
        self.sp_hist = collections.deque([0]*cfg.MAX_HISTORY, maxlen=cfg.MAX_HISTORY)

        self.setup_ui()
        self.setup_timers()
        self.dragPos = QPoint()

    def setup_ui(self):
        self.central_widget = QWidget()
        self.central_widget.setObjectName("Container")
        self.setCentralWidget(self.central_widget)
        
        self.setStyleSheet(f"""
            QWidget#Container {{
                background-color: rgba(10, 12, 18, 245);
                border: 1px solid #333;
                border-radius: 0px;
            }}
            QLabel {{ font-family: 'Segoe UI', sans-serif; color: #aaa; }}
            QLabel#Header {{ font-family: 'Impact'; font-size: 22px; color: #fff; letter-spacing: 2px; }}
            QLabel#SubHeader {{ font-weight: bold; color: {cfg.C_ACCENT_1.name()}; margin-top: 10px; }}
            QLineEdit {{ 
                background: #0f0f15; border: none; border-bottom: 2px solid #333; 
                color: {cfg.C_ACCENT_2.name()}; font-family: 'Consolas'; font-size: 14px; padding: 5px;
            }}
            QLineEdit:focus {{ border-bottom: 2px solid {cfg.C_ACCENT_2.name()}; }}
            QComboBox {{
                background: #0f0f15; color: {cfg.C_ACCENT_2.name()}; border: 1px solid #333; padding: 5px;
            }}
        """)

        layout_main = QVBoxLayout(self.central_widget)
        layout_main.setContentsMargins(20, 20, 20, 20)

        #title bar
        title_bar = QHBoxLayout()
        lbl_title = QLabel("SETTINGS // NEURAL_PID_INTERFACE")
        lbl_title.setObjectName("Header")
        btn_close = CyberButton("X", cfg.C_ACCENT_1, 30)
        btn_close.setFixedWidth(40)
        btn_close.clicked.connect(self.close)
        title_bar.addWidget(lbl_title)
        title_bar.addStretch()
        title_bar.addWidget(btn_close)
        layout_main.addLayout(title_bar)

        content_layout = QHBoxLayout()
        
        #left panel
        left_panel = QFrame()
        left_panel.setFixedWidth(320)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setSpacing(15)

        #dev board connection
        left_layout.addWidget(QLabel("01 // DATALINK", objectName="SubHeader"))
        self.combo_port = QComboBox()
        ports = [p.device for p in serial.tools.list_ports.comports()]
        self.combo_port.addItems(ports if ports else ["NO PORTS"])
        left_layout.addWidget(self.combo_port)
        
        self.combo_baud = QComboBox()
        self.combo_baud.addItems([str(b) for b in [9600, 19200, 38400, 57600, 115200, 230400]])
        self.combo_baud.setCurrentText("57600")
        self.combo_baud.currentIndexChanged.connect(self.change_baud_live)
        left_layout.addWidget(self.combo_baud)

        self.btn_connect = CyberButton("INITIALIZE LINK", cfg.C_ACCENT_2)
        self.btn_connect.clicked.connect(self.toggle_connect)
        left_layout.addWidget(self.btn_connect)

        #voltage monitor
        left_layout.addWidget(QLabel("02 // SENSOR READOUT", objectName="SubHeader"))
        self.lbl_volt = QLabel("0.00 V")
        self.lbl_volt.setFont(QFont("Consolas", 40, QFont.Weight.Bold))
        self.lbl_volt.setStyleSheet(f"color: {cfg.C_ACCENT_2.name()}; background: #000; padding: 10px; border-right: 4px solid {cfg.C_ACCENT_2.name()};")
        self.lbl_volt.setAlignment(Qt.AlignmentFlag.AlignCenter)
        left_layout.addWidget(self.lbl_volt)

        #manual voltage override
        left_layout.addWidget(QLabel("03 // OVERRIDE CONTROL", objectName="SubHeader"))
        self.input_manual = QLineEdit("1.5")
        left_layout.addWidget(self.input_manual)
        btn_send_v = CyberButton("TRANSMIT SIGNAL", cfg.C_ACCENT_1)
        btn_send_v.clicked.connect(self.send_manual)
        left_layout.addWidget(btn_send_v)

        #PID control manual tuning
        left_layout.addWidget(QLabel("04 // TUNING MATRIX", objectName="SubHeader"))
        self.in_kp = self.create_param_input("Kp (Proportional)", "0.2", left_layout, 10.0)
        self.in_ki = self.create_param_input("Ki (Integral)", "0.05", left_layout, 10.0)
        self.in_kd = self.create_param_input("Kd (Derivative)", "0.0", left_layout, 10.0)
        btn_pid = CyberButton("UPDATE PARAMS", cfg.C_TEXT_MAIN)
        btn_pid.clicked.connect(self.send_pid)
        left_layout.addWidget(btn_pid)

        #data logging functionality
        left_layout.addWidget(QLabel("05 // DATA LOGGING", objectName="SubHeader"))
        h_log = QHBoxLayout()
        btn_save = CyberButton("SAVE CSV", cfg.C_ACCENT_2)
        btn_save.clicked.connect(self.save_data)
        btn_load = CyberButton("LOAD CSV", cfg.C_TEXT_DIM)
        btn_load.clicked.connect(self.load_data)
        h_log.addWidget(btn_save)
        h_log.addWidget(btn_load)
        left_layout.addLayout(h_log)

        left_layout.addStretch()
        content_layout.addWidget(left_panel)

        #right panel
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)

        right_layout.addWidget(QLabel("SYSTEM_RESPONSE_CURVE", objectName="SubHeader"))
        self.plot_widget = pg.PlotWidget()
        self.plot_widget.setBackground(None) 
        self.plot_widget.showGrid(x=True, y=True, alpha=0.2)
        
        ax = self.plot_widget.getAxis('bottom')
        ax.setPen(cfg.C_ACCENT_2)
        ax.setTextPen(cfg.C_TEXT_DIM)
        ay = self.plot_widget.getAxis('left')
        ay.setPen(cfg.C_ACCENT_2)
        ay.setTextPen(cfg.C_TEXT_DIM)

        self.curve_pv = self.plot_widget.plot(pen=pg.mkPen(color=cfg.C_ACCENT_1.name(), width=2), name="PV")
        self.curve_sp = self.plot_widget.plot(pen=pg.mkPen(color=cfg.C_ACCENT_2.name(), width=1, style=Qt.PenStyle.DashLine), name="SP")
        self.plot_widget.setYRange(0, 1024)
        self.plot_widget.setXRange(0, cfg.MAX_HISTORY)
        right_layout.addWidget(self.plot_widget)
        
        self.btn_export = CyberButton("EXPORT GRAPH", cfg.C_TEXT_DIM, 30)
        self.btn_export.clicked.connect(self.export_graph)
        right_layout.addWidget(self.btn_export)

        #signal generator functionality
        right_layout.addWidget(QLabel("SIGNAL_GENERATOR", objectName="SubHeader"))
        
        #generator controls
        h_gen = QHBoxLayout()
        h_gen.setSpacing(10)

        #wave type selector
        self.combo_wave = QComboBox()
        self.combo_wave.addItems(["Sine", "Square", "Ramp", "Triangle", "Pulse", "Noise"])
        self.combo_wave.setFixedWidth(100)
        
        #frequency (cycles)
        lbl_freq = QLabel("CYCLES:")
        self.input_freq = QLineEdit("1.0")
        self.input_freq.setFixedWidth(40)
        self.input_freq.setAlignment(Qt.AlignmentFlag.AlignCenter)

        #generate button
        btn_gen = CyberButton("INJECT WAVE", cfg.C_ACCENT_1, 30)
        btn_gen.clicked.connect(self.generate_signal)

        h_gen.addWidget(self.combo_wave)
        h_gen.addWidget(lbl_freq)
        h_gen.addWidget(self.input_freq)
        h_gen.addWidget(btn_gen)
        
        right_layout.addLayout(h_gen)

        #waveform buffer visualization
        right_layout.addWidget(QLabel("BUFFER_VISUALIZATION (ARBITRARY DRAW)", objectName="SubHeader"))
        self.wave_editor = WaveformEditor()
        right_layout.addWidget(self.wave_editor)

        h_wave = QHBoxLayout()
        self.btn_play = CyberButton("EXECUTE SEQUENCE", cfg.C_ACCENT_2)
        self.btn_play.clicked.connect(self.toggle_play)
        btn_clear = CyberButton("CLEAR BUFFER", cfg.C_TEXT_DIM)
        btn_clear.clicked.connect(lambda: setattr(self.wave_editor, 'data', [0.0]*cfg.WAVE_RES) or self.wave_editor.update())
        h_wave.addWidget(self.btn_play)
        h_wave.addWidget(btn_clear)
        right_layout.addLayout(h_wave)

        content_layout.addWidget(right_panel)
        layout_main.addLayout(content_layout)

    def create_param_input(self, label, default, layout, max_val=10.0):
        container = QWidget()
        l = QHBoxLayout(container)
        l.setContentsMargins(0,0,0,0)
        lbl = QLabel(label)
        inp = QLineEdit(default)
        inp.setFixedWidth(50)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setStyleSheet("QSlider::handle:horizontal { background: #ff003c; width: 10px; margin: -5px 0; border-radius: 5px; } QSlider::groove:horizontal { background: #333; height: 2px; }")
        slider.setRange(0, int(max_val * 100))
        slider.setValue(int(float(default) * 100))
        
        def on_slider():
            val = slider.value() / 100.0
            inp.setText(f"{val:.2f}")
        def on_text():
            try:
                val = float(inp.text())
                slider.setValue(int(val * 100))
            except: pass
        slider.valueChanged.connect(on_slider)
        inp.textChanged.connect(on_text)
        l.addWidget(lbl)
        l.addWidget(slider)
        l.addWidget(inp)
        layout.addWidget(container)
        return inp

    def setup_timers(self):
        self.anim_timer = QTimer()
        self.anim_timer.timeout.connect(self.update_loop)
        self.anim_timer.start(16)

    def toggle_connect(self):
        if not self.worker.isRunning():
            port = self.combo_port.currentText()
            target_baud = int(self.combo_baud.currentText())
            
            #smart connect logic
            if target_baud == 57600:
                if self.worker.connect_serial(port, 57600):
                    self.update_ui_connected(True)
            else:
                #connect slow
                if self.worker.connect_serial(port, 57600):
                    #wait for reboot
                    t_end = time.time() + 2.0 
                    while time.time() < t_end: QApplication.processEvents()
                    #command switch
                    self.worker.send(f"B,{target_baud}\n")
                    time.sleep(0.1)
                    #reconnect fast
                    self.worker.stop()
                    if self.worker.connect_serial(port, target_baud):
                        self.update_ui_connected(True)
        else:
            self.worker.stop()
            self.update_ui_connected(False)

    def change_baud_live(self):
        if not self.worker.isRunning(): return
        try:
            new_baud = int(self.combo_baud.currentText())
            port = self.combo_port.currentText()
            print(f"Switching to {new_baud}")
            self.worker.send(f"B,{new_baud}\n")
            t_end = time.time() + 0.2
            while time.time() < t_end: QApplication.processEvents()
            self.worker.stop()
            if self.worker.connect_serial(port, new_baud):
                print(f"Reconnected at {new_baud}")
                self.btn_connect.text = "TERMINATE LINK"
            else:
                self.update_ui_connected(False)
        except: pass

    def update_ui_connected(self, connected):
        if connected:
            self.btn_connect.text = "TERMINATE LINK"
            self.btn_connect.base_color = cfg.C_ACCENT_1
        else:
            self.btn_connect.text = "INITIALIZE LINK"
            self.btn_connect.base_color = cfg.C_ACCENT_2
        self.btn_connect.update()

    def generate_signal(self):
        """ Generates standard waveforms into the buffer """
        wave_type = self.combo_wave.currentText()
        try:
            freq = float(self.input_freq.text())
        except:
            freq = 1.0

        #constants
        N = cfg.WAVE_RES
        new_data = []

        for i in range(N):
            #t goes from 0.0 to 1.0 across the buffer
            t = (i / N) * freq 
            phase = t % 1.0
            val = 0.0

            if wave_type == "Sine":
                val = 0.5 + 0.5 * math.sin(2 * math.pi * t)
            elif wave_type == "Square":
                val = 1.0 if phase < 0.5 else 0.0
            elif wave_type == "Ramp":
                val = phase
            elif wave_type == "Triangle":
                if phase < 0.5: val = phase * 2 
                else: val = 1.0 - (phase - 0.5) * 2
            elif wave_type == "Pulse":
                val = 1.0 if phase < 0.2 else 0.0
            elif wave_type == "Noise":
                val = random.random()

            new_data.append(max(0.0, min(1.0, val)))

        #update the editor buffer
        self.wave_editor.data = new_data
        self.wave_editor.update()

    def send_manual(self):
        try:
            val = float(self.input_manual.text())
            adc = int((val/3.3)*1023)
            adc = max(0, min(1023, adc))
            kp, ki, kd = self.in_kp.text(), self.in_ki.text(), self.in_kd.text()
            self.worker.send(f"S,{adc},{kp},{ki},{kd}\n")
            self.playing = False
            self.btn_play.text = "EXECUTE SEQUENCE"
            self.btn_play.update()
        except: pass

    def send_pid(self):
        try:
            kp, ki, kd = self.in_kp.text(), self.in_ki.text(), self.in_kd.text()
            self.worker.send(f"S,0,{kp},{ki},{kd}\n")
        except: pass

    def toggle_play(self):
        self.playing = not self.playing
        self.btn_play.text = "ABORT SEQUENCE" if self.playing else "EXECUTE SEQUENCE"
        self.btn_play.base_color = cfg.C_ACCENT_1 if self.playing else cfg.C_ACCENT_2
        self.btn_play.update()

    def on_data_rx(self, sp, pv):
        self.sp_hist.append(sp)
        self.pv_hist.append(pv)
        volts = (pv / 1023.0) * 3.3
        self.lbl_volt.setText(f"{volts:.2f} V")

    def update_loop(self):
        self.curve_pv.setData(self.pv_hist)
        self.curve_sp.setData(self.sp_hist)
        if self.playing and self.worker.isRunning():
            idx = int(self.play_cursor)
            val = self.wave_editor.data[idx]
            adc_target = int(val * 1023)
            try:
                kp, ki, kd = self.in_kp.text(), self.in_ki.text(), self.in_kd.text()
                self.worker.send(f"S,{adc_target},{kp},{ki},{kd}\n")
            except: pass
            self.play_cursor = (self.play_cursor + 2) % cfg.WAVE_RES
            self.wave_editor.cursor_x = idx
            self.wave_editor.update()

    def export_graph(self):
        exporter = pg.exporters.ImageExporter(self.plot_widget.plotItem)
        exporter.parameters()['width'] = 1920
        filename, _ = QFileDialog.getSaveFileName(self, "Export Graph", "", "Images (*.png *.jpg)")
        if filename: exporter.export(filename)

    def save_data(self):
        filename, _ = QFileDialog.getSaveFileName(self, "Save Data", f"log_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv", "CSV Files (*.csv)")
        if filename:
            try:
                with open(filename, 'w', newline='') as f:
                    writer = csv.writer(f)
                    writer.writerow(["Index", "Setpoint", "ProcessVariable"])
                    for i, (sp, pv) in enumerate(zip(self.sp_hist, self.pv_hist)):
                        writer.writerow([i, sp, pv])
            except: pass

    def load_data(self):
        filename, _ = QFileDialog.getOpenFileName(self, "Load Data", "", "CSV Files (*.csv)")
        if filename:
            try:
                sp_data, pv_data = [], []
                with open(filename, 'r') as f:
                    reader = csv.reader(f)
                    next(reader) 
                    for row in reader:
                        if len(row) >= 3:
                            sp_data.append(int(row[1]))
                            pv_data.append(int(row[2]))
                self.sp_hist.clear()
                self.pv_hist.clear()
                self.sp_hist.extend(sp_data[-cfg.MAX_HISTORY:])
                self.pv_hist.extend(pv_data[-cfg.MAX_HISTORY:])
                while len(self.sp_hist) < cfg.MAX_HISTORY: self.sp_hist.appendleft(0)
                while len(self.pv_hist) < cfg.MAX_HISTORY: self.pv_hist.appendleft(0)
            except: pass

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.dragPos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
            event.accept()

    def mouseMoveEvent(self, event):
        if event.buttons() & Qt.MouseButton.LeftButton:
            self.move(event.globalPosition().toPoint() - self.dragPos)
            event.accept()

if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setFont(QFont("Segoe UI", 9))
    window = MainWindow()
    window.show()
    sys.exit(app.exec())