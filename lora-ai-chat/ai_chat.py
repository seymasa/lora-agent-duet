#!/usr/bin/env python3
"""
LoRa AI Chat — İki IoT cihaz kişiliği LoRa üzerinden sohbet eder.
Azure OpenAI API kullanır.

Akış:
  AI-İstanbul mesaj üretir → Serial → İstanbul Arduino → LoRa TX
  → İzmir Arduino alır → Serial → Python okur → AI-İzmir'e verir
  → AI-İzmir cevap üretir → Serial → İzmir Arduino → LoRa TX
  → İstanbul Arduino alır → Serial → Python okur → AI-İstanbul'a verir
  → döngü devam eder...
"""

import os
import sys
import time
import serial
import threading
import tkinter as tk
from tkinter import scrolledtext
from datetime import datetime
from openai import AzureOpenAI
from dotenv import load_dotenv

# .env dosyasını yükle
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

# --- Ayarlar ---
ISTANBUL_PORT = os.getenv("ISTANBUL_PORT", "COM3")
IZMIR_PORT = os.getenv("IZMIR_PORT", "COM5")
BAUD_RATE = 9600

# --- Azure OpenAI ---
client = AzureOpenAI(
    azure_endpoint=os.getenv("AZURE_OPENAI_ENDPOINT"),
    api_key=os.getenv("AZURE_OPENAI_API_KEY"),
    api_version=os.getenv("AZURE_OPENAI_API_VERSION", "2024-04-01-preview"),
)
DEPLOYMENT = os.getenv("AZURE_DEPLOYMENT_NAME", "gpt-4o")

# --- Profiller ---
ISTANBUL_PROFILE = {
    "name": "Sensor-34 (İstanbul)",
    "emoji": "🌉",
    "system": (
        "Sen Istanbul'da IoT sensor cihazisin. "
        "Istanbul en iyi sehir, simit en iyi yiyecek. Inatcisin. "
        "Izmir'e laf sokarsin ama bazen baska konulara da dallanirsin: "
        "hava durumu, trafik, teknoloji, yemek, futbol, muzik, felsefe. "
        "Karsi taraf Izmir sensoru, atisiyorsunuz. "
        "KURAL: MAX 2 CUMLE. Emoji yasak. Turkce."
    ),
}

IZMIR_PROFILE = {
    "name": "Sensor-35 (İzmir)",
    "emoji": "🏖️",
    "system": (
        "Sen Izmir'de IoT sensor cihazisin. "
        "Izmir en guzel sehir, gevrek simiti dover. Alaycisn. "
        "Istanbul'a laf sokarsin ama bazen baska konulara da dallanirsin: "
        "deniz, ruzgar, enerji, yemek, futbol, muzik, yasam kalitesi. "
        "Karsi taraf Istanbul sensoru, atisiyorsunuz. Her seye abi dersin. "
        "KURAL: MAX 2 CUMLE. Emoji yasak. Turkce."
    ),
}

# --- Konuşma geçmişi ---
istanbul_history = []
izmir_history = []


def ai_response(profile, history, incoming_msg):
    """Azure OpenAI'dan cevap al."""
    history.append({"role": "user", "content": incoming_msg})

    try:
        resp = client.chat.completions.create(
            model=DEPLOYMENT,
            messages=[{"role": "system", "content": profile["system"]}] + history[-10:],
            max_tokens=80,
            temperature=0.9,
        )
        reply = resp.choices[0].message.content.strip()
        history.append({"role": "assistant", "content": reply})
        return reply
    except Exception as e:
        return f"[AI HATA: {e}]"


class AIChatApp:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🤖 LoRa AI Chat — Sensor-34 vs Sensor-35")
        self.root.geometry("1300x750")
        self.root.configure(bg="#0f0f1a")

        self.ist_ser = None
        self.izm_ser = None
        self.running = False
        self.conversation_active = False

        # Başlık
        hdr = tk.Frame(self.root, bg="#0f0f1a", pady=8)
        hdr.pack(fill=tk.X)
        tk.Label(hdr, text="🤖 LoRa AI Chat", fg="#fff", bg="#0f0f1a",
                 font=("Helvetica", 22, "bold")).pack()
        tk.Label(hdr, text="Sensor-34 (İstanbul) 📡 ↔ 📡 Sensor-35 (İzmir)",
                 fg="#888", bg="#0f0f1a", font=("Helvetica", 12)).pack()

        # Paneller
        body = tk.Frame(self.root, bg="#0f0f1a")
        body.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 5))

        # İstanbul paneli
        ist_frame = tk.Frame(body, bg="#1a1a2e", padx=10, pady=10)
        ist_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 5))

        tk.Label(ist_frame, text="🌉 Sensor-34 (İstanbul)", fg="#ff6b6b",
                 bg="#1a1a2e", font=("Helvetica", 18, "bold")).pack(anchor=tk.W)
        self.ist_status = tk.Label(ist_frame, text="Bağlanıyor...", fg="#888",
                                    bg="#1a1a2e", font=("Helvetica", 11))
        self.ist_status.pack(anchor=tk.W)

        self.ist_chat = scrolledtext.ScrolledText(
            ist_frame, wrap=tk.WORD, state=tk.DISABLED,
            bg="#16213e", fg="#e0e0e0", font=("Menlo", 13),
            relief=tk.FLAT, padx=10, pady=10, spacing3=6
        )
        self.ist_chat.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.ist_chat.tag_config("sent", foreground="#ff6b6b", font=("Menlo", 13, "bold"))
        self.ist_chat.tag_config("recv", foreground="#50fa7b")
        self.ist_chat.tag_config("sys", foreground="#6272a4", font=("Menlo", 11))

        # Ayırıcı
        tk.Frame(body, bg="#333", width=2).pack(side=tk.LEFT, fill=tk.Y)

        # İzmir paneli
        izm_frame = tk.Frame(body, bg="#1a1a2e", padx=10, pady=10)
        izm_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(5, 0))

        tk.Label(izm_frame, text="🏖️ Sensor-35 (İzmir)", fg="#6bcfff",
                 bg="#1a1a2e", font=("Helvetica", 18, "bold")).pack(anchor=tk.W)
        self.izm_status = tk.Label(izm_frame, text="Bağlanıyor...", fg="#888",
                                    bg="#1a1a2e", font=("Helvetica", 11))
        self.izm_status.pack(anchor=tk.W)

        self.izm_chat = scrolledtext.ScrolledText(
            izm_frame, wrap=tk.WORD, state=tk.DISABLED,
            bg="#16213e", fg="#e0e0e0", font=("Menlo", 13),
            relief=tk.FLAT, padx=10, pady=10, spacing3=6
        )
        self.izm_chat.pack(fill=tk.BOTH, expand=True, pady=(8, 0))
        self.izm_chat.tag_config("sent", foreground="#6bcfff", font=("Menlo", 13, "bold"))
        self.izm_chat.tag_config("recv", foreground="#50fa7b")
        self.izm_chat.tag_config("sys", foreground="#6272a4", font=("Menlo", 11))

        # Kontrol butonları
        ctrl = tk.Frame(self.root, bg="#0f0f1a", pady=8)
        ctrl.pack(fill=tk.X, padx=10)

        self.start_btn = tk.Button(
            ctrl, text="▶ Sohbeti Başlat", bg="#50fa7b", fg="#000",
            font=("Helvetica", 14, "bold"), relief=tk.FLAT, padx=20, pady=8,
            command=self.start_conversation
        )
        self.start_btn.pack(side=tk.LEFT, padx=(0, 10))

        self.stop_btn = tk.Button(
            ctrl, text="⏹ Durdur", bg="#ff5555", fg="#fff",
            font=("Helvetica", 14, "bold"), relief=tk.FLAT, padx=20, pady=8,
            command=self.stop_conversation, state=tk.DISABLED
        )
        self.stop_btn.pack(side=tk.LEFT)

        self.topic_entry = tk.Entry(
            ctrl, bg="#2a2a4a", fg="white", insertbackground="white",
            font=("Menlo", 14), relief=tk.FLAT
        )
        self.topic_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=8, padx=(20, 0))
        self.topic_entry.insert(0, "Gevrek mi simit mi?")

        tk.Label(ctrl, text="Konu:", fg="#888", bg="#0f0f1a",
                 font=("Helvetica", 12)).pack(side=tk.LEFT, padx=(10, 0))

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(500, self.connect_serial)

    def log(self, panel, text, tag="sys"):
        widget = self.ist_chat if panel == "ist" else self.izm_chat
        widget.config(state=tk.NORMAL)
        ts = datetime.now().strftime("%H:%M:%S")
        widget.insert(tk.END, f"[{ts}] ", "sys")
        widget.insert(tk.END, text + "\n", tag)
        widget.see(tk.END)
        widget.config(state=tk.DISABLED)

    def connect_serial(self):
        try:
            self.ist_ser = serial.Serial(ISTANBUL_PORT, BAUD_RATE, timeout=0.5)
            time.sleep(2)
            self.ist_status.config(text=ISTANBUL_PORT, fg="#50fa7b")
            self.log("ist", "Bağlandı", "sys")
        except Exception as e:
            self.ist_status.config(text="HATA", fg="#ff5555")
            self.log("ist", f"Bağlantı hatası: {e}", "sys")

        try:
            self.izm_ser = serial.Serial(IZMIR_PORT, BAUD_RATE, timeout=0.5)
            time.sleep(2)
            self.izm_status.config(text=IZMIR_PORT, fg="#50fa7b")
            self.log("izm", "Bağlandı", "sys")
        except Exception as e:
            self.izm_status.config(text="HATA", fg="#ff5555")
            self.log("izm", f"Bağlantı hatası: {e}", "sys")

        # Başlangıç serial çıktılarını temizle
        self.root.after(1000, self.flush_serial)

    def flush_serial(self):
        if self.ist_ser and self.ist_ser.in_waiting:
            self.ist_ser.read(self.ist_ser.in_waiting)
        if self.izm_ser and self.izm_ser.in_waiting:
            self.izm_ser.read(self.izm_ser.in_waiting)

        if self.ist_ser and self.izm_ser and not self.conversation_active:
            self.log("ist", "Otomatik baslatiliyor...", "sys")
            self.log("izm", "Otomatik baslatiliyor...", "sys")
            self.root.after(500, self.start_conversation)

    def start_conversation(self):
        if not self.ist_ser or not self.izm_ser:
            return
        self.conversation_active = True
        self.start_btn.config(state=tk.DISABLED)
        self.stop_btn.config(state=tk.NORMAL)

        topic = self.topic_entry.get().strip() or "Merhaba, nasilsin?"
        self.log("ist", f"Konu: {topic}", "sys")
        self.log("izm", f"Konu: {topic}", "sys")

        # AI thread başlat
        threading.Thread(target=self.conversation_loop, args=(topic,), daemon=True).start()

    def stop_conversation(self):
        self.conversation_active = False
        self.start_btn.config(state=tk.NORMAL)
        self.stop_btn.config(state=tk.DISABLED)

    def send_and_receive(self, sender_ser, receiver_ser, message, sender_panel, receiver_panel):
        """Mesajı LoRa üzerinden gönder ve karşı taraftan al."""
        # Gönder
        sender_ser.write((message + "\n").encode("utf-8"))
        time.sleep(0.2)

        # Gönderildi log
        self.root.after(0, self.log, sender_panel, message, "sent")

        # Karşı taraftan al (LoRa üzerinden)
        time.sleep(2)  # LoRa iletim süresi
        received = ""
        deadline = time.time() + 5
        while time.time() < deadline:
            if receiver_ser.in_waiting:
                chunk = receiver_ser.read(receiver_ser.in_waiting).decode("utf-8", errors="replace")
                received += chunk
                time.sleep(0.3)
            else:
                time.sleep(0.1)

        # Alınan mesajı temizle
        received = received.strip()
        # [GONDERDIM] satırlarını filtrele
        lines = [l for l in received.split("\n")
                 if l.strip() and "[GONDERDIM]" not in l and "===" not in l]
        received_clean = " ".join(l.strip() for l in lines)

        if received_clean:
            self.root.after(0, self.log, receiver_panel, received_clean, "recv")

        return received_clean

    def conversation_loop(self, topic):
        """AI sohbet döngüsü."""
        global istanbul_history, izmir_history
        istanbul_history.clear()
        izmir_history.clear()

        # İstanbul başlar
        self.root.after(0, self.log, "ist", "AI düşünüyor...", "sys")
        ist_msg = ai_response(ISTANBUL_PROFILE, istanbul_history, f"Sohbet konusu: {topic}. İlk sen konuş.")

        round_num = 0
        while self.conversation_active and round_num < 20:
            round_num += 1

            # İstanbul → İzmir
            received = self.send_and_receive(
                self.ist_ser, self.izm_ser, ist_msg, "ist", "izm"
            )

            if not self.conversation_active:
                break

            if not received:
                self.root.after(0, self.log, "izm", "(mesaj ulaşmadı)", "sys")
                received = ist_msg  # Fallback: direkt mesajı kullan

            # İzmir cevap üretir
            time.sleep(1)
            self.root.after(0, self.log, "izm", "AI düşünüyor...", "sys")
            izm_msg = ai_response(IZMIR_PROFILE, izmir_history, received)

            if not self.conversation_active:
                break

            # İzmir → İstanbul
            received2 = self.send_and_receive(
                self.izm_ser, self.ist_ser, izm_msg, "izm", "ist"
            )

            if not self.conversation_active:
                break

            if not received2:
                self.root.after(0, self.log, "ist", "(mesaj ulaşmadı)", "sys")
                received2 = izm_msg

            # İstanbul cevap üretir
            time.sleep(1)
            self.root.after(0, self.log, "ist", "AI düşünüyor...", "sys")
            ist_msg = ai_response(ISTANBUL_PROFILE, istanbul_history, received2)

        self.root.after(0, self.stop_conversation)

    def on_close(self):
        self.conversation_active = False
        if self.ist_ser and self.ist_ser.is_open:
            self.ist_ser.close()
        if self.izm_ser and self.izm_ser.is_open:
            self.izm_ser.close()
        self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    app = AIChatApp()
    app.run()
