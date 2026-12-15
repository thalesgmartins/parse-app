# Memória de Cálculo — Custo por Tenant (E4 · Item 4.4)

Este documento apresenta as **premissas de uso**, a **cotação de infraestrutura**, o **benchmark local de capacidade** e a **decomposição do custo unitário por escritório (tenant)** no **ParseApp**, alinhados aos planos implementados em [`app/services/quotas.py`](../app/services/quotas.py) e ao modelo **Schema-per-Tenant** documentado no [ADR 001](arquitetura/adrs/001-multi-tenancy-isolamento.md).

---

## 1. Premissas de Produto e Volumetria

Os planos comerciais configurados em `CATALOGO_PLANOS` (`app/services/quotas.py:27-64`) são:

| Código do Plano | Nome | Franquia Mensal | Valor Mensal (R$) |
| :--- | :--- | :---: | :---: |
| `trial` | Degustação Inicial | 3 extratos | R$ 0,00 |
| `autonomo` | Advogado Autônomo | 30 extratos | R$ 49,90 |
| `pequeno_escritorio` | Pequeno Escritório | 150 extratos | R$ 129,90 |
| `grande_escritorio` | Grande Escritório | 600 extratos | R$ 299,90 |

### Premissas Operacionais Adotadas (Cenário-Base = 100 Escritórios Ativos):
- **Média de consumo ponderada:** **60 extratos CNIS/mês por escritório** (total de **6.000 extratos/mês** na plataforma).
- **Retenção de PDFs brutos:** **0 MB em object storage**, pois o arquivo original é armazenado apenas temporariamente em disco efêmero (`/tmp/uploads/parseapp`) durante o parsing e removido no bloco `finally:` (ADR 003).
- **Persistência relacional por extrato:** ~1 registro em `extraction_jobs`, ~1 em `extractions_logs` e ~162 a 300 linhas em `contribuicoes`, ocupando em média **50 KB/extrato** com índices B-tree no PostgreSQL (`~3,0 MB/mês` ou `~36 MB/ano` por escritório; `~3,6 GB/ano` para 100 escritórios).
- **Taxa de câmbio de referência:** `US$ 1,00 = R$ 5,80`.

---

## 2. Benchmark Real de Capacidade (Medido Localmente)

Para dimensionar o hardware de compute sem estimativas arbitrárias, executamos o parser (`app/core/parser.py`) e a API FastAPI sobre extratos CNIS sintéticos gerados via `script/gerar_cnis_ficticio.py`:

| Operação Medida | Massa de Teste | Latência Média | Latência Máx / p95 | Memória / Observação |
| :--- | :--- | :---: | :---: | :--- |
| **Parsing (`extrair_dados_pdf`)** | CNIS sintético 4 páginas, 1996–2026, 162 competências (50,5 KB) | **1.497,3 ms** (~1,50 s) | máx **1.515,7 ms** | Pico alocado no parser: **30,44 MB** |
| **Validação Fail-Fast (`validar_cabecalho_cnis_rapido`)** | PDF não-CNIS (rejeição antes da fila pesada) | **0,26 ms** | p95 **0,33 ms** | Evita desperdício de CPU em arquivos inválidos |
| **Navegação & Polling HTTP (`k6` · `/login` e `/status`)** | 3.284 reqs totais, 10 VUs (Uvicorn 2 workers + Postgres 16) | p50 **26,24 ms** | p95 **54,21 ms** | **65,29 req/s** sustentados, 0 erros |
| **Barreira Cross-Tenant (`k6` · `/status` e `/csv` 404)** | 1.642 tentativas cross-tenant (Postgres 16 multi-schema) | p50 **48,10 ms** | p95 **60,13 ms** | **0,00% vazamento**, 100% HTTP 404 |

### Capacidade Derivada do Nó de Compute (2 vCPUs / 4 GB RAM):
- Assumindo extratos reais mais longos (20–40 páginas, média conservadora de **3,5 s de CPU** por parsing) e fator de utilização segura de **60%** da CPU:
  $$\text{Vazão por nó (2 vCPUs)} = \frac{2 \times 3.600\text{ s/h} \times 0{,}60}{3{,}5\text{ s/extrato}} \approx 1.234\text{ extratos/hora}$$
- Para **6.000 extratos/mês** distribuídos em horário comercial (~176 horas úteis/mês), a demanda média é de apenas **34 extratos/hora** (com picos de ~180 extratos/hora nas manhãs de segunda-feira — menos de **15% da capacidade do nó**).
- Em memória RAM, 4 workers simultâneos consomem ~120 MB para parsing + ~180 MB base do FastAPI/Python (**~300 MB total** em pico).

---

## 3. Cotação de Infraestrutura (Valores Públicos de Referência)

Cotação mensal de infraestrutura gerenciada para sustentar a base inicial de **10 a 250 escritórios** (referência de mercado DigitalOcean / AWS Lightsail / Cloud gerenciada, com câmbio `R$ 5,80/USD`):

| Componente | Especificação Técnica | Cotação (USD/mês) | Custo Mensal (R$) |
| :--- | :--- | :---: | :---: |
| **1. Compute (`parse-app`)** | 1 instância Docker (2 vCPUs, 4 GB RAM, 80 GB NVMe) para API FastAPI + Worker | US$ 24,00 | **R$ 139,20** |
| **2. Banco de Dados (`postgres`)** | PostgreSQL 16 gerenciado (2 GB RAM, 30 GB SSD, pool único multi-schema) | US$ 18,00 | **R$ 104,40** |
| **3. Backups Automatizados** | Snapshots diários com retenção FIFO de 30 dias (LGPD D+60) | US$ 5,00 | **R$ 29,00** |
| **4. Object Storage (S3/R2)** | Eliminado pelo armazenamento efêmero em disco local (ADR 003) | US$ 0,00 | **R$ 0,00** |
| **5. Rede, TLS & DNS** | Cloudflare Free (WAF + TLS 1.3) + Registro domínio `.com.br` (R$ 40/ano ÷ 12) | — | **R$ 3,33** |
| **6. Egress & Logs Sanitizados** | Tráfego de saída HTTP/CSV (~50 GB/mês) e retenção de logs sem PII | US$ 4,84 | **R$ 28,07** |
| **Total Fixo de Infraestrutura** | **Infraestrutura Base Compartilhada (Schema-per-Tenant)** | — | **R$ 304,00 / mês** |

### Custos Variáveis de Pagamento e Armazenamento:
- **Gateway Asaas (`app/services/asaas.py`):** Custo transacional apenas para planos pagos. Referência padrão para cobrança via **PIX / Boleto**: **R$ 1,99 por fatura liquidada** (ou ~2,99% + R$ 0,49 no cartão de crédito). Na memória de cálculo abaixo adota-se o custo base de **R$ 1,99/fatura** (PIX/Boleto) e apresenta-se a sensibilidade para cartão.
- **Custo marginal de armazenamento por extrato:** 50 KB/extrato ≈ **R$ 0,00003/extrato** (desprezível dentro da cota de 30 GB do plano do banco).

---

## 4. Memória de Cálculo — Custo Decomposto por Tenant (R$/escritório/mês)

A fórmula do custo unitário mensal por escritório pagante é:

$$\text{Custo Unitário}_{\text{tenant}} = \frac{\text{Custo Fixo Infra}}{N_{\text{tenants}}} + \text{Custo Variável}_{\text{extratos}} + \text{Taxa Gateway}_{\text{plano}}$$

### 4.1 Decomposição por Faixa de Escala (Plano `autonomo` — R$ 49,90/mês)

| Parcela do Custo | 10 Escritórios (Início) | 100 Escritórios (Meta Base) | 500 Escritórios (Escala*) |
| :--- | :---: | :---: | :---: |
| **Infra Compute (`parse-app`) ÷ N** | R$ 13,92 | R$ 1,39 | R$ 0,56 |
| **Banco PostgreSQL (`postgres`) ÷ N** | R$ 10,44 | R$ 1,04 | R$ 0,52 |
| **Backups (30d FIFO) + Domínio + Logs ÷ N** | R$ 6,04 | R$ 0,61 | R$ 0,36 |
| **Subtotal Infra Compartilhada / Tenant** | **R$ 30,40** | **R$ 3,04** | **R$ 1,44** |
| **Storage Marginal (60 extratos × 50 KB)** | R$ 0,00 | R$ 0,00 | R$ 0,00 |
| **Taxa Gateway Asaas (PIX/Boleto)** | R$ 1,99 | R$ 1,99 | R$ 1,99 |
| **Custo Total por Escritório Pagante** | **R$ 32,39** | **R$ 5,03** | **R$ 3,43** |
| **Margem Bruta Unitária (sobre R$ 49,90)** | **R$ 17,51 (35,1%)** | **R$ 44,87 (89,9%)** | **R$ 46,47 (93,1%)** |

*\*Nota sobre o cenário de 500 escritórios: considera upgrade da infraestrutura compartilhada para ~R$ 720,00/mês (2 nós Compute + PostgreSQL 4 vCPUs / 8 GB RAM + backups maiores), resultando em R$ 720,00 ÷ 500 = R$ 1,44/tenant.*

### 4.2 Decomposição por Tier de Assinatura (na Meta Base de 100 Escritórios)

| Plano (`app/services/quotas.py`) | Preço (R$) | Infra Rateada | Gateway (PIX / Cartão 2,99%+0,49) | Custo Total (PIX / Cartão) | Margem Bruta (PIX / Cartão) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`trial` (Degustação — 3 extratos)** | R$ 0,00 | R$ 3,04 | R$ 0,00 | **R$ 3,04** | Subsídio de aquisição (CAC) |
| **`autonomo` (30 extratos)** | R$ 49,90 | R$ 3,04 | R$ 1,99 / R$ 1,98 | **R$ 5,03 / R$ 5,02** | **89,9% / 89,9%** |
| **`pequeno_escritorio` (150 extratos)** | R$ 129,90 | R$ 3,04 | R$ 1,99 / R$ 4,37 | **R$ 5,03 / R$ 7,41** | **96,1% / 94,3%** |
| **`grande_escritorio` (600 extratos)** | R$ 299,90 | R$ 3,04 | R$ 1,99 / R$ 9,46 | **R$ 5,03 / R$ 12,50** | **98,3% / 95,8%** |

### 4.3 Efeito de Contas `trial` Subsidiadas e Ponto de Equilíbrio (*Break-even*)
- **Subsídio de contas `trial`:** Se para cada 100 escritórios pagantes houver 20 contas `trial` ativas simultaneamente (120 schemas no banco), o custo de infra por pagante passa de R$ 3,04 para `R$ 304,00 ÷ 100 = R$ 3,04` (mesmo valor, já que apenas os 100 pagantes cobrem a infra de R$ 304,00). Se compararmos `R$ 304,00 ÷ 120 = R$ 2,53` por schema, cada pagante absorve `0,20 × R$ 2,53 = R$ 0,51` pelas contas trial — impacto inferior a **1,1% da receita** do plano mínimo.
- **Ponto de Equilíbrio (*Break-even*):** Considerando apenas o plano de entrada (`autonomo` a R$ 49,90, receita líquida após taxa PIX de R$ 47,91):
  $$\text{Break-even} = \left\lceil \frac{\text{R\$ } 304{,}00}{\text{R\$ } 47{,}91} \right\rceil = \mathbf{7\text{ escritórios pagantes}}$$

---

## 5. Comparação Econômica: Por que não Silo Físico?

Se o ParseApp adotasse o modelo **Silo Físico** (1 instância/banco gerenciado separado por escritório, cotado conservadoramente a US$ 15,00/mês ≈ **R$ 87,00/mês** por banco):
- Custo de banco apenas para 100 escritórios: `100 × R$ 87,00` = **R$ 8.700,00/mês** (contra **R$ 104,40/mês** no Schema-per-Tenant).
- No plano `autonomo` (R$ 49,90/mês), cada escritório geraria **prejuízo operacional de -R$ 39,09/mês (-78%)** antes mesmo de somar compute e backups.
- Portanto, o **Schema-per-Tenant** é economicamente indispensável para sustentar o modelo B2B SaaS do ParseApp com isolamento estrutural no PostgreSQL.
