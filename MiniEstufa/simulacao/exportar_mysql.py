"""
Exporta o historico gravado pelo Cygnus (MySQL do Docker) para CSV, uma tabela por entidade.
Uso (com a plataforma no ar):  python exportar_mysql.py [pasta_saida]
Gera <pasta>/<entidade>.csv com recvTime, attrName, attrValue.
"""
import os
import subprocess
import sys

SAIDA = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados_plataforma")
SQL = ["docker", "exec", "me-mysql", "mysql", "-uroot", "-p123", "-B", "fei", "-e"]

os.makedirs(SAIDA, exist_ok=True)
tabelas = subprocess.run(SQL + ["SHOW TABLES"], capture_output=True, text=True).stdout.split()[1:]
for t in tabelas:
    if not t.startswith("miniestufa_"):
        continue
    out = subprocess.run(SQL + [f"SELECT recvTime, attrName, attrValue FROM `{t}` ORDER BY recvTime"],
                         capture_output=True, text=True).stdout
    nome = t.replace("miniestufa_urn_ngsi-ld_", "").rsplit("_", 1)[0]
    with open(os.path.join(SAIDA, nome + ".csv"), "w", encoding="utf-8", newline="") as f:
        f.write(out.replace("\t", ","))
    print(nome, out.count("\n") - 1, "linhas")
