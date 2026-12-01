# Revisão

1. `listar_vagas(status="ensaiada")`. Para cada uma, mostre `ver_ensaio`, numerando as vagas (1, 2, 3...) na ordem da lista. Esses números valem só nesta conversa.
2. Interprete as respostas do Julio:
   - `<vaga>: <campo> = <valor>` ou pedido em linguagem natural → `corrigir_campo` e mostre a tabela nova. Se o valor corrigido veio dos Dados pessoais, ou era `sem_resposta`, pergunte se é para salvar como resposta padrão; com o sim dele, `salvar_resposta_padrao`.
   - `ok <vagas>` → `aprovar_ensaio` para cada uma. Se der erro de campo sem resposta, mostre os campos e peça o valor.
   - `pula <vaga>` → `atualizar_vaga(status="manual", motivo="pulada na revisão")`.
   - "abre no navegador <vaga>" → abra a URL do ensaio com `browser_navigate`, preencha de novo com os valores do arquivo e pare na tela de envio. O Julio corrige e envia ele mesmo. Quando ele disser que enviou, `registrar_envio(confirmado=true)`.
3. Ao fim, diga quantas vagas estão aprovadas e pergunte se é para enviar agora (ramo de envio).
