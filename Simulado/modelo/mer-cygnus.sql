USE estufa;

CREATE OR REPLACE VIEW dim_fazenda AS
SELECT 'mantiqueira' AS fazenda_id, 'Fazenda Morangos da Mantiqueira' AS nome;

CREATE OR REPLACE VIEW dim_cultivo AS
SELECT 'morango' AS cultivo_id, 'Morango' AS nome;

CREATE OR REPLACE VIEW dim_tipo_atuador AS
SELECT 'ventilador' AS tipo_atuador_id, 'Ventilador' AS nome
UNION ALL SELECT 'bomba', 'Bomba de irrigação';

CREATE OR REPLACE VIEW dim_estufa AS
SELECT e.estufa_id, e.nome, 'mantiqueira' AS fazenda_id,
       'morango' AS cultivo_id, e.perfil_simulado
FROM (
    SELECT 'Estufa01' AS estufa_id, 'Estufa 01' AS nome, 'Carga térmica moderada' AS perfil_simulado
    UNION ALL
    SELECT 'Estufa02', 'Estufa 02', 'Maior carga térmica e secagem'
) AS e;

CREATE OR REPLACE VIEW dim_atuador AS
SELECT CONCAT('urn:ngsi-ld:Actuator:', e.estufa_id, a.sufixo) AS dispositivo_id,
       e.estufa_id, a.nome, a.tipo_atuador_id
FROM dim_estufa AS e
CROSS JOIN (
    SELECT '-Fan' AS sufixo, 'Ventilador 1' AS nome, 'ventilador' AS tipo_atuador_id
    UNION ALL SELECT '-Fan2', 'Ventilador 2', 'ventilador'
    UNION ALL SELECT '-Irrigation', 'Bomba', 'bomba'
) AS a;

CREATE OR REPLACE VIEW dim_sensor AS
SELECT CONCAT('urn:ngsi-ld:Sensor:', e.estufa_id, s.sufixo) AS sensor_id,
       e.estufa_id, s.nome, s.grandeza, s.unidade, s.coluna_fato
FROM dim_estufa AS e
CROSS JOIN (
    SELECT '-Temperature' AS sufixo, 'Temperatura do ar' AS nome, 'temperature' AS grandeza,
           'CEL' AS unidade, 'temperatura_c' AS coluna_fato
    UNION ALL SELECT '-SoilMoisture', 'Umidade do solo', 'soilMoisture', 'P1', 'umidade_solo_pct'
) AS s;

CREATE OR REPLACE VIEW fato_amostra_estufa AS
WITH notificacao AS (
    SELECT entityId, CAST(recvTimeTs AS UNSIGNED) AS recebido_ms,
           CASE WHEN JSON_VALID(attrMd)
                THEN JSON_UNQUOTE(JSON_EXTRACT(attrMd, '$[0].value')) END AS medicao_em,
           MAX(CASE WHEN attrName = 'sample' THEN CAST(attrValue AS UNSIGNED) END) AS amostra_ms,
           MAX(CASE WHEN attrName = 'value' THEN CAST(attrValue AS DECIMAL(8,2)) END) AS medida
    FROM estufa.estufa
    WHERE fiwareServicePath = '/estufa'
      AND entityType = 'Sensor'
      AND attrName <> 'TimeInstant'
    GROUP BY entityId, recebido_ms, medicao_em
    HAVING amostra_ms IS NOT NULL
), deduplicada AS (
    SELECT n.*,
           SUBSTRING_INDEX(SUBSTRING_INDEX(entityId, ':', -1), '-', 1) AS estufa_id,
           ROW_NUMBER() OVER (PARTITION BY entityId, amostra_ms ORDER BY recebido_ms DESC, medicao_em DESC) AS ordem
    FROM notificacao AS n
)
SELECT e.estufa_id, e.fazenda_id, e.cultivo_id, n.amostra_ms,
       CAST(TIMESTAMPADD(MICROSECOND, n.amostra_ms * 1000, '1970-01-01 00:00:00') AS DATETIME(3)) AS instante_utc,
       MAX(CASE WHEN n.entityId LIKE '%-Temperature' THEN n.medida END) AS temperatura_c,
       MAX(CASE WHEN n.entityId LIKE '%-SoilMoisture' THEN n.medida END) AS umidade_solo_pct
FROM deduplicada AS n
JOIN dim_estufa AS e ON e.estufa_id = n.estufa_id
WHERE n.ordem = 1
GROUP BY e.estufa_id, e.fazenda_id, e.cultivo_id, n.amostra_ms;

CREATE OR REPLACE VIEW fato_estado_atuador AS
WITH observacao AS (
    SELECT a.dispositivo_id, a.estufa_id, e.fazenda_id, e.cultivo_id, a.tipo_atuador_id,
           CAST(h.recvTimeTs AS UNSIGNED) AS recebido_ms,
           MAX(h.attrValue = 'ON') AS ligado
    FROM estufa.estufa AS h
    JOIN dim_atuador AS a ON a.dispositivo_id = h.entityId
    JOIN dim_estufa AS e ON e.estufa_id = a.estufa_id
    WHERE h.fiwareServicePath = '/estufa'
      AND h.attrName = 'state' AND h.attrValue IN ('ON', 'OFF')
    GROUP BY a.dispositivo_id, a.estufa_id, e.fazenda_id, e.cultivo_id, a.tipo_atuador_id, recebido_ms
    HAVING COUNT(DISTINCT h.attrValue) = 1
), anterior AS (
    SELECT o.*, LAG(ligado) OVER (PARTITION BY dispositivo_id ORDER BY recebido_ms) AS ligado_anterior
    FROM observacao AS o
)
SELECT dispositivo_id, estufa_id, fazenda_id, cultivo_id, tipo_atuador_id, recebido_ms,
       CAST(TIMESTAMPADD(MICROSECOND, recebido_ms * 1000, '1970-01-01 00:00:00') AS DATETIME(3)) AS instante_utc,
       ligado, ligado_anterior
FROM anterior
WHERE ligado_anterior IS NULL OR ligado <> ligado_anterior;
