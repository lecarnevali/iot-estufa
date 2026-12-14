"""Planta simulada (um passo por amostra de campo) e regras de histerese do controlador."""


from contrato import ESTUFAS


def evoluir(estufa, estado, atuadores, ganho, fator_secagem, irrigacao_liquida):
    temperatura, umidade = estado
    equilibrio = estufa.equilibrio_sem_ventilacao - 9 * ventiladores_ativos(atuadores)
    variacao_solo = irrigacao_liquida if atuadores["bomba"] == "ON" else -estufa.secagem * fator_secagem
    return (
        temperatura + ganho * (equilibrio - temperatura),
        min(100.0, max(0.0, umidade + variacao_solo)),
    )


def ventiladores_ativos(atuadores):
    return sum(atuadores[nome] == "ON" for nome in ("vent", "reforco"))


def planta(estufa, estado, atuadores):
    return evoluir(estufa, estado, atuadores, ganho=0.15, fator_secagem=1, irrigacao_liquida=2.5)


def comandos(atuadores, temperatura=None, umidade=None):
    """Histerese sobre a medida: a temperatura comanda os ventiladores, e a umidade, a bomba."""
    if temperatura is not None:
        for nome, ligar, desligar in (("vent", 29.0, 26.0), ("reforco", 31.0, 28.0)):
            if atuadores[nome] == "OFF" and temperatura >= ligar:
                yield nome, "ON"
            elif atuadores[nome] == "ON" and temperatura <= desligar:
                yield nome, "OFF"
    if umidade is not None:
        if atuadores["bomba"] == "OFF" and umidade <= 30.0:
            yield "bomba", "ON"
        elif atuadores["bomba"] == "ON" and umidade >= 42.0:
            yield "bomba", "OFF"


if __name__ == "__main__":
    desligados = dict.fromkeys(("vent", "reforco", "bomba"), "OFF")
    ligados = dict.fromkeys(desligados, "ON")
    fria, quente = ESTUFAS
    assert planta(fria, (28, 35), desligados) == (28.9, 34.25)
    assert planta(quente, (28, 35), desligados) == (29.95, 34.0)
    assert planta(fria, (28, 99), ligados)[1] == 100
    assert planta(fria, (28, 0.2), desligados)[1] == 0
    assert list(comandos(desligados, temperatura=29, umidade=30)) == [("vent", "ON"), ("bomba", "ON")]
    assert list(comandos(desligados, temperatura=31)) == [("vent", "ON"), ("reforco", "ON")]
    assert list(comandos(ligados, temperatura=28, umidade=42)) == [("reforco", "OFF"), ("bomba", "OFF")]
    assert list(comandos(ligados, temperatura=26, umidade=42)) == [(nome, "OFF") for nome in ligados]
    assert list(comandos(desligados, umidade=35)) == []
    assert list(comandos(ligados, temperatura=27)) == [("reforco", "OFF")]
    print("Dinâmica e histerese verificadas")
