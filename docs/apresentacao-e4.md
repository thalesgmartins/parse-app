# Apresentação Final (E4) — ParseApp

**Disciplina:** Arquitetura de Software SaaS  
**Defesa:** 17/12/2026  
**Autor:** Thales Martins  
**Estilo:** Pitch técnico objetivo (5–7 min + demo ao vivo)

---

### Slide 1: O Problema e o Produto
# ParseApp
### Extração automatizada de extratos CNIS do INSS para escritórios previdenciários

- **A dor:** Um extrato CNIS tem até 80 páginas e 40 anos de salários. Digitar isso na mão leva de 1 a 2 horas por cliente e gera erro em cálculos de aposentadoria.
- **A entrega:** O advogado sobe o PDF e recebe as competências estruturadas em segundos, prontas para exportar em CSV.
- **Modelo B2B (`app/services/quotas.py`):** Trial (3 extratos), Autônomo (30 / R$ 49,90), Pequeno Escritório (150 / R$ 129,90) e Grande Escritório (600 / R$ 299,90).

> **Fala:** "O ParseApp resolve um gargalo bem concreto da advocacia previdenciária: transformar PDFs extensos do CNIS em dados estruturados em segundos. Hoje vou apresentar a arquitetura multi-tenant, os números de custo por tenant, os SLOs medidos e as provas de isolamento e segurança para a entrega E4."

---

### Slide 2: Isolamento Multi-Tenant (ADR 001 alinhado ao código)
# Schema-per-Tenant no PostgreSQL 16

Alinhamos o **ADR 001** ao que roda em produção em `app/database/tenancy.py`:

| Critério | Silo (1 DB / cliente) | Pool (`advogado_id` + RLS) | Schema-per-Tenant (ParseApp) |
| :--- | :---: | :---: | :---: |
| **Custo p/ 100 escritórios** | R$ 7.500–12.000/mês | R$ 304,00/mês | **R$ 304,00/mês** |
| **Custo por escritório** | R$ 75–120/mês (quebra plano R$ 49,90) | R$ 3,04/mês | **R$ 3,04/mês** |
| **Risco de vazamento** | Zero | Médio (falha em policy/WHERE) | **Muito baixo** (`search_path` no catálogo SQL) |
| **Expurgo no cancelamento** | `DROP DATABASE` | `DELETE` lento + *bloat* | **`DROP SCHEMA CASCADE`** (atômico) |

- **Schema `public`:** `advogados` e `assinaturas` (Asaas).
- **Schema `tenant_<32_hex>`:** `clientes`, `contribuicoes`, `extraction_jobs`, `extractions_logs`.

> **Fala:** "Corrigimos o ADR 001 para refletir o código em `app/database/tenancy.py` e comparar Pool, Silo e Schema com números reais. O Silo inviabiliza o plano de R$ 49,90 porque só o banco custaria de 75 a 120 reais por escritório. O Schema-per-Tenant mantém o custo de infra em R$ 3,04 por escritório, com tabelas isoladas por namespace."

---

### Slide 3: Como o Banco Sabe Qual Escritório Fala + Defesa na API
# Isolamento em Duas Camadas (Banco + HTTP 404)

1. **Validação estrita do nome do schema (`app/database/tenancy.py:32`):**
   Regex `^tenant_[0-9a-f]{32}$` antes de qualquer DDL ou `SET LOCAL`.
2. **Injeção na requisição (`app/api/auth.py:206`):**
   JWT válido extrai `advogado_id` e ativa `SET LOCAL search_path TO "tenant_<id>", public`.
3. **Renovação no pool (`Session.after_begin`):**
   Listener reaplica `SET LOCAL search_path` em toda nova transação da sessão.
4. **Barreira explícita na API (`app/api/cnis.py:427, 487, 522`):**
   Tentativa de acessar job ou exportar CSV de outro advogado retorna **HTTP 404** (validado em `tests/test_async_cnis_api.py:195` e `tests/test_export.py:238`).

> **Fala:** "Quando o token JWT entra na rota, `obter_usuario_logado` ativa o schema do escritório e um listener do SQLAlchemy reaplica o `search_path` a cada transação no pool. Além disso, as rotas de job e exportação CSV validam a posse do registro e devolvem HTTP 404 para recursos de terceiros — negando até a existência do UUID."

---

### Slide 4: Arquitetura Assíncrona e Resiliência (ADRs 002, 003, 005, 006)
# 2 Serviços + Fila SKIP LOCKED + Volume Efêmero

- **Ambiente (`docker-compose.yml` / ADR 005):** `parse-app` (FastAPI + Worker) e `postgres` (PostgreSQL 16 Alpine) com healthcheck.
- **Síncrono (`HTTP`):** Upload em streaming (limite 20 MB -> 413), autenticação e webhooks Asaas (timeout 5s).
- **Assíncrono (`SKIP LOCKED` / ADR 002):** Fila transacional em `extraction_jobs`. Se o container reiniciar com jobs em `processing`, o `lifespan` volta todos para `pending`.
- **Volume efêmero (ADR 003):** PDF gravado em `/tmp/uploads/parseapp` e removido obrigatoriamente no `finally:` (`os.unlink`).

> **Fala:** "Rodamos dois serviços no Docker Compose. O upload responde rápido de forma síncrona, enquanto o parsing pesado vai para a fila SKIP LOCKED no Postgres. O PDF fica em volume compartilhado e é deletado no finally. Se o motor cair no meio de um lote, o lifespan restaura os jobs em processamento para pendente na subida."

---

### Slide 5: Memória de Cálculo — Custo por Tenant (`docs/custo-por-tenant.md`)
# Quanto Custa Cada Escritório em R$?

**Benchmark medido (`script/gerar_cnis_ficticio.py`):** 1,50 s/extrato (4 págs, 162 competências), pico de 30,44 MB RAM, ~50 KB/extrato no Postgres.

**Cotação Fixa Compartilhada (Meta: 100 escritórios, 60 extratos/mês cada):**
- Compute (`parse-app` 2 vCPU / 4 GB): **R$ 139,20/mês**
- Postgres Gerenciado (2 GB / 30 GB SSD): **R$ 104,40/mês**
- Backups (30d FIFO) + Domínio `.com.br` + Logs/Egress: **R$ 60,40/mês**
- **Total Infra Fixa:** **R$ 304,00/mês** (Object Storage = R$ 0,00)

| Plano (`quotas.py`) | Receita | Infra ÷ 100 | Gateway Asaas (PIX) | Custo Total | Margem Bruta |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **`autonomo`** | R$ 49,90 | R$ 3,04 | R$ 1,99 | **R$ 5,03** | **89,9%** |
| **`pequeno_escritorio`** | R$ 129,90 | R$ 3,04 | R$ 1,99 | **R$ 5,03** | **96,1%** |
| **`grande_escritorio`** | R$ 299,90 | R$ 3,04 | R$ 1,99 | **R$ 5,03** | **98,3%** |

**Ponto de equilíbrio (*break-even*):** **7 clientes** no plano `autonomo`.

> **Fala:** "Decompomos o custo real por tenant: nossa infra compartilhada custa R$ 304 por mês — 139 de compute, 104 de Postgres e 60 de backup, domínio e egress, sem gasto de S3 pelo descarte efêmero. Rateando por 100 escritórios dá R$ 3,04 por tenant, mais R$ 1,99 da taxa PIX do Asaas. Mesmo no plano de entrada de R$ 49,90, a margem bruta passa de 89% e o break-even ocorre com 7 clientes."

---

### Slide 6: SLOs, Fórmulas e Carga (`docs/slo.md`)
# Metas da E1 Transformadas em SLI/SLO + Carga

- **SLO-1 (Navegação e Polling):** `>= 99,0%` em `<= 300 ms` (`p95 <= 300 ms`)
- **SLO-2 (Barreira Cross-Tenant 404):** `>= 99,0%` em `<= 100 ms` e `0%` vazamento
- **SLO-3 (Detecção Fail-Fast):** `>= 99,5%` em `<= 3.000 ms` com estorno de quota
- **SLO-4 (Disponibilidade 5xx):** `>= 99,5%` (Error Budget: 3h36/mês)

**Resultado Local (`script/load/executar_carga_local.py`, 100 reqs, conc. 10) + Script `k6` (`script/load/k6_slo.js`):**

| Endpoint / Fluxo | Vazão | p50 | p95 | Erros | Status |
| :--- | :---: | :---: | :---: | :---: | :---: |
| `GET /login` | 1.578,4 req/s | 5,11 ms | **8,46 ms** | 0 | **< 300 ms** |
| `GET /cnis/jobs/{id}/status` | 339,4 req/s | 26,78 ms | **53,69 ms** | 0 | **< 300 ms** |
| `GET /cnis/jobs/{outro}/status` (404) | 449,0 req/s | 21,52 ms | **29,23 ms** | 0 | **< 100 ms** |
| `GET /cnis/jobs/{outro}/csv` (404) | 410,0 req/s | 23,76 ms | **30,86 ms** | 0 | **< 100 ms** |
| `validar_cabecalho_cnis_rapido` | — | 0,26 ms | **0,33 ms** | 0 | **< 3.000 ms** |

> **Fala:** "Transformamos as metas de 300 ms e 100 ms do Checkpoint 1 em SLIs formais com error budget e script k6 versionado. Na medição local contra o Uvicorn, o polling ficou em 53,6 ms no p95 e a barreira 404 cross-tenant respondeu em ~30 ms no p95 — bem abaixo da meta de 100 ms. Também registramos com transparência o limite observado com 20 conexões simultâneas no pool padrão do SQLAlchemy."

---

### Slide 7: Segurança, LGPD e Uso de IA (`docs/seguranca.md`, `docs/lgpd.md`, `docs/uso-de-ia.md`)
# Hardening, Conformidade e Transparência

- **Hardening `SECRET_KEY` (`app/core/config.py:carregar_secret_key`):**
  A aplicação agora **recusa subir (`RuntimeError`)** se `SECRET_KEY` faltar ou usar valor padrão inseguro (testado em `tests/test_security.py`).
- **Controles de Segurança:** `bcrypt`, JWT em cookie `HttpOnly`/`SameSite=Lax`, `slowapi` (5/min login, 3/min registro), upload máx. 20 MB (413), HMAC no webhook Asaas.
- **LGPD:** Indicativos de auxílio-doença enquadrados no **Art. 11, II, "d"**; zero PII em logs; cancelamento com 30 dias de exportação, `DROP SCHEMA CASCADE` no D+30 e expiração em backups FIFO no D+60.
- **Uso de IA (`docs/uso-de-ia.md`):** Assistência documentada com validação humana por testes/linters e zero dados reais de segurados enviados a LLMs.

> **Fala:** "Além do checklist de segurança completo, fechamos a porta apontada na devolutiva: `app/core/config.py` agora recusa subir sem uma `SECRET_KEY` explícita. Na LGPD, o auxílio-doença está fundamentado no Art. 11, II, 'd', e documentamos em `docs/uso-de-ia.md` como usamos IA apenas sobre massa sintética e com validação humana."

---

### Slide 8: Demo ao Vivo e Fechamento
# Validação Contínua e Demonstração

```bash
# 1. Suite completa + lint + tipagem estrita
.venv/bin/pytest -q && .venv/bin/ruff check . && .venv/bin/mypy app

# 2. Demo ao vivo de isolamento multi-tenant (Banco + API HTTP 404)
.venv/bin/python3 script/demo_isolamento_ao_vivo.py
```

- **93 testes passando** no Pytest (incluindo os testes de `SECRET_KEY` obrigatória e isolamento cross-tenant 404).
- **Ruff e Mypy:** zero erros.
- **Documentação E1–E4 completa em `docs/`** pronta para defesa.

> **Fala:** "Para encerrar, vou rodar a suíte de testes e o script de demonstração ao vivo comprovando o isolamento no banco e os bloqueios 404 na API. Obrigado e fico à disposição da banca."
