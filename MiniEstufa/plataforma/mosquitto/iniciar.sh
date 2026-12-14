#!/bin/sh
# Sobe o Mosquitto local. Se NUVEM_HOST estiver definido (arquivo nuvem.env, fora do git),
# acrescenta a ponte com o broker da nuvem (HiveMQ Cloud, TLS na porta 8883).
# So atravessam dois topicos: o resumo do estado (sai) e os pedidos da pagina remota (entram).
set -e
CONF=/tmp/mosquitto.conf
cp /mosquitto/config/mosquitto.conf "$CONF"
if [ -n "$NUVEM_HOST" ]; then
  P="${NUVEM_PREFIXO:-miniestufa}"
  cat >> "$CONF" <<FIM

connection nuvem
address ${NUVEM_HOST}:${NUVEM_PORTA:-8883}
remote_clientid ${P}-ponte
bridge_protocol_version mqttv311
bridge_cafile /etc/ssl/certs/ca-certificates.crt
bridge_insecure false
try_private false
notifications false
cleansession true
keepalive_interval 60
restart_timeout 10 120
topic estado out 1 miniestufa/remoto/ ${P}/
topic cmd in 1 miniestufa/remoto/ ${P}/
FIM
  if [ -n "$NUVEM_USUARIO" ]; then
    printf 'remote_username %s\nremote_password %s\n' "$NUVEM_USUARIO" "$NUVEM_SENHA" >> "$CONF"
  fi
  echo "ponte com a nuvem: ${NUVEM_HOST}, topicos ${P}/estado e ${P}/cmd"
else
  echo "sem nuvem (NUVEM_HOST vazio): so broker local"
fi
exec mosquitto -c "$CONF"
