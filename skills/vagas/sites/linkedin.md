# LinkedIn

## Leitura da vaga

Na página `https://www.linkedin.com/jobs/view/<id>/`, rode com `browser_evaluate`. `publicada` ("4 days ago") serve para o A3 e para a nota. Testado em 01/12/2026.

```js
async () => {
  await new Promise(r => setTimeout(r, 1500));
  const main = document.querySelector('main') || document.body;
  const mais = [...main.querySelectorAll('button, a')].find(b => /^(Exibir mais|See more|… more|more|… mais|mais)$/i.test((b.innerText || '').trim()));
  if (mais) { mais.click(); await new Promise(r => setTimeout(r, 800)); }
  const txt = main.innerText;
  const linhas = txt.slice(0, 800).split('\n').map(s => s.trim()).filter(Boolean);
  const topo = (linhas[2] || '').split(' · ');
  const modo = linhas.find(s => /^(Remote|Hybrid|On-site|Remoto|Híbrido|Presencial)$/i.test(s)) || '';
  const easy = document.querySelector('[aria-label*="Easy Apply"], [aria-label*="Candidatura simplificada"]');
  const ext = document.querySelector('[aria-label*="company website"], [aria-label*="site da empresa"]');
  let link = '';
  if (ext && ext.href) { try { link = new URL(ext.href).searchParams.get('url') || ext.href; } catch (e) { link = ext.href; } }
  const i = txt.search(/About the job|Sobre a vaga/);
  let desc = i >= 0 ? txt.slice(i) : '';
  const fim = desc.search(/\n(About the company|Sobre a empresa|Set alert for similar jobs|Criar alerta|Job search smarter with Premium|Pesquise vagas com o Premium)/);
  if (fim > 0) desc = desc.slice(0, fim);
  return { empresa: linhas[0], titulo: linhas[1], local: topo[0] || '', publicada: topo.find(s => /ago|atrás|Reposted|Republicad/i.test(s)) || '', modo,
    candidatura: easy ? 'easy_apply' : ext ? 'externo' : '', link_externo: link,
    fechada: /No longer accepting|Não aceita mais/i.test(txt), descricao: desc.replace(/\n+/g, ' ') };
}
```

- O botão "Apply on company website" às vezes é um `<a>`, com o link real no parâmetro `url` de `linkedin.com/safety/go/`. O script já extrai esse link. Outras vezes é um `<button>` sem `href`: aí `link_externo` volta vazio.

## Plano B da leitura

Quando o script acima falhar, leia o endpoint público com `browser_evaluate`, de dentro da aba logada. Pelo servidor do MCP o LinkedIn devolve 429. Troque `ids` pelos ids que faltam, até 10 por chamada. Não traz o selo Remote/Hybrid nem o link externo. Testado em 01/12/2026.

```js
async () => {
  const ids = ["<id>", "<id>"];
  const limpa = s => (s || '').replace(/<br\s*\/?>|<\/(p|li|ul|h\d)>/gi, ' ').replace(/<[^>]+>/g, '').replace(/&amp;/g, '&').replace(/&nbsp;|&#39;|&quot;/g, ' ').replace(/\s+/g, ' ').trim();
  const pega = (t, cls) => { const i = t.indexOf(cls); if (i < 0) return ''; const s = t.indexOf('>', i) + 1; return limpa(t.slice(s, t.indexOf('</', s))); };
  const saida = [];
  for (const [n, id] of ids.entries()) {
    if (n) await new Promise(r => setTimeout(r, 3000));
    const r = await fetch('/jobs-guest/jobs/api/jobPosting/' + id);
    if (!r.ok) { saida.push({ id, erro: 'HTTP ' + r.status }); if (r.status === 429) break; continue; }
    const t = await r.text();
    const di = t.indexOf('show-more-less-html__markup'); const ds = t.indexOf('>', di) + 1;
    saida.push({ id, titulo: pega(t, 'top-card-layout__title'), empresa: pega(t, 'topcard__org-name-link'),
      local: pega(t, 'topcard__flavor--bullet'), fechada: /closed-job/.test(t), externo: /offsite-apply-icon/.test(t),
      descricao: di < 0 ? '' : limpa(t.slice(ds, t.indexOf('<button', ds))) });
  }
  return saida;
}
```

Um `erro: "HTTP 429"` é tripwire.

## Easy Apply


- Abra `https://www.linkedin.com/jobs/view/<id>/` e clique no botão cujo texto é "Candidatura simplificada" ou "Easy Apply". O formulário abre num modal.
- O modal tem várias páginas com botão "Avançar"/"Next", depois "Revisar"/"Review", e no fim "Enviar candidatura"/"Submit application". No ensaio, pare na página de revisão.
- Contato (e-mail, telefone, código do país) já vem preenchido do perfil. Registre esses campos com o valor que aparece e origem `dados`.
- Currículo: o LinkedIn mostra os currículos já enviados, com a data. Se o `resume.pdf` com a data do arquivo atual não estiver lá, anexe pelo caminho 4 de `formularios.md` (`__armaUpload` e depois clique em "Upload resume"/"Carregar currículo"). O LinkedIn guarda o arquivo na conta e o seleciona; aparece "Resume uploaded successfully". Testado em 30/11/2026.
- Clique: os cliques do Playwright podem travar esperando o elemento estabilizar. Rode `browser_tabs` com `action: "select"` na aba antes. Se ainda travar, clique pelo elemento com `browser_evaluate`.
- O modal fica em `[aria-labelledby="dialog-header"]`. Há outros `[role=dialog]` na página (player de vídeo), não use esse seletor.
- Pode haver consentimento LGPD como `<select>` obrigatório e caixas separadas de "receber oportunidades por e-mail/telefone". Marque só o consentimento obrigatório.
- Perguntas de anos de experiência são campos numéricos. Use os números de "Anos de experiência" dos Dados pessoais.
- Ao fechar o modal sem enviar, o LinkedIn pergunta se quer salvar. Escolha "Descartar"/"Discard".
- Confirmação: o modal mostra "Sua candidatura foi enviada" / "Your application was sent".
