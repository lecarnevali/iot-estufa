import json
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from contrato import ORION, TENANT


class FalhaHTTP(Exception):
    def __init__(self, status, metodo, url, detalhe):
        super().__init__(f"{metodo} {url}: HTTP {status}: {detalhe}")
        self.status = status


def pedir(base, metodo, caminho, corpo=None):
    dados = None if corpo is None else json.dumps(corpo, allow_nan=False).encode()
    headers = dict(TENANT)
    if dados is not None:
        headers["Content-Type"] = "application/json"
    url = base + caminho
    req = Request(url, data=dados, headers=headers, method=metodo)
    try:
        with urlopen(req, timeout=5) as resposta:
            conteudo = resposta.read()
            return json.loads(conteudo) if conteudo else None
    except HTTPError as erro:
        with erro:
            detalhe = erro.read().decode(errors="replace")
        raise FalhaHTTP(erro.code, metodo, url, detalhe) from erro


def orion(metodo, caminho, corpo=None):
    return pedir(ORION, metodo, caminho, corpo)
