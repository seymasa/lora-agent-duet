// ISTANBUL - CHAT (cift yonlu)
#include <SoftwareSerial.h>
SoftwareSerial lora(10, 11);
String buf = "";

void setup() {
  Serial.begin(9600);
  lora.begin(9600);
  pinMode(7, OUTPUT); digitalWrite(7, LOW);  // M0
  pinMode(6, OUTPUT); digitalWrite(6, LOW);  // M1
  delay(1000);
  Serial.println(F("=== ISTANBUL CHAT ==="));
}

void loop() {
  // LoRa'dan gelen -> ekrana yaz
  while (lora.available()) {
    Serial.write(lora.read());
  }

  // Kullanicidan gelen -> LoRa'ya gonder
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      if (buf.length() > 0) {
        lora.println(buf);
        Serial.print(F("[GONDERDIM] "));
        Serial.println(buf);
        buf = "";
      }
    } else if (c != '\r') {
      buf += c;
    }
  }
}
