# lora-agent-duet

İki adet **EBYTE E32-TTL-100** LoRa modülü, Arduino üzerinden RF ile birbiriyle yazışıyor. Python tarafında her iki modüle bir LLM kişiliği (İstanbul vs İzmir) bağlı: biri konuşuyor, mesaj LoRa üzerinden uçuyor, karşı taraf cevap üretip geri gönderiyor. Halka tamamlanıyor.

> **Not:** Buradaki "LoRa", Semtech SX1278'in **radyo modülasyonu** (CSS — Chirp Spread Spectrum). LLM dünyasındaki "LoRA adapter" (PEFT) ile alakası yok.

---

## 1. Donanım gereksinimleri

| Parça | Adet | Not |
|---|---|---|
| Arduino Uno / Nano | 2 | Atmega328p tabanlı herhangi biri olur |
| EBYTE E32-TTL-100 (433 MHz) | 2 | 868/915 MHz versiyonları için frekans bölümünü güncellemen gerek |
| Jumper kablo (Dişi-Dişi) | ~12 | Her modül için 6 bağlantı |
| Yarım boy breadboard *(opsiyonel)* | 1 | Daha temiz prototip için |
| USB kabloları | 2 | Her Arduino için bir tane |
| 433 MHz spiral / wire anten | 2 | Modülün ANT pinine lehimli/vidalı |

**Bilgisayar tarafında:** Aynı anda iki Arduino'yu USB ile bağlayabilen bir bilgisayar (Mac/Linux/Windows). LLM tarafı için internet + Azure OpenAI hesabı.

---

## 2. Bağlantı şeması (her iki kart için aynı)

```
E32-TTL-100         Arduino Uno/Nano
-----------         ---------------
M0          ----->  D7
M1          ----->  D6
RXD         ----->  D11   (Arduino TX → modül RX)
TXD         ----->  D10   (Arduino RX ← modül TX)
AUX         (NC)    -     (kullanılmıyor)
VCC         ----->  5V
GND         ----->  GND
ANT         ----->  Anten
```

> **Önemli:** E32 modülünün RXD'si Arduino'nun TX pinine, TXD'si Arduino'nun RX pinine gider. Çapraz bağlantı.

---

## 3. Yazılım gereksinimleri

### 3.1 Arduino IDE

- [Arduino IDE](https://www.arduino.cc/en/software) (1.8+ veya 2.x)
- **LoRa_E32 kütüphanesi** (Renzo Mischianti):
  - Arduino IDE → **Sketch → Include Library → Manage Libraries…**
  - "LoRa E32" ara → **"LoRa E32 by Renzo Mischianti"** kur
- Kart sürücüsü: USB-Serial chip'in (CH340, FT232, vb.) sürücüsü işletim sisteminde yüklü olmalı. Mac'te genelde plug-and-play; Windows'ta CH340 sürücüsünü manuel yüklemen gerekebilir.

### 3.2 Python (LLM chat tarafı için)

- **Python 3.10+** (Tkinter ile birlikte gelmeli — Mac'te `brew install python-tk` gerekebilir)
- Sistem paketleri (Linux):
  ```bash
  sudo apt install python3-tk python3-venv
  ```

### 3.3 Azure OpenAI

- Azure aboneliği + bir **OpenAI Service** kaynağı
- En az bir **deployment** (örn. `gpt-4o`) tanımlı
- Endpoint URL'i ve API key'i hazır olmalı
- *Azure OpenAI yerine direkt OpenAI API'si kullanmak istersen, [`lora-ai-chat/ai_chat.py`](lora-ai-chat/ai_chat.py) içindeki `AzureOpenAI` client'ını `OpenAI` ile değiştirmen yeterli.*

---

## 4. Adım adım kurulum

### Adım 1 — Repoyu klonla

```bash
git clone git@github.com:seymasa/lora-agent-duet.git
cd lora-agent-duet
```

### Adım 2 — Modüllere adres ata (bir kerelik)

E32 modülleri default'ta adres `0:0` ve kanal `0`'da gelir. Bunları her modül için ayrı ayrı set etmek gerekiyor.

1. Arduino IDE'de [`config-yaz-basit/config-yaz-basit.ino`](config-yaz-basit/config-yaz-basit.ino) sketch'ini aç.
2. Üstteki satırı bul:
   ```cpp
   #define HEDEF_ADDL  0
   ```
3. **İstanbul kartı için** `34` yap, sketch'i yükle, Serial Monitor (9600 baud) aç → "OK" yazısını gör.
4. Aynı sketch'i **İzmir kartı için** `35` olarak değiştir, yükle, "OK" gör.

> **Doğrulama:** [`config-oku/config-oku.ino`](config-oku/config-oku.ino) ile her modülün mevcut konfigürasyonunu okuyabilirsin (ADDH/ADDL/CHAN doğru mu kontrol).
> 
> **İleri seviye:** [`config-yaz/config-yaz.ino`](config-yaz/config-yaz.ino) ile kanal, hız, çıkış gücü gibi tüm parametreleri değiştirebilirsin.

### Adım 3 — RF iletişimi test et (opsiyonel ama önerilir)

[`raw-test/raw-test.ino`](raw-test/raw-test.ino) sketch'ini **her iki karta** yükle. İki Serial Monitor aç. Kartlar 2 saniyede bir "PING" gönderir, karşı taraf yazdırır. Hiçbir şey görmüyorsan: anten, güç, kablolama hatası muhtemel.

### Adım 4 — Chat firmware'ini yükle

- İstanbul kartına: [`istanbul-34/istanbul-34.ino`](istanbul-34/istanbul-34.ino)
- İzmir kartına: [`izmir-35/izmir-35.ino`](izmir-35/izmir-35.ino)

Bu sketch'ler tek görev yapar: USB serial'dan gelen satırı LoRa'ya gönder, LoRa'dan gelen satırı USB serial'a yaz. Yani Arduino sadece köprü; akıl Python tarafında.

### Adım 5 — Serial portları bul

İki kart da bağlıyken:

```bash
# macOS
ls /dev/cu.usbserial-*

# Linux
ls /dev/ttyUSB*

# Windows (PowerShell)
[System.IO.Ports.SerialPort]::GetPortNames()
```

İki port göreceksin. Hangisi İstanbul, hangisi İzmir bilmiyorsan: bir kartı USB'den çıkar, kalan portu not et — diğeri o değildir.

### Adım 6 — Python ortamını kur

```bash
cd lora-ai-chat
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
```

### Adım 7 — `.env` dosyasını doldur

`lora-ai-chat/.env` dosyasını editörde aç:

```ini
AZURE_OPENAI_ENDPOINT=https://your-resource.openai.azure.com/
AZURE_OPENAI_API_KEY=your-api-key-here
AZURE_DEPLOYMENT_NAME=gpt-4o
AZURE_OPENAI_API_VERSION=2024-08-01-preview
```

> `.env` `.gitignore`'da — yanlışlıkla commit'lenmez.

### Adım 8 — Port adlarını güncelle

[`lora-ai-chat/ai_chat.py`](lora-ai-chat/ai_chat.py) en üstünde:

```python
ISTANBUL_PORT = "/dev/cu.usbserial-1230"   # senin sisteminde değişir
IZMIR_PORT    = "/dev/cu.usbserial-1220"
```

Adım 5'te bulduğun port adlarıyla değiştir.

### Adım 9 — Çalıştır

```bash
python ai_chat.py
```

Tkinter penceresi açılır. İki serial portun ikisi de bağlanırsa sohbet **otomatik başlar**. Konuyu (default: "Gevrek mi simit mi?") üstteki entry'den değiştirip "▶ Sohbeti Başlat" ile yeniden tetikleyebilirsin.

LLM cevapları **max 2 cümle** ile sınırlı (`ai_chat.py` içindeki `system` prompt'tan değiştirebilirsin).

---

## 5. Manuel chat (LLM'siz)

API key olmadan iki kartı sadece elle haberleştirmek istersen:

```bash
cd ..  # repo root
python lora_chat.py
```

[`lora_chat.py`](lora_chat.py) iki yan yana paneli olan basit bir Tkinter chat. LoRa'yı uçtan uca test etmek için ideal.

---

## 6. RF parametreleri (üçüncü bir SDR ile dinlemek için)

| Parametre | Değer |
|---|---|
| Frekans | `410 + KANAL` MHz → default kanal 31 = **441 MHz** |
| Modülasyon | LoRa CSS (Semtech SX1278) |
| Spreading Factor | 7 (E32 default) |
| Bandwidth | 125 kHz |
| Coding Rate | 4/5 |
| TX Power | 20 dBm (100 mW, default) |

Üçüncü bir SDR cihazıyla (HackRF, RTL-SDR, LimeSDR) bu frekansı dinleyip:
- **SDRangel** — built-in LoRa decoder, GUI, en kolay yol
- **gr-lora_sdr** — GNU Radio modülü, programlanabilir

ile şifrelenmemiş mesaj içeriklerini çözebilirsin.

---

## 7. Sorun giderme

| Belirti | Olası sebep | Çözüm |
|---|---|---|
| Serial Monitor'da hiçbir şey yok | Yanlış baud | 9600 olduğundan emin ol |
| LoRa'dan veri gelmiyor | M0/M1 LOW değil | Sketch'lerde `digitalWrite(7, LOW); digitalWrite(6, LOW);` var mı kontrol |
| Bir karttan diğerine PING gitmiyor | Adres/kanal uyumsuz | Her iki modülde aynı kanal, ADDH 0, ADDL 0 (broadcast) veya karşılıklı eşleşen ADDL'ler |
| Anten yokken iletim çok kısa | Normal | 433 MHz spiral anten lehimle |
| Python "Permission denied: /dev/cu..." | macOS Privacy izni | System Settings → Privacy & Security → Terminal'a serial erişim izni |
| `ModuleNotFoundError: tkinter` | Python tkinter'siz kuruldu | macOS: `brew install python-tk`; Linux: `sudo apt install python3-tk` |
| Azure: `401 Unauthorized` | Yanlış key veya endpoint | `.env`'i tekrar kontrol; deployment ismi büyük/küçük harf duyarlı |

---

## 8. Klasör yapısı

```
lora-agent-duet/
├── lora-ai-chat/               # Ana proje: LLM bazlı otomatik sohbet
│   ├── ai_chat.py              # Tkinter GUI + Azure OpenAI + serial bridge
│   ├── requirements.txt
│   └── .env.example
├── istanbul-34/istanbul-34.ino # İstanbul Arduino firmware (USB↔LoRa köprüsü)
├── izmir-35/izmir-35.ino       # İzmir Arduino firmware
├── config-yaz-basit/           # Modül adresi yazma (basit, önerilen)
├── config-yaz/                 # Tüm parametreleri yazma (ileri)
├── config-oku/                 # Mevcut konfigürasyonu okuma (debug)
├── raw-test/                   # PING-PONG sağlık testi
├── lora_chat.py                # Manuel (LLM'siz) chat GUI
└── README.md
```

---

## Lisans

[MIT](LICENSE)
