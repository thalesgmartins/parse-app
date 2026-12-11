# Documentação Técnica — ParseApp

Este diretório centraliza os artefatos de arquitetura, operação, segurança, custos e conformidade do **ParseApp**, cobrindo as entregas **E1 a E4** da disciplina de Arquitetura de Software SaaS.

---

## 1. Arquitetura, Visão e Domínio (E1 & E2)

| Artefato | Arquivo | Descrição |
| :--- | :--- | :--- |
| **Visão do Produto e Personas** | [`docs/visao.md`](visao.md) | Problema do CNIS, clientes fictícios, personas de tenant e catálogo de planos (`app/services/quotas.py`). |
| **Diagramas C4 (Níveis 1, 2 e 3)** | [`docs/c4/README.md`](c4/README.md) / [`docs/arquitetura/c4-model.md`](arquitetura/c4-model.md) | Contexto (Asaas, Meu INSS, Notificações), Contêineres com limites de tenant e fila `SKIP LOCKED`, e Componentes críticos. |
| **Mapa de Contextos (DDD)** | [`docs/contextos.md`](contextos.md) | Bounded Contexts (Identidade, Assinaturas/Quotas, Ingestão/Fila, Domínio Previdenciário), ACL e Linguagem Ubíqua. |
| **Atributos de Qualidade** | [`docs/atributos.md`](atributos.md) | Cenários estímulo-resposta mensuráveis e trade-offs explícitos. |
| **Mapeamento LGPD** | [`docs/lgpd.md`](lgpd.md) | Papéis, dados sensíveis de saúde sob **Art. 11, II, "d"**, salvaguardas por camada e ciclo de cancelamento (`D+30` / `D+60`). |

---

## 2. ADRs — Registros de Decisão de Arquitetura

| ADR | Decisão | Arquivo |
| :--- | :--- | :--- |
| **ADR 001** | **Multi-Tenancy: Schema-per-Tenant no PostgreSQL** (comparativo Pool vs Silo vs Schema com números do ParseApp, `SET LOCAL search_path` e listener `after_begin`) | [`001-multi-tenancy-isolamento.md`](arquitetura/adrs/001-multi-tenancy-isolamento.md) |
| **ADR 002** | **Processamento Assíncrono com Fila Transacional (`FOR UPDATE SKIP LOCKED`)** e recuperação de jobs no `lifespan` | [`002-processamento-assincrono-fila-postgres.md`](arquitetura/adrs/002-processamento-assincrono-fila-postgres.md) |
| **ADR 003** | **Armazenamento Efêmero em Volume Compartilhado** (`/tmp/uploads/parseapp`) com remoção no `finally:` | [`003-armazenamento-efemero.md`](arquitetura/adrs/003-armazenamento-efemero.md) |
| **ADR 004** | **Descarte de Auto-Atualização In-App** em modelo Cloud SaaS centralizado (CI/CD + Release Please) | [`004-descarte-auto-update-in-app.md`](arquitetura/adrs/004-descarte-auto-update-in-app.md) |
| **ADR 005** | **Ambiente de Execução Multi-Serviços** (`parse-app` + `postgres` via Docker Compose) | [`005-ambiente-execucao-multiservicos.md`](arquitetura/adrs/005-ambiente-execucao-multiservicos.md) |
| **ADR 006** | **Padrão de Comunicação entre Serviços** (Síncrono HTTP/REST vs Assíncrono com Fila Relacional) | [`006-comunicacao-entre-servicos.md`](arquitetura/adrs/006-comunicacao-entre-servicos.md) |

*(Espelho compatível disponível também em [`docs/adr/`](adr/)).*

---

## 3. Operação, Custos, Segurança e Governança (E3 & E4)

| Artefato | Arquivo | Descrição |
| :--- | :--- | :--- |
| **Custo por Tenant (4.4)** | [`docs/custo-por-tenant.md`](custo-por-tenant.md) | Premissas, cotação de infraestrutura em R$, benchmark local e custo decomposto por escritório/tier. |
| **SLOs, SLIs e Carga (3.3–3.4)** | [`docs/slo.md`](slo.md) | Fórmulas de SLI, SLOs (300 ms / 100 ms / 3 s), Error Budget, script [`script/load/k6_slo.js`](../script/load/k6_slo.js) e resultados locais. |
| **Checklist de Segurança (3.5)** | [`docs/seguranca.md`](seguranca.md) | Controles mapeados ao código e testes + hardening de `SECRET_KEY` obrigatória em `app/core/config.py`. |
| **Uso de IA (Seção 3, Item 4)** | [`docs/uso-de-ia.md`](uso-de-ia.md) | Transparência de ferramentas utilizadas, validação humana e política de zero dados reais. |
| **Apresentação / Slides E4 (4.5)** | [`docs/slides-e4.html`](slides-e4.html) / [`docs/apresentacao-e4.md`](apresentacao-e4.md) | Deck interativo em HTML e roteiro em Markdown para a defesa final. |
