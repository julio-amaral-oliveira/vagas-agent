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
