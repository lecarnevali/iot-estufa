"""Gera postman/estufa-iot.postman_collection.json (Postman Collection v2.1).

A pasta de exemplos é montada a partir de modelo/exemplos/*/*.json. Rode depois de mudar os exemplos:
    python3 postman/gerar-colecao.py
"""
import json
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "postman" / "estufa-iot.postman_collection.json"
TENANT = [{"key": "fiware-service", "value": "{{service}}"}, {"key": "fiware-servicepath", "value": "{{servicepath}}"}]
JSON = [{"key": "Content-Type", "value": "application/json"}]


def espera(ms):
    return f"setTimeout(() => {{}}, {ms});"


def req(nome, metodo, url, testes, corpo=None, cabecalhos=None, antes=None, descricao=None):
    item = {"name": nome, "request": {"method": metodo, "header": list(cabecalhos if cabecalhos is not None else TENANT),
                                      "url": url}, "response": []}
    if descricao:
        item["request"]["description"] = descricao
    if corpo is not None:
        item["request"]["header"] += JSON
        item["request"]["body"] = {"mode": "raw", "raw": json.dumps(corpo, ensure_ascii=False, indent=2),
                                   "options": {"raw": {"language": "json"}}}
    eventos = []
    if antes:
        eventos.append({"listen": "prerequest", "script": {"type": "text/javascript", "exec": antes}})
    eventos.append({"listen": "test", "script": {"type": "text/javascript", "exec": testes}})
    item["event"] = eventos
    return item


def status(codigo):
    return f'pm.test("Status {codigo}", () => pm.response.to.have.status({codigo}));'


def sql(nome, consulta, testes, antes=None, descricao=None):
    """Consulta o MySQL pela API do Grafana (fonte de dados mysql-estufa)."""
    corpo = {"queries": [{"refId": "A", "datasource": {"uid": "mysql-estufa"}, "rawSql": consulta, "format": "table"}]}
    return req(nome, "POST", "{{grafana}}/api/ds/query",
               [status(200), "const valor = pm.response.json().results.A.frames[0].data.values[0][0];", *testes],
               corpo=corpo, cabecalhos=[], antes=antes, descricao=descricao)


def sensor(estufa, sufixo, valor, tipo="Number"):
    return req(f"Força {valor if tipo == 'Number' else repr(valor)} no sensor {estufa}{sufixo}", "PATCH",
               f"{{{{orion}}}}/v2/entities/urn:ngsi-ld:Sensor:{estufa}{sufixo}/attrs?type=Sensor",
               [status(204)], corpo={"value": {"type": tipo, "value": valor}})


def comando(estufa, sufixo, estado, antes=None):
    return req(f"Comando {estado} em {estufa}{sufixo}", "PATCH",
               f"{{{{orion}}}}/v2/entities/urn:ngsi-ld:Actuator:{estufa}{sufixo}/attrs?type=Actuator",
               [status(204)], corpo={"setState": {"type": "command", "value": estado}}, antes=antes)


def decidiu(nome, dispositivo, estado, marcador, condicao_medida, antes):
    return req(nome, "GET", "{{controlador}}/status", [
        status(200),
        f'const inicio = Number(pm.collectionVariables.get("{marcador}"));',
        "const decisoes = pm.response.json().decisoes.filter(d => Date.parse(d.instante) >= inicio);",
        f'const alvo = decisoes.find(d => d.dispositivo === "{dispositivo}" && d.estado === "{estado}" && {condicao_medida});',
        f'pm.test("O controlador decidiu {estado} em {dispositivo}", () => pm.expect(alvo, JSON.stringify(decisoes)).to.exist);',
    ], cabecalhos=[], antes=antes)


def marcar(nome):
    return [f'pm.collectionVariables.set("{nome}", Date.now());']


def historico_estado(nome, entidade, atributo, valor, marcador, antes):
    return sql(nome,
               f"SELECT COUNT(*) FROM estufa WHERE entityId = 'urn:ngsi-ld:Actuator:{entidade}' AND attrName = '{atributo}' "
               f"AND attrValue = '{valor}' AND CAST(recvTimeTs AS UNSIGNED) >= {{{{inicio}}}}",
               [f'pm.test("O Cygnus registrou {atributo} = {valor}", () => pm.expect(valor).to.be.at.least(1));'],
               antes=[f'pm.variables.set("inicio", pm.collectionVariables.get("{marcador}"));', *antes])


ambiente = {"name": "1 - Ambiente", "description": "Confere se os serviços respondem nas portas publicadas.", "item": [
    req("Orion responde", "GET", "{{orion}}/version",
        [status(200), 'pm.test("Versão do Orion", () => pm.expect(pm.response.json().orion.version).to.be.a("string"));'],
        cabecalhos=[]),
    req("IoT Agent responde", "GET", "{{iota}}/iot/about",
        [status(200), 'pm.test("Versão do IoT Agent", () => pm.expect(pm.response.json().version).to.be.a("string"));'],
        cabecalhos=[]),
    req("Controlador responde", "GET", "{{controlador}}/status",
        [status(200), 'pm.test("Modo informado", () => pm.expect(["automático", "observação"]).to.include(pm.response.json().modo));'],
        cabecalhos=[]),
    req("Grafana responde", "GET", "{{grafana}}/api/health",
        [status(200), 'pm.test("Banco do Grafana ok", () => pm.expect(pm.response.json().database).to.eql("ok"));'],
        cabecalhos=[]),
]}

contexto = {"name": "2 - Contexto provisionado", "description": "Entidades, dispositivos e subscrições criados pelo provisionador.", "item": [
    req("Tipos e contagens", "GET", "{{orion}}/v2/types", [
        status(200),
        "const n = Object.fromEntries(pm.response.json().map(t => [t.type, t.count]));",
        'pm.test("2 Estufa, 4 Sensor e 6 Actuator", () => pm.expect(n).to.include({Estufa: 2, Sensor: 4, Actuator: 6}));',
        'pm.test("Sem tipos antigos", () => pm.expect(n).to.not.have.any.keys("Greenhouse", "DigitalTwin"));']),
    req("Estufas", "GET", "{{orion}}/v2/entities?type=Estufa&options=keyValues", [
        status(200),
        'pm.test("Estufa 01 e Estufa 02", () => pm.expect(pm.response.json().map(e => e.name).sort()).to.eql(["Estufa 01", "Estufa 02"]));']),
    req("Dispositivos da Estufa 01 por refEstufa", "GET",
        "{{orion}}/v2/entities?q=refEstufa==urn:ngsi-ld:Estufa:Estufa01&attrs=id&options=keyValues", [
        status(200), 'pm.test("2 sensores e 3 atuadores", () => pm.expect(pm.response.json()).to.have.lengthOf(5));']),
    req("Sensores com unidade e leitura", "GET", "{{orion}}/v2/entities?type=Sensor&attrs=measures,unit,value,sample&options=keyValues", [
        status(200),
        "const sensores = pm.response.json();",
        'pm.test("Unidades CEL e P1", () => sensores.forEach(s => pm.expect(s.unit).to.eql(s.measures === "temperature" ? "CEL" : "P1")));',
        'pm.test("Leitura numérica", () => sensores.forEach(s => pm.expect(s.value).to.be.a("number")));']),
    req("Atuadores com estado", "GET", "{{orion}}/v2/entities?type=Actuator&attrs=kind,state&options=keyValues", [
        status(200),
        'pm.test("6 atuadores em ON ou OFF", () => { const a = pm.response.json(); pm.expect(a).to.have.lengthOf(6); a.forEach(x => pm.expect(["ON", "OFF"]).to.include(x.state)); });']),
    req("Subscrições", "GET", "{{orion}}/v2/subscriptions", [
        status(200),
        "const subs = pm.response.json();",
        'pm.test("Histórico e controle", () => pm.expect(subs.map(s => s.description)).to.include.members(["Historico estufa - Sensor", "Historico estufa - Actuator", "Controle estufa - Sensor"]));',
        'pm.test("Todas ativas", () => subs.forEach(s => pm.expect(s.status).to.eql("active")));']),
    req("Grupo de serviço no IoT Agent", "GET", "{{iota}}/iot/services", [
        status(200), 'pm.test("apikey estufa em /iot/json", () => pm.expect(pm.response.json().services.some(s => s.apikey === "estufa" && s.resource === "/iot/json")).to.be.true);']),
    req("Dispositivos no IoT Agent", "GET", "{{iota}}/iot/devices", [
        status(200), 'pm.test("10 dispositivos", () => pm.expect(pm.response.json().count).to.eql(10));']),
]}

controle = {"name": "3 - Controle automático", "description": (
    "Força leituras no Orion e confere a reação do controlador. A simulação continua rodando: a leitura real seguinte "
    "(a cada 2 s) volta a valer, por isso a coleção confere a decisão no /status do controlador e o acionamento no "
    "histórico do Cygnus, e não o estado atual do atuador. Requer CONTROLE_AUTOMATICO=true."), "item": [
    {**sensor("Estufa01", "-Temperature", 20), "event": [
        {"listen": "prerequest", "script": {"type": "text/javascript", "exec": marcar("inicioVentilacao")}},
        {"listen": "test", "script": {"type": "text/javascript", "exec": [status(204)]}}]},
    {**sensor("Estufa01", "-Temperature", 32), "event": [
        {"listen": "prerequest", "script": {"type": "text/javascript", "exec": [espera(1500)]}},
        {"listen": "test", "script": {"type": "text/javascript", "exec": [status(204)]}}]},
    decidiu("Controlador decidiu ligar o reforço com 32 °C", "reforco01", "ON", "inicioVentilacao", "d.medida === 32", [espera(1000)]),
    historico_estado("Reforço ligou no histórico", "Estufa01-Fan2", "state", "ON", "inicioVentilacao", [espera(2500)]),
    {**sensor("Estufa01", "-SoilMoisture", 45), "event": [
        {"listen": "prerequest", "script": {"type": "text/javascript", "exec": marcar("inicioIrrigacao")}},
        {"listen": "test", "script": {"type": "text/javascript", "exec": [status(204)]}}]},
    {**sensor("Estufa01", "-SoilMoisture", 20), "event": [
        {"listen": "prerequest", "script": {"type": "text/javascript", "exec": [espera(1500)]}},
        {"listen": "test", "script": {"type": "text/javascript", "exec": [status(204)]}}]},
    decidiu("Controlador decidiu ligar a bomba com umidade baixa", "bomba01", "ON", "inicioIrrigacao", "d.medida <= 30", [espera(1000)]),
    historico_estado("Bomba ligou no histórico", "Estufa01-Irrigation", "state", "ON", "inicioIrrigacao", [espera(2500)]),
]}

manual = {"name": "4 - Comando manual", "description": (
    "Envia setState pelo Orion, como faria um operador. O controlador pode reverter o comando na leitura seguinte, "
    "então a confirmação é conferida no histórico."), "item": [
    comando("Estufa02", "-Fan2", "ON", antes=marcar("inicioManual")),
    req("Comando confirmado no Orion", "GET",
        "{{orion}}/v2/entities/urn:ngsi-ld:Actuator:Estufa02-Fan2?type=Actuator&attrs=setState_status&options=keyValues",
        [status(200), 'pm.test("setState_status OK", () => pm.expect(pm.response.json().setState_status).to.eql("OK"));'],
        antes=[espera(1500)]),
    historico_estado("Resposta OK ON no histórico", "Estufa02-Fan2", "setState_info", "OK ON", "inicioManual", [espera(1500)]),
]}

erros = {"name": "5 - Erros e robustez", "description": "Entradas inválidas e consultas sem resultado.", "item": [
    comando("Estufa01", "-Fan2", "OFF"),
    {**comando("Estufa01", "-Fan2", "ABRIR", antes=[espera(1500)]), "name": "Comando com valor inválido (ABRIR)"},
    req("Comando inválido fica pendente", "GET",
        "{{orion}}/v2/entities/urn:ngsi-ld:Actuator:Estufa01-Fan2?type=Actuator&attrs=setState_status&options=keyValues",
        [status(200), 'pm.test("O dispositivo rejeitou: PENDING", () => pm.expect(pm.response.json().setState_status).to.eql("PENDING"));'],
        antes=[espera(1500)]),
    {**comando("Estufa01", "-Fan2", "OFF"), "name": "Restaura com comando válido"},
    {**sensor("Estufa02", "-Temperature", "quente", tipo="Text"), "event": [
        {"listen": "prerequest", "script": {"type": "text/javascript", "exec": marcar("inicioTexto")}},
        {"listen": "test", "script": {"type": "text/javascript", "exec": [status(204)]}}]},
    req("Leitura não numérica é ignorada", "GET", "{{controlador}}/status", [
        status(200),
        'const inicio = Number(pm.collectionVariables.get("inicioTexto"));',
        'pm.test("Nenhuma decisão com o texto", () => pm.expect(pm.response.json().decisoes.filter(d => Date.parse(d.instante) >= inicio && d.medida === "quente")).to.be.empty);'],
        cabecalhos=[], antes=[espera(800)]),
    req("Sensor inexistente", "GET", "{{orion}}/v2/entities/urn:ngsi-ld:Sensor:Estufa03-Temperature?type=Sensor",
        [status(404)]),
    req("Estufa inexistente não tem dispositivos", "GET",
        "{{orion}}/v2/entities?q=refEstufa==urn:ngsi-ld:Estufa:Estufa09&attrs=refEstufa&options=keyValues",
        [status(200), 'pm.test("Lista vazia", () => pm.expect(pm.response.json()).to.be.empty);'],
        descricao=("Sem attrs, o Orion também repassa a consulta ao IoT Agent, registrado como provedor do comando "
                   "setState, e os atuadores voltam pelo registro mesmo sem atender ao filtro q. Pedir só atributos "
                   "guardados no Orion, como refEstufa, evita esse encaminhamento.")),
]}

exemplos_itens = []
caminho = [{"key": "fiware-service", "value": "{{service}}"}, {"key": "fiware-servicepath", "value": "{{caminhoTeste}}"}]
arquivos = sorted((RAIZ / "modelo" / "exemplos").glob("*/*.json"))
for arquivo in arquivos:
    entidade = json.loads(arquivo.read_text())
    rotulo = f"{arquivo.parent.name}/{arquivo.name}"
    exemplos_itens.append(req(f"Cria {rotulo}", "POST", "{{orion}}/v2/entities", [status(201)], corpo=entidade,
                              cabecalhos=caminho))
    campos = {k: v["value"] for k, v in entidade.items() if isinstance(v, dict) and v.get("type") != "command"}
    exemplos_itens.append(req(f"Relê {rotulo}", "GET",
                              f"{{{{orion}}}}/v2/entities/{entidade['id']}?type={entidade['type']}&options=keyValues", [
        status(200),
        f"const esperado = {json.dumps(campos, ensure_ascii=False)};",
        "const lido = pm.response.json();",
        'pm.test("Atributos iguais ao exemplo", () => Object.entries(esperado).forEach(([k, v]) => {'
        ' if (typeof v === "string" && /^\\d{4}-\\d\\d-\\d\\dT/.test(v)) pm.expect(Date.parse(lido[k])).to.eql(Date.parse(v));'
        ' else pm.expect(lido[k], k).to.eql(v); }));'], cabecalhos=caminho))
for arquivo in reversed(arquivos):
    entidade = json.loads(arquivo.read_text())
    exemplos_itens.append(req(f"Remove {arquivo.parent.name}/{arquivo.name}", "DELETE",
                              f"{{{{orion}}}}/v2/entities/{entidade['id']}?type={entidade['type']}", [status(204)],
                              cabecalhos=caminho))
exemplos_itens.append(req("O caminho de teste ficou vazio", "GET", "{{orion}}/v2/entities", [
    status(200), 'pm.test("Nenhuma entidade sobrou", () => pm.expect(pm.response.json()).to.be.empty);'], cabecalhos=caminho))
exemplos = {"name": "6 - Exemplos do modelo", "description": (
    "Cria, relê e remove os exemplos de modelo/exemplos num caminho isolado ({{caminhoTeste}}), sem tocar no contexto "
    "da simulação. Gerada a partir dos JSONs por postman/gerar-colecao.py."), "item": exemplos_itens}

historico = {"name": "7 - Histórico (views do MER Cygnus)", "description": (
    "Consulta o MySQL pela API do Grafana. Requer as views de modelo/mer-cygnus.sql aplicadas "
    "(comando em modelo/README.md)."), "item": [
    sql("dim_sensor tem 4 sensores", "SELECT COUNT(*) FROM dim_sensor",
        ['pm.test("4 sensores", () => pm.expect(valor).to.eql(4));']),
    sql("Amostras nos últimos 5 minutos", "SELECT COUNT(*) FROM fato_amostra_estufa WHERE instante_utc > UTC_TIMESTAMP() - INTERVAL 5 MINUTE",
        ['pm.test("Há amostras recentes", () => pm.expect(valor).to.be.above(0));']),
    sql("Chaves replicadas sem nulos", "SELECT COUNT(*) FROM fato_estado_atuador WHERE estufa_id IS NULL OR fazenda_id IS NULL OR cultivo_id IS NULL OR tipo_atuador_id IS NULL",
        ['pm.test("Nenhuma chave nula", () => pm.expect(valor).to.eql(0));']),
    sql("Fato e dimensão concordam", "SELECT COUNT(*) FROM fato_estado_atuador f JOIN dim_atuador a USING (dispositivo_id) WHERE a.estufa_id <> f.estufa_id OR a.tipo_atuador_id <> f.tipo_atuador_id",
        ['pm.test("Nenhuma divergência", () => pm.expect(valor).to.eql(0));']),
]}

colecao = {
    "info": {
        "name": "Estufa IoT",
        "description": ("Cenários de teste da estufa IoT: ambiente, contexto provisionado, controle automático, comando "
                        "manual, erros, exemplos do modelo e histórico. Suba a pilha com `docker compose up -d` e rode as "
                        "pastas em ordem. As variáveis da coleção apontam para as portas padrão do `.env.example`."),
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "variable": [
        {"key": "orion", "value": "http://127.0.0.1:1026"},
        {"key": "iota", "value": "http://127.0.0.1:4041"},
        {"key": "controlador", "value": "http://127.0.0.1:5001"},
        {"key": "grafana", "value": "http://127.0.0.1:3000"},
        {"key": "service", "value": "estufa"},
        {"key": "servicepath", "value": "/estufa"},
        {"key": "caminhoTeste", "value": "/postman"},
    ],
    "item": [ambiente, contexto, controle, manual, erros, exemplos, historico],
}
SAIDA.write_text(json.dumps(colecao, ensure_ascii=False, indent=2) + "\n")
print(f"{SAIDA.relative_to(RAIZ)}: {sum(len(p['item']) for p in colecao['item'])} requisições")
