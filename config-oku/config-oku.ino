/*
 * E32 Konfigurasyon Okuyucu
 * Moduldeki mevcut ayarlari seri porta yazdirir
 */

#include "LoRa_E32.h"
#include <SoftwareSerial.h>

SoftwareSerial mySerial(10, 11);
LoRa_E32 e32ttl(&mySerial);

void setup() {
  Serial.begin(9600);
  delay(500);
  e32ttl.begin();
  delay(1000);

  Serial.println(F("=== E32 KONFIGURASYON OKUYUCU ==="));

  ResponseStructContainer c = e32ttl.getConfiguration();
  Configuration config = *(Configuration*)c.data;

  Serial.print(F("Status: "));
  Serial.println(c.status.getResponseDescription());

  Serial.println(F("--- MODUL AYARLARI ---"));
  Serial.print(F("ADDH   : ")); Serial.println(config.ADDH);
  Serial.print(F("ADDL   : ")); Serial.println(config.ADDL);
  Serial.print(F("CHAN   : ")); Serial.println(config.CHAN);

  Serial.print(F("Baud   : "));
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

  Serial.print(F("AirRate: "));
  switch(config.SPED.airDataRate) {
    case 0: Serial.println(F("0.3k")); break;
    case 1: Serial.println(F("1.2k")); break;
    case 2: Serial.println(F("2.4k")); break;
    case 3: Serial.println(F("4.8k")); break;
    case 4: Serial.println(F("9.6k")); break;
    case 5: Serial.println(F("19.2k")); break;
  }

  Serial.print(F("TxMode : "));
  if (config.OPTION.fixedTransmission == 0)
    Serial.println(F("Transparent"));
  else
    Serial.println(F("Fixed"));

  Serial.print(F("TxPower: "));
  switch(config.OPTION.transmissionPower) {
    case 0: Serial.println(F("20dBm")); break;
    case 1: Serial.println(F("17dBm")); break;
    case 2: Serial.println(F("14dBm")); break;
    case 3: Serial.println(F("10dBm")); break;
  }

  c.close();
  Serial.println(F("=== BITTI ==="));
}

void loop() {}
