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
- Skills over MCP: o servidor serve `skills/vagas` pela extensão `io.modelcontextprotocol/skills` (FastMCP 4.2.6). Harnesses sem suporte recebem a skill como pasta pelo `scripts/install.py`.

## Harnesses

`scripts/install.py` liga `skills/vagas` em `~/.agents/skills` e na pasta de skills de cada harness, e registra os MCPs `vagas` e `playwright` (`@playwright/mcp --extension`):

- Claude Code: `claude mcp add -s user`. Também recebe a skill por Skills over MCP.
- Codex: `codex mcp add`.
- opencode: chave `mcp` em `~/.config/opencode/opencode.json` e `opencode.jsonc` (os dois existem e são JSON puro).
- Hermes: `hermes mcp add`, respondendo "Y" à pergunta de habilitar as ferramentas.
