import threading
import time
import tkinter as tk
from snap7 import client as s7client
from snap7.util import get_bool

PLC_IP = '192.168.66.123'
DB_NUMBER = 1
BYTE_OFFSET = 2  # DB1.DBX2.x
BIT_SIGNALS = {
    'START': 1, # DB1.DBX2.1
    'STOP': 2,  # DB1.DBX2.2
    'OK': 3,    # DB1.DBX2.3
    'NG': 4     # DB1.DBX2.4
}

class AirleakMonitor(threading.Thread):
    def __init__(self, update_callback):
        threading.Thread.__init__(self)
        self.daemon = True
        self.update_callback = update_callback
        self._running = True
        self._client = s7client.Client()
        self.connected = False

    def stop(self):
        self._running = False
        try:
            self._client.disconnect()
        except:
            pass

    def run(self):
        while self._running:
            try:
                if not self.connected:
                    self._client.connect(PLC_IP, 0, 1)
                    self.connected = self._client.get_connected()
                if self.connected:
                    # Đọc 1 byte tại DB1.DBX2
                    data = self._client.db_read(DB_NUMBER, BYTE_OFFSET, 1)
                    values = {}
                    for name, bit in BIT_SIGNALS.items():
                        values[name] = get_bool(data, 0, bit)
                    # Cập nhật lên giao diện
                    self.update_callback(values)
                else:
                    self.update_callback({key: 'MẤT KẾT NỐI' for key in BIT_SIGNALS})
            except Exception as e:
                self.connected = False
                self.update_callback({key: 'LỖI' for key in BIT_SIGNALS})
                try:
                    self._client.disconnect()
                except:
                    pass
                time.sleep(2)  # Thử lại kết nối sau 2s
            time.sleep(0.5)

class AirleakGUI(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title('GIÁM SÁT AIRLEAK PLC')
        self.geometry('300x220')
        self.resizable(False, False)
        self.vars = {}
        row = 0
        for name in BIT_SIGNALS:
            label_name = tk.Label(self, text=name, font=('Arial', 14, 'bold'))
            label_name.grid(row=row, column=0, padx=20, pady=15, sticky='w')
            var = tk.StringVar()
            value_label = tk.Label(self, textvariable=var, font=('Arial', 14))
            value_label.grid(row=row, column=1, padx=20, pady=15)
            self.vars[name] = var
            row += 1
        self.protocol("WM_DELETE_WINDOW", self.on_close)

        self.monitor = AirleakMonitor(self.update_status)
        self.monitor.start()

    def update_status(self, values):
        # Gọi từ thread khác cần dùng after
        def do_update():
            for name, val in values.items():
                if val is True:
                    self.vars[name].set("ON")
                elif val is False:
                    self.vars[name].set("OFF")
                else:
                    self.vars[name].set(str(val))
        self.after(0, do_update)

    def on_close(self):
        self.monitor.stop()
        self.destroy()

if __name__ == '__main__':
    app = AirleakGUI()
    app.mainloop()
