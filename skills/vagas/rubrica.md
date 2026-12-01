# Rubrica

## Stage A: hard filters

Cheapest first. A reject is logged with its code, so the job is never read again. Missing information passes, unless the row says otherwise.

| Code | Reject when | Notes |
|---|---|---|
| A1 | `vagas_vistas` devolve o id, ou `checar_duplicata` devolve outra vaga com o mesmo conteúdo. | Catches one post under two company names (AI/R and Compass UOL). |
| A2 | "No longer accepting applications", "Não aceita mais candidaturas", or no Apply button. | |
| A3 | Posted more than 30 days ago. | Use the original date, not "Reposted". |
| A4 | The company is on the blocklist. | Blocklist: strategy and management consulting (EY, Bain, Visagio, McKinsey/QuantumBlack, Deloitte, BCG, Accenture Strategy, Oliver Wyman, Kearney, Strategy&) and AMLabs / AMLabs Ventures. IT outsourcing is allowed. For aggregator posts (Jobgether, Alignerr, Hire Feed), check the real employer against the list. |
| A5 | Work mode is not Remote, and not Hybrid in Campinas. | Read the page badge, not the city text. "São Paulo (Remote)" is remote. Badge missing: search the text for `100% remoto`, `remote`, `home office`, `presencial`, `híbrido`. Still unclear: reject. |
| A6 | The badge says Remote but the text says `híbrido`, `presencial`, `3x`, `anywhere office`. | The text wins. Reason `ambiguous`, listed in the report. |
| A7 | Brazil roles: PJ, `pessoa jurídica`, contractor, B2B, freelance, hourly, temporary, a fixed term. | International roles (employer outside Brazil, USD pay, or an English-only post for Brazil/LATAM) may be contractor or B2B. They are rejected for hourly pay under US$3,500 a month at 160 hours, or a term under 6 months. No contract stated: assume CLT. |
| A8 | The posted maximum is under R$13,000 a month (Brazil) or US$3,500 a month (international). | No salary, "a combinar", "competitive": pass. Read `k`, `mil`, `R$ 12.000`. |
| A9 | The main stack is Java or Kotlin without Python; the main duty is data engineering, prompt or conversation design only, legacy (COBOL, mainframe), MEAN-only; internship or junior only; two or more talent-network phrases (`our global network of developers`, `join our talent pool`, a generic multi-role post). | |
| A10 | O link de candidatura exige login ou conta num site externo. | Easy Apply passa. Site externo sem conta passa no filtro; se não estiver na lista fechada (`checar_site`), a vaga entra no ranking mas vai para `manual` em vez de ensaio. |

## Stage B: score, 0 to 100

Read the description once and write down the evidence for each component. Score concepts, never raw tokens: a concept counts once, whatever its synonyms.

| | Points | Full credit |
|---|---|---|
| A. Role substance | 30 | Core duty is building LLM, agent or RAG systems (`construir agentes`, `pipelines RAG`, `aplicações com LLMs`) = 30. One of several duties = 15. Only mentioned = 0. |
| B. Stack overlap | 25 | Python 5, FastAPI/Pydantic 2, TypeScript/Node 3, AWS (Bedrock, Lambda, DynamoDB, SQS) 6, LangGraph/LangChain/Strands 4, vector DB (Qdrant, pgvector, Pinecone) 3, Docker/CI/CD 2. |
| C. Differentiators | 15 | MCP or A2A 4, evals / LLM-as-a-judge / `avaliação de LLMs` 4, guardrails / governance / policy 3, observability (LangFuse, OTel, tracing) 2, multi-agent or tool calling 2. |
| D. Seniority fit | 10 | Pleno, `3-6 anos`, mid = 10. Senior, `5-8 anos` = 9. Staff, principal, lead, `8+ anos` = 4. People management = 0. |
| E. Company | 5 | Fintech or payments 5. Product company, bank, scale-up 3. Outsourcing or unknown 2. |
| F. Salary | 5 | Maximum at R$16k / US$4,500 or more = 5. Within range = 3. None = 2. |
| G. Recency | 5 | 3 days or fewer = 5, 7 = 4, 14 = 2, 30 = 1. |
| H. Apply friction | 5 | Easy Apply = 5. Formulário externo na lista fechada = 4. Fora da lista = 2. |

Evidence rules:
- A keyword counts in full only inside a duty sentence (`você irá`, `build`, `own`). In "about us" or a bare list it is worth half. A nice-to-have earns a quarter.
- A line with 12 or more technologies and no duties caps B at 10 and C at 5.
- A title carries no weight. "Prompt Engineer" earns component A only when the duties show engineering work.

Penalty: a required stack item the CV lacks (PyTorch/TensorFlow-first, GCP-only, Java, C++, Kafka, fine-tuning) costs -10 for the first, -5 for each more, at most -15. "Obrigatório / requisitos" is required; "diferencial / desejável / nice to have" is not.

Pass: total 65 or more, and A+B+C at least 40 of 70. A job under the line becomes `rejeitada` with reason `threshold` or `core-gate`.

## Ranking

Sort by total, descending. Ties go by higher A+B+C, Easy Apply over external, more recent, salary at the top of the range, fintech. Staff and Principal stay in, with their lower D.
