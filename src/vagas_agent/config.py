from __future__ import annotations

import os
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

from dotenv import dotenv_values

REPO = Path(__file__).resolve().parents[2]


@dataclass(frozen=True)
class Config:
    dados_dir: Path
    ensaios_por_rodada: int

    @property
    def tracker_db(self) -> Path:
        return self.dados_dir / "tracker.db"

    @property
    def dados_pessoais(self) -> Path:
        return self.dados_dir / "dados-pessoais.md"

    @property
    def respostas_dir(self) -> Path:
        return self.dados_dir / "respostas"

    @property
    def relatorios_dir(self) -> Path:
        return self.dados_dir / "relatorios"

    @property
    def resume_tex(self) -> Path:
        return self.dados_dir / "resume.tex"

    @property
    def resume_pdf(self) -> Path:
        return self.dados_dir / "resume.pdf"


def carregar(env: Mapping[str, str] | None = None, env_file: Path | None = None) -> Config:
    arquivo = env_file if env_file is not None else REPO / ".env"
    valores = {k: v for k, v in dotenv_values(arquivo).items() if v is not None} if arquivo.exists() else {}
    valores.update(os.environ if env is None else env)
    dados_dir = Path(valores.get("VAGAS_DADOS_DIR") or REPO / "dados").expanduser()
    ensaios = int(valores.get("VAGAS_ENSAIOS_POR_RODADA", "5"))
    if ensaios < 1:
        raise ValueError("VAGAS_ENSAIOS_POR_RODADA precisa ser 1 ou mais")
    return Config(dados_dir=dados_dir, ensaios_por_rodada=ensaios)
