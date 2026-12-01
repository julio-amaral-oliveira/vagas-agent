# vagas-agent

Agente que encontra vagas de AI Engineer compatíveis com o perfil do Julio e preenche as candidaturas, deixando para ele só a confirmação.

## Language

**Vaga**:
Um anúncio de emprego identificado pelo id do LinkedIn, que é a chave de de-duplicação.
_Avoid_: oportunidade, posting, job

**Candidatura**:
O envio de um formulário para uma vaga, seja no Easy Apply ou em um formulário externo.
_Avoid_: aplicação, application

**Easy Apply**:
O formulário de candidatura dentro do próprio LinkedIn.
_Avoid_: candidatura simplificada

**Formulário externo**:
O formulário de candidatura num site de recrutamento fora do LinkedIn (Greenhouse, Lever etc.) que aceita envio sem criar conta.
_Avoid_: ATS, site da empresa, portal

**Dados pessoais**:
O arquivo local, fora do controle de versão, com as informações do Julio usadas para preencher formulários.
_Avoid_: perfil, config, Dados.md

**Lista fechada**:
Os sites onde o agente pode preencher formulários. Fora dela o agente não digita nada.
_Avoid_: allowlist, whitelist, domínios confiáveis

## Candidatura

**Rodada**:
Uma execução disparada pelo Julio no chat: busca vagas, aplica filtros e nota, e faz o ensaio das melhores.
_Avoid_: run, execução, batch

**Ensaio**:
O preenchimento de um formulário até a tela de envio, sem enviar, para produzir o arquivo de respostas.
_Avoid_: rehearse, dry run, simulação

**Arquivo de respostas**:
O registro, por vaga, de cada campo do formulário e do valor que o agente preencheu no ensaio. É o que o Julio aprova.
_Avoid_: rascunho, preview

**Revisão**:
O momento em que o Julio confere o arquivo de respostas, corrige o que quiser e aprova. Acontece no navegador ou no chat.
_Avoid_: aprovação, confirmação, approve
