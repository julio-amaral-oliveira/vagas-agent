# Breezy HR

Verificado em 30/11/2026 com Ittude, "Automation tester" (`ittude.breezy.hr/p/1df497222680-automation-tester/apply`). Nada foi enviado.

- URL do formulário: `https://<empresa>.breezy.hr/p/<id>-<slug>/apply`
- Páginas: uma só. Não exige conta.
- Idioma: a interface segue o idioma do Chrome (em português: "Dados pessoais", "Nome completo", "Endereço de e-mail", "Telefone").
- Upload de currículo: "Carregar currículo*" com `input[type=file]` (nome `cResume`). Upload não testado neste site; use o caminho 3 de `formularios.md` (`__anexa` no `input[type=file]`).
- Controles difíceis: poucos. "Experiência" e "Carta de apresentação" são textarea opcionais.
- Campo-isca: há um campo de texto escondido com nome `hp_<código>`. Nunca preencha e não liste no ensaio.
- Atalhos: "Usar meu currículo do Indeed" e "Candidatar-se com LinkedIn". Não use.
- Botão de envio: "Enviar candidatura" (em inglês, "Submit Application").
- Confirmação: não verificada (nada foi enviado).
