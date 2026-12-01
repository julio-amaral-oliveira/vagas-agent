# Greenhouse

Verificado em 30/11/2026 com You.com, "Senior AI Engineer, Product Engineering" (`job-boards.greenhouse.io/youcom/jobs/5231873008`). Nada foi enviado.

- URL do formulário: `https://job-boards.greenhouse.io/<empresa>/jobs/<id>` (também `boards.greenhouse.io`). O formulário fica na mesma página, abaixo da descrição. O botão "Apply" só rola até ele.
- Páginas: uma só. Não exige conta.
- Upload de currículo: botão "Attach" com `input[type=file]` por trás. Há também "Dropbox", "Google Drive" e "Enter manually": não use. Upload não testado neste site; use o caminho 3 de `formularios.md` (`__anexa` no `input[type=file]`).
- Controles difíceis: quase todas as perguntas de escolha (Country, Location (City), sim/não, autorização de trabalho, visto, perguntas demográficas) são combobox com "Toggle flyout". Digite parte da resposta, espere a lista e clique na opção. Location (City) é autocomplete com botão "Locate me": não use o "Locate me". Escolha a opção pelo nome exato (`getByRole('option', { name: 'Advanced', exact: true })`), nunca com Enter. Telefone tem seletor de país separado ("Select country", widget intl-tel-input): a lista dele tem uns 250 países e mistura-se aos `[role=option]` dos outros combobox, então filtre pelo combobox aberto antes de listar opções. Em 01/12/2026 esse seletor não aceitou o país por nenhum caminho; se a bandeira não mudar, siga a regra de valor não aceito do `formularios.md`.
- Atalhos: "Autofill my application" abre login de terceiros. Não use.
- Captcha: reCAPTCHA Enterprise invisível. Se aparecer um desafio visível, pare e passe ao Julio.
- Botão de envio: "Submit application".
- Confirmação: não verificada (nada foi enviado). Confira se a página troca para uma mensagem de agradecimento e se o formulário some.
