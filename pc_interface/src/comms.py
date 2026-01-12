import serial
import queue
from PyQt6.QtCore import QThread, pyqtSignal

class SerialWorker(QThread):
    """ Runs serial communication in a separate thread """
    data_received = pyqtSignal(int, int) # Setpoint, Process Variable

    def __init__(self):
        super().__init__()
        self.ser = None
        self.running = False
        self.port = ""
        self.tx_queue = queue.Queue() #queue for outgoing messages

    def connect_serial(self, port, baud_rate=57600):
        try:
            self.ser = serial.Serial(port, baud_rate, timeout=0.1)
            self.running = True
            self.start()
            return True
        except Exception as e:
            print(f"Serial Connection Error: {e}")
            return False

    def stop(self):
        """ Stops the thread and closes the port safely """
        self.running = False
        self.wait() #wait for thread to finish
        if self.ser:
            try:
                self.ser.close()
            except: pass
            self.ser = None

    def send(self, data_str):
        self.tx_queue.put(data_str)

    def run(self):
        while self.running and self.ser:
            #handle writing
            try:
                msg = self.tx_queue.get_nowait()
                try: self.ser.write(msg.encode())
                except: pass
            except queue.Empty:
                pass
            
            #handle reading
            try:
                if self.ser.in_waiting:
                    line = self.ser.readline().decode('utf-8', errors='ignore').strip()
                    if line.startswith("DATA"):
                        parts = line.split(',')
                        if len(parts) == 4:
                            self.data_received.emit(int(parts[1]), int(parts[2]))
            except:
                pass
            self.msleep(10) # Prevent CPU hogging