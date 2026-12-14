import time
from pathlib import Path

ARQUIVO = Path("/tmp/estufa-pulso")


def registrar():
    ARQUIVO.touch()


if __name__ == "__main__":
    raise SystemExit(0 if ARQUIVO.exists() and time.time() - ARQUIVO.stat().st_mtime < 15 else 1)
