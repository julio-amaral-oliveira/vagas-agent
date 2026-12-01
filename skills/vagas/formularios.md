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
