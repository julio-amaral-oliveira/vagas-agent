# Rodada

Cinco passos. Cada um termina no seu critério de pronto.

## 1. Preparação

- `configuracao`: guarde `ensaios_por_rodada`. Se `resume_pdf_desatualizado` for true, escreva "recompilar o currículo" no relatório; os ensaios seguem, o envio espera o PDF novo.
- `ler_dados_pessoais`: guarde o texto para os ensaios.
- `checar_playwright`: se `ok` for false, há mais de um Playwright MCP disputando a extensão e o navegador vai travar. É tripwire: mostre os `pid` e o `inicio` de cada processo e peça ao Julio para rodar `pkill -f "playwright-mcp --extension"` e reconectar a extensão.
- `browser_navigate` para `https://www.linkedin.com/feed/` e `browser_snapshot`: confirme que está logado.

Pronto quando a sessão está confirmada. Falha é tripwire.

## 2. Coleta

Consultas: `AI Engineer`, `LLM Engineer`, `GenAI`, `Agentic`, `Engenheiro de IA`, `ML Engineer`, `MLOps`, `Desenvolvedor Python IA`.

URL: `https://www.linkedin.com/jobs/search-results/?keywords=<consulta>&geoId=106057199&f_TPR=r604800` (Brasil, última semana). Leia no máximo 3 páginas por consulta (`&start=25`, `&start=50`). A busca do LinkedIn (verificada em 30/11/2026) descarta `f_WT`, `f_E`, `sortBy` e `location`: não adianta mandá-los. Remoto e híbrido em Campinas saem do campo `location` de cada card, que termina em `(Remote)`, `(Hybrid)` ou `(On-site)`; senioridade sai da descrição no passo 3. Em cada página, rode com `browser_evaluate`:

```js
async () => {
  const sel = 'div[role=button][componentkey^="job-card-component-ref-"]';
  let list = document.querySelector(sel);
  while (list && list.scrollHeight <= list.clientHeight + 10) list = list.parentElement;
  for (let i = 0; i < 15; i++) { (list || window).scrollBy(0, 700); await new Promise(r => setTimeout(r, 400)); }
  const jobs = new Map();
  document.querySelectorAll(sel).forEach(card => {
    const id = card.getAttribute('componentkey').replace('job-card-component-ref-', '');
    let t = card.innerText.split('\n').map(s => s.trim().replace(/\s*\(Verified job\)$/, '')).filter(Boolean);
    t = t.filter((s, i) => i === 0 || s !== t[i - 1]);
    const location = t.find(s => /\((Remote|Hybrid|On-site)\)$/.test(s)) || t[2] || '';
    if (/^\d+$/.test(id)) jobs.set(id, { id, title: t[0] || '', company: t[1] || '', location,
      easy_apply: /Easy Apply|Candidatura simplificada/.test(card.innerText) });
  });
  return [...jobs.values()];
}
```

Ainda no card, aplique o A5: descarte o que não for `(Remote)` nem `Campinas` com `(Hybrid)`. Card sem modo no local passa para o passo 3.

Se a busca logada falhar sem tripwire (página vazia, seletor sumiu), use `buscar_guest` com as mesmas consultas e filtre remoto e senioridade pelo texto no passo 3.

Passe todos os ids por `vagas_vistas` e descarte os que voltarem.

Pronto quando cada id novo é candidato.

## 3. Filtro e nota

Aplique a Stage A de [rubrica.md](rubrica.md), do mais barato para o mais caro: A1 a A4 pelo card. Para os que sobrarem, abra `https://www.linkedin.com/jobs/view/<id>/` e rode o script de leitura de [sites/linkedin.md](sites/linkedin.md). Ele devolve empresa, título, local, modo, tipo de candidatura, link externo, se está fechada e a descrição inteira, numa chamada só e sem `browser_snapshot`. Espere de 20 a 60 segundos entre vagas. Rode `checar_duplicata` com título, empresa e descrição. Aplique o resto da Stage A e dê a nota da Stage B, anotando a evidência de cada componente.

O `modo` do script é o selo da página que o A5 manda ler.

Se a página logada falhar sem tripwire (seletor sumiu, descrição vazia), use o script de plano B de [sites/linkedin.md](sites/linkedin.md) com os ids que faltam. Ele lê o endpoint público, que não traz o selo Remote/Hybrid: decida o A5 só pela descrição.

Link de candidatura: `candidatura="easy_apply"` usa `https://www.linkedin.com/jobs/view/<id>/`. `candidatura="externo"` com `link_externo` preenchido passa por `checar_site`. Com `link_externo` vazio, o LinkedIn escondeu o link atrás de um botão: registre `site_candidatura` vazio e anote "link externo atrás de botão" no `motivo`.

Registre as vagas com `registrar_vagas`, em lotes de até 20. Cada item precisa de `id`, `link` (sempre `https://www.linkedin.com/jobs/view/<id>/`) e `status`; preencha também `empresa`, `titulo`, `modo` e `local` do script de leitura. A evidência da nota e o código da rejeição vão em `motivo`, para rejeitadas e para `na_fila`. `descricao` recebe a descrição inteira, que vira o hash do A1, e não é guardada: rejeitadas com `status="rejeitada"` e o código no `motivo`; aprovadas no filtro com `status="na_fila"`, `nota`, `descricao` e `site_candidatura` (o nome devolvido por `checar_site`, ou vazio).

Pronto quando cada candidato tem linha no tracker (`registrar_vagas` sem `erros`) e cada rejeitada tem motivo. Vaga cuja descrição não abre é pulada e anotada, nunca avaliada só pelo título.

## 4. Ensaios

Ordene as vagas `na_fila` (desta rodada e das anteriores) pelo ranking da rubrica. Das que passam na nota de corte, pegue as `ensaios_por_rodada` primeiras.

- Fora da lista fechada: `atualizar_vaga(status="manual", motivo="site fora da lista fechada: <host>")`, e pegue a próxima.
- Link externo atrás de botão: `atualizar_vaga(status="manual", motivo="link externo atrás de botão")`, e pegue a próxima. Não clique no botão: no modo extensão ele abre uma aba que o Playwright não controla.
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
