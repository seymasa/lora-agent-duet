/*
 * EN BASIT TEST
 * 1) Modulu transparent mod, adres=0, kanal=0 (fabrika ayari) yapar
 * 2) Her 2 saniyede "PING" gonderir
 * 3) Gelen her byte'i yazdirir
 *
 * HER IKI KARTA DA AYNI KODU YUKLE
 * Biri gonderirken digeri alacak
 */

#include "LoRa_E32.h"
#include <SoftwareSerial.h>

SoftwareSerial mySerial(10, 11);
LoRa_E32 e32ttl(&mySerial, -1, 7, 6);  // AUX=-1, M0=D7, M1=D6

unsigned long lastSend = 0;
int sayac = 0;

void setup() {
  Serial.begin(9600);
  delay(500);
  e32ttl.begin();
  delay(1000);

  // FABRIKA AYARINA SIFIRLA
  Serial.println(F("Sifirlaniyor..."));
  ResponseStructContainer c = e32ttl.getConfiguration();
  Configuration config = *(Configuration*)c.data;

  config.ADDH = 0;
  config.ADDL = 0;     // AYNI ADRES
  config.CHAN = 0;      // AYNI KANAL (fabrika)
  config.SPED.uartBaudRate = UART_BPS_9600;
  config.SPED.airDataRate = AIR_DATA_RATE_010_24;
  config.SPED.uartParity = MODE_00_8N1;
  config.OPTION.fixedTransmission = FT_TRANSPARENT_TRANSMISSION;
  config.OPTION.wirelessWakeupTime = WAKE_UP_250;
  config.OPTION.ioDriveMode = IO_D_MODE_PUSH_PULLS_PULL_UPS;
  config.OPTION.transmissionPower = POWER_20;

  ResponseStatus rs = e32ttl.setConfiguration(config, WRITE_CFG_PWR_DWN_SAVE);
  Serial.print(F("Config: "));
  Serial.println(rs.getResponseDescription());
  c.close();

  // Dogrula
  ResponseStructContainer c2 = e32ttl.getConfiguration();
  Configuration v = *(Configuration*)c2.data;
  Serial.print(F("ADDL="));  Serial.print(v.ADDL);
  Serial.print(F(" CHAN=")); Serial.print(v.CHAN);
  Serial.print(F(" Fixed=")); Serial.println(v.OPTION.fixedTransmission);
  c2.close();

  Serial.println(F("=== HAZIR - Gonderip dinliyor ==="));
}

void loop() {
  // GONDER: her 2 saniyede
  if (millis() - lastSend > 2000) {
    lastSend = millis();
    sayac++;
    String msg = "PING" + String(sayac);
    mySerial.println(msg);  // Direkt SoftwareSerial'a yaz
    Serial.print(F("[TX] "));
    Serial.println(msg);
  }

  // DINLE: gelen her byte'i yazdir
  if (mySerial.available()) {
    String incoming = "";
    delay(50);  // Tum byte'larin gelmesini bekle
    while (mySerial.available()) {
      char c = mySerial.read();
      if (c >= 32 && c <= 126) {
        incoming += c;
      }
    }
    if (incoming.length() > 0) {
      Serial.print(F("[RX] "));
      Serial.println(incoming);
    }
  }
}
