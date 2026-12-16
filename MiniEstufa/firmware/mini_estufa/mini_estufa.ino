/*
 * PEL220 - IoT e Gemeos Digitais - Projeto mini estufa com Peltier
 * Firmware unico para ESP8266 (NodeMCU, em casa) e ESP32 (DevKit, no lab).
 *
 * Fala com o IoT Agent JSON pelo Mosquitto, um "dispositivo" por sensor/atuador:
 *   medidas    /json/miniestufa/<dev>/attrs    dhtin {t,h}  solo {m,a}
 *              (so ha um DHT22, dentro da caixa; o tempo de fora vem do Open-Meteo no servidor)
 *                                              peltier {p}  fan {s}  bomba {s}  led {c}
 *   comandos   /miniestufa/<dev>/cmd           peltier {"pwm": 40} {"off": ""}
 *                                              fan {"on": ""} {"off": ""}
 *                                              bomba {"regar": 3} {"off": ""}
 *                                              led {"cor": "255,0,180"} {"off": ""}
 *   resultado  /json/miniestufa/<dev>/cmdexe
 *
 * Peltier: o comando vem de -100 a 100 (% do maximo). O sinal so diz se o controle quer
 * aquecer ou resfriar: o sentido de verdade e o dos fios (trocados a mao). PWM limitado
 * em PELTIER_MAX. Seguranca local: DHT22 sem resposta desliga; ventoinhas ligam junto;
 * bomba no maximo 5 s por comando; acima de 45 degC dentro, Peltier desliga.
 *
 * SIMULAR 1: sensor que nao responder vira valor simulado (mesma fisica da esp_simulada).
 * Wi-Fi e IP do PC ficam em segredos.h (copiar de segredos.h.exemplo).
 *
 * LIGACAO: 0 = Wi-Fi direto no Mosquitto
 *          1 = cabo USB no PC (plataforma/ponte_serial.py)
 *          2 = ESP-NOW ate a ESP32 gateway (firmware/gateway_espnow), que fica no USB do PC
 *              com a ponte_serial.py. So ESP32. Nao precisa de roteador nem senha de Wi-Fi.
 */

#if defined(ESP8266)
  #include <ESP8266WiFi.h>
#else
  #include <WiFi.h>
  #include <esp_now.h>
  #include <esp_wifi.h>
#endif
#include <PubSubClient.h>
#include <DHT.h>
#include <Adafruit_NeoPixel.h>
#include "segredos.h"
#if !defined(ESP8266)
  #include "driver/rtc_io.h"
#endif

// --- 1. Configuracao ----------------------------------------------------------
#define SIMULAR 1          // sensor sem resposta vira valor simulado
#define SOLO_LIGADO 1      // sensor de solo resistivo (YL, 2 pinos) no D32
#define LIGACAO 2          // 0 = Wi-Fi, 1 = cabo USB, 2 = ESP-NOW ate a gateway (ver cabecalho)
#define CANAL_ESPNOW 1     // igual ao da gateway
#define RELES 1            // 1 = placa de reles HW-316: Peltier + ventoinhas no mesmo rele (ver saida())
                           // 0 = MOSFETs (Peltier por PWM, ventoinha separada)
#if LIGACAO == 2 && defined(ESP8266)
  #error "ESP-NOW so no ESP32: use LIGACAO 0 ou 1 no ESP8266"
#endif
static const char *CHAVE = "miniestufa";
static const uint32_t INTERVALO_MS = 5000;   // DHT22 pede >= 2 s
static const int PELTIER_MAX = 40;           // % de PWM no maximo (12 V / ~2 ohm: ~2,4 A a 40 %)
static const uint32_t TIMEOUT_PELTIER_MS = 0;   // 0 = sem limite: fica ligado ate o comando de desligar
static const float T_CORTE = 45.0;

#if defined(ESP8266)            // numeros de GPIO (servem em qualquer placa); na NodeMCU/Wemos e o Dx do comentario
  const int P_DHT_IN = 14, P_SOLO = A0;                   // D5, A0
  const int P_PELTIER = 5, P_FAN = 4, P_BOMBA = 13;       // D1, D2, D7
  const int P_FITA = 15;                                  // D8: dados da fita WS2812B (30 LEDs)
  const int ADC_MAX = 1023;
  const int P_LED = 2, LED_ON = LOW;                     // LED azul da placa (GPIO2/D4), acende em LOW
  const int SOLO_SECO = 800, SOLO_MOLHADO = 400;   // calibrar: leitura no ar e na agua
#else                           // ESP32 DevKit
  const int P_DHT_IN = 4, P_SOLO = 32;                 // 32: ADC1 com pull-up interno (sensor de 2 pinos)
  #if RELES
  const int P_PELTIER = 26, P_FAN = 26, P_BOMBA = 25;     // IN2 (D26) Peltier + ventoinhas, IN1 (D25) bomba
  #else                                                   // nao usar D12 com o modulo de reles: trava o boot
  const int P_PELTIER = 25, P_FAN = 26, P_BOMBA = 27;
  #endif
  const int P_FITA = 13;                                  // dados da fita WS2812B (D13)
  const int ADC_MAX = 4095;
  const int P_LED = 2, LED_ON = HIGH;                    // LED azul da DevKit
  const int SOLO_SECO = 4065, SOLO_MOLHADO = 760;   // calibrado em 16/12/2026: no ar 4065, terra encharcada 760
#endif

WiFiClient rede;
PubSubClient mqtt(rede);
DHT dhtIn(P_DHT_IN, DHT22);
const int N_LEDS = 30;
Adafruit_NeoPixel fita(N_LEDS, P_FITA, NEO_GRB + NEO_KHZ800);
const int BRILHO_FITA = 60;   // luz so acende e apaga (branca); 30 LEDs a 60/255 ficam em ~0,4 A

// --- 2. Atuadores -------------------------------------------------------------
int peltier = 0;                 // -100..100, como recebido
uint32_t ultCmdPeltier = 0;
bool fan = false;
uint32_t bombaAte = 0;
int cor[3] = {0, 0, 0};

// Liga/desliga uma saida digital.
// Reles HW-316 com VCC em 5 V: o HIGH de 3,3 V do ESP32 nao apaga o optoacoplador, o rele
// continua ligado. Por isso: liga = pino em LOW; desliga = pino solto (entrada, sem pull).
void saida(int pino, bool on) {
#if RELES
  if (on) { digitalWrite(pino, LOW); pinMode(pino, OUTPUT); }
  else pinMode(pino, INPUT);
#else
  digitalWrite(pino, on ? HIGH : LOW);
#endif
}

void pwm(int pino, int porcento) {          // 0..100 % -> 0..255
  analogWrite(pino, map(constrain(porcento, 0, 100), 0, 100, 0, 255));
}

void aplicarPeltier(int u) {
  peltier = constrain(u, -100, 100);
#if RELES
  saida(P_PELTIER, peltier != 0);   // rele: liga/desliga, sem PWM
#else
  pwm(P_PELTIER, abs(peltier) * PELTIER_MAX / 100);
#endif
  if (peltier != 0) aplicarFan(true);       // nunca Peltier sem ventoinha
}

void aplicarFan(bool ligado) {
#if RELES
  fan = peltier != 0;          // mesmo rele do Peltier: ventoinha acompanha
  (void)ligado;
#else
  fan = ligado || peltier != 0;
  digitalWrite(P_FAN, fan ? HIGH : LOW);
#endif
}

void aplicarCor(int r, int g, int b) {
  // a ordem das cores desta fita nao bate com o GRB: a luz so acende (branca) ou apaga
  bool acesa = r || g || b;
  cor[0] = cor[1] = cor[2] = acesa ? 255 : 0;
  for (int i = 0; i < N_LEDS; i++) fita.setPixelColor(i, acesa ? fita.Color(255, 255, 255) : 0);
  fita.show();
}

bool bombaLigada() { return (int32_t)(bombaAte - millis()) > 0; }

// --- LED da placa: 1 piscada longa ao enviar medidas, 3 rapidas ao receber comando ----
int piscadas = 0, piscaMs = 0;
uint32_t piscaProx = 0;
bool ledAceso = false;

void piscar(int vezes, int ms) { piscadas = vezes * 2; piscaMs = ms; piscaProx = 0; }

void atualizaLed() {
  if (piscadas == 0 || millis() < piscaProx) return;
  ledAceso = !ledAceso;
  digitalWrite(P_LED, ledAceso ? LED_ON : !LED_ON);
  piscadas--;
  piscaProx = millis() + piscaMs;
}

// --- 3. Sensores (com simulacao) ------------------------------------------------
// Solo: sensor resistivo de 2 pinos (OUT e GND). O pull-up interno do pino faz o divisor com a
// terra (terra molhada = resistencia baixa = leitura baixa). O analogRead() desliga o pull-up,
// entao ele e religado antes de cada leitura. Media de 10 leituras.
int lerSolo() {
#if defined(ESP8266)
  return analogRead(P_SOLO);
#else
  long soma = 0;
  for (int i = 0; i < 10; i++) {
    analogRead(P_SOLO);
    rtc_gpio_pullup_en((gpio_num_t)P_SOLO);
    delayMicroseconds(200);
    soma += analogRead(P_SOLO);
  }
  return soma / 10;
#endif
}

float simIn = 23.0, simHum = 60.0, simSolo = 50.0;
uint32_t ultFisica = 0;

void fisicaSimulada() {
  float dt = (millis() - ultFisica) / 1000.0;
  ultFisica = millis();
  float tex = 23.0;
  float k = (peltier >= 0 ? 1.5e-4 : 0.9e-4) * (fan ? 1.0 : 0.3);
  simIn += dt * ((tex - simIn) / 700.0 + k * peltier);
  simSolo -= dt * 0.002;
  if (bombaLigada()) simSolo = min(95.0f, simSolo + 5.0f * dt);
}

float ruido(float d) { return random(-100, 101) / 100.0 * d; }

bool lerDht(DHT &dht, float &t, float &h, float tSim, float hSim) {
  t = dht.readTemperature();
  h = dht.readHumidity();
  bool ok = !isnan(t) && !isnan(h);
  if (!ok && SIMULAR) { t = tSim + ruido(0.2); h = hSim + ruido(0.5); }
  return ok;
}

#if LIGACAO == 2
// O callback do ESP-NOW roda na tarefa do Wi-Fi: so copia a linha para a fila, o loop() trata.
uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};
struct Linha { char txt[250]; };
QueueHandle_t filaNow;
void aoReceberNow(const esp_now_recv_info_t *info, const uint8_t *dados, int tam) {
  Linha l;
  tam = min(tam, (int)sizeof(l.txt) - 1);
  memcpy(l.txt, dados, tam);
  l.txt[tam] = 0;
  xQueueSend(filaNow, &l, 0);
}
void iniciarEspNow() {
  filaNow = xQueueCreate(8, sizeof(Linha));
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
  esp_wifi_set_channel(CANAL_ESPNOW, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) { Serial.println("ESP-NOW falhou, reiniciando"); delay(2000); ESP.restart(); }
  esp_now_peer_info_t par = {};
  memcpy(par.peer_addr, BROADCAST, 6);
  par.channel = CANAL_ESPNOW;
  par.encrypt = false;
  esp_now_add_peer(&par);
  esp_now_register_recv_cb(aoReceberNow);
  Serial.printf("ESP-NOW ok, canal %d, MAC desta placa %s\n", CANAL_ESPNOW, WiFi.macAddress().c_str());
}
uint32_t ultNow = 0;   // ultima mensagem vinda da gateway
#endif

// --- 4. MQTT ----------------------------------------------------------------------
void publicar(const char *dev, const char *sufixo, const char *json) {
  char topico[64];
  snprintf(topico, sizeof(topico), "/json/%s/%s/%s", CHAVE, dev, sufixo);
#if LIGACAO == 1
  Serial.printf("@MQTT %s %s\n", topico, json);   // a ponte no PC publica no Mosquitto
#elif LIGACAO == 2
  char linha[240];
  int n = snprintf(linha, sizeof(linha), "@MQTT %s %s", topico, json);
  esp_now_send(BROADCAST, (uint8_t *)linha, n + 1);
  Serial.printf("-> (ESP-NOW) %s %s\n", topico, json);
#else
  mqtt.publish(topico, json);
  Serial.printf("-> %s %s\n", topico, json);
#endif
}

void publicarEstado(const char *dev) {
  char buf[64];
  if (!strcmp(dev, "peltier")) snprintf(buf, sizeof(buf), "{\"p\": %d}", peltier);
  else if (!strcmp(dev, "fan")) snprintf(buf, sizeof(buf), "{\"s\": \"%s\"}", fan ? "ON" : "OFF");
  else if (!strcmp(dev, "bomba")) snprintf(buf, sizeof(buf), "{\"s\": \"%s\"}", bombaLigada() ? "ON" : "OFF");
  else snprintf(buf, sizeof(buf), "{\"c\": \"%d,%d,%d\"}", cor[0], cor[1], cor[2]);
  publicar(dev, "attrs", buf);
}

// Pega o valor de "chave" no JSON simples {"chave": valor}. Devolve false se a chave nao existe.
bool valorDe(const String &msg, const char *chave, String &valor) {
  int i = msg.indexOf(String("\"") + chave + "\"");
  if (i < 0) return false;
  i = msg.indexOf(':', i) + 1;
  int fim = msg.indexOf('}', i);
  valor = msg.substring(i, fim);
  valor.trim();
  valor.replace("\"", "");
  return true;
}

void aoReceber(char *topico, byte *payload, unsigned int tam) {
  String msg, v;
  for (unsigned int i = 0; i < tam; i++) msg += (char)payload[i];
  Serial.printf("<- RECEBIDO %s %s\n", topico, msg.c_str());
  piscar(3, 60);
  String t(topico);
  const char *dev = t.indexOf("/peltier/") >= 0 ? "peltier" : t.indexOf("/fan/") >= 0 ? "fan"
                  : t.indexOf("/bomba/") >= 0 ? "bomba" : "led";
  String nome, res = "ERRO comando desconhecido";

  if (!strcmp(dev, "peltier")) {
    if (valorDe(msg, "pwm", v)) { aplicarPeltier(v.toInt()); ultCmdPeltier = millis(); nome = "pwm"; res = "OK " + String(peltier); }
    else if (valorDe(msg, "off", v)) { aplicarPeltier(0); nome = "off"; res = "OK desligado"; }
  } else if (!strcmp(dev, "fan")) {
    if (valorDe(msg, "on", v)) { aplicarFan(true); nome = "on"; res = "OK ON"; }
    else if (valorDe(msg, "off", v)) { aplicarFan(false); nome = "off"; res = fan ? "OK ON - Peltier ligado" : "OK OFF"; }
  } else if (!strcmp(dev, "bomba")) {
    if (valorDe(msg, "regar", v)) { float s = constrain(v.toFloat(), 0, 5); bombaAte = millis() + s * 1000; saida(P_BOMBA, true); nome = "regar"; res = "OK regando " + String(s, 0) + " s"; }
    else if (valorDe(msg, "off", v)) { bombaAte = millis(); saida(P_BOMBA, false); nome = "off"; res = "OK desligada"; }
  } else {
    if (valorDe(msg, "cor", v)) { int r = 0, g = 0, b = 0; sscanf(v.c_str(), "%d,%d,%d", &r, &g, &b); aplicarCor(r, g, b); nome = "cor"; res = "OK " + v; }
    else if (valorDe(msg, "off", v)) { aplicarCor(0, 0, 0); nome = "off"; res = "OK apagado"; }
  }
  if (nome.length() == 0) nome = "erro";
  char buf[96];
  snprintf(buf, sizeof(buf), "{\"%s\": \"%s\"}", nome.c_str(), res.c_str());
  publicar(dev, "cmdexe", buf);
  publicarEstado(dev);
}

// --- 5. Rede ------------------------------------------------------------------------
void conectarWifi() {
  if (WiFi.status() == WL_CONNECTED) return;
  Serial.printf("Wi-Fi: conectando a %s", WIFI_SSID);
  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_SENHA);
  uint32_t inicio = millis();
  while (WiFi.status() != WL_CONNECTED && millis() - inicio < 30000) { delay(500); Serial.print('.'); }
  if (WiFi.status() == WL_CONNECTED) Serial.printf("\nWi-Fi OK, IP %s\n", WiFi.localIP().toString().c_str());
  else Serial.println("\nWi-Fi falhou, nova tentativa");
}

void conectarMqtt() {
  if (mqtt.connected() || WiFi.status() != WL_CONNECTED) return;
  String id = "miniestufa-" + String(random(0xffff), HEX);
  Serial.printf("MQTT: %s:%d... ", MQTT_HOST, MQTT_PORTA);
  if (mqtt.connect(id.c_str())) {
    Serial.println("OK");
    const char *devs[] = {"peltier", "fan", "bomba", "led"};
    for (const char *d : devs) {
      char t[48];
      snprintf(t, sizeof(t), "/%s/%s/cmd", CHAVE, d);
      mqtt.subscribe(t);
    }
  } else {
    Serial.printf("falhou (rc=%d)\n", mqtt.state());
    delay(3000);
  }
}

// --- 6. Laco ------------------------------------------------------------------------
void setup() {
  Serial.begin(115200);
  delay(300);
  Serial.println();
  Serial.println("=== PEL220 mini estufa ===");
  Serial.printf("Placa: %s | simulacao: %s | solo ligado: %s\n",
#if defined(ESP8266)
                "ESP8266",
#else
                "ESP32",
#endif
                SIMULAR ? "sim" : "nao", SOLO_LIGADO ? "sim" : "nao");
  if (LIGACAO == 1) Serial.println("Ligacao: cabo USB (rodar plataforma/ponte_serial.py no PC)");
  else if (LIGACAO == 2) Serial.println("Ligacao: ESP-NOW ate a ESP32 gateway no PC");
  else Serial.printf("Wi-Fi: %s | MQTT: %s:%d | chave: %s\n", WIFI_SSID, MQTT_HOST, MQTT_PORTA, CHAVE);
  Serial.println("LED da placa: 1 piscada longa = enviou medidas, 3 rapidas = recebeu comando");
  pinMode(P_LED, OUTPUT);
  digitalWrite(P_LED, !LED_ON);
#if RELES
  for (int p : {P_PELTIER, P_BOMBA}) saida(p, false);
#else
  for (int p : {P_PELTIER, P_FAN, P_BOMBA}) { saida(p, false); pinMode(p, OUTPUT); }
#endif
#if defined(ESP8266)
  analogWriteRange(255);
  analogWriteFreq(1000);
#endif
  fita.begin();
  fita.setBrightness(BRILHO_FITA);
  fita.show();
  dhtIn.begin();
#if !defined(ESP8266)
  analogReadResolution(12);
#endif
  randomSeed(analogRead(P_SOLO) ^ micros());
#if LIGACAO == 2
  iniciarEspNow();
#endif
  mqtt.setServer(MQTT_HOST, MQTT_PORTA);
  mqtt.setCallback(aoReceber);
  mqtt.setBufferSize(512);
  ultFisica = millis();
}

uint32_t ultMedida = 0;
bool bombaAntes = false;

// Pelo cabo: a ponte manda "@CMD <topico> <json>" para cada comando que chega no Mosquitto
String linhaSerial;
void lerSerial() {
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      tratarLinha(linhaSerial);
      linhaSerial = "";
    } else if (linhaSerial.length() < 300) {
      linhaSerial += c;
    }
  }
}

// Linha "@CMD <topico> <json>" (do cabo ou do ESP-NOW) vira comando
void tratarLinha(String l) {
  l.trim();
  if (!l.startsWith("@CMD ")) return;
  int esp = l.indexOf(' ', 5);
  if (esp < 0) return;
  String topico = l.substring(5, esp), json = l.substring(esp + 1);
  aoReceber((char *)topico.c_str(), (byte *)json.c_str(), json.length());
}

bool conectado() { return LIGACAO != 0 || mqtt.connected(); }

void loop() {
#if LIGACAO == 1
  lerSerial();
#elif LIGACAO == 2
  Linha l;
  while (xQueueReceive(filaNow, &l, 0) == pdTRUE) { ultNow = millis(); tratarLinha(String(l.txt)); }
#else
  conectarWifi();
  conectarMqtt();
  mqtt.loop();
#endif
  atualizaLed();
  if (SIMULAR) fisicaSimulada();

  // seguranca local
  if (TIMEOUT_PELTIER_MS && peltier != 0 && millis() - ultCmdPeltier > TIMEOUT_PELTIER_MS) { aplicarPeltier(0); publicarEstado("peltier"); }
  if (!bombaLigada()) saida(P_BOMBA, false);
  if (bombaLigada() != bombaAntes) { bombaAntes = bombaLigada(); publicarEstado("bomba"); }

  if (conectado() && millis() - ultMedida >= INTERVALO_MS) {
    ultMedida = millis();
    float ti, hi;
    bool okIn = lerDht(dhtIn, ti, hi, simIn, simHum);
    if (okIn && ti > T_CORTE && peltier != 0) { aplicarPeltier(0); Serial.println("CORTE: dentro acima do limite"); }
    if (!okIn && peltier != 0) { aplicarPeltier(0); Serial.println("CORTE: DHT22 sem resposta, Peltier desligado"); }

    int adc = lerSolo();
    float solo = constrain(100.0 * (SOLO_SECO - adc) / (SOLO_SECO - SOLO_MOLHADO), 0, 100);
    if (SIMULAR && !SOLO_LIGADO) { solo = simSolo + ruido(0.5); adc = -1; }

    char buf[80];
    snprintf(buf, sizeof(buf), "{\"t\": %.1f, \"h\": %.1f}", ti, hi);  publicar("dhtin", "attrs", buf);
    snprintf(buf, sizeof(buf), "{\"m\": %.1f, \"a\": %d}", solo, adc); publicar("solo", "attrs", buf);
    for (const char *d : {"peltier", "fan", "bomba", "led"}) publicarEstado(d);
    if (!okIn) Serial.println("   (DHT sem resposta: valores simulados)");
    Serial.printf("== STATUS %lus | %s %s (%d dBm) | dentro %.1f C solo %.0f%% | Peltier %d%% fan %s bomba %s luz %d,%d,%d\n",
                  millis() / 1000, LIGACAO == 1 ? "cabo USB" : LIGACAO == 2 ? "ESP-NOW" : "Wi-Fi", LIGACAO ? "-" : WiFi.localIP().toString().c_str(), LIGACAO ? 0 : (int)WiFi.RSSI(), ti, solo, peltier,
                  fan ? "ON" : "OFF", bombaLigada() ? "ON" : "OFF", cor[0], cor[1], cor[2]);
    piscar(1, 250);
  }
}
