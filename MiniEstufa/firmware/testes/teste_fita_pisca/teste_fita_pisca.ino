/*
 * PEL220 - mini estufa - TESTE: fita de LED acende 5 s e apaga 5 s (cor de cultivo 255,0,120)
 * Dados da fita: ESP32 D13 | ESP8266 D8. Serial 115200 mostra cada troca.
 */
#include <Adafruit_NeoPixel.h>

#if defined(ESP8266)
const int PINO_FITA = 15;   // D8
#else
const int PINO_FITA = 13;   // D13
#endif
const int N_LEDS = 30;
Adafruit_NeoPixel fita(N_LEDS, PINO_FITA, NEO_GRB + NEO_KHZ800);

void cor(uint8_t r, uint8_t g, uint8_t b) {
  for (int i = 0; i < N_LEDS; i++) fita.setPixelColor(i, fita.Color(r, g, b));
  fita.show();
}

void setup() {
  Serial.begin(115200);
  fita.begin();
  fita.setBrightness(255);
}

void loop() {
  cor(255, 0, 120); Serial.println("LIGA");  delay(5000);
  cor(0, 0, 0);     Serial.println("APAGA"); delay(5000);
}
