# vagas-agent v1 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Um agente, disparado no chat de qualquer harness (Claude Code, Codex, opencode, Hermes), que busca vagas de AI Engineer no LinkedIn, filtra e dá nota com a rubrica do Julio, faz o ensaio do formulário das melhores, mostra o arquivo de respostas para revisão e envia só o que o Julio aprovou.

**Architecture:** Três peças. (1) A skill `skills/vagas/` é a inteligência: fluxo, rubrica, regras de formulário, manhas de cada site. (2) O MCP do projeto (`vagas`, Python/FastMCP) guarda estado e regras fixas: tracker em SQLite, lista fechada, Dados pessoais, arquivos de respostas, busca guest. (3) O Playwright MCP em modo extensão controla o Chrome do Julio, já logado no LinkedIn. A skill é servida pelo MCP via Skills over MCP e também ligada na pasta de skills de cada harness (ver `docs/adr/0002-skill-via-mcp-com-fallback.md`). O preenchimento é feito pelo modelo, sem mapeamento fixo (ver `docs/adr/0001-agente-preenche-formularios.md`).

**Tech Stack:** Python 3.11+, uv, FastMCP, python-dotenv, pytest, SQLite (stdlib), `@playwright/mcp` com a extensão Playwright MCP Bridge no Chrome.

## Global Constraints

- Repo: `/Users/julio-vinicius/Documents/Codigos/vagas-agent`. Vocabulário do `GLOSSARY.md` em código, skill e mensagens: vaga, candidatura, rodada, ensaio, arquivo de respostas, revisão, lista fechada, Dados pessoais, formulário externo.
- Tudo de dado pessoal fica em `dados/` (Dados pessoais, currículo, tracker, respostas, relatórios) e `dados/` está no `.gitignore`. Nada de `dados/` entra em commit. Confira com `git status` antes de cada commit.
- `VAGAS_ENSAIOS_POR_RODADA` (padrão `5`) define quantos ensaios uma rodada faz. `VAGAS_DADOS_DIR` (padrão `<repo>/dados`) define onde ficam os dados. Ambos podem vir do ambiente ou de `<repo>/.env`; o ambiente vence.
- Status de vaga, exatamente estes: `rejeitada`, `na_fila`, `ensaiada`, `aprovada`, `enviada`, `incerta`, `manual`, `expirada`, `mudou`.
- A skill só pode citar ferramentas do MCP `vagas` e do Playwright MCP (`browser_navigate`, `browser_snapshot`, `browser_click`, `browser_type`, `browser_fill_form`, `browser_select_option`, `browser_file_upload`, `browser_evaluate`, `browser_wait_for`, `browser_tabs`). Nenhuma ferramenta específica de um harness.
- O agente nunca clica em Enviar sem `aprovar_ensaio` ter rodado para aquela vaga na revisão, e nunca digita fora da lista fechada.
- Commits sem linha `Co-Authored-By` e sem atribuição de IA.
- Texto para o usuário em português do Brasil.

## File Structure

```
vagas-agent/
├── .env.example                  # VAGAS_ENSAIOS_POR_RODADA, VAGAS_DADOS_DIR
├── .gitignore                    # dados/, .env, .venv, __pycache__
├── GLOSSARY.md                   # já existe
├── README.md                     # instalação e uso
├── pyproject.toml                # pacote vagas_agent, script vagas-agent
├── docs/adr/                     # já existe (0001, 0002)
├── dados/                        # NÃO versionado
│   ├── dados-pessoais.md         # cópia do Dados.md do Obsidian
│   ├── resume.tex / resume.pdf
│   ├── tracker.db
│   ├── respostas/<vaga_id>.json  # um arquivo de respostas por vaga
│   └── relatorios/<AAAA-MM-DD>.md
├── scripts/install.py            # registra MCPs e liga a skill em cada harness
├── skills/vagas/
│   ├── SKILL.md                  # entrada: ramos rodada / revisão / envio, guarda-corpos
│   ├── rodada.md                 # busca, filtro, nota, ensaio, relatório
│   ├── revisao.md                # mostrar, corrigir, aprovar
│   ├── envio.md                  # repreencher o aprovado, conferir, enviar
│   ├── rubrica.md                # filtros A1–A10 e nota 0–100
│   ├── formularios.md            # como deduzir e registrar cada campo
│   └── sites/<site>.md           # manhas de cada site da lista fechada
├── src/vagas_agent/
│   ├── __init__.py
│   ├── config.py                 # Config + carregar()
│   ├── tracker.py                # Tracker (SQLite) + hash_conteudo()
│   ├── importar.py               # importa o vagas-tracker.md antigo
│   ├── sites.py                  # lista fechada
│   ├── respostas.py              # arquivo de respostas
│   ├── dados.py                  # leitura e escrita dos Dados pessoais
│   ├── guest.py                  # busca guest do LinkedIn (sem login)
│   └── server.py                 # FastMCP: ferramentas + Skills over MCP
└── tests/
    ├── conftest.py
    ├── test_config.py
    ├── test_tracker.py
    ├── test_importar.py
    ├── test_sites.py
    ├── test_respostas.py
    ├── test_dados.py
    ├── test_guest.py
    ├── fixtures/guest_search.html
    ├── fixtures/guest_detail.html
    └── test_server.py
```

---

### Task 1: Esqueleto do repo, configuração e migração dos dados

**Files:**
- Create: `pyproject.toml`, `.gitignore`, `.env.example`, `README.md`, `src/vagas_agent/__init__.py`, `src/vagas_agent/config.py`, `tests/conftest.py`, `tests/test_config.py`
- Create (não versionado): `dados/dados-pessoais.md`, `dados/resume.tex`, `dados/resume.pdf`

**Interfaces:**
- Produces: `vagas_agent.config.Config` (dataclass frozen com `dados_dir: Path`, `ensaios_por_rodada: int` e as propriedades `tracker_db`, `dados_pessoais`, `respostas_dir`, `relatorios_dir`, `resume_tex`, `resume_pdf`, todas `Path`); `vagas_agent.config.carregar(env: Mapping[str, str] | None = None) -> Config`; `vagas_agent.config.REPO: Path`.

- [ ] **Step 1: Inicializar o repo e o projeto**

```bash
cd /Users/julio-vinicius/Documents/Codigos/vagas-agent
git init -b main
uv init --lib --name vagas-agent --python 3.11
uv add fastmcp python-dotenv
uv add --dev pytest
```

Depois substitua o `pyproject.toml` gerado pelo abaixo, mantendo as versões que o `uv add` resolveu nas linhas de dependência:

```toml
[project]
name = "vagas-agent"
version = "0.1.0"
description = "Agente de candidatura a vagas: busca, ensaio, revisão e envio."
requires-python = ">=3.11"
dependencies = [
    "fastmcp>=X.Y.Z",        # a versão que o uv resolveu
    "python-dotenv>=X.Y.Z",  # a versão que o uv resolveu
]

[project.scripts]
vagas-agent = "vagas_agent.server:main"

[build-system]
requires = ["hatchling"]
build-backend = "hatchling.build"

[tool.hatch.build.targets.wheel]
packages = ["src/vagas_agent"]

[dependency-groups]
dev = ["pytest>=X.Y.Z"]      # a versão que o uv resolveu

[tool.pytest.ini_options]
testpaths = ["tests"]
pythonpath = ["src"]
```

- [ ] **Step 2: `.gitignore` e `.env.example`**

`.gitignore`:
```
dados/
.env
.venv/
__pycache__/
*.pyc
```

`.env.example`:
```
# Quantos ensaios uma rodada faz (vagas de maior nota).
VAGAS_ENSAIOS_POR_RODADA=5
# Pasta dos dados pessoais. Padrão: <repo>/dados
# VAGAS_DADOS_DIR=
```

- [ ] **Step 3: Copiar os dados do Obsidian para `dados/`**

```bash
mkdir -p dados/respostas dados/relatorios
cp "/Users/julio-vinicius/Documents/obsidian/diario/carreira/Dados.md" dados/dados-pessoais.md
cp /Users/julio-vinicius/Documents/obsidian/diario/carreira/resume.tex dados/resume.tex
cp /Users/julio-vinicius/Documents/obsidian/diario/carreira/resume.pdf dados/resume.pdf
git status --short
```
Expected: `dados/` não aparece na saída do `git status`.

- [ ] **Step 4: Escrever o teste de configuração**

`tests/conftest.py`:
```python
import pytest
from vagas_agent.config import Config


@pytest.fixture
def cfg(tmp_path):
    (tmp_path / "respostas").mkdir()
    (tmp_path / "relatorios").mkdir()
    return Config(dados_dir=tmp_path, ensaios_por_rodada=5)
```

`tests/test_config.py`:
```python
import pytest
from vagas_agent.config import REPO, carregar


def test_padroes(tmp_path):
    cfg = carregar({}, env_file=tmp_path / "nao-existe.env")
    assert cfg.ensaios_por_rodada == 5
    assert cfg.dados_dir == REPO / "dados"
    assert cfg.tracker_db == REPO / "dados" / "tracker.db"
    assert cfg.respostas_dir == REPO / "dados" / "respostas"


def test_ambiente_vence_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("VAGAS_ENSAIOS_POR_RODADA=8\n")
    assert carregar({}, env_file=env_file).ensaios_por_rodada == 8
    assert carregar({"VAGAS_ENSAIOS_POR_RODADA": "2"}, env_file=env_file).ensaios_por_rodada == 2


def test_dados_dir_customizado(tmp_path):
    cfg = carregar({"VAGAS_DADOS_DIR": str(tmp_path)}, env_file=tmp_path / "x.env")
    assert cfg.dados_pessoais == tmp_path / "dados-pessoais.md"


def test_ensaios_invalido(tmp_path):
    with pytest.raises(ValueError):
        carregar({"VAGAS_ENSAIOS_POR_RODADA": "0"}, env_file=tmp_path / "x.env")
```

- [ ] **Step 5: Rodar e ver falhar**

Run: `uv run pytest tests/test_config.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'vagas_agent.config'`

- [ ] **Step 6: Implementar `config.py`**

`src/vagas_agent/__init__.py`: arquivo vazio (apague o `hello()` que o `uv init` criou).

`src/vagas_agent/config.py`:
```python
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
```

- [ ] **Step 7: Rodar e ver passar**

Run: `uv run pytest tests/test_config.py -v`
Expected: 4 passed

- [ ] **Step 8: README mínimo**

`README.md`:
```markdown
# vagas-agent

Agente que busca vagas de AI Engineer no LinkedIn, faz o ensaio do formulário das melhores e envia só o que você aprovar na revisão. Funciona em Claude Code, Codex, opencode e Hermes.

## Instalação

1. Instale a extensão Playwright MCP Bridge no Chrome e deixe o Chrome aberto, logado no LinkedIn.
2. `uv sync`
3. `cp .env.example .env` e ajuste se quiser.
4. Coloque em `dados/`: `dados-pessoais.md`, `resume.tex`, `resume.pdf`. A pasta não é versionada.
5. `uv run python scripts/install.py`

## Uso

No chat do harness: "roda as vagas" (rodada), "mostra os ensaios" (revisão), "envia a 2" (envio).
```

- [ ] **Step 9: Commit**

```bash
git status --short   # conferir: nada de dados/
git add .gitignore .env.example README.md pyproject.toml uv.lock src tests GLOSSARY.md docs
git commit -m "chore: esqueleto do vagas-agent com configuração"
```

---

### Task 2: Tracker em SQLite e importação do tracker antigo

**Files:**
- Create: `src/vagas_agent/tracker.py`, `src/vagas_agent/importar.py`, `tests/test_tracker.py`, `tests/test_importar.py`

**Interfaces:**
- Consumes: `Config.tracker_db` (Task 1).
- Produces:
  - `STATUS: frozenset[str]` com os 9 status das Global Constraints.
  - `hash_conteudo(titulo: str, empresa: str, descricao: str) -> str`
  - `class Tracker(path: Path)` com `vistas(ids: list[str]) -> list[str]`, `id_por_hash(h: str) -> str | None`, `registrar(vaga: dict) -> None`, `atualizar(id: str, status: str, motivo: str = "") -> None`, `listar(status: str | None = None) -> list[dict]`.
  - Colunas de `vaga` (chaves do dict): `id`, `link`, `empresa`, `titulo`, `modo`, `local`, `salario`, `nota`, `status`, `motivo`, `hash_conteudo`, `site_candidatura`, `vista_em`, `enviada_em`.
  - `importar_markdown(texto: str, tracker: Tracker) -> int` (quantas linhas importou).

- [ ] **Step 1: Teste do tracker**

`tests/test_tracker.py`:
```python
import datetime as dt

import pytest
from vagas_agent.tracker import Tracker, hash_conteudo


@pytest.fixture
def tr(cfg):
    return Tracker(cfg.tracker_db)


def vaga(**kw):
    base = {"id": "1", "link": "https://www.linkedin.com/jobs/view/1/", "status": "na_fila",
            "empresa": "Acme", "titulo": "AI Engineer", "nota": 70}
    base.update(kw)
    return base


def test_registrar_e_listar(tr):
    tr.registrar(vaga())
    [row] = tr.listar()
    assert row["empresa"] == "Acme"
    assert row["vista_em"] == dt.date.today().isoformat()


def test_vistas_devolve_so_conhecidas(tr):
    tr.registrar(vaga(id="1"))
    assert tr.vistas(["1", "2"]) == ["1"]


def test_registrar_de_novo_preserva_vista_em(tr):
    tr.registrar(vaga())
    tr._con.execute("UPDATE vagas SET vista_em='2026-01-01'")
    tr.registrar(vaga(nota=80))
    [row] = tr.listar()
    assert row["nota"] == 80
    assert row["vista_em"] == "2026-01-01"


def test_status_invalido(tr):
    with pytest.raises(ValueError):
        tr.registrar(vaga(status="pending"))


def test_atualizar_enviada_grava_data(tr):
    tr.registrar(vaga())
    tr.atualizar("1", "enviada")
    [row] = tr.listar("enviada")
    assert row["enviada_em"] == dt.date.today().isoformat()


def test_atualizar_vaga_inexistente(tr):
    with pytest.raises(KeyError):
        tr.atualizar("999", "manual")


def test_hash_ignora_caixa_e_espacos():
    a = hash_conteudo("AI Engineer", "AI/R", "Construir   agentes " + "x" * 400)
    b = hash_conteudo("ai engineer", "ai/r", "construir agentes " + "x" * 400 + "diferente no fim")
    assert a == b


def test_id_por_hash(tr):
    h = hash_conteudo("t", "e", "d")
    tr.registrar(vaga(hash_conteudo=h))
    assert tr.id_por_hash(h) == "1"
    assert tr.id_por_hash("outro") is None
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/test_tracker.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'vagas_agent.tracker'`

- [ ] **Step 3: Implementar `tracker.py`**

```python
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
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest tests/test_tracker.py -v`
Expected: 8 passed

- [ ] **Step 5: Teste da importação**

O tracker antigo (`obsidian/diario/carreira/vagas-tracker.md`) tem o cabeçalho `| id | link | company | title | mode | location | salary | score | status | reason | seen | applied |`.

`tests/test_importar.py`:
```python
from vagas_agent.importar import importar_markdown
from vagas_agent.tracker import Tracker

ANTIGO = """\
| id | link | company | title | mode | location | salary | score | status | reason | seen | applied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 111 | https://www.linkedin.com/jobs/view/111/ | Avenue Code | Senior AI Engineer | remote | Brazil | - | 75 | pending | | 2026-10-25 | |
| 222 | https://www.linkedin.com/jobs/view/222/ | Sora Union | AI Engineer | remote | Brazil | - | ~55 | rejected | core-gate (PyTorch) | 2026-10-25 | |
| 333 | https://www.linkedin.com/jobs/view/333/ | Open Earth | Data Engineer | remote | Brazil | - | - | rejected | A9 | 2026-10-25 | |
"""


def test_importa_e_mapeia_status(cfg):
    tr = Tracker(cfg.tracker_db)
    assert importar_markdown(ANTIGO, tr) == 3
    por_id = {r["id"]: r for r in tr.listar()}
    assert por_id["111"]["status"] == "na_fila"
    assert por_id["111"]["nota"] == 75
    assert por_id["222"]["status"] == "rejeitada"
    assert por_id["222"]["nota"] == 55
    assert por_id["222"]["motivo"] == "core-gate (PyTorch)"
    assert por_id["333"]["nota"] is None
    assert por_id["111"]["vista_em"] == "2026-10-25"
```

- [ ] **Step 6: Rodar e ver falhar**

Run: `uv run pytest tests/test_importar.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'vagas_agent.importar'`

- [ ] **Step 7: Implementar `importar.py`**

```python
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
```

- [ ] **Step 8: Rodar e ver passar; importar o tracker real**

Run: `uv run pytest tests/test_importar.py -v`
Expected: 1 passed

Run: `uv run python -m vagas_agent.importar "/Users/julio-vinicius/Documents/obsidian/diario/carreira/vagas-tracker.md"`
Expected: `10 vagas importadas`

- [ ] **Step 9: Commit**

```bash
git status --short   # conferir: nada de dados/
git add src/vagas_agent/tracker.py src/vagas_agent/importar.py tests/test_tracker.py tests/test_importar.py
git commit -m "feat: tracker de vagas em SQLite com importação do tracker antigo"
```

---

### Task 3: Lista fechada

**Files:**
- Create: `src/vagas_agent/sites.py`, `tests/test_sites.py`

**Interfaces:**
- Produces: `LISTA_FECHADA: dict[str, tuple[str, ...]]` (nome do site → sufixos de domínio); `site_de(url: str) -> str | None`.

A lista começa com 10 candidatos. A Task 9 confirma, com uma vaga real de cada, que o site aceita envio sem criar conta, e tira da lista o que exigir conta.

- [ ] **Step 1: Teste**

`tests/test_sites.py`:
```python
import pytest
from vagas_agent.sites import LISTA_FECHADA, site_de


@pytest.mark.parametrize("url,site", [
    ("https://www.linkedin.com/jobs/view/123/", "linkedin"),
    ("https://br.linkedin.com/jobs/view/123/", "linkedin"),
    ("https://boards.greenhouse.io/acme/jobs/1", "greenhouse"),
    ("https://job-boards.greenhouse.io/acme/jobs/1", "greenhouse"),
    ("https://jobs.lever.co/acme/abc", "lever"),
    ("https://jobs.ashbyhq.com/acme/abc", "ashby"),
    ("https://apply.workable.com/acme/j/ABC/", "workable"),
    ("https://acme.teamtailor.com/jobs/1", "teamtailor"),
])
def test_site_conhecido(url, site):
    assert site_de(url) == site


@pytest.mark.parametrize("url", [
    "https://acme.gupy.io/jobs/1",
    "https://evil-linkedin.com/jobs/1",
    "https://linkedin.com.evil.io/x",
    "https://acme.com/careers?gh_jid=1",
    "nao e url",
])
def test_fora_da_lista(url):
    assert site_de(url) is None


def test_lista_tem_linkedin():
    assert "linkedin" in LISTA_FECHADA
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/test_sites.py -v`
Expected: FAIL com `ModuleNotFoundError`

- [ ] **Step 3: Implementar `sites.py`**

```python
from __future__ import annotations

from urllib.parse import urlparse

# Sites onde o agente pode preencher formulários. Fora deles não digita nada.
# Cada site precisa de um arquivo em skills/vagas/sites/<nome>.md.
LISTA_FECHADA: dict[str, tuple[str, ...]] = {
    "linkedin": ("linkedin.com",),
    "greenhouse": ("greenhouse.io",),
    "lever": ("jobs.lever.co",),
    "ashby": ("jobs.ashbyhq.com",),
    "workable": ("apply.workable.com",),
    "teamtailor": ("teamtailor.com",),
    "smartrecruiters": ("jobs.smartrecruiters.com",),
    "recruitee": ("recruitee.com",),
    "breezy": ("breezy.hr",),
    "bamboohr": ("bamboohr.com",),
}


def site_de(url: str) -> str | None:
    host = (urlparse(url).hostname or "").casefold()
    if not host:
        return None
    for nome, dominios in LISTA_FECHADA.items():
        if any(host == d or host.endswith("." + d) for d in dominios):
            return nome
    return None
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest tests/test_sites.py -v`
Expected: 14 passed

- [ ] **Step 5: Commit**

```bash
git add src/vagas_agent/sites.py tests/test_sites.py
git commit -m "feat: lista fechada de sites de candidatura"
```

---

### Task 4: Arquivo de respostas

**Files:**
- Create: `src/vagas_agent/respostas.py`, `tests/test_respostas.py`

**Interfaces:**
- Produces:
  - `ORIGENS = ("dados", "curriculo", "redigido", "sem_resposta", "corrigido")`
  - `@dataclass Campo(rotulo: str, valor: str | None, origem: str, opcoes: list[str] = [])`
  - `@dataclass ArquivoRespostas(vaga_id: str, url: str, site: str, campos: list[Campo], aprovado: bool = False, ensaiado_em: str = <hoje>)`
  - `salvar(pasta: Path, arq: ArquivoRespostas) -> Path`
  - `ler(pasta: Path, vaga_id: str) -> ArquivoRespostas` (levanta `FileNotFoundError`)
  - `corrigir(pasta: Path, vaga_id: str, numero: int, valor: str) -> ArquivoRespostas` (número 1-based; desaprova)
  - `aprovar(pasta: Path, vaga_id: str) -> ArquivoRespostas` (levanta `ValueError` se algum campo estiver sem valor)
  - `comparar(arq: ArquivoRespostas, rotulos_na_tela: list[str]) -> dict` com chaves `novos: list[str]` e `faltando: list[str]`
  - `como_tabela(arq: ArquivoRespostas) -> str` (markdown numerado)

- [ ] **Step 1: Teste**

`tests/test_respostas.py`:
```python
import pytest
from vagas_agent import respostas as r


def arquivo():
    return r.ArquivoRespostas(
        vaga_id="42", url="https://jobs.lever.co/acme/1", site="lever",
        campos=[
            r.Campo("Nome completo", "Julio", "dados"),
            r.Campo("Pretensão salarial", "14000", "dados"),
            r.Campo("Por que a Acme?", "Porque ...", "redigido"),
            r.Campo("Aceita trabalhar com Java?", None, "sem_resposta", ["Sim", "Não"]),
        ],
    )


def test_salvar_e_ler(cfg):
    r.salvar(cfg.respostas_dir, arquivo())
    lido = r.ler(cfg.respostas_dir, "42")
    assert lido.campos[1].valor == "14000"
    assert lido.campos[3].opcoes == ["Sim", "Não"]
    assert lido.aprovado is False


def test_corrigir_desaprova_e_marca_origem(cfg):
    arq = arquivo()
    arq.aprovado = True
    r.salvar(cfg.respostas_dir, arq)
    novo = r.corrigir(cfg.respostas_dir, "42", 2, "15000")
    assert novo.campos[1].valor == "15000"
    assert novo.campos[1].origem == "corrigido"
    assert novo.aprovado is False


def test_corrigir_numero_invalido(cfg):
    r.salvar(cfg.respostas_dir, arquivo())
    with pytest.raises(IndexError):
        r.corrigir(cfg.respostas_dir, "42", 9, "x")


def test_aprovar_exige_todos_os_valores(cfg):
    r.salvar(cfg.respostas_dir, arquivo())
    with pytest.raises(ValueError, match="Aceita trabalhar com Java"):
        r.aprovar(cfg.respostas_dir, "42")
    r.corrigir(cfg.respostas_dir, "42", 4, "Não")
    assert r.aprovar(cfg.respostas_dir, "42").aprovado is True


def test_comparar_ignora_acento_caixa_e_asterisco():
    resultado = r.comparar(arquivo(), [
        "nome completo *", "PRETENSAO SALARIAL", "Por que a Acme?",
        "Aceita trabalhar com Java?", "Link do GitHub",
    ])
    assert resultado == {"novos": ["Link do GitHub"], "faltando": []}


def test_comparar_detecta_campo_que_sumiu():
    resultado = r.comparar(arquivo(), ["Nome completo", "Pretensão salarial", "Por que a Acme?"])
    assert resultado["faltando"] == ["Aceita trabalhar com Java?"]


def test_como_tabela_numera_e_marca_sem_resposta():
    tabela = r.como_tabela(arquivo())
    assert "| 2 | Pretensão salarial | 14000 | dados |" in tabela
    assert "| 4 | Aceita trabalhar com Java? | **sem resposta** (Sim / Não) | sem_resposta |" in tabela
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/test_respostas.py -v`
Expected: FAIL com `ModuleNotFoundError`

- [ ] **Step 3: Implementar `respostas.py`**

```python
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
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest tests/test_respostas.py -v`
Expected: 7 passed

- [ ] **Step 5: Commit**

```bash
git add src/vagas_agent/respostas.py tests/test_respostas.py
git commit -m "feat: arquivo de respostas com correção, aprovação e comparação"
```

---

### Task 5: Dados pessoais

**Files:**
- Create: `src/vagas_agent/dados.py`, `tests/test_dados.py`

**Interfaces:**
- Produces: `ler(path: Path) -> str`; `acrescentar_na_secao(path: Path, secao: str, linha: str) -> None` (cria a seção no fim se não existir); constantes `SECAO_RESPOSTAS = "## Respostas de formulário"`, `SECAO_PENDENTES = "## Perguntas pendentes"`.

- [ ] **Step 1: Teste**

`tests/test_dados.py`:
```python
from vagas_agent import dados

BASE = """Nome: Julio
Cidade: Campinas

## Respostas de formulário
- Inglês: avançado

## Perguntas pendentes
A skill acrescenta aqui.
"""


def test_acrescenta_no_fim_da_secao_certa(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(BASE)
    dados.acrescentar_na_secao(p, dados.SECAO_RESPOSTAS, "- Aviso prévio: 30 dias")
    texto = p.read_text()
    assert "- Inglês: avançado\n- Aviso prévio: 30 dias\n\n## Perguntas pendentes" in texto


def test_cria_secao_que_nao_existe(tmp_path):
    p = tmp_path / "d.md"
    p.write_text("Nome: Julio\n")
    dados.acrescentar_na_secao(p, dados.SECAO_PENDENTES, "- [42] Sabe Java? (Sim / Não)")
    assert p.read_text().endswith("## Perguntas pendentes\n- [42] Sabe Java? (Sim / Não)\n")


def test_ler(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(BASE)
    assert "Campinas" in dados.ler(p)
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/test_dados.py -v`
Expected: FAIL com `ModuleNotFoundError`

- [ ] **Step 3: Implementar `dados.py`**

```python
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
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest tests/test_dados.py -v`
Expected: 3 passed

- [ ] **Step 5: Commit**

```bash
git add src/vagas_agent/dados.py tests/test_dados.py
git commit -m "feat: leitura e escrita dos Dados pessoais"
```

---

### Task 6: Busca guest do LinkedIn

Porta do `ai-job-search/hermes-linkedin-jobs-search/scripts/guest_search.py` como módulo testável. A busca guest é o plano B: ela só honra `f_TPR` e ignora remoto, senioridade e `geoId`.

**Files:**
- Create: `src/vagas_agent/guest.py`, `tests/test_guest.py`, `tests/fixtures/guest_search.html`, `tests/fixtures/guest_detail.html`

**Interfaces:**
- Produces: `parse_cards(html: str) -> list[dict]` (chaves `id`, `title`, `company`, `location`, `date`); `parse_detalhe(html: str) -> dict` (chaves `title`, `company`, `location`, `desc`, `criteria`); `buscar(keywords: list[str], location: str = "Brazil", f_tpr: str | None = "r604800", pages: int = 3, fetch: Callable[[str], str] = fetch, pausa: float = 0.7) -> list[dict]`; `detalhe(job_id: str, fetch=fetch) -> dict`.

- [ ] **Step 1: Fixtures**

`tests/fixtures/guest_search.html`:
```html
<li><div class="base-card" data-entity-urn="urn:li:jobPosting:4435268612">
<h3 class="base-search-card__title">Senior AI Engineer</h3>
<h4 class="base-search-card__subtitle"><a>Avenue Code</a></h4>
<span class="job-search-card__location">Brazil</span>
<time class="job-search-card__listdate" datetime="2026-10-24">1 day ago</time>
</div></li>
<li><div class="base-card" data-entity-urn="urn:li:jobPosting:4482122809">
<h3 class="base-search-card__title">AI Engineer &amp; LLM</h3>
<h4 class="base-search-card__subtitle"><a>Nortal</a></h4>
<span class="job-search-card__location">São Paulo, Brazil</span>
<time class="job-search-card__listdate" datetime="2026-10-23">2 days ago</time>
</div></li>
```

`tests/fixtures/guest_detail.html`:
```html
<h2 class="topcard__title top-card-layout__title">Senior AI Engineer</h2>
<a class="topcard__org-name-link" href="#">Avenue Code</a>
<span class="topcard__flavor topcard__flavor--bullet">Brazil</span>
<div class="show-more-less-html__markup">Você irá <b>construir agentes</b> com LangGraph.</div>
<ul><li>
<h3 class="description__job-criteria-subheader">Seniority level</h3>
<span class="description__job-criteria-text">Mid-Senior level</span>
</li></ul>
```

- [ ] **Step 2: Teste**

`tests/test_guest.py`:
```python
from pathlib import Path

from vagas_agent import guest

FIX = Path(__file__).parent / "fixtures"


def test_parse_cards():
    cards = guest.parse_cards((FIX / "guest_search.html").read_text())
    assert [c["id"] for c in cards] == ["4435268612", "4482122809"]
    assert cards[1]["title"] == "AI Engineer & LLM"
    assert cards[1]["company"] == "Nortal"
    assert cards[0]["date"] == "1 day ago"


def test_parse_detalhe():
    d = guest.parse_detalhe((FIX / "guest_detail.html").read_text())
    assert d["desc"] == "Você irá construir agentes com LangGraph."
    assert d["criteria"] == {"Seniority level": "Mid-Senior level"}


def test_buscar_pagina_ate_vazio_e_deduplica():
    pagina = (FIX / "guest_search.html").read_text()
    chamadas = []

    def fake_fetch(url):
        chamadas.append(url)
        return pagina if "start=0" in url else ""

    vagas = guest.buscar(["AI Engineer", "LLM Engineer"], pages=3, fetch=fake_fetch, pausa=0)
    assert len(vagas) == 2
    assert len(chamadas) == 4  # duas palavras-chave x (página 0 + página vazia)
    assert "f_TPR=r604800" in chamadas[0]
    assert vagas[0]["query"] == "AI Engineer @ Brazil"


def test_buscar_para_a_palavra_chave_no_erro():
    def fake_fetch(url):
        raise OSError("HTTP 429")

    assert guest.buscar(["AI Engineer"], fetch=fake_fetch, pausa=0) == []
```

- [ ] **Step 3: Rodar e ver falhar**

Run: `uv run pytest tests/test_guest.py -v`
Expected: FAIL com `ModuleNotFoundError`

- [ ] **Step 4: Implementar `guest.py`**

```python
from __future__ import annotations

import html
import re
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable

BASE = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETALHE = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{}"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def _limpar(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", html.unescape(s)).strip()
    return re.sub(r"\s+([.,;:!?])", r"\1", s)


def _pegar(padrao: str, texto: str) -> str:
    m = re.search(padrao, texto, re.S)
    return _limpar(m.group(1)) if m else ""


def parse_cards(pagina: str) -> list[dict]:
    cards = []
    for pedaco in pagina.split('data-entity-urn="urn:li:jobPosting:')[1:]:
        m = re.match(r"(\d+)", pedaco)
        if not m:
            continue
        cards.append({
            "id": m.group(1),
            "title": _pegar(r"<h3[^>]*>(.*?)</h3>", pedaco),
            "company": _pegar(r"<h4[^>]*>(.*?)</h4>", pedaco),
            "location": _pegar(r"job-search-card__location[^>]*>(.*?)</span>", pedaco),
            "date": _pegar(r"<time[^>]*>(.*?)</time>", pedaco),
        })
    return cards


def parse_detalhe(pagina: str) -> dict:
    criterios = re.findall(
        r"description__job-criteria-subheader[^>]*>(.*?)</h3>.*?"
        r"description__job-criteria-text[^>]*>(.*?)</span>", pagina, re.S)
    return {
        "title": _pegar(r'class="topcard__title[^"]*">(.*?)</h2>', pagina),
        "company": _pegar(r"topcard__org-name-link[^>]*>(.*?)</a>", pagina),
        "location": _pegar(r"topcard__flavor--bullet[^>]*>(.*?)</span>", pagina),
        "desc": _pegar(r"show-more-less-html__markup[^>]*>(.*?)</div>", pagina),
        "criteria": {_limpar(k): _limpar(v) for k, v in criterios},
    }


def buscar(keywords: list[str], location: str = "Brazil", f_tpr: str | None = "r604800",
           pages: int = 3, fetch: Callable[[str], str] = fetch, pausa: float = 0.7) -> list[dict]:
    vagas: dict[str, dict] = {}
    for kw in keywords:
        for pagina in range(pages):
            params = {"keywords": kw, "location": location, "start": pagina * 10}
            if f_tpr:
                params["f_TPR"] = f_tpr
            try:
                cards = parse_cards(fetch(f"{BASE}?{urllib.parse.urlencode(params)}"))
            except Exception as e:  # 429 e afins: para esta palavra-chave e segue
                print(f"erro {kw} página {pagina}: {e}", file=sys.stderr)
                break
            for c in cards:
                c["query"] = f"{kw} @ {location}"
                vagas.setdefault(c["id"], c)
            if not cards:
                break
            time.sleep(pausa)
    return list(vagas.values())


def detalhe(job_id: str, fetch: Callable[[str], str] = fetch) -> dict:
    return {"id": job_id, **parse_detalhe(fetch(DETALHE.format(job_id)))}
```

- [ ] **Step 5: Rodar e ver passar**

Run: `uv run pytest tests/test_guest.py -v`
Expected: 4 passed

- [ ] **Step 6: Commit**

```bash
git add src/vagas_agent/guest.py tests/test_guest.py tests/fixtures
git commit -m "feat: busca guest do LinkedIn como plano B"
```

---

### Task 7: Servidor MCP

**Files:**
- Create: `src/vagas_agent/server.py`, `tests/test_server.py`

**Interfaces:**
- Consumes: `Config`, `carregar` (Task 1); `Tracker`, `hash_conteudo` (Task 2); `site_de` (Task 3); módulo `respostas` (Task 4); módulo `dados` (Task 5); módulo `guest` (Task 6).
- Produces: `criar_servidor(cfg: Config) -> FastMCP` e `main() -> None`. Ferramentas MCP (nome exato → parâmetros → retorno), que a skill da Task 8 usa:
  - `configuracao()` → `{"ensaios_por_rodada": int, "resume_pdf": str, "resume_tex": str, "resume_pdf_desatualizado": bool}`
  - `vagas_vistas(ids: list[str])` → `list[str]`
  - `checar_duplicata(titulo: str, empresa: str, descricao: str)` → `str | None` (id da vaga igual já vista)
  - `registrar_vaga(id, link, status, empresa="", titulo="", modo="", local="", salario="", nota: int | None = None, motivo="", descricao="", site_candidatura="")` → `str`
  - `atualizar_vaga(id: str, status: str, motivo: str = "")` → `str`
  - `listar_vagas(status: str | None = None)` → `list[dict]`
  - `checar_site(url: str)` → `{"site": str | None, "permitido": bool}`
  - `ler_dados_pessoais()` → `str`
  - `salvar_resposta_padrao(pergunta: str, resposta: str)` → `str`
  - `registrar_pergunta_pendente(vaga_id: str, pergunta: str, opcoes: list[str] = [])` → `str`
  - `salvar_ensaio(vaga_id: str, url: str, campos: list[dict])` → `str` (tabela); `campos` = `[{"rotulo", "valor", "origem", "opcoes"?}]`
  - `ver_ensaio(vaga_id: str)` → `str` (tabela)
  - `corrigir_campo(vaga_id: str, numero: int, valor: str)` → `str` (tabela)
  - `aprovar_ensaio(vaga_id: str)` → `str`
  - `conferir_formulario(vaga_id: str, rotulos_na_tela: list[str])` → `{"pode_enviar": bool, "novos": list[str], "faltando": list[str]}`
  - `registrar_envio(vaga_id: str, confirmado: bool)` → `str`
  - `buscar_guest(keywords: list[str], location: str = "Brazil", f_tpr: str = "r604800", pages: int = 3)` → `list[dict]`
  - `salvar_relatorio(markdown: str)` → `str` (caminho)

- [ ] **Step 1: Teste**

`tests/test_server.py`:
```python
import asyncio

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from vagas_agent.server import criar_servidor


def chamar(mcp, nome, args=None):
    async def _go():
        async with Client(mcp) as c:
            return (await c.call_tool(nome, args or {})).data
    return asyncio.run(_go())


@pytest.fixture
def mcp(cfg):
    cfg.dados_pessoais.write_text("Nome: Julio\n\n## Respostas de formulário\n- Inglês: avançado\n")
    return criar_servidor(cfg)


def test_checar_site(mcp):
    assert chamar(mcp, "checar_site", {"url": "https://jobs.lever.co/a/1"}) == {"site": "lever", "permitido": True}
    assert chamar(mcp, "checar_site", {"url": "https://a.gupy.io/1"}) == {"site": None, "permitido": False}


def test_registrar_e_vistas(mcp):
    chamar(mcp, "registrar_vaga", {"id": "1", "link": "https://www.linkedin.com/jobs/view/1/",
                                   "status": "na_fila", "titulo": "AI Engineer", "empresa": "Acme",
                                   "descricao": "construir agentes", "nota": 70})
    assert chamar(mcp, "vagas_vistas", {"ids": ["1", "2"]}) == ["1"]
    assert chamar(mcp, "checar_duplicata", {"titulo": "ai engineer", "empresa": "ACME",
                                            "descricao": "construir  agentes"}) == "1"


def test_fluxo_ensaio_revisao_envio(mcp):
    chamar(mcp, "registrar_vaga", {"id": "7", "link": "https://www.linkedin.com/jobs/view/7/", "status": "na_fila"})
    tabela = chamar(mcp, "salvar_ensaio", {"vaga_id": "7", "url": "https://jobs.lever.co/a/7", "campos": [
        {"rotulo": "Nome", "valor": "Julio", "origem": "dados"},
        {"rotulo": "Sabe Java?", "valor": None, "origem": "sem_resposta", "opcoes": ["Sim", "Não"]},
    ]})
    assert "**sem resposta**" in tabela
    assert chamar(mcp, "listar_vagas", {"status": "ensaiada"})[0]["id"] == "7"

    with pytest.raises(ToolError, match="Sabe Java"):
        chamar(mcp, "aprovar_ensaio", {"vaga_id": "7"})

    chamar(mcp, "corrigir_campo", {"vaga_id": "7", "numero": 2, "valor": "Não"})
    chamar(mcp, "aprovar_ensaio", {"vaga_id": "7"})
    assert chamar(mcp, "listar_vagas", {"status": "aprovada"})[0]["id"] == "7"

    novo = chamar(mcp, "conferir_formulario", {"vaga_id": "7", "rotulos_na_tela": ["Nome", "Sabe Java?", "CPF"]})
    assert novo == {"pode_enviar": False, "novos": ["CPF"], "faltando": []}

    ok = chamar(mcp, "conferir_formulario", {"vaga_id": "7", "rotulos_na_tela": ["Nome *", "Sabe Java?"]})
    assert ok["pode_enviar"] is True

    chamar(mcp, "registrar_envio", {"vaga_id": "7", "confirmado": True})
    assert chamar(mcp, "listar_vagas", {"status": "enviada"})[0]["id"] == "7"


def test_ensaio_fora_da_lista_fechada_e_recusado(mcp):
    chamar(mcp, "registrar_vaga", {"id": "8", "link": "https://www.linkedin.com/jobs/view/8/", "status": "na_fila"})
    with pytest.raises(ToolError, match="lista fechada"):
        chamar(mcp, "salvar_ensaio", {"vaga_id": "8", "url": "https://a.gupy.io/8", "campos": []})


def test_conferir_sem_aprovacao_e_recusado(mcp):
    chamar(mcp, "registrar_vaga", {"id": "9", "link": "https://www.linkedin.com/jobs/view/9/", "status": "na_fila"})
    chamar(mcp, "salvar_ensaio", {"vaga_id": "9", "url": "https://jobs.lever.co/a/9",
                                  "campos": [{"rotulo": "Nome", "valor": "Julio", "origem": "dados"}]})
    with pytest.raises(ToolError, match="não foi aprovado"):
        chamar(mcp, "conferir_formulario", {"vaga_id": "9", "rotulos_na_tela": ["Nome"]})


def test_resposta_padrao_e_pergunta_pendente(mcp, cfg):
    chamar(mcp, "salvar_resposta_padrao", {"pergunta": "Aviso prévio", "resposta": "30 dias"})
    chamar(mcp, "registrar_pergunta_pendente", {"vaga_id": "7", "pergunta": "Sabe Java?", "opcoes": ["Sim", "Não"]})
    texto = chamar(mcp, "ler_dados_pessoais")
    assert "- Aviso prévio: 30 dias" in texto
    assert "- [7] Sabe Java? (Sim / Não)" in texto


def test_configuracao(mcp):
    conf = chamar(mcp, "configuracao")
    assert conf["ensaios_por_rodada"] == 5
```

- [ ] **Step 2: Rodar e ver falhar**

Run: `uv run pytest tests/test_server.py -v`
Expected: FAIL com `ModuleNotFoundError: No module named 'vagas_agent.server'`

- [ ] **Step 3: Implementar `server.py`**

```python
from __future__ import annotations

import datetime as dt

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError

from vagas_agent import dados, guest, respostas
from vagas_agent.config import REPO, Config, carregar
from vagas_agent.sites import site_de
from vagas_agent.tracker import Tracker, hash_conteudo

SKILLS_DIR = REPO / "skills"


def criar_servidor(cfg: Config) -> FastMCP:
    mcp = FastMCP("vagas", instructions=(
        "Estado e regras do vagas-agent. O fluxo está na skill 'vagas': leia o SKILL.md antes de usar."))
    tracker = Tracker(cfg.tracker_db)

    @mcp.tool
    def configuracao() -> dict:
        """Configuração da rodada e caminhos do currículo."""
        pdf, tex = cfg.resume_pdf, cfg.resume_tex
        desatualizado = pdf.exists() and tex.exists() and tex.stat().st_mtime > pdf.stat().st_mtime
        return {"ensaios_por_rodada": cfg.ensaios_por_rodada, "resume_pdf": str(pdf),
                "resume_tex": str(tex), "resume_pdf_desatualizado": desatualizado}

    @mcp.tool
    def vagas_vistas(ids: list[str]) -> list[str]:
        """Dos ids informados, devolve os que já estão no tracker (filtro A1)."""
        return tracker.vistas(ids)

    @mcp.tool
    def checar_duplicata(titulo: str, empresa: str, descricao: str) -> str | None:
        """Id de uma vaga já vista com o mesmo conteúdo, ou nada (filtro A1)."""
        return tracker.id_por_hash(hash_conteudo(titulo, empresa, descricao))

    @mcp.tool
    def registrar_vaga(id: str, link: str, status: str, empresa: str = "", titulo: str = "",
                       modo: str = "", local: str = "", salario: str = "", nota: int | None = None,
                       motivo: str = "", descricao: str = "", site_candidatura: str = "") -> str:
        """Cria ou atualiza a linha da vaga no tracker."""
        try:
            tracker.registrar({
                "id": id, "link": link, "status": status, "empresa": empresa, "titulo": titulo,
                "modo": modo, "local": local, "salario": salario, "nota": nota, "motivo": motivo,
                "hash_conteudo": hash_conteudo(titulo, empresa, descricao) if descricao else "",
                "site_candidatura": site_candidatura,
            })
        except ValueError as e:
            raise ToolError(str(e)) from e
        return f"vaga {id} registrada como {status}"

    @mcp.tool
    def atualizar_vaga(id: str, status: str, motivo: str = "") -> str:
        """Muda o status de uma vaga."""
        try:
            tracker.atualizar(id, status, motivo)
        except (ValueError, KeyError) as e:
            raise ToolError(str(e)) from e
        return f"vaga {id} agora está {status}"

    @mcp.tool
    def listar_vagas(status: str | None = None) -> list[dict]:
        """Vagas do tracker, opcionalmente filtradas por status."""
        try:
            return tracker.listar(status)
        except ValueError as e:
            raise ToolError(str(e)) from e

    @mcp.tool
    def checar_site(url: str) -> dict:
        """Diz se o link de candidatura está na lista fechada."""
        site = site_de(url)
        return {"site": site, "permitido": site is not None}

    @mcp.tool
    def ler_dados_pessoais() -> str:
        """Conteúdo completo dos Dados pessoais."""
        return dados.ler(cfg.dados_pessoais)

    @mcp.tool
    def salvar_resposta_padrao(pergunta: str, resposta: str) -> str:
        """Acrescenta uma resposta padrão em 'Respostas de formulário' dos Dados pessoais."""
        dados.acrescentar_na_secao(cfg.dados_pessoais, dados.SECAO_RESPOSTAS, f"- {pergunta}: {resposta}")
        return "resposta salva nos Dados pessoais"

    @mcp.tool
    def registrar_pergunta_pendente(vaga_id: str, pergunta: str, opcoes: list[str] = []) -> str:
        """Acrescenta uma pergunta sem resposta em 'Perguntas pendentes' dos Dados pessoais."""
        sufixo = f" ({' / '.join(opcoes)})" if opcoes else ""
        dados.acrescentar_na_secao(cfg.dados_pessoais, dados.SECAO_PENDENTES, f"- [{vaga_id}] {pergunta}{sufixo}")
        return "pergunta registrada"

    @mcp.tool
    def salvar_ensaio(vaga_id: str, url: str, campos: list[dict]) -> str:
        """Grava o arquivo de respostas do ensaio e marca a vaga como ensaiada."""
        site = site_de(url)
        if site is None:
            raise ToolError(f"{url} está fora da lista fechada; marque a vaga como manual")
        try:
            arq = respostas.ArquivoRespostas(
                vaga_id=vaga_id, url=url, site=site,
                campos=[respostas.Campo(**c) for c in campos])
            tracker.atualizar(vaga_id, "ensaiada")
        except (TypeError, ValueError, KeyError) as e:
            raise ToolError(str(e)) from e
        respostas.salvar(cfg.respostas_dir, arq)
        return respostas.como_tabela(arq)

    @mcp.tool
    def ver_ensaio(vaga_id: str) -> str:
        """Tabela numerada do arquivo de respostas da vaga."""
        try:
            return respostas.como_tabela(respostas.ler(cfg.respostas_dir, vaga_id))
        except FileNotFoundError as e:
            raise ToolError(f"vaga {vaga_id} não tem ensaio") from e

    @mcp.tool
    def corrigir_campo(vaga_id: str, numero: int, valor: str) -> str:
        """Troca o valor do campo número N do arquivo de respostas. Desfaz a aprovação."""
        try:
            arq = respostas.corrigir(cfg.respostas_dir, vaga_id, numero, valor)
            tracker.atualizar(vaga_id, "ensaiada")
        except (FileNotFoundError, IndexError, KeyError) as e:
            raise ToolError(str(e)) from e
        return respostas.como_tabela(arq)

    @mcp.tool
    def aprovar_ensaio(vaga_id: str) -> str:
        """Aprova o arquivo de respostas. Só chame quando o Julio aprovar na revisão."""
        try:
            respostas.aprovar(cfg.respostas_dir, vaga_id)
            tracker.atualizar(vaga_id, "aprovada")
        except (FileNotFoundError, ValueError, KeyError) as e:
            raise ToolError(str(e)) from e
        return f"vaga {vaga_id} aprovada para envio"

    @mcp.tool
    def conferir_formulario(vaga_id: str, rotulos_na_tela: list[str]) -> dict:
        """Compara os rótulos do formulário na tela com o arquivo aprovado. Só envie com pode_enviar."""
        try:
            arq = respostas.ler(cfg.respostas_dir, vaga_id)
        except FileNotFoundError as e:
            raise ToolError(f"vaga {vaga_id} não tem ensaio") from e
        if not arq.aprovado:
            raise ToolError(f"o arquivo de respostas da vaga {vaga_id} não foi aprovado")
        diff = respostas.comparar(arq, rotulos_na_tela)
        return {"pode_enviar": not diff["novos"], **diff}

    @mcp.tool
    def registrar_envio(vaga_id: str, confirmado: bool) -> str:
        """Registra o envio: enviada se a confirmação apareceu, incerta se não."""
        status = "enviada" if confirmado else "incerta"
        try:
            tracker.atualizar(vaga_id, status)
        except KeyError as e:
            raise ToolError(str(e)) from e
        return f"vaga {vaga_id} {status}"

    @mcp.tool
    def buscar_guest(keywords: list[str], location: str = "Brazil", f_tpr: str = "r604800",
                     pages: int = 3) -> list[dict]:
        """Busca pública do LinkedIn (plano B). Só honra f_TPR; filtre remoto e senioridade depois."""
        return guest.buscar(keywords, location, f_tpr, pages)

    @mcp.tool
    def salvar_relatorio(markdown: str) -> str:
        """Grava o relatório da rodada em dados/relatorios/<data>.md."""
        cfg.relatorios_dir.mkdir(parents=True, exist_ok=True)
        destino = cfg.relatorios_dir / f"{dt.date.today().isoformat()}.md"
        destino.write_text(markdown)
        return str(destino)

    return mcp


def main() -> None:
    criar_servidor(carregar()).run()
```

- [ ] **Step 4: Rodar e ver passar**

Run: `uv run pytest -v`
Expected: todos passam (8 arquivos de teste)

Se `call_tool(...).data` não existir na versão instalada do FastMCP, troque `.data` no helper `chamar` pelo campo de resultado estruturado da versão (`uv run python -c "import fastmcp; print(fastmcp.__version__)"` e veja `gofastmcp.com/clients/tools`). Não mude as ferramentas.

- [ ] **Step 5: Teste rápido do executável**

Run: `uv run python -c "from vagas_agent.server import criar_servidor, main; from vagas_agent.config import carregar; criar_servidor(carregar()); print('ok')"`
Expected: `ok`, sem traceback. (Não rode `vagas-agent` direto: ele fica esperando um cliente MCP no stdin.)

- [ ] **Step 6: Commit**

```bash
git add src/vagas_agent/server.py tests/test_server.py
git commit -m "feat: servidor MCP com tracker, lista fechada, ensaio e envio"
```

---

### Task 8: A skill `vagas`

**Files:**
- Create: `skills/vagas/SKILL.md`, `skills/vagas/rodada.md`, `skills/vagas/revisao.md`, `skills/vagas/envio.md`, `skills/vagas/formularios.md`, `skills/vagas/rubrica.md`, `skills/vagas/sites/linkedin.md`

**Interfaces:**
- Consumes: as ferramentas MCP da Task 7, exatamente com os nomes listados lá, e as ferramentas do Playwright MCP das Global Constraints.

- [ ] **Step 1: `rubrica.md` a partir da rubrica atual**

```bash
mkdir -p skills/vagas/sites
cp /Users/julio-vinicius/Documents/Codigos/ai-job-search/claude-vagas-linkedin/rubric.md skills/vagas/rubrica.md
```

Edite `skills/vagas/rubrica.md`:
1. Troque o título `# Rubric` por `# Rubrica`.
2. Na linha `A1`, troque "The id is in the tracker, or a hash of normalized title + company + first 300 characters of the description matches a row." por "`vagas_vistas` devolve o id, ou `checar_duplicata` devolve outra vaga com o mesmo conteúdo."
3. Substitua a linha `A10` inteira por:
   `| A10 | O link de candidatura exige login ou conta num site externo. | Easy Apply passa. Site externo sem conta passa no filtro; se não estiver na lista fechada (\`checar_site\`), a vaga entra no ranking mas vai para \`manual\` em vez de ensaio. |`
4. Na tabela da Stage B, linha `H. Apply friction`, troque a célula de pontos por: `Easy Apply = 5. Formulário externo na lista fechada = 4. Fora da lista = 2.`
5. No fim, onde diz que jobs abaixo da linha viram `rejected`, troque `rejected` por `rejeitada`.

- [ ] **Step 2: `SKILL.md`**

```markdown
---
name: vagas
description: Busca vagas de AI Engineer no LinkedIn para o Julio, faz o ensaio do formulário das melhores, mostra o arquivo de respostas para revisão e envia só o que ele aprovar. Use quando ele pedir para rodar as vagas, revisar ensaios ou enviar candidaturas.
---

# vagas

Três ramos. Leia só o arquivo do ramo pedido.

- "roda as vagas", "busca vagas", "rodada" → [rodada.md](rodada.md). Busca, filtra, dá nota e faz o ensaio das melhores. Nunca envia.
- "mostra os ensaios", "revisar", "corrige o campo", "ok 1, 3" → [revisao.md](revisao.md). Mostra, corrige e aprova arquivos de respostas.
- "envia", "manda a 2" → [envio.md](envio.md). Envia só vagas com arquivo de respostas aprovado.
- Sem pedido claro → pergunte qual dos três.

[rubrica.md](rubrica.md) tem os filtros e a nota. [formularios.md](formularios.md) diz como deduzir cada campo. `sites/<site>.md` tem as manhas de cada site da lista fechada.

## Ferramentas

- MCP `vagas`: estado e regras (tracker, lista fechada, Dados pessoais, arquivos de respostas, relatório).
- Playwright MCP: o navegador. Ele está conectado no Chrome do Julio pela extensão, já logado no LinkedIn.

Abra vagas e formulários sempre por URL com `browser_navigate`. Nunca clique em cards de lista: a lista se reorganiza entre a leitura e o clique.

## Tripwires

Um tripwire encerra o ramo na hora. Escreva o que aconteceu no relatório (rodada) ou na resposta (revisão e envio) e pare. Nunca resolva, nunca faça login, nunca tente de novo.

- O LinkedIn mostra checkpoint, CAPTCHA, "atividade incomum", pedido de senha ou a sessão deslogada.
- Uma página 429 ou "too many requests".
- Um formulário pede para criar conta ou digitar senha.
- O Playwright MCP não responde ou não acha o Chrome.

## Ritmo

Aja como uma pessoa lendo: uma página por vez, de 20 a 60 segundos entre páginas do LinkedIn. Uma rodada por dia.

## Guarda-corpos

- Só digite em sites da lista fechada (`checar_site` devolve `permitido: true`).
- Só clique em Enviar no ramo de envio, para vagas com `aprovar_ensaio` feito, e depois de `conferir_formulario` devolver `pode_enviar: true`.
- `aprovar_ensaio` só roda quando o Julio aprovar aquela vaga na conversa atual.
- Afirme só o que está no `resume.tex` ou nos Dados pessoais. Habilidade ou tempo de experiência que não está lá nunca é digitado.
- Envie como arquivo só o `resume.pdf` informado por `configuracao`.
```

- [ ] **Step 3: `rodada.md`**

```markdown
# Rodada

Cinco passos. Cada um termina no seu critério de pronto.

## 1. Preparação

- `configuracao`: guarde `ensaios_por_rodada`. Se `resume_pdf_desatualizado` for true, escreva "recompilar o currículo" no relatório; os ensaios seguem, o envio espera o PDF novo.
- `ler_dados_pessoais`: guarde o texto para os ensaios.
- `browser_navigate` para `https://www.linkedin.com/feed/` e `browser_snapshot`: confirme que está logado.

Pronto quando a sessão está confirmada. Falha é tripwire.

## 2. Coleta

Busque cada consulta em Remoto (`f_WT=2`) e Híbrido Campinas (`f_WT=3`, `location=Campinas`), mid-senior (`f_E=4`), última semana (`f_TPR=r604800`), mais recentes (`sortBy=DD`): `AI Engineer`, `LLM Engineer`, `GenAI`, `Agentic`, `Engenheiro de IA`, `ML Engineer`, `MLOps`, `Desenvolvedor Python IA`.

URL: `https://www.linkedin.com/jobs/search/?keywords=<consulta>&location=Brazil&f_WT=2&f_E=4&f_TPR=r604800&sortBy=DD` (troque os parâmetros para o híbrido). Leia no máximo 3 páginas por consulta (`&start=25`, `&start=50`). Em cada página, rode com `browser_evaluate`:

```js
async () => {
  const first = document.querySelector('[data-occludable-job-id], [data-job-id]');
  let list = first;
  while (list && list.scrollHeight <= list.clientHeight + 10) list = list.parentElement;
  for (let i = 0; i < 12; i++) { (list || window).scrollBy(0, 600); await new Promise(r => setTimeout(r, 400)); }
  const jobs = new Map();
  document.querySelectorAll('[data-occludable-job-id], [data-job-id]').forEach(card => {
    const id = card.getAttribute('data-occludable-job-id') || card.getAttribute('data-job-id');
    const t = card.innerText.split('\n').map(s => s.trim()).filter(Boolean);
    if (id && /^\d+$/.test(id)) jobs.set(id, { id, title: t[0] || '', company: t[1] || '', extra: t.slice(2, 6).join(' | ') });
  });
  return [...jobs.values()];
}
```

Se a busca logada falhar sem tripwire (página vazia, seletor sumiu), use `buscar_guest` com as mesmas consultas e filtre remoto e senioridade pelo texto no passo 3.

Passe todos os ids por `vagas_vistas` e descarte os que voltarem.

Pronto quando cada id novo é candidato.

## 3. Filtro e nota

Aplique a Stage A de [rubrica.md](rubrica.md), do mais barato para o mais caro: A1 a A4 pelo card. Para os que sobrarem, abra `https://www.linkedin.com/jobs/view/<id>/`, expanda "Exibir mais" / "See more" e leia a descrição inteira. Rode `checar_duplicata` com título, empresa e descrição. Aplique o resto da Stage A e dê a nota da Stage B, anotando a evidência de cada componente.

Descubra o link de candidatura: Easy Apply é `https://www.linkedin.com/jobs/view/<id>/`; para "Candidatar-se" externo, leia o `href` do botão com `browser_evaluate` (sem clicar) e passe por `checar_site`.

Registre toda vaga com `registrar_vaga`: rejeitadas com `status="rejeitada"` e o código no `motivo`; aprovadas no filtro com `status="na_fila"`, `nota`, `descricao` e `site_candidatura` (o nome devolvido por `checar_site`, ou vazio).

Pronto quando cada candidato tem linha no tracker e cada rejeitada tem motivo. Vaga cuja descrição não abre é pulada e anotada, nunca avaliada só pelo título.

## 4. Ensaios

Ordene as vagas `na_fila` (desta rodada e das anteriores) pelo ranking da rubrica. Das que passam na nota de corte, pegue as `ensaios_por_rodada` primeiras.

- Fora da lista fechada: `atualizar_vaga(status="manual", motivo="site fora da lista fechada: <host>")`, e pegue a próxima.
- Na lista fechada: faça o ensaio seguindo [formularios.md](formularios.md) e `sites/<site>.md`. Preencha página por página até a tela de envio, **sem clicar em Enviar**. Depois chame `salvar_ensaio` com todos os campos, na ordem em que apareceram. Feche a aba.

Pronto quando cada vaga escolhida está `ensaiada` ou `manual`.

## 5. Relatório

Monte o relatório em markdown e grave com `salvar_relatorio`:
- uma seção por vaga ensaiada, com empresa, título, nota, link e a tabela de `ver_ensaio`;
- vagas `manual` com o motivo;
- rejeições `ambiguous` (A6);
- perguntas registradas em `registrar_pergunta_pendente`;
- tripwires.

Mostre ao Julio o relatório e termine com: "Para revisar: `ok <números>`, `<n>: campo X = valor`, ou `pula <n>`."
```

- [ ] **Step 4: `formularios.md`**

```markdown
# Formulários

Antes de digitar, confira `checar_site` para a URL atual. Fora da lista fechada, pare e marque a vaga como `manual`.

Leia o formulário com `browser_snapshot`. Para cada campo, na ordem em que aparece, decida a origem do valor. A primeira regra que servir vale.

| Origem | Quando | O que fazer |
|---|---|---|
| `dados` | A resposta está nos Dados pessoais (contato, documentos, endereço, respostas de formulário). | Preencha com o valor de lá, no formato que o campo pede. |
| `curriculo` | A resposta está no `resume.tex` (empresas, cargos, datas, formação, tecnologias). | Preencha com o que o currículo afirma, sem arredondar para cima. |
| `redigido` | Texto livre: "por que esta empresa", "conte sobre você", carta de apresentação. | Redija em até 150 palavras, no idioma da vaga, usando só fatos do currículo e da descrição da vaga. |
| `sem_resposta` | Nenhuma das anteriores dá certeza, ou um dropdown não tem opção igual à resposta mapeada, ou a pergunta é sobre tecnologia que o currículo não mostra. | Deixe em branco, chame `registrar_pergunta_pendente` com as opções, e grave o campo com `valor: null` e as `opcoes`. |

Regras:
- Upload de currículo: `browser_file_upload` com o `resume_pdf` de `configuracao`. Nenhum outro arquivo.
- Caixas de consentimento: marque só as obrigatórias (LGPD, política de privacidade). Deixe desmarcadas as de marketing e newsletter. Registre cada caixa como campo, com valor "marcado" ou "desmarcado".
- Vaga internacional (empregador fora do Brasil, salário em USD, anúncio só em inglês): use a pretensão em USD.
- Campo opcional sem resposta conhecida: deixe em branco e registre com `valor: ""` e origem `dados`. Só campo obrigatório vira `sem_resposta`.
- Cada campo vira um item em `salvar_ensaio`: `{"rotulo": <rótulo como aparece na tela>, "valor": <texto>, "origem": <origem>, "opcoes": [<opções, se for escolha>]}`.
```

- [ ] **Step 5: `revisao.md`**

```markdown
# Revisão

1. `listar_vagas(status="ensaiada")`. Para cada uma, mostre `ver_ensaio`, numerando as vagas (1, 2, 3...) na ordem da lista. Esses números valem só nesta conversa.
2. Interprete as respostas do Julio:
   - `<vaga>: <campo> = <valor>` ou pedido em linguagem natural → `corrigir_campo` e mostre a tabela nova. Se o valor corrigido veio dos Dados pessoais, ou era `sem_resposta`, pergunte se é para salvar como resposta padrão; com o sim dele, `salvar_resposta_padrao`.
   - `ok <vagas>` → `aprovar_ensaio` para cada uma. Se der erro de campo sem resposta, mostre os campos e peça o valor.
   - `pula <vaga>` → `atualizar_vaga(status="manual", motivo="pulada na revisão")`.
   - "abre no navegador <vaga>" → abra a URL do ensaio com `browser_navigate`, preencha de novo com os valores do arquivo e pare na tela de envio. O Julio corrige e envia ele mesmo. Quando ele disser que enviou, `registrar_envio(confirmado=true)`.
3. Ao fim, diga quantas vagas estão aprovadas e pergunte se é para enviar agora (ramo de envio).
```

- [ ] **Step 6: `envio.md`**

```markdown
# Envio

Para cada vaga pedida, uma por vez, com o ritmo do SKILL.md.

1. `listar_vagas(status="aprovada")`. Vaga pedida que não está ali: avise e pule.
2. `configuracao`: se `resume_pdf_desatualizado`, pare tudo e peça para recompilar o currículo.
3. Reabra a vaga no LinkedIn e confira de novo A2, A5, A6, A7, A8 e A10 da [rubrica.md](rubrica.md). Falhou: `atualizar_vaga(status="mudou", motivo=<código>)` e pule.
4. `ver_ensaio` para ter o arquivo aprovado. Abra a URL do ensaio e preencha cada página com **exatamente** os valores do arquivo, seguindo `sites/<site>.md`. Não deduza nada novo.
5. A cada página, antes de avançar, chame `conferir_formulario` com todos os rótulos da página. Se `pode_enviar` for false: pare, `atualizar_vaga(status="manual", motivo="campo novo: <novos>")` e avise o Julio que esta vaga vai para revisão no navegador.
6. Na tela final, clique Enviar uma vez.
7. Confirmação visível ("Candidatura enviada", "Application sent", "Thank you for applying") → `registrar_envio(confirmado=true)`. Sem confirmação → `registrar_envio(confirmado=false)`. Vaga `incerta` nunca é reenviada.

No fim, mostre uma tabela: empresa, título, resultado.
```

- [ ] **Step 7: `sites/linkedin.md`**

```markdown
# LinkedIn Easy Apply

- Abra `https://www.linkedin.com/jobs/view/<id>/` e clique no botão cujo texto é "Candidatura simplificada" ou "Easy Apply". O formulário abre num modal.
- O modal tem várias páginas com botão "Avançar"/"Next", depois "Revisar"/"Review", e no fim "Enviar candidatura"/"Submit application". No ensaio, pare na página de revisão.
- Contato (e-mail, telefone, código do país) já vem preenchido do perfil. Registre esses campos com o valor que aparece e origem `dados`.
- Currículo: o LinkedIn mostra os currículos já enviados. Se o `resume.pdf` atual não estiver lá, use "Carregar currículo" com `browser_file_upload`.
- Perguntas de anos de experiência são campos numéricos. Use os números de "Anos de experiência" dos Dados pessoais.
- Ao fechar o modal sem enviar, o LinkedIn pergunta se quer salvar. Escolha "Descartar"/"Discard".
- Confirmação: o modal mostra "Sua candidatura foi enviada" / "Your application was sent".
```

- [ ] **Step 8: Conferir os nomes de ferramenta citados**

Run:
```bash
grep -ohE '`[a-z_]+`' skills/vagas/*.md | sort -u
```
Expected: todo nome que parece ferramenta está na lista da Task 7 ou nas ferramentas do Playwright das Global Constraints. Corrija qualquer outro.

- [ ] **Step 9: Commit**

```bash
git add skills
git commit -m "feat: skill vagas com rodada, revisão, envio e rubrica"
```

---

### Task 9: Lista fechada verificada e manhas de cada site

Trabalho manual com o navegador. Pré-requisito: Chrome aberto com a extensão Playwright MCP Bridge e o Playwright MCP registrado no harness da sessão (`npx @playwright/mcp@latest --extension`).

**Files:**
- Create: `skills/vagas/sites/<site>.md` para cada site que ficar na lista
- Modify: `src/vagas_agent/sites.py` (remover sites que exigem conta), `tests/test_sites.py` (se um site removido aparecer nos casos)

- [ ] **Step 1: Testar a conexão com o Chrome**

No harness, peça: "abra https://www.linkedin.com/jobs/ e me diga se estou logado". Expected: o agente lê a página pelo `browser_snapshot` e confirma o login. Se a extensão não conectar ou cair, anote o erro e troque o Playwright MCP para perfil dedicado: `npx @playwright/mcp@latest --user-data-dir ~/.vagas-agent/chrome-profile`, faça login uma vez nessa janela e siga.

- [ ] **Step 2: Achar uma vaga real por site**

Para cada site de `LISTA_FECHADA` (menos `linkedin`), ache uma vaga aberta que use o site. Busca útil: `site:jobs.lever.co "AI Engineer"` (troque o domínio). Abra o formulário com `browser_navigate`.

- [ ] **Step 3: Verificar se exige conta**

Para cada formulário: role até o fim sem preencher. Exige criar conta, login ou senha antes de enviar → o site sai da lista. Remova a entrada de `LISTA_FECHADA` em `src/vagas_agent/sites.py` e qualquer caso dele em `tests/test_sites.py`.

- [ ] **Step 4: Escrever `sites/<site>.md` para cada site que ficou**

Siga este formato, com o que você viu no formulário real (sem enviar nada):

```markdown
# <Nome do site>

- URL do formulário: <padrão, ex.: https://jobs.lever.co/<empresa>/<id>/apply>
- Páginas: <uma página / várias, e o nome dos botões de avançar>
- Upload de currículo: <como é o controle; se aceita browser_file_upload direto>
- Controles difíceis: <dropdowns customizados, autocomplete de cidade, campos de data e como preencher cada um>
- Botão de envio: <texto exato>
- Confirmação: <texto ou URL que aparece depois do envio>
```

- [ ] **Step 5: Rodar os testes**

Run: `uv run pytest -v`
Expected: todos passam

- [ ] **Step 6: Commit**

```bash
git add src/vagas_agent/sites.py tests/test_sites.py skills/vagas/sites
git commit -m "feat: lista fechada verificada e manhas de cada site"
```

---

### Task 10: Skills over MCP

O FastMCP tem suporte experimental à extensão `io.modelcontextprotocol/skills` (SEP-2640). A documentação está em `https://gofastmcp.com/servers/skills`. Se a versão instalada não tiver o módulo, esta task termina no Step 1 com uma nota no README, e a skill chega aos harnesses só pelo script da Task 11.

**Files:**
- Modify: `src/vagas_agent/server.py`, `tests/test_server.py`, `README.md`

**Interfaces:**
- Consumes: `SKILLS_DIR` e `criar_servidor` (Task 7).
- Produces: o servidor declara a extensão e responde `skills/list` com a skill `vagas`.

- [ ] **Step 1: Confirmar a API na versão instalada**

Run:
```bash
uv run python -c "import fastmcp, fastmcp.skills.extension as e; print(fastmcp.__version__, dir(e))"
```
Expected: imprime a versão e uma lista com `SkillsExtension`. Leia `https://gofastmcp.com/servers/skills` para o nome exato do provedor de diretório (a documentação cita `SkillsDirectoryProvider`) e de onde importá-lo nesta versão. Se o import falhar, rode `uv add fastmcp --upgrade` e repita. Se ainda falhar, acrescente ao README a linha "Skills over MCP: aguardando suporte no FastMCP; a skill é instalada como pasta pelo `scripts/install.py`." e faça o commit desta task só com isso.

- [ ] **Step 2: Teste**

Acrescente ao fim de `tests/test_server.py`:
```python
def test_servidor_expoe_a_skill_vagas(mcp):
    async def _go():
        async with Client(mcp) as c:
            recursos = await c.list_resources()
            return [str(r.uri) for r in recursos]
    uris = asyncio.run(_go())
    assert any("vagas" in u and "SKILL.md" in u for u in uris)
```

- [ ] **Step 3: Rodar e ver falhar**

Run: `uv run pytest tests/test_server.py::test_servidor_expoe_a_skill_vagas -v`
Expected: FAIL no `assert any(...)`

- [ ] **Step 4: Registrar a extensão**

Em `criar_servidor`, logo depois de criar `mcp`, acrescente o registro conforme a documentação lida no Step 1. Na forma descrita pela documentação de 30/11/2026:

```python
    from fastmcp.skills.extension import SkillsExtension
    from fastmcp.server.providers.skills import SkillsDirectoryProvider  # ajuste o caminho ao da versão

    mcp.add_provider(SkillsDirectoryProvider(SKILLS_DIR, experimental_skills=True))
    mcp.add_extension(SkillsExtension())
```

Use os nomes e assinaturas exatos da versão instalada; o requisito é o teste do Step 2 passar e o servidor anunciar `io.modelcontextprotocol/skills`.

- [ ] **Step 5: Rodar e ver passar**

Run: `uv run pytest -v`
Expected: todos passam

- [ ] **Step 6: Commit**

```bash
git add src/vagas_agent/server.py tests/test_server.py README.md
git commit -m "feat: servir a skill vagas por Skills over MCP"
```

---

### Task 11: Instalação nos quatro harnesses

**Files:**
- Create: `scripts/install.py`
- Modify: `README.md`

**Interfaces:**
- Consumes: `REPO` (Task 1), `skills/vagas/` (Task 8).
- Produces: `uv run python scripts/install.py [--dry-run]` liga a skill e registra os MCPs `vagas` e `playwright` em Claude Code, Codex, opencode e Hermes.

- [ ] **Step 1: Escrever `scripts/install.py`**

```python
#!/usr/bin/env python3
"""Liga a skill vagas e registra os MCPs vagas e playwright em cada harness instalado."""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SKILL = REPO / "skills" / "vagas"
HOME = Path.home()

VAGAS_CMD = ["uv", "--directory", str(REPO), "run", "vagas-agent"]
PLAYWRIGHT_CMD = ["npx", "@playwright/mcp@latest", "--extension"]

PASTAS_DE_SKILL = {
    "agents": HOME / ".agents" / "skills",
    "claude": HOME / ".claude" / "skills",
    "codex": HOME / ".codex" / "skills",
    "opencode": HOME / ".config" / "opencode" / "skills",
    "hermes": HOME / ".hermes" / "skills" / "productivity",
}


def rodar(cmd: list[str], dry: bool) -> None:
    print("$", " ".join(cmd))
    if not dry:
        subprocess.run(cmd, check=False)


def ligar_skill(dry: bool) -> None:
    for nome, pasta in PASTAS_DE_SKILL.items():
        if nome != "agents" and not shutil.which(nome):
            continue
        destino = pasta / "vagas"
        print(f"skill -> {destino}")
        if dry:
            continue
        pasta.mkdir(parents=True, exist_ok=True)
        if destino.is_symlink() or destino.exists():
            if destino.resolve() == SKILL:
                continue
            raise SystemExit(f"{destino} já existe e não aponta para {SKILL}; remova à mão")
        destino.symlink_to(SKILL, target_is_directory=True)


def claude(dry: bool) -> None:
    rodar(["claude", "mcp", "add", "-s", "user", "vagas", "--", *VAGAS_CMD], dry)
    rodar(["claude", "mcp", "add", "-s", "user", "playwright", "--", *PLAYWRIGHT_CMD], dry)


def codex(dry: bool) -> None:
    rodar(["codex", "mcp", "add", "vagas", "--", *VAGAS_CMD], dry)
    rodar(["codex", "mcp", "add", "playwright", "--", *PLAYWRIGHT_CMD], dry)


def opencode(dry: bool) -> None:
    config = HOME / ".config" / "opencode" / "opencode.json"
    dados = json.loads(config.read_text()) if config.exists() else {}
    mcp = dados.setdefault("mcp", {})
    mcp["vagas"] = {"type": "local", "command": VAGAS_CMD, "enabled": True}
    mcp["playwright"] = {"type": "local", "command": PLAYWRIGHT_CMD, "enabled": True}
    print(f"opencode -> {config}")
    if not dry:
        config.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n")


def hermes(dry: bool) -> None:
    print("hermes: acrescente em ~/.hermes/config.yaml, dentro de mcp_servers:")
    print(f"  vagas:\n    command: {VAGAS_CMD[0]}\n    args: {json.dumps(VAGAS_CMD[1:])}")
    print(f"  playwright:\n    command: {PLAYWRIGHT_CMD[0]}\n    args: {json.dumps(PLAYWRIGHT_CMD[1:])}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    ligar_skill(args.dry_run)
    for nome, fn in {"claude": claude, "codex": codex, "opencode": opencode, "hermes": hermes}.items():
        if shutil.which(nome):
            fn(args.dry_run)
        else:
            print(f"{nome}: não instalado, pulando")


if __name__ == "__main__":
    main()
```

- [ ] **Step 2: Rodar em modo de ensaio**

Run: `uv run python scripts/install.py --dry-run`
Expected: lista os links de skill e os comandos de MCP dos quatro harnesses, sem alterar nada.

- [ ] **Step 3: Conferir os formatos de config antes de rodar de verdade**

- `codex mcp add --help`: confirme que aceita `<nome> -- <comando>`.
- `~/.config/opencode/opencode.json`: confirme que o arquivo usa a chave `mcp` com `type: "local"` e `command` como lista (formato da documentação do opencode). O usuário também tem `opencode.jsonc` na mesma pasta; veja qual dos dois o opencode carrega (`opencode debug config` ou a documentação) e ajuste `config` no script se for o `.jsonc`.
- `~/.hermes/config.yaml`: confirme a chave `mcp_servers` e o formato `command`/`args`, e se o Hermes lê skills em `~/.hermes/skills/<categoria>/<nome>`.

Ajuste o script ao que encontrar.

- [ ] **Step 4: Rodar de verdade e verificar em cada harness**

Run: `uv run python scripts/install.py`

Em cada harness, numa sessão nova, peça "liste as ferramentas do MCP vagas e diga se a skill vagas está disponível". Expected: as 18 ferramentas da Task 7 aparecem, e a skill `vagas` é encontrada. No Hermes, acrescente antes o trecho de `mcp_servers` que o script imprimiu.

- [ ] **Step 5: README**

Acrescente ao README uma seção "Harnesses" com o resultado do Step 4 para cada um (funciona / o que precisou de ajuste).

- [ ] **Step 6: Commit**

```bash
git add scripts/install.py README.md
git commit -m "feat: instalação da skill e dos MCPs em Claude, Codex, opencode e Hermes"
```

---

### Task 12: Rodada de ponta a ponta

Verificação com o Chrome real. Nada é enviado sem o Julio aprovar na conversa.

- [ ] **Step 1: Rodada no Claude Code**

Numa sessão nova: "roda as vagas". Expected: relatório em `dados/relatorios/<hoje>.md` com até 5 vagas ensaiadas, cada uma com a tabela do arquivo de respostas; `listar_vagas(status="ensaiada")` bate com o relatório.

- [ ] **Step 2: Revisão no chat**

Corrija um campo (`1: <campo> = <valor>`), aprove uma vaga (`ok 1`) e pule outra (`pula 2`). Expected: a tabela muda, a vaga 1 fica `aprovada`, a 2 fica `manual`.

- [ ] **Step 3: Envio de uma vaga**

O Julio escolhe uma vaga aprovada de que ele gosta de verdade e pede "envia a 1". Expected: confirmação na tela e status `enviada` com a data de hoje.

- [ ] **Step 4: Revisão no navegador**

Numa vaga ensaiada: "abre no navegador a <n>". Expected: o formulário fica preenchido no Chrome, parado na tela de envio, sem envio pelo agente.

- [ ] **Step 5: Mesmo fluxo no opencode**

Repita os Steps 1 e 2 no opencode (pode ser com 1 ensaio: `VAGAS_ENSAIOS_POR_RODADA=1` no `.env`). Expected: mesmo comportamento. Anote no README qualquer diferença.

- [ ] **Step 6: Commit do que mudou**

```bash
git status --short   # conferir: nada de dados/
git add README.md skills
git commit -m "docs: resultado da rodada de ponta a ponta"
```

---

## Fora do v1

Telegram e agendamento; selo de "top applicant", número de candidatos e vaga com menos de 24h na nota; calibração da nota pelos resultados; formulários externos que exigem conta (Gupy); busca direta nos quadros do Greenhouse e do Lever.
