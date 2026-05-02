/*
 * E32 Config Yazici
 * M0=D7, M1=D6
 * ADDL ve modu asagidan degistir
 */

#include "LoRa_E32.h"
#include <SoftwareSerial.h>

// ===== DEGISTIR: Istanbul=34, Izmir=35 =====
#define HEDEF_ADDL  0
// ============================================

SoftwareSerial mySerial(10, 11);
LoRa_E32 e32ttl(&mySerial, -1, 7, 6);

bool done = false;

void setup() {
  Serial.begin(9600);
  delay(1000);
  e32ttl.begin();
  delay(2000);
}

void loop() {
  if (done) return;
  done = true;

  ResponseStructContainer c = e32ttl.getConfiguration();
  Configuration config = *(Configuration*)c.data;
  Serial.print(F("Onceki: ADDL=")); Serial.print(config.ADDL);
  Serial.print(F(" CHAN=")); Serial.println(config.CHAN);

  config.ADDH = 0;
  config.ADDL = HEDEF_ADDL;
  config.CHAN = 0;
  config.SPED.uartBaudRate = UART_BPS_9600;
  config.SPED.airDataRate = AIR_DATA_RATE_010_24;
  config.SPED.uartParity = MODE_00_8N1;
  config.OPTION.fixedTransmission = FT_TRANSPARENT_TRANSMISSION;
  config.OPTION.wirelessWakeupTime = WAKE_UP_250;
  config.OPTION.ioDriveMode = IO_D_MODE_PUSH_PULLS_PULL_UPS;
  config.OPTION.transmissionPower = POWER_20;

  ResponseStatus rs = e32ttl.setConfiguration(config, WRITE_CFG_PWR_DWN_SAVE);
  Serial.print(F("Yazma: ")); Serial.println(rs.getResponseDescription());
  c.close();

  delay(1000);
  ResponseStructContainer c2 = e32ttl.getConfiguration();
  Configuration v = *(Configuration*)c2.data;
  Serial.print(F("Yeni: ADDL=")); Serial.print(v.ADDL);
  Serial.print(F(" CHAN=")); Serial.print(v.CHAN);
  Serial.print(F(" Fixed=")); Serial.println(v.OPTION.fixedTransmission);
  c2.close();
  Serial.println(F("TAMAM"));
}
