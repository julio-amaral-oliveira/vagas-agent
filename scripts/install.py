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


def _bin(nome: str) -> str:
    caminho = shutil.which(nome)
    if not caminho:
        raise SystemExit(f"{nome} não encontrado no PATH")
    return caminho


VAGAS_CMD = [_bin("uv"), "--directory", str(REPO), "run", "vagas-agent"]
PLAYWRIGHT_CMD = [_bin("npx"), "-y", "@playwright/mcp@latest", "--extension"]

PASTAS_DE_SKILL = {
    "agents": HOME / ".agents" / "skills",
    "claude": HOME / ".claude" / "skills",
    "codex": HOME / ".codex" / "skills",
    "opencode": HOME / ".config" / "opencode" / "skills",
    "hermes": HOME / ".hermes" / "skills" / "productivity",
}
CONFIGS_OPENCODE = [HOME / ".config" / "opencode" / "opencode.json",
                    HOME / ".config" / "opencode" / "opencode.jsonc"]


def rodar(cmd: list[str], dry: bool, entrada: str | None = None) -> None:
    print("$", " ".join(cmd))
    if not dry:
        subprocess.run(cmd, check=False, input=entrada, text=True)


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
    for config in CONFIGS_OPENCODE:
        if not config.exists():
            continue
        dados = json.loads(config.read_text())
        mcp = dados.setdefault("mcp", {})
        mcp["vagas"] = {"type": "local", "command": VAGAS_CMD, "enabled": True}
        mcp["playwright"] = {"type": "local", "command": PLAYWRIGHT_CMD, "enabled": True}
        print(f"opencode -> {config}")
        if not dry:
            config.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n")


def hermes(dry: bool) -> None:
    # O hermes pergunta "Enable all N tools? [Y/n/select]"; respondemos Y.
    rodar(["hermes", "mcp", "add", "vagas", "--command", VAGAS_CMD[0], "--args", *VAGAS_CMD[1:]], dry, "Y\n")
    rodar(["hermes", "mcp", "add", "playwright", "--command", PLAYWRIGHT_CMD[0], "--args", *PLAYWRIGHT_CMD[1:]], dry, "Y\n")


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
