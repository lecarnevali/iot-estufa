# Modelo de ameaças

| Ameaça | Impacto | Defesa | Teste |
|---|---|---|---|
| Alguém publica comandos no broker da nuvem | liga bomba/Peltier fora de hora | HiveMQ Cloud com usuário e senha e TLS; só dois tópicos atravessam a ponte; o serviço `remoto` só aceita comandos de uma lista | a fazer: pedido com dispositivo fora da lista deve aparecer como ignorado no log do `me-remoto` |
| Senha vazada no repositório | acesso ao broker | `segredos.h` e `miniestufa-nuvem.env` fora do git (`.gitignore`), arquivo da nuvem fora da pasta | feito: `git ls-files` não lista nenhum dos dois |
| Plataforma cai com o Peltier ligado | superaquecimento | firmware desliga o Peltier após 2 min sem comando e acima de 45 °C | a fazer: parar o `me-gemeo` e ver o Peltier desligar em 2 min |
| Bomba presa ligada | alagamento | no máximo 10 s por comando no firmware | a fazer: comando `regar 60` deve virar 10 s |
| Internet cai | perde acesso remoto | controle continua local; página mostra a idade da última medida | a fazer: desligar a ponte e ver o gêmeo seguir |
| PC exposto na internet | invasão | nenhuma porta aberta: só conexão de saída (8883) | -- |
