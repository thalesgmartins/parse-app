# ADR 006: Padrão de Comunicação entre Serviços (Síncrono REST/HTTP vs Assíncrono com Fila SKIP LOCKED)

## Status
Aprovado e Implementado

## Data
2026-10-19 (Implementação da Etapa 2)

## Contexto
O ecossistema do ParseApp envolve a interação contínua entre múltiplos serviços e subsistemas:
1. O Front-end Web e o Gateway HTTP (`parse-app`).
2. O Banco de Dados Multi-Tenant e Fila Transacional (`postgres`).
3. O Motor de Extração de PDFs em segundo plano (`app.services.worker`).
4. Os Gateways e Provedores Externos (ex.: Gateway de Pagamentos Asaas).

Era indispensável fundamentar arquiteturalmente as decisões sobre **quando utilizar comunicação síncrona** e **quando adotar comunicação assíncrona** entre os componentes, demonstrando padrões de resiliência (timeout, retries e fail-fast).

---

## Decisão e Matriz de Comunicação

Adotamos um modelo híbrido estritamente justificado pela natureza de cada operação:

```
┌────────────────────────────┐     HTTP Síncrono (REST)       ┌────────────────────────────┐
│      Cliente / Browser     │ ─────────────────────────────> │       parse-app (API)      │
│  (Upload & Polling HTMX)   │ <───────────────────────────── │  (Valida JWT, Fail-Fast)   │
└────────────────────────────┘         < 80 ms                └────────────────────────────┘
                                                                            │
                                                                   Assíncrono Transacional
                                                                   (INSERT + SKIP LOCKED)
                                                                            │
                                                                            ▼
┌────────────────────────────┐    Assíncrono (SKIP LOCKED)    ┌────────────────────────────┐
│     Worker de Extração     │ <───────────────────────────── │      postgres (Queue)      │
│ (pdfplumber, parse, limpa) │ ─────────────────────────────> │  (extraction_jobs status)  │
└────────────────────────────┘         Job Concluído          └────────────────────────────┘
```

### 1. Comunicação Síncrona (HTTP / REST)
- **Onde é utilizada:**
  - Ingestão inicial de arquivos (`POST /cnis/extrair-html` e `POST /cnis/extrair`).
  - Autenticação e controle de sessão (`POST /api/auth/login`, `GET /api/auth/google/callback`).
  - Polling de atualização de interface (`GET /cnis/jobs/{job_id}`).
  - Recepção de eventos do Gateway de Pagamento (`POST /api/billing/webhook`).
- **Justificativa Técnica:**
  - A requisição requer validação imediata de pré-condições (autenticidade do token JWT, existência do cliente e validação *fail-fast* dos bytes do cabeçalho do PDF).
  - O upload síncrono seguido de enfileiramento devolve uma confirmação instantânea ao usuário em **menos de 80 ms**, garantindo responsividade e feedback de interface sem manter conexões abertas por longos períodos.
- **Padrões de Resiliência Implementados:**
  - **Timeouts Rígidos:** Conexões com provedores externos (ex.: chamadas da API do Asaas em `app.services.asaas`) possuem timeout estrito de **5 segundos**.
  - **Fail-Fast:** A verificação de cabeçalho do PDF rejeita documentos não-previdenciários em menos de 100 ms, sem sobrecarregar a fila assíncrona.

### 2. Comunicação Assíncrona (Fila Transacional no PostgreSQL via `SKIP LOCKED`)
- **Onde é utilizada:**
  - Extração de competências salariais e vínculos de PDFs de até 80 páginas.
  - Atualização de saldos de cotas e estornos em lote.
- **Justificativa Técnica:**
  - A varredura de PDFs pesados é CPU-intensive e pode durar entre 2 e 15 segundos. Se executada de forma síncrona na thread HTTP, causaria bloqueio de requisições, saturação de threads do Uvicorn e erros de *Gateway Timeout* (HTTP 504).
  - A fila assíncrona via `SELECT ... FOR UPDATE SKIP LOCKED` garante desacoplamento temporal, processamento ordenado (FIFO) e ausência de contenção entre múltiplos workers simultâneos.
- **Padrões de Resiliência Implementados:**
  - **Autocura Pós-Queda (Startup Recovery):** Na inicialização do contêiner, todos os jobs interrompidos em estado `processing` são automaticamente resetados para `pending` pelo evento `lifespan`.
  - **Retries e Tratamento de Exceções:** Falhas temporárias de leitura tratam o erro graciosamente, registram a causa na coluna `mensagem_erro` e liberam o worker para a próxima tarefa sem interrupção do serviço.

---

## Consequências

### Positivas
- **Desacoplamento e Escalabilidade:** O gateway HTTP atende centenas de requisições por segundo com baixa latência, enquanto a carga pesada é absorvida pelo pool de workers assíncronos.
- **Resiliência a Falhas:** Quedas temporárias do worker não perdem requisições feitas pelo usuário, pois o job está seguramente persistido no PostgreSQL.
- **Experiência do Usuário Fluida:** Feedback visual imediato com spinner e polling assíncrono HTMX a cada 1 segundo.

### Negativas / Riscos Mitigados
- **Eventual Delay de Visualização:** O usuário não recebe o resultado instantaneamente na mesma resposta HTTP, precisando de um mecanismo de notificação ou polling na tela.
  - *Mitigação:* Implementação de polling ultraleve via HTMX que consome menos de 2 KB por requisição de checagem e cessa automaticamente na conclusão do job.
