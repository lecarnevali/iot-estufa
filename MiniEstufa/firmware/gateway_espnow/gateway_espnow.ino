/*
 * PEL220 - Mini estufa - ESP32 gateway (fica no USB do PC servidor)
 *
 *   ESP32 da caixa  --ESP-NOW-->  esta ESP32  --USB-->  ponte_serial.py  -->  Mosquitto (Docker)
 *                   <--ESP-NOW--              <--USB--                   <--  comandos
 *
 * So repassa linhas de texto, sem entender o conteudo:
 *   radio -> USB   "@MQTT <topico> <json>"   (medidas e respostas da caixa)
 *   USB -> radio   "@CMD <topico> <json>"    (comandos que chegam no Mosquitto)
 * Usa broadcast: nao precisa configurar MAC. O canal tem que ser o mesmo da caixa (CANAL_ESPNOW).
 * LED da placa: 1 piscada = chegou da caixa, 3 rapidas = mandou comando.
 *
 * No PC: python plataforma/ponte_serial.py COMx   (fechar o Serial Monitor antes)
 */
#include <WiFi.h>
#include <esp_now.h>
#include <esp_wifi.h>

#define CANAL_ESPNOW 1
const int P_LED = 2;
uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

struct Linha { char txt[250]; };
QueueHandle_t fila;
uint32_t recebidas = 0, enviadas = 0, ultRecebida = 0;

void aoReceberNow(const esp_now_recv_info_t *info, const uint8_t *dados, int tam) {
  Linha l;
  tam = min(tam, (int)sizeof(l.txt) - 1);
  memcpy(l.txt, dados, tam);
  l.txt[tam] = 0;
  xQueueSend(fila, &l, 0);
}

int piscadas = 0, piscaMs = 0;
uint32_t piscaProx = 0;
bool aceso = false;
void piscar(int vezes, int ms) { piscadas = vezes * 2; piscaMs = ms; piscaProx = 0; }
void atualizaLed() {
  if (piscadas == 0 || millis() < piscaProx) return;
  aceso = !aceso;
  digitalWrite(P_LED, aceso);
  piscadas--;
  piscaProx = millis() + piscaMs;
}

void setup() {
  Serial.begin(115200);
  delay(300);
  pinMode(P_LED, OUTPUT);
  fila = xQueueCreate(16, sizeof(Linha));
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
  Serial.println();
  Serial.println("=== PEL220 mini estufa - gateway ESP-NOW ===");
  Serial.printf("canal %d, MAC %s\n", CANAL_ESPNOW, WiFi.macAddress().c_str());
}

String linhaUsb;
uint32_t ultStatus = 0;

void loop() {
  atualizaLed();

  // radio -> USB: a ponte_serial.py publica as linhas "@MQTT"
  Linha l;
  while (xQueueReceive(fila, &l, 0) == pdTRUE) {
    Serial.println(l.txt);
    recebidas++;
    ultRecebida = millis();
    piscar(1, 120);
  }

  // USB -> radio: comandos "@CMD"
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      linhaUsb.trim();
      if (linhaUsb.startsWith("@CMD ") && linhaUsb.length() < 249) {
        esp_now_send(BROADCAST, (const uint8_t *)linhaUsb.c_str(), linhaUsb.length() + 1);
        enviadas++;
        piscar(3, 60);
      }
      linhaUsb = "";
    } else if (linhaUsb.length() < 300) {
      linhaUsb += c;
    }
  }

  if (millis() - ultStatus > 30000) {
    ultStatus = millis();
    Serial.printf("== GATEWAY %lus | da caixa: %lu (ultima ha %lus) | comandos enviados: %lu\n",
                  millis() / 1000, recebidas, ultRecebida ? (millis() - ultRecebida) / 1000 : 0, enviadas);
  }
}
