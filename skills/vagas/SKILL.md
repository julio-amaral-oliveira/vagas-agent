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
- O Playwright MCP não responde ou não acha o Chrome, ou `checar_playwright` devolve `ok: false`.

## Ritmo

Aja como uma pessoa lendo: uma página por vez, de 20 a 60 segundos entre páginas logadas do LinkedIn. `buscar_guest` e o script de plano B do `linkedin.md` já fazem a própria pausa. Uma rodada por dia.

## Guarda-corpos

- Só digite em sites da lista fechada (`checar_site` devolve `permitido: true`).
- Escolha opções e avance páginas sempre por clique. Enter dentro de um formulário pode enviá-lo, então nunca use `browser_press_key` com Enter nem `submit: true` no `browser_type` em página de candidatura.
- Só clique em Enviar no ramo de envio, para vagas com `aprovar_ensaio` feito, e depois de `conferir_formulario` devolver `pode_enviar: true`.
- `aprovar_ensaio` só roda quando o Julio aprovar aquela vaga na conversa atual.
- Afirme só o que está no `resume.tex` ou nos Dados pessoais. Habilidade ou tempo de experiência que não está lá nunca é digitado.
- Envie como arquivo só o `resume.pdf` informado por `configuracao`.
