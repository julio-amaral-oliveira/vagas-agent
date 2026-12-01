from __future__ import annotations

import datetime as dt
import hashlib
import re
import sqlite3
from pathlib import Path

STATUS = frozenset({"rejeitada", "na_fila", "ensaiada", "aprovada", "enviada",
                    "incerta", "manual", "expirada", "mudou"})

COLUNAS = ("id", "link", "empresa", "titulo", "modo", "local", "salario", "nota", "status",
           "motivo", "hash_conteudo", "site_candidatura", "vista_em", "enviada_em")

SCHEMA = """
CREATE TABLE IF NOT EXISTS vagas (
    id TEXT PRIMARY KEY,
    link TEXT NOT NULL,
    empresa TEXT NOT NULL DEFAULT '',
    titulo TEXT NOT NULL DEFAULT '',
    modo TEXT NOT NULL DEFAULT '',
    local TEXT NOT NULL DEFAULT '',
    salario TEXT NOT NULL DEFAULT '',
    nota INTEGER,
    status TEXT NOT NULL,
    motivo TEXT NOT NULL DEFAULT '',
    hash_conteudo TEXT NOT NULL DEFAULT '',
    site_candidatura TEXT NOT NULL DEFAULT '',
    vista_em TEXT NOT NULL,
    enviada_em TEXT
)
"""


def _normalizar(texto: str) -> str:
    return re.sub(r"\s+", " ", texto).strip().casefold()


def hash_conteudo(titulo: str, empresa: str, descricao: str) -> str:
    chave = "|".join([_normalizar(titulo), _normalizar(empresa), _normalizar(descricao)[:300]])
    return hashlib.sha1(chave.encode()).hexdigest()


def _checar_status(status: str) -> None:
    if status not in STATUS:
        raise ValueError(f"status inválido: {status!r}. Use um de {sorted(STATUS)}")


class Tracker:
    def __init__(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self._con = sqlite3.connect(path, check_same_thread=False)  # FastMCP chama ferramentas em threads
        self._con.row_factory = sqlite3.Row
        self._con.execute(SCHEMA)
        self._con.commit()

    def vistas(self, ids: list[str]) -> list[str]:
        if not ids:
            return []
        marcas = ",".join("?" * len(ids))
        rows = self._con.execute(f"SELECT id FROM vagas WHERE id IN ({marcas})", ids)
        conhecidas = {r["id"] for r in rows}
        return [i for i in ids if i in conhecidas]

    def id_por_hash(self, h: str) -> str | None:
        row = self._con.execute("SELECT id FROM vagas WHERE hash_conteudo = ?", (h,)).fetchone()
        return row["id"] if row else None

    def registrar(self, vaga: dict) -> None:
        _checar_status(vaga["status"])
        dados = {c: vaga[c] for c in COLUNAS if c in vaga and c not in ("vista_em", "enviada_em")}
        dados["vista_em"] = dt.date.today().isoformat()
        cols = ",".join(dados)
        marcas = ",".join("?" * len(dados))
        update = ",".join(f"{c}=excluded.{c}" for c in dados if c not in ("id", "vista_em"))
        self._con.execute(
            f"INSERT INTO vagas ({cols}) VALUES ({marcas}) ON CONFLICT(id) DO UPDATE SET {update}",
            list(dados.values()),
        )
        self._con.commit()

    def atualizar(self, id: str, status: str, motivo: str = "") -> None:
        _checar_status(status)
        enviada_em = dt.date.today().isoformat() if status == "enviada" else None
        cur = self._con.execute(
            "UPDATE vagas SET status=?, motivo=?, enviada_em=COALESCE(?, enviada_em) WHERE id=?",
            (status, motivo, enviada_em, id),
        )
        if cur.rowcount == 0:
            raise KeyError(f"vaga {id} não está no tracker")
        self._con.commit()

    def listar(self, status: str | None = None) -> list[dict]:
        if status is None:
            rows = self._con.execute("SELECT * FROM vagas ORDER BY vista_em DESC, nota DESC")
        else:
            _checar_status(status)
            rows = self._con.execute(
                "SELECT * FROM vagas WHERE status=? ORDER BY nota DESC", (status,))
        return [dict(r) for r in rows]
