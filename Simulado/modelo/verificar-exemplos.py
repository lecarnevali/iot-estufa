"""Envia os exemplos a um caminho isolado no Orion e compara os atributos ao reler."""
import argparse
from datetime import datetime
import json
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlencode
from urllib.request import Request, urlopen
from uuid import uuid4


def request(method, url, headers, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    if data is not None:
        headers = {**headers, "Content-Type": "application/json"}
    req = Request(url, data=data, method=method, headers=headers)
    try:
        with urlopen(req, timeout=10) as response:
            return response.status, response.read()
    except HTTPError as exc:
        raise RuntimeError(f"{method} {url} retornou {exc.code}: {exc.read().decode()}") from exc


def compare(entity, stored):
    for field, expected in entity.items():
        actual = stored[field]
        if field in ("id", "type"):
            matches = actual == expected
        else:
            a, b = actual["value"], expected["value"]
            if expected["type"] == "DateTime":
                a = datetime.fromisoformat(a.replace("Z", "+00:00"))
                b = datetime.fromisoformat(b.replace("Z", "+00:00"))
            matches = actual["type"] == expected["type"] and a == b
        if not matches:
            raise ValueError(f"{entity['id']}.{field}: esperado {expected!r}, recebido {actual!r}")


def load_examples():
    paths = sorted(Path(__file__).with_name("exemplos").glob("*/*.json"))
    examples = {path: json.loads(path.read_text()) for path in paths}
    by_id = {entity["id"]: entity for entity in examples.values()}
    if len(examples) != 12 or len(by_id) != 12:
        raise ValueError("Esperadas 12 entidades com IDs distintos")
    for estufa in ("Estufa01", "Estufa02"):
        prefix = "urn:ngsi-ld:"
        parent = f"{prefix}Estufa:{estufa}"
        expected = {
            f"{prefix}Sensor:{estufa}-Temperature", f"{prefix}Sensor:{estufa}-SoilMoisture",
            f"{prefix}Actuator:{estufa}-Fan", f"{prefix}Actuator:{estufa}-Fan2",
            f"{prefix}Actuator:{estufa}-Irrigation",
        }
        children = {e["id"] for e in by_id.values() if e.get("refEstufa", {}).get("value") == parent}
        if parent not in by_id or children != expected:
            raise ValueError(f"Referências incompletas em {parent}")
    return examples


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orion", default="http://127.0.0.1:1026")
    parser.add_argument("--offline", action="store_true", help="verifica IDs, relações e estados localmente")
    args = parser.parse_args()
    examples = load_examples()
    if args.offline:
        print("12 entidades, 2 estufas e seus vínculos conferidos")
        return
    service_path = "/modelo_" + uuid4().hex
    url = args.orion.rstrip("/") + "/v2/entities"
    headers = {"Fiware-Service": "estufa", "Fiware-ServicePath": service_path}
    print(f"Tenant estufa, caminho temporário {service_path}", flush=True)
    created = []
    try:
        for path, entity in examples.items():
            status, _ = request("POST", url, headers, entity)
            if status != 201:
                raise RuntimeError(f"{path.name}: POST retornou {status}, esperado 201")
            entity_url = url + "/" + quote(entity["id"], safe=":") + "?" + urlencode({"type": entity["type"]})
            created.append(entity_url)
            status, data = request("GET", entity_url, headers)
            if status != 200:
                raise RuntimeError(f"{path.name}: GET retornou {status}, esperado 200")
            compare(entity, json.loads(data))
            print(f"POST 201, GET 200 e conteúdo conferido — {path.parent.name}/{path.name}")
    finally:
        for entity_url in reversed(created):
            request("DELETE", entity_url, headers)


if __name__ == "__main__":
    main()
