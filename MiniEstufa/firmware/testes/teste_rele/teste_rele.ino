/*
 * PEL220 - Mini estufa - bomba no rele 1 (HW-316), dose de agua por comando
 * IN1 no GPIO 23 (D23). Placa ativa em LOW: IN em LOW = rele liga (LED da placa acende).
 * Nao usar D12: o modulo puxa o IN para cima, o ESP32 le D12 alto na partida, liga a flash
 * em 1,8 V e nao da boot ("invalid header: 0xffffffff", boot:0x33).
 *
 * Cada "on" joga UMA dose (padrao 250 mL) e desliga sozinho. Modo auto: 3 s depois de ligar
 * a placa, joga uma dose so; depois so por comando.
 *
 * Serial Monitor 115200, "Nova linha":
 *   on          uma dose
 *   off         para a bomba na hora
 *   dose 250    muda a dose (mL, 50 a 500)
 *   auto / manual   liga ou desliga a dose automatica na partida
 *   cal         liga a bomba 10 s num copo medidor
 *   vazao 320   informa quantos mL sairam no "cal" -> ajusta o tempo da dose
 * Dose, vazao e modo ficam gravados (nao perdem ao desligar).
 *
 * Rele 2 (IN2 no GPIO 15 / D15): ventoinhas + Peltier juntos, ciclo 10 s ligado / 5 s desligado.
 *   ciclo on / ciclo off    liga ou para o ciclo (comeca ligado)
 * D15 em nivel alto na partida e o normal do ESP32, entao o modulo puxando para cima nao atrapalha.
 *
 * Alimentacao do modulo: VCC no VIN (5 V da USB), nao no 3V3.
 */
#include <Preferences.h>

const int P_RELE = 23;
const int P_RELE2 = 15;                   // ventoinhas + Peltier
const uint32_t CICLO_ON_MS = 10000, CICLO_OFF_MS = 5000;
bool ciclo = true, r2 = false;
uint32_t r2Troca = 0;

void rele2(bool on) {
  r2 = on;
  digitalWrite(P_RELE2, on ? LOW : HIGH);
  r2Troca = millis();
  Serial.printf("FANS + PELTIER %s\n", on ? "LIGADOS (10 s)" : "DESLIGADOS (5 s)");
}

const int LIGA = LOW, DESLIGA = HIGH;     // ativo em LOW
const uint32_t MAX_LIGADA_MS = 15000;     // seguranca: nunca mais que 15 s seguidos
const uint32_t ESPERA_AUTO_MS = 3000;

Preferences pref;
float doseMl = 250;        // mL por "on"
float vazaoMlS = 50;       // mL/s da bomba (sem calibrar: chute de bomba 12 V pequena)
bool autoModo = true, autoFeito = false;
uint32_t ligadaAte = 0;
bool ligada = false;
String linha;

void bomba(uint32_t ms, const char *motivo) {
  ms = min(ms, MAX_LIGADA_MS);
  digitalWrite(P_RELE, LIGA);
  ligada = true;
  ligadaAte = millis() + ms;
  Serial.printf("BOMBA LIGADA (%s) por %.1f s\n", motivo, ms / 1000.0);
}

void pararBomba(const char *motivo) {
  digitalWrite(P_RELE, DESLIGA);
  if (ligada) Serial.printf("BOMBA DESLIGADA (%s)\n", motivo);
  ligada = false;
}

uint32_t tempoDose() { return (uint32_t)(1000.0 * doseMl / vazaoMlS); }

void dose(const char *motivo) {
  bomba(tempoDose(), motivo);
  Serial.printf("  dose %.0f mL, vazao %.1f mL/s\n", doseMl, vazaoMlS);
}

void mostrar() {
  Serial.printf("dose %.0f mL | vazao %.1f mL/s | tempo da dose %.1f s | modo %s\n",
                doseMl, vazaoMlS, tempoDose() / 1000.0, autoModo ? "auto (dose 3 s apos ligar)" : "manual");
}

void setup() {
  digitalWrite(P_RELE, DESLIGA);   // comeca desligado, sem estalo na partida
  pinMode(P_RELE, OUTPUT);
  digitalWrite(P_RELE2, HIGH);
  pinMode(P_RELE2, OUTPUT);
  Serial.begin(115200);
  delay(300);
  pref.begin("bomba", false);
  doseMl = pref.getFloat("dose", 250);
  vazaoMlS = pref.getFloat("vazao", 50);
  autoModo = pref.getBool("auto", true);
  Serial.println("\n=== rele 1 bomba (GPIO 23) | rele 2 fans + Peltier (GPIO 15) ===");
  mostrar();
  Serial.println("comandos: on | off | dose N | auto | manual | cal | vazao N | ciclo on | ciclo off");
  rele2(true);
}

void comando(String c) {
  c.trim(); c.toLowerCase();
  if (c == "on") dose("comando");
  else if (c == "off") pararBomba("comando");
  else if (c == "auto" || c == "manual") { autoModo = (c == "auto"); pref.putBool("auto", autoModo); mostrar(); }
  else if (c.startsWith("dose ")) {
    doseMl = constrain(c.substring(5).toFloat(), 50, 500); pref.putFloat("dose", doseMl); mostrar();
  } else if (c == "ciclo on") { ciclo = true; rele2(true); }
  else if (c == "ciclo off") { ciclo = false; rele2(false); Serial.println("ciclo parado"); }
  else if (c == "cal") {
    Serial.println("CALIBRAR: bomba 10 s num copo medidor; depois digite: vazao <mL que sairam>");
    bomba(10000, "calibracao");
  } else if (c.startsWith("vazao ")) {
    float ml = c.substring(6).toFloat();
    if (ml > 0) { vazaoMlS = ml / 10.0; pref.putFloat("vazao", vazaoMlS); mostrar(); }
  } else if (c.length()) Serial.println("? comandos: on | off | dose N | auto | manual | cal | vazao N | ciclo on | ciclo off");
}

void loop() {
  while (Serial.available()) {
    char ch = Serial.read();
    if (ch == '\n' || ch == '\r') { comando(linha); linha = ""; }
    else if (linha.length() < 40) linha += ch;
  }
  if (autoModo && !autoFeito && millis() >= ESPERA_AUTO_MS) { autoFeito = true; dose("auto, 3 s apos ligar"); }
  if (ciclo && millis() - r2Troca >= (r2 ? CICLO_ON_MS : CICLO_OFF_MS)) rele2(!r2);
  if (ligada && (int32_t)(millis() - ligadaAte) >= 0) pararBomba("fim da dose");
}
