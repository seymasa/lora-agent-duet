/*
 * E32 Konfigurasyon Yazici & Dogrulayici
 * Fixaj Kontrol V1.33
 * M0=D7, M1=D6 (tahmin - kart etiketlerinden)
 * AUX pin'i de deneniyor: D2, D3, D4, D5
 *
 * KULLANIM: Yükle, Serial Monitor aç, sonucu oku.
 * Adres ve kanal parametrelerini asagida degistir.
 */

#include "LoRa_E32.h"
#include <SoftwareSerial.h>

// ===== BURAYA MODULE GORE DEGISTIR =====
#define HEDEF_ADDL   35    // Istanbul=34, Izmir=35  <-- DEGISTIR
#define HEDEF_CHAN    31    // Her iki modul ayni kanal
// ========================================

#define M0_PIN  7
#define M1_PIN  6

SoftwareSerial mySerial(10, 11);
// AUX pini olmadan, sadece M0 ve M1 ile
LoRa_E32 e32ttl(&mySerial, -1, M0_PIN, M1_PIN);

void printConfig(const char* baslik) {
  ResponseStructContainer c = e32ttl.getConfiguration();
  Configuration config = *(Configuration*)c.data;

  Serial.println(baslik);
  Serial.print(F("  Status : ")); Serial.println(c.status.getResponseDescription());
  Serial.print(F("  ADDH   : ")); Serial.println(config.ADDH);
  Serial.print(F("  ADDL   : ")); Serial.println(config.ADDL);
  Serial.print(F("  CHAN   : ")); Serial.println(config.CHAN);
  Serial.print(F("  Baud   : "));
  switch(config.SPED.uartBaudRate) {
    case 0: Serial.println(F("1200")); break;
    case 1: Serial.println(F("2400")); break;
    case 2: Serial.println(F("4800")); break;
    case 3: Serial.println(F("9600")); break;
    case 4: Serial.println(F("19200")); break;
    case 5: Serial.println(F("38400")); break;
    case 6: Serial.println(F("57600")); break;
    case 7: Serial.println(F("115200")); break;
  }
  Serial.print(F("  AirRate: "));
  switch(config.SPED.airDataRate) {
    case 0: Serial.println(F("0.3k")); break;
    case 1: Serial.println(F("1.2k")); break;
    case 2: Serial.println(F("2.4k")); break;
    case 3: Serial.println(F("4.8k")); break;
    case 4: Serial.println(F("9.6k")); break;
    case 5: Serial.println(F("19.2k")); break;
  }
  Serial.print(F("  TxMode : "));
  Serial.println(config.OPTION.fixedTransmission == 0 ? F("Transparent") : F("Fixed"));
  Serial.print(F("  TxPower: "));
  switch(config.OPTION.transmissionPower) {
    case 0: Serial.println(F("20dBm")); break;
    case 1: Serial.println(F("17dBm")); break;
    case 2: Serial.println(F("14dBm")); break;
    case 3: Serial.println(F("10dBm")); break;
  }
  c.close();
}

void setup() {
  Serial.begin(9600);
  delay(500);
  e32ttl.begin();
  delay(1000);

  Serial.println(F("=== E32 KONFIGURASYON YAZICI ==="));
  Serial.print(F("Hedef ADDL: ")); Serial.println(HEDEF_ADDL);
  Serial.print(F("Hedef CHAN: ")); Serial.println(HEDEF_CHAN);
  Serial.println();

  // Onceki durumu oku
  printConfig("--- ONCEKI AYARLAR ---");
  Serial.println();

  // Yeni konfigürasyon yaz
  Serial.println(F("Konfigurasyon yaziliyor..."));

  ResponseStructContainer c = e32ttl.getConfiguration();
  Configuration config = *(Configuration*)c.data;

  config.ADDH = 0;
  config.ADDL = HEDEF_ADDL;
  config.CHAN = HEDEF_CHAN;
  config.SPED.uartBaudRate = UART_BPS_9600;
  config.SPED.airDataRate = AIR_DATA_RATE_010_24;
  config.SPED.uartParity = MODE_00_8N1;
  config.OPTION.fixedTransmission = FT_TRANSPARENT_TRANSMISSION;
  config.OPTION.wirelessWakeupTime = WAKE_UP_250;
  config.OPTION.ioDriveMode = IO_D_MODE_PUSH_PULLS_PULL_UPS;
  config.OPTION.transmissionPower = POWER_20;

  ResponseStatus rs = e32ttl.setConfiguration(config, WRITE_CFG_PWR_DWN_SAVE);
  Serial.print(F("Yazma sonucu: "));
  Serial.println(rs.getResponseDescription());
  c.close();

  Serial.println();
  delay(1000);

  // Dogrulama icin tekrar oku
  printConfig("--- YENI AYARLAR (DOGRULAMA) ---");

  Serial.println();
  Serial.println(F("=== BITTI ==="));
}

void loop() {}
