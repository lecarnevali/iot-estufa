/*
 * PEL220 - mini estufa - TESTE da fita de LED (WS2812B, 5 LEDs)
 *
 * Ligacao:  fita 5V  -> VIN da placa (5 V do USB)
 *           fita GND -> GND
 *           fita DO/DIN -> ESP8266: D8 (GPIO15)  |  ESP32: D13 (GPIO 13)
 * Use a ponta da fita com a seta saindo do conector (entrada de dados, DIN).
 * Se piscar errado: resistor de 330 ohm em serie no fio de dados.
 *
 * Sozinho, passa por: vermelho, verde, azul, branco, roxo de cultivo e arco-iris.
 * Pelo Serial Monitor (115200, "Nova linha"): digite  255,0,180  para fixar uma cor,
 * "auto" para voltar a sequencia, "off" para apagar, "b 40" para brilho (0-255).
 * Biblioteca: Adafruit NeoPixel.
 */
#include <Adafruit_NeoPixel.h>

#if defined(ESP8266)
const int PINO_FITA = 15;   // D8
#else
const int PINO_FITA = 13;   // D13
#endif
const int N_LEDS = 35;

Adafruit_NeoPixel fita(N_LEDS, PINO_FITA, NEO_GRB + NEO_KHZ800);
bool automatico = true;
int passo = 0;
uint32_t prox = 0;

void cor(uint8_t r, uint8_t g, uint8_t b) {
  for (int i = 0; i < N_LEDS; i++) fita.setPixelColor(i, fita.Color(r, g, b));
  fita.show();
  Serial.printf("cor %d,%d,%d\n", r, g, b);
}

void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println("\n=== teste fita LED: 1 s por cor; digite R,G,B / auto / off / b N ===");
  fita.begin();
  fita.setBrightness(255);
  fita.show();
}

void loop() {
  if (Serial.available()) {
    String l = Serial.readStringUntil('\n');
    l.trim();
    int r, g, b;
    if (l == "auto") automatico = true;
    else if (l == "off") { automatico = false; cor(0, 0, 0); }
    else if (l.startsWith("b ")) { fita.setBrightness(l.substring(2).toInt()); fita.show(); Serial.println("brilho " + l.substring(2)); }
    else if (sscanf(l.c_str(), "%d,%d,%d", &r, &g, &b) == 3) { automatico = false; cor(r, g, b); }
  }
  if (!automatico || millis() < prox) return;
  prox = millis() + 1000;
  switch (passo++ % 7) {
    case 0: cor(255, 0, 0); break;
    case 1: cor(0, 255, 0); break;
    case 2: cor(0, 0, 255); break;
    case 3: cor(255, 255, 255); break;
    case 4: cor(255, 0, 180); break;
    case 5: cor(255, 180, 120); break;
    case 6:                                   // arco-iris: cada LED de uma cor
      for (int i = 0; i < N_LEDS; i++) fita.setPixelColor(i, fita.ColorHSV(i * 65535L / N_LEDS));
      fita.show();
      Serial.println("arco-iris");
      break;
  }
}
