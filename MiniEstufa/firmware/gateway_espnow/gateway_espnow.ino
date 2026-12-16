/*
 * PEL220 - Mini estufa - gateway ESP-NOW (fica no USB do PC servidor)
 * Compila para ESP8266 (NodeMCU, a usada no lab) e para ESP32.
 *
 *   ESP32 da caixa  --ESP-NOW-->  esta placa  --USB-->  ponte_serial.py  -->  Mosquitto (Docker)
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
#if defined(ESP8266)
  #include <ESP8266WiFi.h>
  #include <espnow.h>
  const bool LED_ACESO = LOW;     // LED azul da NodeMCU acende em LOW
#else
  #include <WiFi.h>
  #include <esp_now.h>
  #include <esp_wifi.h>
  const bool LED_ACESO = HIGH;
#endif

#define CANAL_ESPNOW 1
const int P_LED = 2;
uint8_t BROADCAST[6] = {0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF};

// O callback roda fora do loop(): so copia a linha para uma fila circular, o loop() imprime.
struct Linha { char txt[250]; };
const int N_FILA = 8;
Linha fila[N_FILA];
volatile int filaIni = 0, filaFim = 0;
uint32_t recebidas = 0, enviadas = 0, ultRecebida = 0;

void guardar(const uint8_t *dados, int tam) {
  int prox = (filaFim + 1) % N_FILA;
  if (prox == filaIni) return;               // fila cheia: descarta
  tam = min(tam, (int)sizeof(Linha::txt) - 1);
  memcpy(fila[filaFim].txt, dados, tam);
  fila[filaFim].txt[tam] = 0;
  filaFim = prox;
}

#if defined(ESP8266)
void aoReceberNow(uint8_t *mac, uint8_t *dados, uint8_t tam) { guardar(dados, tam); }
#else
void aoReceberNow(const esp_now_recv_info_t *info, const uint8_t *dados, int tam) { guardar(dados, tam); }
#endif

void enviarNow(const char *txt, int tam) {
#if defined(ESP8266)
  esp_now_send(BROADCAST, (uint8_t *)txt, tam);
#else
  esp_now_send(BROADCAST, (const uint8_t *)txt, tam);
#endif
}

int piscadas = 0, piscaMs = 0;
uint32_t piscaProx = 0;
bool aceso = false;
void piscar(int vezes, int ms) { piscadas = vezes * 2; piscaMs = ms; piscaProx = 0; }
void atualizaLed() {
  if (piscadas == 0 || millis() < piscaProx) return;
  aceso = !aceso;
  digitalWrite(P_LED, aceso ? LED_ACESO : !LED_ACESO);
  piscadas--;
  piscaProx = millis() + piscaMs;
}

void setup() {
  Serial.begin(115200);
  delay(300);
  pinMode(P_LED, OUTPUT);
  digitalWrite(P_LED, !LED_ACESO);
  WiFi.mode(WIFI_STA);
  WiFi.disconnect();
#if defined(ESP8266)
  wifi_set_channel(CANAL_ESPNOW);
  if (esp_now_init() != 0) { Serial.println("ESP-NOW falhou, reiniciando"); delay(2000); ESP.restart(); }
  esp_now_set_self_role(ESP_NOW_ROLE_COMBO);
  esp_now_add_peer(BROADCAST, ESP_NOW_ROLE_COMBO, CANAL_ESPNOW, NULL, 0);
#else
  esp_wifi_set_channel(CANAL_ESPNOW, WIFI_SECOND_CHAN_NONE);
  if (esp_now_init() != ESP_OK) { Serial.println("ESP-NOW falhou, reiniciando"); delay(2000); ESP.restart(); }
  esp_now_peer_info_t par = {};
  memcpy(par.peer_addr, BROADCAST, 6);
  par.channel = CANAL_ESPNOW;
  par.encrypt = false;
  esp_now_add_peer(&par);
#endif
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
  while (filaIni != filaFim) {
    Serial.println(fila[filaIni].txt);
    filaIni = (filaIni + 1) % N_FILA;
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
        enviarNow(linhaUsb.c_str(), linhaUsb.length() + 1);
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
