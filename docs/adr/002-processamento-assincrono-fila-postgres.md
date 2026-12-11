# ADR 002: Processamento Assíncrono com Fila Transacional no PostgreSQL (SKIP LOCKED)

## Status
Aprovado e Implementado

## Data
2026-10-08 (Implementação Inicial) | 2026-10-20 (Revisão para Etapa 2 - Resiliência e Recuperabilidade)

## Contexto
Extratos previdenciários CNIS podem variar de 5 a mais de 80 páginas, com centenas de vínculos e remunerações desde 1982. A leitura e extração dos dados via `pdfplumber` demanda de 2 a 15 segundos de computação intensiva de CPU por documento.

Executar o parsing de forma síncrona dentro da requisição HTTP (`POST /cnis/extrair-html`):
1. **Bloquearia os workers do servidor HTTP (Uvicorn):** Degradando a capacidade de atendimento da API e elevando o tempo de resposta a níveis inaceitáveis.
2. **Geraria Timeouts de Rede (HTTP 504):** Conexões lentas ou clientes móveis sofreriam quedas de requisição.
3. **Causaria Perda de Estado em Quedas:** Caso o servidor reiniciasse durante o processamento, o documento seria perdido sem rastreabilidade.

## Decisão

Adotamos **Processamento Assíncrono com Fila Transacional Nativa no PostgreSQL** desacoplada do binário do arquivo:

1. **Separação entre Metadados e Binário:**
   - O arquivo PDF **NÃO é armazenado no banco de dados nem na fila**. Ele é gravado via streaming no volume de arquivos temporários compartilhado (`parse_uploads:/tmp/uploads/parseapp/{job_id}.pdf`).
   - A fila de trabalhos reside na tabela `extraction_jobs`, registrando: `job_id`, `advogado_id`, `cliente_id`, `nome_arquivo`, `caminho_arquivo_temp`, `status` (`pending`, `processing`, `completed`, `failed`) e timestamps.

2. **Consumo Concorrente com `FOR UPDATE SKIP LOCKED`:**
   Os workers buscam tarefas de forma atômica e não-bloqueante:
   ```sql
   SELECT * FROM extraction_jobs
   WHERE status = 'pending'
   ORDER BY created_at ASC
   LIMIT 1
   FOR UPDATE SKIP LOCKED;
   ```
   Isso permite múltiplos workers assíncronos processando arquivos em paralelo sem conflitos de concorrência ou repetição de tarefas.

3. **Comportamento em Queda do Motor com 30 PDFs na Fila:**
   *Cenário Crítico:* O contêiner da aplicação sofre um crash de hardware ou reinício abrupto (`docker restart parse-app`) com 30 PDFs pendentes ou em processamento.
   - **Onde estão os arquivos?** Como o diretório temporário está montado no volume Docker persistente `parse_uploads`, os 30 arquivos físicos **não se perdem no reinício do contêiner**.
   - **O que acontece com os jobs em andamento?** Na reinicialização, o evento de *startup* (`lifespan` do FastAPI em `app.main`) executa uma rotina de autocura transacional:
     ```python
     stmt = update(JobExtracao).where(JobExtracao.status == "processing").values(status="pending")
     db.execute(stmt)
     db.commit()
     ```
   - Todos os jobs que foram interrompidos com status `processing` retornam de forma limpa para `pending`.
   - O motor de extração retoma imediatamente a execução da fila a partir do ponto de parada, sem necessidade de reenvio pelo usuário.
   - Caso algum arquivo específico tenha sofrido corrupção no momento da queda, o bloco `try/except` do worker captura a falha, marca o job como `failed` com mensagem clara, estorna os créditos de cota do advogado e continua consumindo os demais 29 arquivos normalmente.

4. **Experiência do Usuário Reativa (HTMX Polling):**
   O endpoint de upload responde ao navegador em menos de 80ms entregando o fragmento de progresso com `hx-trigger="every 1s"`. A interface consulta periodicamente `GET /cnis/jobs/{job_id}`, recebendo a tabela final formatada assim que o status transiciona para `completed`.

---

## Consequências

### Positivas
- **Simplicidade Operacional Extrema (KISS):** Elimina a necessidade de subir e manter um broker intermediário (Redis, RabbitMQ ou Kafka) com monitoramento e custos próprios.
- **Transacionalidade ACID:** O enfileiramento do job, a reserva de créditos de assinatura e o histórico de auditoria ocorrem sob a mesma transação relacional.
- **Recuperação Transparente a Falhas:** Nenhuma perda de trabalhos enfileirados em reinícios do serviço.

### Negativas / Riscos Mitigados
- **Volume Extremo de Mensagens:** Filas em tabelas relacionais sofrem com fragmentação de índices e *bloat* se o volume ultrapassar dezenas de milhares de mensagens por minuto.
  - *Mitigação:* O fluxo do ParseApp é da ordem de dezenas a centenas de arquivos por hora, onde o PostgreSQL opera com menos de 1% de utilização de I/O.
