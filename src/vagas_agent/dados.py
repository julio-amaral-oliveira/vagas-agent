from __future__ import annotations

from pathlib import Path

SECAO_RESPOSTAS = "## Respostas de formulário"
SECAO_PENDENTES = "## Perguntas pendentes"


def ler(path: Path) -> str:
    return path.read_text()


def acrescentar_na_secao(path: Path, secao: str, linha: str) -> None:
    linhas = path.read_text().splitlines()
    if secao not in linhas:
        if linhas and linhas[-1].strip():
            linhas.append("")
        linhas += [secao, linha]
    else:
        inicio = linhas.index(secao) + 1
        fim = next((i for i in range(inicio, len(linhas)) if linhas[i].startswith("## ")), len(linhas))
        ultima = fim
        while ultima > inicio and not linhas[ultima - 1].strip():
            ultima -= 1
        linhas.insert(ultima, linha)
    path.write_text("\n".join(linhas) + "\n")
