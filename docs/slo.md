# SLOs, SLIs, Error Budgets e Teste de Carga (E3 · Itens 3.3 e 3.4)

Este documento formaliza as metas qualitativas definidas na Etapa 1 ([`Checkpoint 1.pdf`](Checkpoint%201.pdf), Seção 1.4 — *300 ms*, *100 ms* e *3 s*) em **SLIs (Service Level Indicators)**, **fórmulas matemáticas**, **SLOs (Service Level Objectives)**, **Error Budgets** e **resultados de teste de carga**.

---

## 1. Definição de SLIs, Fórmulas e SLOs

Janela de medição padrão: **30 dias corridos** (ou por execução de suíte de carga).

| ID | Indicador (SLI) | Fórmula do SLI | Meta (SLO) | Error Budget (30 dias) |
| :--- | :--- | :--- | :--- | :--- |
| **SLO-1** | **Latência de Navegação e Polling HTTP**<br>(`GET /login`, `/dashboard`, `/cnis/jobs/{id}/status`) | $$\text{SLI}_1 = \frac{\text{req. válidas com } t \le 300\text{ ms}}{\text{total de req. válidas}} \times 100\%$$ | **$\ge 99{,}0\%$** das requisições em **$\le 300\text{ ms}$** (`p95 <= 300 ms`) | 1,0% das requisições podem exceder 300 ms |
| **SLO-2** | **Latência da Barreira Cross-Tenant (404)**<br>(`GET /cnis/jobs/{outro}/status` e `/csv`) | $$\text{SLI}_2 = \frac{\text{respostas } 404 \text{ com } t \le 100\text{ ms}}{\text{total de acessos cross-tenant}} \times 100\%$$ | **$\ge 99{,}0\%$** em **$\le 100\text{ ms}$** (`p95 <= 100 ms`) e **100% HTTP 404** (0% vazamento) | 1,0% em latência; **0% de tolerância** para vazamento |
| **SLO-3** | **Detecção Fail-Fast de PDF Inválido**<br>(`validar_cabecalho_cnis_rapido`) | $$\text{SLI}_3 = \frac{\text{rejeições inválidas com } t \le 3000\text{ ms}}{\text{total de arquivos não-CNIS}} \times 100\%$$ | **$\ge 99{,}5\%$** em **$\le 3.000\text{ ms}$** (3 s) com estorno de quota | 0,5% em latência; 100% de estorno transacional |
| **SLO-4** | **Disponibilidade da API (Erros 5xx)** | $$\text{SLI}_4 = \frac{\text{req. totais} - \text{erros } 5\text{xx}}{\text{req. totais}} \times 100\%$$ | **$\ge 99{,}5\%$** sem falhas 5xx | **0,5%** ($\approx 3\text{h } 36\text{min/mês}$ de indisponibilidade) |

---

## 2. Script Oficial de Carga em k6

O teste de carga em **k6** está versionado em [`script/load/k6_slo.js`](../script/load/k6_slo.js) com os *thresholds* travados diretamente nos SLOs acima:

```javascript
thresholds: {
  latencia_navegacao_ms: ["p(95)<300"],
  latencia_isolamento_404_ms: ["p(95)<100"],
  taxa_vazamento_tenant: ["rate==0"],
  http_req_failed: ["rate<0.005"],
}
```

### Como executar com o k6 via Docker (PostgreSQL 16 + Schema-per-Tenant ativo)

1. Suba o banco PostgreSQL e o servidor FastAPI (ex.: `docker compose up -d` ou Uvicorn com `--workers 2`):
   ```bash
   uvicorn app.main:app --host 127.0.0.1 --port 8000 --workers 2
   ```
2. Provisione os dois tenants isolados (`Tenant A` e `Tenant B`) com schemas próprios no PostgreSQL e obtenha as variáveis de ambiente:
   ```bash
   uv run python script/load/preparar_dados_k6.py
   ```
3. Execute o teste de carga oficial com a imagem `grafana/k6` (usando os valores impressos no passo 2):
   ```bash
   docker run --rm --network host -i \
     -e BASE_URL=http://127.0.0.1:8000 \
     -e COOKIE_TENANT_A="access_token=<JWT_TENANT_A>" \
     -e JOB_ID_A="<UUID_JOB_TENANT_A>" \
     -e JOB_ID_B="<UUID_JOB_TENANT_B>" \
     grafana/k6:latest run - < script/load/k6_slo.js
   ```

---

## 3. Resultados Observados no k6 (PostgreSQL 16 + Schema-per-Tenant)

Execução do script oficial [`script/load/k6_slo.js`](../script/load/k6_slo.js) via `grafana/k6:latest` (rampa de 50 s, até 10 VUs simultâneos, 4 requisições por iteração: `GET /login`, `GET /cnis/jobs/{id}/status`, `GET /cnis/jobs/{outro}/status` e `GET /cnis/jobs/{outro}/csv`) contra o ParseApp conectado a um **PostgreSQL 16 Alpine** com dois schemas isolados (`tenant_<32_hex>`):

### 3.1 Comparativo: 1 Worker vs 2 Workers Uvicorn

| Métrica k6 / Threshold | Meta (SLO) | 1 Worker Uvicorn (3.608 reqs) | 2 Workers Uvicorn (3.284 reqs) | Status (2 Workers) |
| :--- | :---: | :---: | :---: | :---: |
| **`latencia_navegacao_ms` (p50 / p95)** | `p(95) < 300 ms` | 7,38 ms / **46,21 ms** | 26,24 ms / **54,21 ms** | **Aprovado** |
| **`latencia_isolamento_404_ms` (p50 / p95)** | `p(95) < 100 ms` | 36,85 ms / **123,24 ms** (violou) | 48,10 ms / **60,13 ms** | **Aprovado** |
| **`taxa_vazamento_tenant`** | `rate == 0` | **0,00%** (0 / 1.804) | **0,00%** (0 / 1.642) | **Aprovado** |
| **`http_req_failed` (erros 5xx)** | `rate < 0.005` | **0,00%** (0 / 3.608) | **0,00%** (0 / 3.284) | **Aprovado** |
| **Checks aprovados** | `100%` | **100,00%** (3.608 / 3.608) | **100,00%** (3.284 / 3.284) | **Aprovado** |
| **Vazão sustentada** | — | 72,07 req/s | 65,29 req/s | — |

Para o **SLO-3 (Validação Fail-Fast)**, a medição direta de `validar_cabecalho_cnis_rapido` em 20 execuções registrou **p50 = 0,26 ms** e **p95 = 0,33 ms** (meta `<= 3.000 ms`, **Aprovado**).

### 3.2 Varredura de Estresse e Ponto de Saturação (Limite por Worker e por Instância)

Para mapear até onde uma única instância (2 vCPUs / 2 workers) aguenta antes de saturar, executamos degraus sequenciais de 10 s no `k6` (`--vus N --duration 10s`) contra o mesmo PostgreSQL 16:

**1 Worker Uvicorn (pool padrão do SQLAlchemy = `5 + 10 = 15` conexões simultâneas):**

| VUs | Vazão | p95 Navegação (`< 300 ms`) | p95 404 (`< 100 ms`) | Erros | Comportamento Observado |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **5** | 66,6 req/s | **28,77 ms** | **61,85 ms** | 0,00% | Saudável (todos os SLOs atendidos) |
| **10** | 82,4 req/s | **95,50 ms** | **215,10 ms** | 0,00% | Violou SLO de 100 ms por bloqueio no event loop único |
| **20** | 0,87 req/s | 175,41 ms | saturado | — | **Colapso:** esgotou as 15 conexões do `QueuePool` |
| **35** | 0,00 req/s | saturado | saturado | — | **Colapso total** |

**1 Instância · 2 Workers Uvicorn (`2 × 15 = 30` conexões simultâneas):**

| VUs | Vazão | p95 Navegação (`< 300 ms`) | p95 404 (`< 100 ms`) | Erros | Comportamento Observado |
| :---: | :---: | :---: | :---: | :---: | :--- |
| **10** | **108,7 req/s** | **57,95 ms** | **63,86 ms** | **0,00%** | **Saudável** (todos os SLOs atendidos) |
| **20** | 17,1 req/s | 68,98 ms | 1m 02s (`p90=59,9 ms`) | 0,18% | 1 worker atingiu > 15 conexões e sofreu timeout de pool |
| **30** | 20,5 req/s | 65,74 ms | 67,90 ms | 0,00% | No limite absoluto das 30 conexões (vazão degrada) |
| **40** | 1,75 req/s | **30,36 s** | saturado | — | **Colapso:** atingiu o `pool_timeout=30s` do SQLAlchemy |

- **Capacidade segura da instância atual (2 workers):** até **10–15 VUs contínuos (~108 req/s)** com 0% de erro e 0% de vazamento — o que corresponde a **~500 advogados humanos ativos simultaneamente** considerando uso típico (~1 req a cada 5 s por usuário).

### 3.3 Gargalo Identificado pelo k6 e Ação de Mitigação
- Com **1 único worker Uvicorn**, o threshold `latencia_isolamento_404_ms` violou a meta de 100 ms (`p95 = 123,24 ms`, código de saída `99` do k6), pois a dependência `obter_usuario_logado` (`app/api/auth.py:206`) é `async def` executando driver síncrono do SQLAlchemy (`psycopg`), causando contenção no event loop único durante os 3 round-trips SQL por requisição autenticada (`SELECT advogados`, `SET LOCAL search_path`, `SELECT extraction_jobs`).
- Ao subir com **`--workers 2`** (alinhado à instância de **2 vCPUs** cotada em [`docs/custo-por-tenant.md`](custo-por-tenant.md)), o `p95` da barreira cross-tenant caiu pela metade para **60,13 ms** e **todos os 4 thresholds do k6 passaram** (código de saída `0`, 0% de vazamento em 1.642 tentativas cross-tenant).
- **Evolução futura planejada:** Ajustar `pool_size=20, max_overflow=20` em `app/database/session.py` e migrar `obter_usuario_logado` para `def` (threadpool do Starlette) ou SQLAlchemy assíncrono para escalar ainda mais por worker.
