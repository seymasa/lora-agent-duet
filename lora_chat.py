#!/usr/bin/env python3
"""
LoRa Chat Monitor - İstanbul (34) & İzmir (35)
"""

import tkinter as tk
from tkinter import scrolledtext
import serial
import threading
import time
from datetime import datetime

IZMIR_PORT = "/dev/cu.usbserial-1220"
ISTANBUL_PORT = "/dev/cu.usbserial-1230"
BAUD_RATE = 9600


class ChatPanel(tk.Frame):
    def __init__(self, parent, city_name, serial_port, accent_color):
        super().__init__(parent, bg="#1a1a2e", padx=14, pady=14)
        self.city_name = city_name
        self.serial_port = serial_port
        self.ser = None
        self.running = False
        self.accent = accent_color

        # Başlık
        header = tk.Frame(self, bg="#1a1a2e")
        header.pack(fill=tk.X, pady=(0, 10))

        self.dot = tk.Label(header, text="●", fg="gray", bg="#1a1a2e",
                            font=("Helvetica", 18))
        self.dot.pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(header, text=city_name, fg=accent_color, bg="#1a1a2e",
                 font=("Helvetica", 22, "bold")).pack(side=tk.LEFT)

        self.status = tk.Label(header, text="Bağlanıyor...", fg="#888",
                               bg="#1a1a2e", font=("Helvetica", 13))
        self.status.pack(side=tk.RIGHT)

        # Giriş alanı — ÜSTTE (chat alanından önce)
        inp_frame = tk.Frame(self, bg="#1a1a2e")
        inp_frame.pack(fill=tk.X, pady=(0, 8))

        self.entry = tk.Entry(
            inp_frame, bg="#2a2a4a", fg="white", insertbackground="white",
            font=("Menlo", 16), relief=tk.FLAT
        )
        self.entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=10, padx=(0, 8))
        self.entry.bind("<Return>", self._send)

        tk.Button(
            inp_frame, text=" Gönder ▶ ", bg=accent_color, fg="white",
            font=("Helvetica", 14, "bold"), relief=tk.FLAT,
            activebackground=accent_color, command=lambda: self._send(None),
            padx=16, pady=8
        ).pack(side=tk.RIGHT)

        # Chat alanı — ALTTA
        self.chat = scrolledtext.ScrolledText(
            self, wrap=tk.WORD, state=tk.DISABLED,
            bg="#16213e", fg="#e0e0e0",
            font=("Menlo", 14), relief=tk.FLAT,
            padx=12, pady=12, spacing3=4
        )
        self.chat.pack(fill=tk.BOTH, expand=True)

        self.chat.tag_config("gelen", foreground="#50fa7b", font=("Menlo", 14, "bold"))
        self.chat.tag_config("giden", foreground=accent_color, font=("Menlo", 14))
        self.chat.tag_config("sistem", foreground="#6272a4", font=("Menlo", 12))
        self.chat.tag_config("hata", foreground="#ff5555", font=("Menlo", 13, "bold"))
        self.chat.tag_config("zaman", foreground="#44475a", font=("Menlo", 11))

    def _log(self, text, tag="sistem"):
        self.chat.config(state=tk.NORMAL)
        ts = datetime.now().strftime("%H:%M:%S")
        self.chat.insert(tk.END, f"[{ts}] ", "zaman")
        self.chat.insert(tk.END, text + "\n", tag)
        self.chat.see(tk.END)
        self.chat.config(state=tk.DISABLED)

    def connect(self):
        try:
            self.ser = serial.Serial(self.serial_port, BAUD_RATE, timeout=0.1)
            time.sleep(2)
            self.running = True
            self.dot.config(fg="#50fa7b")
            self.status.config(text=self.serial_port, fg="#50fa7b")
            self._log(f"✓ Bağlandı", "sistem")
            threading.Thread(target=self._read, daemon=True).start()
        except serial.SerialException as e:
            self.dot.config(fg="#ff5555")
            self.status.config(text="HATA", fg="#ff5555")
            self._log(f"✗ {e}", "hata")

    def _read(self):
        while self.running:
            try:
                if self.ser and self.ser.in_waiting:
                    line = self.ser.readline().decode("utf-8", errors="replace").strip()
                    if not line or line == ".." or len(line) < 3:
                        continue

                    if "[GELEN]" in line:
                        tag = "gelen"
                    elif "[GONDERILDI]" in line:
                        tag = "giden"
                    elif "HATA" in line or "Error" in line:
                        tag = "hata"
                    else:
                        tag = "sistem"

                    self.chat.after(0, self._log, line, tag)
            except (serial.SerialException, OSError):
                self.chat.after(0, self._log, "Bağlantı koptu!", "hata")
                break
            time.sleep(0.05)

    def _send(self, _event):
        msg = self.entry.get().strip()
        if msg and self.ser and self.ser.is_open:
            self.ser.write((msg + "\n").encode())
            self.entry.delete(0, tk.END)

    def disconnect(self):
        self.running = False
        if self.ser and self.ser.is_open:
            self.ser.close()


class App:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("📡 LoRa Chat — İstanbul ↔ İzmir")
        self.root.geometry("1300x700")
        self.root.configure(bg="#0f0f1a")
        self.root.minsize(900, 500)

        # Başlık
        hdr = tk.Frame(self.root, bg="#0f0f1a", pady=10)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="📡  LoRa Chat Monitor", fg="#fff", bg="#0f0f1a",
                 font=("Helvetica", 24, "bold")).pack()
        tk.Label(hdr, text="E32-TTL-100  ·  Kanal 31  ·  9600 baud", fg="#555",
                 bg="#0f0f1a", font=("Helvetica", 13)).pack()

        # Paneller
        body = tk.Frame(self.root, bg="#0f0f1a")
        body.pack(fill=tk.BOTH, expand=True, padx=12, pady=(0, 12))

        self.ist = ChatPanel(body, "İSTANBUL (34)", ISTANBUL_PORT, "#ff6b6b")
        self.ist.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 6))

        tk.Frame(body, bg="#333", width=2).pack(side=tk.LEFT, fill=tk.Y)

        self.izm = ChatPanel(body, "İZMİR (35)", IZMIR_PORT, "#6bcfff")
        self.izm.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(6, 0))

        self.root.protocol("WM_DELETE_WINDOW", self._quit)
        self.root.after(500, self._connect)

    def _connect(self):
        self.ist.connect()
        self.izm.connect()

    def _quit(self):
        self.ist.disconnect()
        self.izm.disconnect()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
