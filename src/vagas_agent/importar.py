from __future__ import annotations

import re
import sys
from pathlib import Path

from vagas_agent.config import carregar
from vagas_agent.tracker import Tracker

MAPA_STATUS = {
    "pending": "na_fila", "queued": "na_fila", "rejected": "rejeitada", "applied": "enviada",
    "uncertain": "incerta", "manual": "manual", "expired": "expirada", "changed": "mudou",
}


def _nota(texto: str) -> int | None:
    m = re.search(r"\d+", texto)
    return int(m.group()) if m else None


def importar_markdown(texto: str, tracker: Tracker) -> int:
    linhas = [l for l in texto.splitlines() if l.startswith("|")]
    cabecalho = [c.strip() for c in linhas[0].strip("|").split("|")]
    n = 0
    for linha in linhas[2:]:
        celulas = dict(zip(cabecalho, (c.strip() for c in linha.strip("|").split("|"))))
        tracker.registrar({
            "id": celulas["id"], "link": celulas["link"], "empresa": celulas["company"],
            "titulo": celulas["title"], "modo": celulas["mode"], "local": celulas["location"],
            "salario": "" if celulas["salary"] == "-" else celulas["salary"],
            "nota": _nota(celulas["score"]), "status": MAPA_STATUS[celulas["status"]],
            "motivo": celulas["reason"],
        })
        tracker._con.execute("UPDATE vagas SET vista_em=? WHERE id=?", (celulas["seen"], celulas["id"]))
        n += 1
    tracker._con.commit()
    return n


def main() -> None:
    origem = Path(sys.argv[1])
    tr = Tracker(carregar().tracker_db)
    print(f"{importar_markdown(origem.read_text(), tr)} vagas importadas")


if __name__ == "__main__":
    main()
