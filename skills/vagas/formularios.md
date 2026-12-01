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
- Upload de currículo: só o `resume_pdf` de `configuracao`, nenhum outro arquivo. No modo extensão o `browser_file_upload` falha com `Not allowed`, então anexe assim:
  1. `preparar_anexo` (MCP `vagas`) grava o script e devolve o caminho em `script`.
  2. `browser_run_code_unsafe` com `filename` igual a esse caminho. Repita depois de cada navegação: o script vive na página.
  3. Se o campo de arquivo já existe na página: `browser_evaluate` com `el => window.__anexa(el)` no `input[type=file]` certo.
  4. Se o site cria o campo só no clique (LinkedIn): `browser_evaluate` com `() => window.__armaUpload()`, depois clique no botão de upload. Confira `window.__ultimoAnexo` e o nome do arquivo na tela.
  O script tem o PDF dentro e o Playwright mostra o código na saída. Não copie essa saída para relatórios.
- Caixas de consentimento: marque só as obrigatórias (LGPD, política de privacidade). Deixe desmarcadas as de marketing e newsletter. Registre cada caixa como campo, com valor "marcado" ou "desmarcado".
- Vaga internacional (empregador fora do Brasil, salário em USD, anúncio só em inglês): use a pretensão em USD.
- Campo opcional sem resposta conhecida: deixe em branco e registre com `valor: ""` e origem `dados`. Só campo obrigatório vira `sem_resposta`.
- O valor gravado é o que aparece na tela depois de preencher. Se um campo não aceitou o valor (combobox que não fixou a opção, texto misturado como "BBrazil"), grave `valor: null` com origem `sem_resposta` e registre a pergunta pendente.
- Cada campo vira um item em `salvar_ensaio`: `{"rotulo": <rótulo como aparece na tela>, "valor": <texto>, "origem": <origem>, "opcoes": [<opções, se for escolha>]}`.
