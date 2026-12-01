# LinkedIn Easy Apply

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
