from __future__ import annotations

import datetime as dt
import json
import re
import unicodedata
from dataclasses import asdict, dataclass, field
from pathlib import Path

ORIGENS = ("dados", "curriculo", "redigido", "sem_resposta", "corrigido")


@dataclass
class Campo:
    rotulo: str
    valor: str | None
    origem: str
    opcoes: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if self.origem not in ORIGENS:
            raise ValueError(f"origem inválida: {self.origem!r}. Use uma de {ORIGENS}")


@dataclass
class ArquivoRespostas:
    vaga_id: str
    url: str
    site: str
    campos: list[Campo]
    aprovado: bool = False
    ensaiado_em: str = field(default_factory=lambda: dt.date.today().isoformat())


def _caminho(pasta: Path, vaga_id: str) -> Path:
    return pasta / f"{vaga_id}.json"


def salvar(pasta: Path, arq: ArquivoRespostas) -> Path:
    pasta.mkdir(parents=True, exist_ok=True)
    destino = _caminho(pasta, arq.vaga_id)
    destino.write_text(json.dumps(asdict(arq), ensure_ascii=False, indent=2))
    return destino


def ler(pasta: Path, vaga_id: str) -> ArquivoRespostas:
    bruto = json.loads(_caminho(pasta, vaga_id).read_text())
    bruto["campos"] = [Campo(**c) for c in bruto["campos"]]
    return ArquivoRespostas(**bruto)


def corrigir(pasta: Path, vaga_id: str, numero: int, valor: str) -> ArquivoRespostas:
    arq = ler(pasta, vaga_id)
    if not 1 <= numero <= len(arq.campos):
        raise IndexError(f"campo {numero} não existe; o arquivo tem {len(arq.campos)} campos")
    campo = arq.campos[numero - 1]
    campo.valor, campo.origem = valor, "corrigido"
    arq.aprovado = False
    salvar(pasta, arq)
    return arq


def aprovar(pasta: Path, vaga_id: str) -> ArquivoRespostas:
    arq = ler(pasta, vaga_id)
    vazios = [c.rotulo for c in arq.campos if c.valor is None or c.valor == ""]
    if vazios:
        raise ValueError("campos sem resposta: " + "; ".join(vazios))
    arq.aprovado = True
    salvar(pasta, arq)
    return arq


def _norm(rotulo: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", rotulo).encode("ascii", "ignore").decode()
    return re.sub(r"[\s*:]+", " ", sem_acento).strip().casefold()


def comparar(arq: ArquivoRespostas, rotulos_na_tela: list[str]) -> dict:
    aprovados = {_norm(c.rotulo): c.rotulo for c in arq.campos}
    na_tela = {_norm(r): r for r in rotulos_na_tela}
    return {
        "novos": [orig for n, orig in na_tela.items() if n not in aprovados],
        "faltando": [orig for n, orig in aprovados.items() if n not in na_tela],
    }


def como_tabela(arq: ArquivoRespostas) -> str:
    linhas = [f"**Vaga {arq.vaga_id}** ({arq.site}) {arq.url}", "",
              "| # | Campo | Valor | Origem |", "|---|---|---|---|"]
    for i, c in enumerate(arq.campos, 1):
        if c.valor is None or c.valor == "":
            valor = "**sem resposta**" + (f" ({' / '.join(c.opcoes)})" if c.opcoes else "")
        else:
            valor = c.valor.replace("\n", "<br>").replace("|", "\\|")
        linhas.append(f"| {i} | {c.rotulo} | {valor} | {c.origem} |")
    linhas.append("")
    linhas.append("Aprovado." if arq.aprovado else "Aguardando revisão.")
    return "\n".join(linhas)
