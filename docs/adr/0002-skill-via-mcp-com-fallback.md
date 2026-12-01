# A skill é servida pelo MCP do projeto e também instalada como arquivo

O projeto precisa rodar em Claude Code, Codex, opencode e Hermes. A inteligência (rubrica, regras de formulário, fluxo) vive numa pasta `skills/vagas/` que é a fonte única. O MCP do projeto serve essa pasta pela extensão Skills over MCP (SEP-2640), e o script de instalação também liga a mesma pasta na pasta de skills de cada harness, porque em 30/11/2026 a extensão estava em beta no Claude Code e sem suporte conhecido no opencode e no Hermes. Não usamos manifesto de plugin do Claude Code: o MCP já empacota ferramentas e skill para quem suporta a extensão, e o link de pasta cobre o resto.

## Consequences

- `claude -p` não carrega skills de MCP. Uma rodada agendada por linha de comando vai depender do arquivo de skill instalado, não da extensão.
- Quando todos os harnesses suportarem a extensão, os links de pasta podem sair do script de instalação.
