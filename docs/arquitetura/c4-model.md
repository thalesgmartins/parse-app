# Modelagem Arquitetural — C4 Model (Níveis 1, 2 e 3)

Este documento descreve formalmente a arquitetura do **ParseApp** utilizando a abordagem **C4 Model** (Contexto, Contêineres e Componentes Críticos), explicitando os limites de *tenancy*, a fila de processamento, as integrações externas e as fronteiras dos microsserviços/contêineres.

---

## 1. C4 Nível 1 — Diagrama de Contexto de Sistema

O diagrama de contexto posiciona o ParseApp no ecossistema do escritório de advocacia previdenciária e delineia suas interações com sistemas externos:

```mermaid
flowchart TD
    Advogado["Advogado Previdenciário\n[Pessoa / Usuário do Tenant]\nOpera a plataforma para extrair dados do CNIS"]
    GovBr["Portal Meu INSS / Gov.br\n[Sistema Externo Governamental]\nFonte oficial dos arquivos PDF autenticados"]
    ParseApp["ParseApp\n[Sistema de Software SaaS]\nPlataforma Multi-Tenant de Ingestão, Validação e Extração"]
    Gateway["Gateway de Pagamento (Asaas)\n[Sistema Externo B2B]\nGestão de assinaturas, cobranças via PIX/Cartão e webhooks"]
    Notificacoes["Serviço de Notificações (SMTP/Webhooks)\n[Sistema Externo]\nEnvio de alertas de conclusão de lotes e faturamento"]

    Advogado -->|1. Emite extrato CNIS em PDF| GovBr
    Advogado -->|2. Faz upload do PDF e acompanha progresso| ParseApp
    ParseApp -->|3. Exporta salários e competências estruturados| Advogado
    ParseApp -->|4. Cria clientes e gerencia faturas| Gateway
    Gateway -->|5. Dispara webhooks de status de pagamento| ParseApp
    ParseApp -->|6. Envia confirmações e alertas de cota| Notificacoes
    Notificacoes -->|7. Entrega e-mails e avisos ao advogado| Advogado
```

### Elementos do Nível 1:
- **Advogado Previdenciário:** Usuário autenticado representando um escritório assinante (*tenant*).
- **Portal Meu INSS / Gov.br:** Sistema externo de onde o segurado ou advogado faz o download do extrato oficial.
- **ParseApp:** Sistema central multi-tenant responsável por autenticar, enfileirar, processar e estruturar os dados.
- **Gateway de Pagamento (Asaas):** Provedor externo responsável por gerenciar planos, faturas recorrentes e confirmações financeiras via webhook.
- **Serviço de Notificações:** Infraestrutura de envio de e-mails transacionais (boas-vindas, extrato concluído, alertas de renovação).

---

## 2. C4 Nível 2 — Diagrama de Contêineres (com Limites de Tenant e Fila)

O diagrama de contêineres detalha as unidades de execução implantáveis, os protocolos de rede, a fila assíncrona desacoplada e as conexões com os sistemas externos:

```mermaid
flowchart TD
    Advogado["Advogado Previdenciário\n[Navegador Web]"]

    subgraph ParseAppBoundary ["Fronteira da Aplicação ParseApp"]
        Frontend["Front-end Web\n[HTML5, HTMX, Tailwind CSS]\nRenderizado no servidor via Jinja2 (HDA)"]
        API["API HTTP Gateway & Ingestão\n[Python 3.12, FastAPI, Uvicorn]\nAutenticação JWT, Rotas REST e Webhooks"]
        
        subgraph DataLayer ["Camada de Dados & Persistência"]
            Postgres[("PostgreSQL 16 Multi-Tenant\n[Banco de Dados Relacional]")]
            FilaTransacional["Fila Transacional de Extração\n[Tabela extraction_jobs]\nConcorrência segura via FOR UPDATE SKIP LOCKED"]
            VolumeEfemero[/"Volume Efêmero Compartilhado\n[/tmp/uploads/parseapp]\nArmazenamento temporário de PDFs durante parsing"/]
        end

        Worker["Motor de Extração Assíncrono\n[Python 3.12 Worker, pdfplumber]\nConsumo da fila, parsing e expurgo em finally:"]
    end

    subgraph ExternalSystems ["Sistemas Externos Conectados"]
        GatewayExt["Gateway de Pagamento\n(Asaas REST API / Webhooks)"]
        NotifExt["Serviço de Notificações\n(Provedor SMTP / E-mail)"]
    end

    Advogado -->|HTTPS / HTML & HTMX Polling| Frontend
    Frontend -->|Chamadas HTTP / Multipart Upload| API
    API -->|Grava arquivo temporário| VolumeEfemero
    API -->|Insere job status: pending| FilaTransacional
    API -->|Consulta usuários e faturamento no schema public| Postgres
    API -->|Ativa schema isolado tenant_xxx| Postgres
    API -->|Cria cobrança / sincroniza plano| GatewayExt
    GatewayExt -->|Webhooks HTTP POST /api/billing/webhook| API

    FilaTransacional -.->|SKIP LOCKED dequeue| Worker
    Worker -->|Lê binário por streaming| VolumeEfemero
    Worker -->|Valida fail-fast e parseia páginas| Worker
    Worker -->|Persiste clientes e contribuições no tenant_xxx| Postgres
    Worker -->|Atualiza status: completed / failed| FilaTransacional
    Worker -->|Exclusão física do PDF no finally:| VolumeEfemero
    Worker -->|Dispara alerta de conclusão| NotifExt
    API -->|Envia e-mails transacionais| NotifExt
```

### Fronteiras de *Tenant* no Nível 2:
- **No Banco de Dados:** Isolamento físico-lógico estrito por **Schema-per-Tenant** (`tenant_<32_hex>`). O schema `public` contém exclusivamente entidades globais de gestão do SaaS (`advogados`, `assinaturas`). Todos os dados sensíveis dos clientes do escritório residem estritamente dentro de seu respectivo schema.
- **Na Fila de Trabalhos:** A tabela `extraction_jobs` armazena o `advogado_id` de cada trabalho. O worker assume a identidade do tenant ao iniciar a tarefa através do comando `SET LOCAL search_path TO "tenant_<id>", public`.
- **No Volume Efêmero:** Os arquivos temporários são nomeados com o UUID único do job (`{job_id}.pdf`) e são destruídos deterministicamente no encerramento da execução.

---

## 3. C4 Nível 3 — Diagrama de Componentes Críticos

Para demonstrar a maturidade da engenharia da aplicação, detalhamos o nível 3 dos **três componentes mais críticos** do ParseApp:

```mermaid
flowchart TD
    subgraph ComponentesCriticos ["Componentes Internos de Alta Criticidade"]
        subgraph TenancyComp ["1. Módulo de Tenancy & Segurança (app.database.tenancy)"]
            TenantGen["Gerador & Validador de Schemas\n(gerar_nome_schema, validar_nome_schema)"]
            DDLProvisioner["Provisionador DDL Automatizado\n(provisionar_schema_tenant)"]
            PathHook["Listener de Transação SQLAlchemy\n(_aplicar_search_path_na_transacao)"]
        end

        subgraph IngestionComp ["2. Pipeline de Ingestão & Fail-Fast (app.core.parser)"]
            ByteSniffer["Validador Fail-Fast de Bytes\n(validar_cabecalho_cnis_rapido)"]
            PdfExtractor["Motor de Leitura & Normalização\n(extrair_dados_pdf via pdfplumber)"]
            RegexEngine["Parser Regex de Competências\n(Detecção MM/AAAA e Salários Nominais)"]
        end

        subgraph WorkerComp ["3. Orquestrador de Filas & Quotas (app.services)"]
            QueueConsumer["Consumidor SKIP LOCKED\n(obter_proximo_job_transacional)"]
            QuotaGuard["Guardião Atômico de Cotas\n(reservar_creditos, confirmar, estornar)"]
            EphemeralCleaner["Limpador Determinístico\n(Expurgo físico em bloco finally:)"]
        end
    end

    TenantGen --> DDLProvisioner
    DDLProvisioner --> PathHook

    ByteSniffer --> PdfExtractor
    PdfExtractor --> RegexEngine

    QueueConsumer --> QuotaGuard
    QuotaGuard --> ByteSniffer
    ByteSniffer --> EphemeralCleaner
```

### Detalhamento dos Componentes Críticos:

1. **Módulo de Tenancy e Isolamento (`app.database.tenancy`):**
   - **`gerar_nome_schema(advogado_id)` / `validar_nome_schema()`:** Garante que apenas identificadores hexadecimais canônicos de 32 caracteres gerem schemas (`tenant_0123456789abcdef...`), prevenindo vulnerabilidades de injeção de SQL em comandos DDL estruturais.
   - **`provisionar_schema_tenant(db, schema_name)`:** Executa os DDLs de criação de tabelas isoladas de clientes e contribuições sob demanda na primeira ativação do tenant.
   - **`_aplicar_search_path_na_transacao()`:** Listener registrado no evento `Session.after_begin` do SQLAlchemy 2.0 que reaplica `SET LOCAL search_path TO "tenant_<id>", public` a cada início de transação, eliminando condições de corrida entre workers e requisições HTTP concorrentes que compartilham o pool de conexões.

2. **Pipeline de Ingestão e Validação Fail-Fast (`app.core.parser`):**
   - **`validar_cabecalho_cnis_rapido(pdf_path)`:** Inspeciona os metadados e os primeiros 2 KB do arquivo. Caso o documento não possua as assinaturas textuais governamentais do INSS, o processamento é cancelado em menos de 100 ms, impedindo desperdício de CPU em PDFs inválidos de centenas de páginas.
   - **`extrair_dados_pdf()` com Regex Especializado:** Varre as seções de vínculos e relações previdenciárias, isolando sequências de datas `MM/AAAA` e convertendo formatos numéricos monetários brasileiros (`R$ 1.412,00` -> `1412.00`).

3. **Orquestrador de Filas e Quotas (`app.services.worker` & `app.services.quotas`):**
   - **Fila Concorrente ACID:** Utiliza `SELECT ... FOR UPDATE SKIP LOCKED` para permitir múltiplos workers simultâneos sem contenção de locks ou deadlocks.
   - **Gestor Atômico de Créditos:** Reserva a cota de extrações antes do processamento e, em caso de erro de formato ou arquivo corrompido, realiza o **estorno imediato** da cota para o cliente.
   - **Garantia de Descarte Efêmero:** Invoca `os.unlink` dentro de bloco incondicional `finally:`, assegurando conformidade estrita com o Artigo 11 da LGPD.
