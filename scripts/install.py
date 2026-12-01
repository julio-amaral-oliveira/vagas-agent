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
TOKEN_VAR = "PLAYWRIGHT_MCP_EXTENSION_TOKEN"


def ler_env() -> dict[str, str]:
    arquivo = REPO / ".env"
    if not arquivo.exists():
        return {}
    valores = {}
    for linha in arquivo.read_text().splitlines():
        linha = linha.strip()
        if linha and not linha.startswith("#") and "=" in linha:
            chave, valor = linha.split("=", 1)
            valores[chave.strip()] = valor.strip().strip('"').strip("'")
    return valores


TOKEN = ler_env().get(TOKEN_VAR, "")
PLAYWRIGHT_ENV = {TOKEN_VAR: TOKEN} if TOKEN else {}
ENV_ARGS = [f"{k}={v}" for k, v in PLAYWRIGHT_ENV.items()]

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
    print("$", " ".join(c.replace(TOKEN, "***") if TOKEN else c for c in cmd))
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
    # -e é variádico no claude: o nome do servidor vem antes dele.
    for nome, cmd, env in (("vagas", VAGAS_CMD, []), ("playwright", PLAYWRIGHT_CMD, ENV_ARGS)):
        rodar(["claude", "mcp", "remove", "-s", "user", nome], dry)
        opcoes = [a for par in env for a in ("-e", par)]
        rodar(["claude", "mcp", "add", "-s", "user", nome, *opcoes, "--", *cmd], dry)


def codex(dry: bool) -> None:
    rodar(["codex", "mcp", "add", "vagas", "--", *VAGAS_CMD], dry)
    env = [a for par in ENV_ARGS for a in ("--env", par)]
    rodar(["codex", "mcp", "add", "playwright", *env, "--", *PLAYWRIGHT_CMD], dry)


def opencode(dry: bool) -> None:
    for config in CONFIGS_OPENCODE:
        if not config.exists():
            continue
        dados = json.loads(config.read_text())
        mcp = dados.setdefault("mcp", {})
        mcp["vagas"] = {"type": "local", "command": VAGAS_CMD, "enabled": True}
        mcp["playwright"] = {"type": "local", "command": PLAYWRIGHT_CMD, "enabled": True}
        if PLAYWRIGHT_ENV:
            mcp["playwright"]["environment"] = PLAYWRIGHT_ENV
        print(f"opencode -> {config}")
        if not dry:
            config.write_text(json.dumps(dados, indent=2, ensure_ascii=False) + "\n")


def hermes(dry: bool) -> None:
    # Removemos antes para o hermes só perguntar "Enable all N tools? [Y/n/select]".
    for nome, cmd, env in (("vagas", VAGAS_CMD, []), ("playwright", PLAYWRIGHT_CMD, ENV_ARGS)):
        rodar(["hermes", "mcp", "remove", nome], dry, "y\n")
        opcoes = ["--env", *env] if env else []
        rodar(["hermes", "mcp", "add", nome, "--command", cmd[0], *opcoes, "--args", *cmd[1:]], dry, "Y\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()
    if not TOKEN:
        print(f"aviso: {TOKEN_VAR} não está no .env; a extensão vai pedir aprovação a cada conexão")
    ligar_skill(args.dry_run)
    for nome, fn in {"claude": claude, "codex": codex, "opencode": opencode, "hermes": hermes}.items():
        if shutil.which(nome):
            fn(args.dry_run)
        else:
            print(f"{nome}: não instalado, pulando")


if __name__ == "__main__":
    main()
