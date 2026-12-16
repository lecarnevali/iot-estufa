// Teste dos sensores: DHT22 no GPIO4 (D4) e solo capacitivo no GPIO34.
// Rele IN2 (GPIO2) liga Peltier + fans ao iniciar; desliga com "off" ou apos 15 min.
// DHT a cada 2,5 s, solo a cada 100 ms; imprime a media de cada janela de 10 s (115200).
#include <DHT.h>
#include "driver/rtc_io.h"
#include <Adafruit_NeoPixel.h>
const int P_FITA = 13, N_LEDS = 30;   // fita WS2812B: dados no D13
Adafruit_NeoPixel fita(N_LEDS, P_FITA, NEO_RGB + NEO_KHZ800);
const int P_DHT = 4, P_SOLO = 32;   // YL (2 pinos): OUT no D32 com pull-up interno, GND no GND
const int P_PELTIER = 26, P_BOMBA = 25;   // IN1 = D25 (bomba), IN2 = D26 (Peltier + fans)   // reles HW-316: LOW liga, pino solto desliga
const unsigned long MAX_PELTIER_MS = 15UL * 60 * 1000;   // seguranca: desliga sozinho em 15 min
bool peltier = false; unsigned long tPeltier = 0;

// Rele com VCC em 5 V: HIGH de 3,3 V nao apaga o optoacoplador. Liga = OUTPUT LOW; desliga = pino solto (INPUT).
void rele(int pino, bool on) {
  if (on) { digitalWrite(pino, LOW); pinMode(pino, OUTPUT); }
  else pinMode(pino, INPUT);
}

void setPeltier(bool on) {
  peltier = on; tPeltier = millis();
  rele(P_PELTIER, on);
  Serial.println(on ? ">> PELTIER + FANS LIGADOS" : ">> PELTIER + FANS DESLIGADOS");
}
const int SOLO_SECO = 4065, SOLO_MOLHADO = 760;   // calibrado em 16/12: YL no ar = 4065; na terra encharcada = 760
DHT dht(P_DHT, DHT22);

float somaT = 0, somaH = 0; int nDht = 0, falhas = 0;
long somaSolo = 0; int nSolo = 0;
unsigned long tDht = 0, tSolo = 0, tJanela = 0;

void setup() {
  Serial.begin(115200);
  delay(500);
  rele(P_BOMBA, false);
  rele(P_PELTIER, false);
  fita.begin(); fita.setBrightness(150);
  for (int i = 0; i < N_LEDS; i++) fita.setPixelColor(i, fita.Color(255, 0, 120));   // rosa (vermelho + azul)
  fita.show();
  dht.begin();
  analogReadResolution(12);
  pinMode(P_SOLO, INPUT_PULLUP);   // sem VCC no sensor: o pull-up faz o divisor com a terra
  Serial.println("\n== TESTE SENSORES: media de 10 s ==");
  tJanela = millis();
  setPeltier(true);   // serial: "on" / "off"
}

void loop() {
  unsigned long agora = millis();
  if (Serial.available()) {
    String c = Serial.readStringUntil('\n'); c.trim();
    if (c == "on") setPeltier(true); else if (c == "off") setPeltier(false);
    else if (c == "bH") { rele(P_BOMBA, true); Serial.println("BOMBA ON"); }
    else if (c == "bL") { rele(P_BOMBA, false); Serial.println("BOMBA OFF"); }
    else if (c == "pH") { rele(P_PELTIER, true); Serial.println("PELTIER ON"); }
    else if (c == "pL") { rele(P_PELTIER, false); Serial.println("PELTIER OFF"); }
  }
  if (peltier && agora - tPeltier >= MAX_PELTIER_MS) setPeltier(false);
  if (agora - tSolo >= 100) { tSolo = agora; analogRead(P_SOLO); rtc_gpio_pullup_en(GPIO_NUM_32); delayMicroseconds(200); somaSolo += analogRead(P_SOLO); nSolo++; }
  if (agora - tDht >= 2500) {
    tDht = agora;
    float t = dht.readTemperature(), h = dht.readHumidity();
    if (isnan(t) || isnan(h)) falhas++; else { somaT += t; somaH += h; nDht++; }
  }
  if (agora - tJanela >= 10000) {
    tJanela = agora;
    int adc = nSolo ? somaSolo / nSolo : 0;
    float solo = constrain(100.0 * (SOLO_SECO - adc) / (SOLO_SECO - SOLO_MOLHADO), 0, 100);
    if (nDht) Serial.printf("T = %.1f C   UR = %.1f %%   ", somaT / nDht, somaH / nDht);
    else Serial.print("DHT22 sem resposta   ");
    Serial.print(peltier ? "[PELTIER ON]  " : "[PELTIER OFF] ");
    Serial.printf("Solo = %.0f %% (ADC %d)   [DHT %d leituras, %d falhas]\n", solo, adc, nDht, falhas);
    somaT = somaH = 0; nDht = falhas = 0; somaSolo = 0; nSolo = 0;
  }
}
