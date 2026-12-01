# Envio

Para cada vaga pedida, uma por vez, com o ritmo do SKILL.md. Antes da primeira, `checar_playwright`: `ok: false` é tripwire.

1. `listar_vagas(status="aprovada")`. Vaga pedida que não está ali: avise e pule.
2. `configuracao`: se `resume_pdf_desatualizado`, pare tudo e peça para recompilar o currículo.
3. Reabra a vaga no LinkedIn e confira de novo A2, A5, A6, A7, A8 e A10 da [rubrica.md](rubrica.md). Falhou: `atualizar_vaga(status="mudou", motivo=<código>)` e pule.
4. `ver_ensaio` para ter o arquivo aprovado. Abra a URL do ensaio e preencha cada página com **exatamente** os valores do arquivo, seguindo `sites/<site>.md`. Não deduza nada novo.
5. A cada página, antes de avançar, chame `conferir_formulario` com todos os rótulos da página. Se `pode_enviar` for false: pare, `atualizar_vaga(status="manual", motivo="campo novo: <novos>")` e avise o Julio que esta vaga vai para revisão no navegador.
6. Na tela final, clique Enviar uma vez.
7. Confirmação visível ("Candidatura enviada", "Application sent", "Thank you for applying") → `registrar_envio(confirmado=true)`. Sem confirmação → `registrar_envio(confirmado=false)`. Vaga `incerta` nunca é reenviada.

No fim, mostre uma tabela: empresa, título, resultado.
