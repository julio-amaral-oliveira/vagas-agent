# SmartRecruiters

Verificado em 30/11/2026 com SmartRecruiters Inc, "Senior / Lead Engineering Operations Manager" (`jobs.smartrecruiters.com/SmartRecruiters/744000158320111`). Nada foi enviado. Só a primeira página foi vista: as seguintes não foram verificadas.

- URL do formulário: na página da vaga, clique em "I'm interested". Abre `https://jobs.smartrecruiters.com/oneclick-ui/company/<empresa>/publication/<uuid>`. O link direto do botão aponta para `www.smartr.me`, que dá 404 e fica fora da lista fechada: sempre clique, não navegue pelo href.
- Páginas: várias. A primeira termina em "Next". Ela não pede conta nem senha. Se uma página seguinte pedir conta, senha ou código por e-mail, pare e marque a vaga como `manual`.
- Componentes em shadow DOM: o snapshot mostra os campos, mas seletores CSS simples podem não achá-los. Use as refs do snapshot.
- Upload de currículo: área "Resume" com `input[type=file]` (dropzone). Há outra dropzone no topo para autopreenchimento e "Upload profile image": não use. Upload não testado neste site; use o caminho 3 de `formularios.md` (`__anexa` no `input[type=file]`).
- Controles difíceis: e-mail aparece duas vezes ("email" e "confirm email"). Telefone tem botão "Country code" com busca por país. Experience e Education têm botões "Add" que abrem subformulários. Perfis (LinkedIn, Facebook, Twitter, Website) são texto. "Message to the Hiring Team" é textarea.
- Atalhos: "Apply With Indeed". Não use.
- Botão de envio: não verificado (fica numa página depois de "Next").
- Confirmação: não verificada.
