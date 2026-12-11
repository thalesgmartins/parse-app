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

### Como executar com o k6 (após subir o ambiente com `docker compose up -d` ou Uvicorn):

```bash
BASE_URL=http://localhost:8000 \
COOKIE_TENANT_A="access_token=<JWT_TENANT_A>" \
JOB_ID_A="<UUID_JOB_TENANT_A>" \
JOB_ID_B="<UUID_JOB_TENANT_B>" \
k6 run script/load/k6_slo.js
```

---

## 3. Resultados Observados de Carga (Baseline Local)

Como o ambiente Linux local de desenvolvimento não possui o binário `k6` instalado, executamos os mesmos cenários do `k6_slo.js` contra uma instância **Uvicorn** real (`app.main:app`) por meio do runner reproduzível [`script/load/executar_carga_local.py`](../script/load/executar_carga_local.py) (100 requisições por rota com 10 clientes concorrentes via `httpx2` + SQLite local isolado) e do benchmark do parser (`app/core/parser.py`):

```bash
.venv/bin/python3 script/load/executar_carga_local.py
```

| Fluxo / Endpoint Testado | Reqs / Conc. | Erros | Vazão (RPS) | p50 | p95 | p99 | Máx | Meta SLO | Status |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `GET /login` (Navegação geral) | 100 / 10 | 0 | 1.578,4/s | 5,11 ms | **8,46 ms** | 9,58 ms | 9,93 ms | `p95 <= 300 ms` | **Aprovado** |
| `GET /cnis/jobs/{id}/status` (Polling próprio) | 100 / 10 | 0 | 339,4/s | 26,78 ms | **53,69 ms** | 61,86 ms | 63,99 ms | `p95 <= 300 ms` | **Aprovado** |
| `GET /cnis/jobs/{outro}/status` (Cross-tenant 404) | 100 / 10 | 0 | 449,0/s | 21,52 ms | **29,23 ms** | 30,60 ms | 30,69 ms | `p95 <= 100 ms` | **Aprovado** |
| `GET /cnis/jobs/{outro}/csv` (Cross-tenant CSV 404) | 100 / 10 | 0 | 410,0/s | 23,76 ms | **30,86 ms** | 32,12 ms | 33,25 ms | `p95 <= 100 ms` | **Aprovado** |
| Validação Fail-Fast (`validar_cabecalho_cnis_rapido`) | 20 runs | 0 | — | 0,26 ms | **0,33 ms** | — | — | `p95 <= 3.000 ms` | **Aprovado** |

### Limites e Gargalos Identificados nos Testes (Transparência Técnica)
- Durante os ensaios com **20 clientes concorrentes simultâneos** em um único processo Uvicorn contra SQLite, observou-se contenção no pool padrão do SQLAlchemy (`pool_size=5, max_overflow=10` = 15 conexões simultâneas em `app/database/session.py`) somado ao fato de `obter_usuario_logado` (`app/api/auth.py:206`) ser `async def` executando driver síncrono.
- **Ação de evolução planejada:** Para suportar > 15 requisições simultâneas no mesmo instante com folga em produção sobre PostgreSQL 16, recomenda-se ajustar `pool_size=20, max_overflow=20` em `app/database/session.py` e rodar múltiplos workers Uvicorn (`--workers 2` ou `4`).
