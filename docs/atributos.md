# Atributos de Qualidade e Cenários de Arquitetura — ParseApp

Este documento especifica os cenários mensuráveis de **Atributos de Qualidade** (Quality Attribute Scenarios) do ParseApp, baseados na metodologia SEI/CMU (Fonte do Estímulo, Estímulo, Artefato, Ambiente, Resposta e Medida de Resposta), bem como os *trade-offs* explícitos assumidos na arquitetura.

---

## 1. Cenários Estímulo-Resposta Mensuráveis

### Cenário 1: Desempenho e Vazão Sob Pico de Ingestão Assíncrona
- **Atributo:** Desempenho / Eficiência de Recursos
- **Fonte do Estímulo:** Múltiplos escritórios concorrentes (tenants) enviando extratos simultaneamente no início da semana.
- **Estímulo:** Ingestão concorrente de 30 extratos CNIS em PDF (média de 35 páginas cada) no intervalo de 60 segundos.
- **Artefato:** API Gateway FastAPI (`/cnis/extrair-html`) e Fila Transacional PostgreSQL (`extraction_jobs`).
- **Ambiente:** Operação normal de produção em contêineres Docker compartilhados com 2 vCPUs e 2 GB de RAM.
- **Resposta:**
  1. A API recebe o upload via streaming, valida os primeiros 2.048 bytes (validação *fail-fast* de cabeçalho CNIS) e persiste o arquivo no volume efêmero compartilhado.
  2. A API enfileira o job com status `pending` e retorna o fragmento HTML de polling em menos de **80 ms** por requisição, mantendo a latência HTTP do gateway abaixo de 100 ms para todas as demais rotas da aplicação.
  3. O *Motor de Processamento Assíncrono* consome os jobs ordenadamente utilizando `FOR UPDATE SKIP LOCKED`.
- **Medida de Resposta:**
  - Tempo de resposta do endpoint de upload: **p95 < 120 ms**.
  - Vazão média de extração: **< 4,5 segundos por extrato**.
  - Consumo de memória RAM dos processos Uvicorn: **constante e limitado a < 150 MB** (streaming multipart sem acúmulo de binário em RAM).
  - Taxa de sucesso de jobs válidos: **100%**.

### Cenário 2: Resiliência e Fail-Fast contra Documentos Inválidos ou Corrompidos
- **Atributo:** Resiliência / Disponibilidade
- **Fonte do Estímulo:** Usuário final (advogado ou estagiário) submetendo arquivo acidentalmente inválido (ex.: petição inicial, procuração, foto escaneada sem OCR, ou PDF protegido por senha criptográfica).
- **Estímulo:** Upload de arquivo corrompido ou formato não-CNIS no formulário de extração.
- **Artefato:** Módulo de Validação Rápida (`app.core.parser.validar_cabecalho_cnis_rapido`) e Motor de Processamento.
- **Ambiente:** Sistema em qualquer estado de carga.
- **Resposta:**
  1. O validador *fail-fast* inspeciona a assinatura inicial de texto do arquivo. Caso não contenha os marcadores oficiais (`PREVIDÊNCIA SOCIAL`, `CNIS`, `EXTRATO DE INFORMAÇÕES SOCIAIS`), o processamento pesado é imediatamente abortado antes de percorrer dezenas de páginas.
  2. O job é marcado atomicamente como `failed` no banco com a mensagem descritiva amigável.
  3. O crédito reservado da assinatura do advogado é **estornado automaticamente** via `estornar_reserva_credito()`, não penalizando a cota mensal por erro do operador.
  4. O arquivo temporário é sumariamente expurgado no bloco `finally:` via `os.unlink`.
  5. O processo worker permanece 100% operacional sem reinício do contêiner.
- **Medida de Resposta:**
  - Detecção e rejeição do documento inválido: **< 1,2 segundo**.
  - Estorno do crédito: **imediato na mesma transação**.
  - Disponibilidade dos demais workers concorrentes: **100% inalterada**.

### Cenário 3: Isolamento Estrito de Dados entre Tenants (Confidencialidade LGPD)
- **Atributo:** Segurança / Confidencialidade
- **Fonte do Estímulo:** Tenant malicioso ou usuário com token JWT adulterado tentando acessar clientes, jobs ou históricos contributivos de outro escritório via ID injection (`GET /cnis/jobs/{uuid_outro_tenant}`).
- **Estímulo:** Tentativa deliberada de acesso a identificador pertencente ao Tenant B a partir de uma sessão autenticada do Tenant A.
- **Artefato:** Camada de Isolamento Multi-Tenant (`app.database.tenancy`) e Repositório de Dados.
- **Ambiente:** Execução em produção com múltiplos schemas provisionados (`tenant_<uuid>`).
- **Resposta:**
  1. A requisição é autenticada e o schema exclusivo do Tenant A é ativado na sessão SQL (`SET LOCAL search_path TO "tenant_A", public`).
  2. A consulta ao banco busca a entidade dentro do schema isolado do Tenant A, onde o identificador requisitado não existe.
  3. A camada de aplicação traduz a ausência do registro em retorno HTTP 404 (*Not Found*), sem revelar a existência ou metadados de recursos de terceiros.
- **Medida de Resposta:**
  - Taxa de vazamento de dados entre inquilinos: **estritamente 0%**.
  - Tempo de validação e resposta HTTP 404: **< 30 ms**.
  - Registro de auditoria gerado com endereço IP e ID da tentativa.

### Cenário 4: Recuperabilidade Pós-Queda Súbita do Ambiente (Disponibilidade)
- **Atributo:** Tolerância a Falhas / Recuperabilidade
- **Fonte do Estímulo:** Falha de hardware do host, reinício abrupto do contêiner Docker (`docker restart parse-app`) ou queda de energia enquanto 30 extratos estavam na fila.
- **Estímulo:** Interrupção súbita durante o processamento ativo de múltiplos jobs.
- **Artefato:** Ciclo de Vida da Aplicação (`app.main.lifespan`) e Volume Compartilhado Persistente (`parse_uploads`).
- **Ambiente:** Reinício do contêiner da aplicação.
- **Resposta:**
  1. No evento de inicialização (`lifespan`), a aplicação conecta-se ao PostgreSQL.
  2. Identifica todos os registros na tabela `extraction_jobs` com status `processing` que ficaram órfãos devido à queda do worker anterior.
  3. Executa a transição atômica desses registros de volta para `status = 'pending'`.
  4. Como os arquivos PDF residem no volume compartilhado preservado (`parse_uploads`), o worker reinicia o consumo ordenado da fila sem que o usuário precise reenviar os arquivos.
- **Medida de Resposta:**
  - Tempo de recuperação e reativação da fila no startup: **< 500 ms**.
  - Perda de arquivos binários pendentes: **0 arquivos perdidos**.
  - Jobs recuperados automaticamente para processamento: **100% dos jobs pendentes/órfãos**.

---

## 2. Trade-offs Arquiteturais Explícitos

A arquitetura do ParseApp equilibra deliberadamente concessões técnicas:

| Eixo Arquitetural | Decisão Adotada | Alternativa Sacrificada | Justificativa do Trade-off |
| :--- | :--- | :--- | :--- |
| **Isolamento de Dados vs Custo de Nuvem** | *Schema-per-Tenant* no PostgreSQL compartilhado | *Database-per-Tenant* (Silo Físico) | Sacrifica-se o isolamento físico estrito de instâncias de banco para viabilizar um custo fixo de entrada baixo (~R$ 40 a R$ 120/mês para toda a base inicial de 100 escritórios), sem comprometer a confidencialidade lógica. |
| **Simplicidade de Infraestrutura vs Throughput Extremo** | Fila Relacional ACID via `FOR UPDATE SKIP LOCKED` | Broker Dedicado (RabbitMQ / Apache Kafka + Celery) | Sacrifica-se a capacidade teórica de milhões de mensagens/segundo em troca de complexidade operacional mínima: zero brokers adicionais para monitorar, zero problemas de consistência entre banco e fila, e garantias transacionais ACID nativas. |
| **Privacidade / LGPD vs Reanálise Histórica** | Armazenamento Estritamente Efêmero (expurgo no `finally:`) | Data Lake / S3 Permanente com PDFs brutos | Sacrifica-se a possibilidade de reprocessar retroativamente o PDF original quando uma nova versão do parser for lançada em troca de eliminar 100% do risco de vazamento de documentos brutos em disco e cumprir o princípio da minimização de dados da LGPD. |
| **Interatividade Web vs Complexidade de Build** | HTML Over the Wire (HTMX + Jinja2 + Tailwind) | Single Page Application (SPA com React/Next.js/Node) | Sacrifica-se o ecossistema complexo de JavaScript client-side e gerenciadores de estado em troca de renderização unificada em Python, zero etapas pesadas de bundling, e produtividade rápida para equipes pequenas. |
