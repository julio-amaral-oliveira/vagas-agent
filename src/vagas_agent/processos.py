from __future__ import annotations

import subprocess
from collections.abc import Callable


def _ps() -> str:
    return subprocess.run(["ps", "-axo", "pid=,lstart=,command="],
                          capture_output=True, text=True, check=True).stdout


def playwright_extensao(ps: Callable[[], str] = _ps) -> list[dict]:
    """Processos do Playwright MCP em modo --extension. A extensão atende um cliente por vez."""
    achados = []
    for linha in ps().splitlines():
        if "playwright-mcp" not in linha or "--extension" not in linha:
            continue
        partes = linha.split(None, 6)
        if len(partes) < 7:
            continue
        pid, *inicio, comando = partes
        if "npm exec" in comando or comando.startswith("sh "):
            continue  # o wrapper do npx; o processo node aparece em outra linha
        achados.append({"pid": int(pid), "inicio": " ".join(inicio), "comando": comando[:160]})
    return achados
