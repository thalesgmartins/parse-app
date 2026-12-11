# Mapa de Contextos Delimitados (Domain-Driven Design — DDD)

Este documento estabelece o **Mapa de Contextos (Context Map)** e o vocabulário da **Linguagem Ubíqua** da plataforma **ParseApp**, demonstrando o alinhamento arquitetural entre as fronteiras de domínio, o código-fonte implementado e os diagramas do **C4 Model** (Níveis 2 e 3).

---

## 1. Mapeamento de Bounded Contexts (Contextos Delimitados)

A arquitetura do ParseApp está decomposta em quatro Bounded Contexts principais, além das integrações com serviços externos:

```mermaid
flowchart TD
    subgraph CoreDomain ["ParseApp SaaS — Mapa de Contextos DDD"]
        IdentityContext["1. Contexto de Identidade e Acesso\n(Identity & Access Context)\n- Autenticação JWT e Google OAuth\n- Gestão de Tenancy e Schemas"]
        
        BillingContext["2. Contexto de Assinaturas e Quotas\n(Billing & Subscriptions Context)\n- Planos: Trial, Autônomo, Banca, Corp\n- Gestão de franquia e reserva de créditos"]
        
        IngestionContext["3. Contexto de Ingestão e Fila\n(Ingestion & Processing Queue Context)\n- Upload streaming e volume efêmero\n- Fila transacional SKIP LOCKED\n- Validação fail-fast de cabeçalhos"]
        
        SocialSecurityContext["4. Contexto de Domínio Previdenciário\n(Social Security Analysis Context)\n- Segurados / Titulares\n- Histórico de vínculos e salários\n- Competências MM/AAAA e indicadores"]
    end

    subgraph ExternalSystems ["Sistemas Externos"]
        AsaasGateway["Gateway de Pagamentos\n(Asaas REST API)"]
        GovBrPortal["Portal Meu INSS / Gov.br\n(Extratos Oficiais)"]
    end

    GovBrPortal -.->|Origem do PDF| IngestionContext
    AsaasGateway -->|Upstream / ACL| BillingContext

    IdentityContext -->|Shared Kernel: Advogado UUID| BillingContext
    BillingContext -->|Customer-Supplier: Guardião de Cotas| IngestionContext
    IdentityContext -->|Ativa Schema do Tenant| SocialSecurityContext
    IngestionContext -->|Conformist / Parser Mapper| SocialSecurityContext
```

---

## 2. Relações e Padrões de Integração entre Contextos

| Contexto Upstream (Fornecedor) | Contexto Downstream (Consumidor) | Padrão DDD de Integração | Justificativa Arquitetural |
| :--- | :--- | :---: | :--- |
| **Gateway Asaas (Externo)** | **Assinaturas & Quotas** | **Anticorruption Layer (ACL)** | O módulo `app.services.asaas` isola a aplicação do modelo de dados proprietário do Asaas, traduzindo webhooks e faturas para o domínio interno de planos (`app.database.models.Assinatura`). |
| **Identidade & Acesso** | **Assinaturas & Quotas** | **Shared Kernel** | Compartilham o conceito central de `Advogado` e a chave primária `advogado_id` no schema `public`. |
| **Assinaturas & Quotas** | **Ingestão & Fila** | **Customer-Supplier** | A rota de upload exige a aprovação do `Guardião de Cotas` (`reservar_creditos_extracao`) antes de autorizar a entrada do PDF na fila. Em caso de documento inválido, a cota é estornada. |
| **Identidade & Acesso** | **Domínio Previdenciário** | **Conformist com Isolamento de Schema** | O contexto de identidade fornece o identificador de sessão (`tenant_<uuid>`), definindo o limite físico de acesso às entidades de clientes e contribuições via `SET LOCAL search_path`. |
| **Ingestão & Fila** | **Domínio Previdenciário** | **Domain Translation Service** | O worker assíncrono converte o stream de texto bruto do PDF em entidades de primeira classe (`CnisCompetencia`, `Cliente`, `Contribuicao`) gravadas no schema do tenant. |

---

## 3. Dicionário de Linguagem Ubíqua (Ubiquitous Language)

A linguagem ubíqua está expressamente refletida nos nomes de módulos, classes, métodos e tabelas do código-fonte:

| Termo Ubíquo | Contexto Primário | Correspondência no Código (`app/`) | Significado de Negócio |
| :--- | :---: | :--- | :--- |
| **Tenant / Escritório** | Identidade & Acesso | `app.database.tenancy` / `schema_name` | Escritório de advocacia cliente assinante do SaaS com isolamento exclusivo no banco. |
| **Segurado / Cliente** | Domínio Previdenciário | `app.database.models.Cliente` | O cidadão/trabalhador titular do histórico previdenciário atendido pelo escritório. |
| **Competência** | Domínio Previdenciário | `app.core.schemas.CnisCompetencia` | Registro mensal de remuneração no formato padronizado `MM/AAAA` (ex.: `03/2021`). |
| **Salário de Contribuição** | Domínio Previdenciário | `Contribuicao.valor` | Valor nominal monetário sobre o qual incidiu contribuição previdenciária ao INSS. |
| **Indicador Previdenciário** | Domínio Previdenciário | `app.core.parser` | Siglas normativas do INSS (ex.: `IREC-INDPEND`, `PEXT`) que exigem saneamento pelo advogado. |
| **Job de Extração** | Ingestão & Fila | `app.database.models.JobExtracao` | Entidade que representa a tarefa assíncrona com ciclo de vida: `pending` -> `processing` -> `completed` / `failed`. |
| **Validação Fail-Fast** | Ingestão & Fila | `validar_cabecalho_cnis_rapido` | Verificação dos primeiros bytes do arquivo para rejeitar PDFs falsos antes do enfileiramento pesado. |
| **Franquia / Quota** | Assinaturas & Quotas | `app.services.quotas` | Volume mensal de extrações contratadas conforme o plano (`trial: 3`, `autonomo: 30`, `banca: 150`). |
| **Estorno de Reserva** | Assinaturas & Quotas | `estornar_reserva_credito` | Devolução imediata da cota consumida caso o arquivo enviado seja corrompido ou inválido. |

---

## 4. Coerência entre o C4 Model (Etapa 1) e o Context Map (Etapa 2)

A evolução entre o modelo de contêineres C4 e os contextos delimitados do DDD foi preservada com total coerência:

1. **Serviço Web & API (C4) ↔ Contextos de Identidade, Assinaturas e Ingestão (DDD):**
   - No C4, o contêiner `API HTTP & Ingestão` atua como o ponto de entrada das requisições. No DDD, esse contêiner é segregado logicamente em subdomínios autônomos (`app/api/auth.py`, `app/api/billing.py`, `app/api/cnis.py`).
2. **Motor de Processamento Assíncrono (C4) ↔ Contexto de Domínio Previdenciário (DDD):**
   - O contêiner de processamento (`app.services.worker`) é o executor exclusivo da lógica de negócio pesada, mapeando termos do domínio previdenciário e alimentando as tabelas dentro do schema do tenant.
3. **Gateway de Pagamento Asaas (C4 Nível 1 e 2) ↔ Bounded Context Externo com ACL (DDD):**
   - A dependência externa do gateway financeiro mapeada no C4 materializa-se no DDD através do módulo `app.services.asaas`, mantendo o núcleo da aplicação 100% desacoplado de especificidades do fornecedor.
