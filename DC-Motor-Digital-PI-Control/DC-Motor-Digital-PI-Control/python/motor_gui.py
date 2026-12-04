import math
import re
import time
import tkinter as tk
from tkinter import ttk, messagebox
from collections import deque

import serial
from serial.tools import list_ports
from matplotlib.figure import Figure
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg

BAUD = 115200
MAX_RPM = 110
NUMBER = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)"
FRAME = re.compile(rf"^Reference:\s*({NUMBER})\s+Measured:\s*({NUMBER})\s+PWM:\s*(\d+)\s*$")


def parse_frame(line):
    match = FRAME.fullmatch(line.strip())
    if not match:
        return None
    ref, rpm, pwm = float(match[1]), float(match[2]), int(match[3])
    if not (math.isfinite(ref) and math.isfinite(rpm) and 0 <= pwm <= 255):
        return None
    return ref, rpm, pwm


class MotorGUI:
    def __init__(self, root):
        self.root = root
        self.port = None
        self.buffer = bytearray()
        self.ready = False
        self.start = time.monotonic()
        self.last_rx = None
        self.connected_at = 0
        self.data = deque(maxlen=600)
        root.title('DC Motor | Bidirectional PI Speed Control')
        root.geometry('1000x700')
        root.minsize(760, 530)
        root.protocol('WM_DELETE_WINDOW', self.close)

        bar = ttk.LabelFrame(root, text='Arduino connection', padding=10)
        bar.pack(fill='x', padx=14, pady=(14, 6))
        self.port_name = tk.StringVar()
        self.ports = ttk.Combobox(bar, textvariable=self.port_name, state='readonly', width=16)
        self.ports.pack(side='left')
        ttk.Button(bar, text='Refresh', command=self.refresh).pack(side='left', padx=6)
        self.connect_btn = ttk.Button(bar, text='Connect', command=self.toggle)
        self.connect_btn.pack(side='left', padx=6)
        self.status = tk.StringVar(value='Disconnected')
        ttk.Label(bar, textvariable=self.status).pack(side='left', padx=10)

        controls = ttk.LabelFrame(root, text='Speed command (-110 to +110 RPM)', padding=10)
        controls.pack(fill='x', padx=14, pady=6)
        self.target = tk.StringVar(value='30')
        ttk.Entry(controls, textvariable=self.target, width=12).pack(side='left')
        self.send_btn = ttk.Button(controls, text='Set speed', command=self.send_target, state='disabled')
        self.send_btn.pack(side='left', padx=8)
        self.stop_btn = tk.Button(controls, text='STOP MOTOR', bg='#b42318', fg='white', command=lambda: self.send(0), state='disabled')
        self.stop_btn.pack(side='left', padx=8)
        ttk.Label(controls, text='Positive = forward  |  Negative = reverse  |  0 = stop').pack(side='left', padx=8)

        self.values = [tk.StringVar(value=s) for s in ('Reference: 0 RPM', 'Measured: 0 RPM', 'PWM: 0')]
        metrics = ttk.Frame(root, padding=8)
        metrics.pack(fill='x', padx=14)
        for v in self.values:
            ttk.Label(metrics, textvariable=v, font=('Arial', 15, 'bold')).pack(side='left', expand=True)

        self.figure = Figure(figsize=(9, 5), dpi=100, layout='constrained')
        self.ax, self.ax_pwm = self.figure.subplots(2, 1, sharex=True, gridspec_kw={'height_ratios': [3, 1]})
        self.ref_line, = self.ax.plot([], [], '--', color='#dc2626', label='Reference')
        self.rpm_line, = self.ax.plot([], [], color='#2563eb', label='Measured')
        self.pwm_line, = self.ax_pwm.plot([], [], color='#059669')
        self.ax.set_ylabel('Speed (RPM)')
        self.ax.set_ylim(-120, 120)
        self.ax.legend(loc='upper right')
        self.ax_pwm.set_ylabel('PWM')
        self.ax_pwm.set_ylim(0, 255)
        self.ax_pwm.set_xlabel('Time (s)')
        for ax in (self.ax, self.ax_pwm):
            ax.grid(alpha=.3)
        self.canvas = FigureCanvasTkAgg(self.figure, master=root)
        self.canvas.get_tk_widget().pack(fill='both', expand=True, padx=14, pady=6)
        self.notice = tk.StringVar(value='Close Arduino Serial Monitor before connecting.')
        ttk.Label(root, textvariable=self.notice, wraplength=900).pack(fill='x', padx=14, pady=8)
        self.refresh()
        self.job = root.after(50, self.poll)

    def refresh(self):
        ports = [p.device for p in list_ports.comports()]
        self.ports['values'] = ports
        if self.port_name.get() not in ports:
            self.port_name.set(ports[0] if ports else '')

    def toggle(self):
        if self.port is not None:
            self.disconnect()
            return
        if not self.port_name.get():
            messagebox.showwarning('Connection', 'Select a COM port first.')
            return
        try:
            self.port = serial.Serial(self.port_name.get(), BAUD, timeout=0, write_timeout=0.3)
        except (serial.SerialException, OSError) as exc:
            self.port = None
            messagebox.showerror('Connection error', str(exc))
            return
        self.buffer.clear()
        self.data.clear()
        self.draw()
        self.last_rx = None
        self.ready = False
        self.connected_at = self.start = time.monotonic()
        self.status.set('Waiting for Arduino reset...')
        self.connect_btn.configure(text='Disconnect')
        self.notice.set('Waiting for motor telemetry. Keep the motor clear.')

    def send_target(self):
        try:
            value = float(self.target.get().replace(',', '.'))
            if not math.isfinite(value) or not -MAX_RPM <= value <= MAX_RPM:
                raise ValueError
        except ValueError:
            messagebox.showwarning('Invalid speed', 'Enter a number between -110 and 110 RPM.')
            return
        self.send(value)

    def send(self, value):
        if self.port is None or not self.ready:
            return
        try:
            self.port.write(f'{value:.2f}\n'.encode('ascii'))
            self.notice.set(f'Command sent: {value:g} RPM')
        except (serial.SerialException, OSError) as exc:
            self.disconnect(f'Write failed: {exc}', stop=False)

    def disconnect(self, reason=None, stop=True):
        if self.port is not None:
            try:
                if stop:
                    self.port.write(b'0\n')
            except (serial.SerialException, OSError):
                reason = reason or 'Stop command could not be sent.'
            finally:
                self.port.close()
                self.port = None
        self.ready = False
        self.connect_btn.configure(text='Connect')
        self.send_btn.configure(state='disabled')
        self.stop_btn.configure(state='disabled')
        self.status.set('Disconnected')
        self.notice.set((reason or 'Disconnected; stop command attempted.') + ' Verify the motor is stopped; switch off motor power if needed.')

    def poll(self):
        now = time.monotonic()
        if self.port is not None:
            try:
                self.buffer.extend(self.port.read(min(self.port.in_waiting, 8192)))
                updated = False
                while b'\n' in self.buffer:
                    line, _, remaining = self.buffer.partition(b'\n')
                    self.buffer = bytearray(remaining)
                    line = line.decode('ascii', errors='replace').strip()
                    frame = parse_frame(line)
                    if frame is not None:
                        ref, rpm, pwm = frame
                        self.last_rx = now
                        self.data.append((now - self.start, ref, rpm, pwm))
                        self.values[0].set(f'Reference: {ref:.1f} RPM')
                        self.values[1].set(f'Measured: {rpm:.1f} RPM')
                        self.values[2].set(f'PWM: {pwm}')
                        if not self.ready and now - self.connected_at >= 2:
                            self.ready = True
                            self.send_btn.configure(state='normal')
                            self.stop_btn.configure(state='normal')
                            self.status.set('Connected')
                            self.send(0)
                        updated = True
                    elif line.startswith('HATA:'):
                        self.notice.set(line)
                if len(self.buffer) > 8192:
                    self.buffer.clear()
                if updated:
                    self.draw()
                if self.ready and self.last_rx is not None and now - self.last_rx > 3:
                    self.disconnect('Telemetry lost.')
                elif not self.ready and now - self.connected_at > 10:
                    self.disconnect('No compatible telemetry received.')
            except (serial.SerialException, OSError) as exc:
                self.disconnect(f'Connection lost: {exc}', stop=False)
        self.job = self.root.after(50, self.poll)

    def draw(self):
        if self.data:
            t, ref, rpm, pwm = zip(*self.data)
            self.ref_line.set_data(t, ref)
            self.rpm_line.set_data(t, rpm)
            self.pwm_line.set_data(t, pwm)
            self.ax.set_xlim(max(0, t[-1] - 30), max(30, t[-1]))
            extent = max(120, max(abs(v) for v in rpm) * 1.1)
            self.ax.set_ylim(-extent, extent)
        else:
            for line in (self.ref_line, self.rpm_line, self.pwm_line):
                line.set_data([], [])
            self.ax.set_xlim(0, 30)
        self.canvas.draw_idle()

    def close(self):
        self.root.after_cancel(self.job)
        self.disconnect()
        self.root.destroy()


if __name__ == '__main__':
    root = tk.Tk()
    MotorGUI(root)
    root.mainloop()
