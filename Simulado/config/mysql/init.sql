CREATE USER 'grafana'@'%' IDENTIFIED BY 'estufa-leitura';
GRANT SELECT ON estufa.* TO 'grafana'@'%';
