# ADR 001: Estratégia de Isolamento Multi-Tenancy (Pool vs Silo vs Schema)

## Status
Aprovado e Implementado (`app/database/tenancy.py`)

## Data
2026-10-06 (Proposta Inicial) | 2026-11-01 (Implementação Schema-per-Tenant) | 2026-12-11 (Alinhamento Quantitativo E4)

## Contexto e Desafio
O ParseApp é uma plataforma SaaS B2B voltada a escritórios de advocacia previdenciária. Cada escritório (*tenant*) cadastra seus segurados e processa históricos contributivos que contêm dados pessoais e sensíveis (CPF, NIT, remunerações nominais desde 1982 e indicativos de auxílio-doença/incapacidade).

> **Nota de Evolução (E1 → E4):** No rascunho preliminar da Etapa 1, cogitou-se o modelo *Pool* com coluna discriminadora `advogado_id` e políticas de RLS. A partir de `01/11/2026` (PR #29, `v0.10.0`), a implementação consolidou o modelo **Schema-per-Tenant** no PostgreSQL 16 (`app/database/tenancy.py` e migração `c3a1f7d9e801`), mantendo também a validação explícita de posse na camada de API como defesa em profundidade. Este ADR registra e justifica formalmente essa decisão com números do produto.

A arquitetura precisava escolher entre **Pool**, **Silo** e **Schema-per-Tenant**, equilibrando:
1. **Isolamento estrito entre escritórios:** Garantia de 0% de vazamento entre tenants (LGPD e sigilo profissional OAB).
2. **Unit Economics viável:** Suportar planos a partir de **R$ 49,90/mês** (`autonomo`), **R$ 129,90/mês** (`pequeno_escritorio`) e **R$ 299,90/mês** (`grande_escritorio`) definidos em `app/services/quotas.py`.
3. **Simplicidade operacional:** Migrações, backup, recuperação e expurgo atômico no cancelamento.

---

## Comparativo Quantitativo com Números do ParseApp

Modelagem para a base-alvo de **100 escritórios ativos**, com média ponderada de **60 extratos CNIS/mês por escritório** (**6.000 extratos/mês** na plataforma; detalhamento completo de cotação e benchmark em [docs/custo-por-tenant.md](../../custo-por-tenant.md)):

- **Benchmark local medido (`script/gerar_cnis_ficticio.py` + `app/core/parser.py`):** 1 extrato sintético de 4 páginas / 162 competências ocupa ~50,5 KB em PDF, leva **~1,50 s** de CPU no parsing com pico de **30,44 MB** de RAM e gera ~162 a 300 linhas nas tabelas `contribuicoes` e `extraction_jobs` (~35–60 KB/extrato com índices no PostgreSQL).
- **Volume anual por escritório:** ~60 extratos/mês × 12 meses = 720 extratos/ano ≈ **25 a 43 MB/ano** por tenant (100 tenants = **2,5 a 4,3 GB/ano**).

| Critério de Análise | Opção A: Silo Físico (Database per Tenant) | Opção B: Pool Puro (`advogado_id` + RLS) | Opção C: Schema-per-Tenant (Adotada) |
| :--- | :--- | :--- | :--- |
| **Topologia no PostgreSQL** | 100 bancos isolados (ou 100 instâncias gerenciadas) | 1 banco compartilhado; todas as tabelas no `public` filtradas por `advogado_id` | 1 banco compartilhado; `public` global + 1 schema exclusivo (`tenant_<32_hex>`) por escritório |
| **Custo de Infra (100 tenants)** | **R$ 7.500 a R$ 12.000 / mês** (mín. ~R$ 75–120 por banco gerenciado/mês) | **R$ 304,00 / mês** (1 servidor App+Worker + 1 Postgres gerenciado + backup) | **R$ 304,00 / mês** (mesma infraestrutura compartilhada do Pool) |
| **Custo de Infra por Escritório** | **R$ 75,00 a R$ 120,00 / mês** (inviabiliza plano `autonomo` de R$ 49,90) | **R$ 3,04 / mês** | **R$ 3,04 / mês** (6,1% da receita do plano de R$ 49,90) |
| **Risco de Vazamento Cruzado** | Nulo (isolamento físico de conexões) | **Médio:** Falha em política RLS ou ausência de `SET LOCAL app.current_tenant` expõe todas as linhas da tabela | **Muito Baixo:** Tabelas fisicamente separadas por namespace (`search_path`) + filtro `advogado_id` na API |
| **Complexidade de Migrações** | Crítica (orquestrar DDL em 100 bancos) | Baixa (`alembic upgrade head` único) | Controlada (`alembic upgrade head` no `public` + provisionamento declarativo em `tenancy.py`) |
| **Expurgo de Tenant Cancelado** | Simples (`DROP DATABASE`) | Lento (`DELETE` massivo com *table bloat* e `VACUUM`) | **Simples e Atômico:** `DROP SCHEMA "tenant_<hex>" CASCADE;` |
| **Uso de Pool de Conexões** | Crítico (centenas de pools separados) | Excelente (pool único) | Excelente (pool único com `SET LOCAL search_path` por transação) |

---

## Decisão Tomada

Adotamos a **Opção C: Schema-per-Tenant no PostgreSQL 16**, combinada com **defesa em profundidade na camada de API**.

### Como cada requisição informa ao banco qual escritório está falando:
1. **Separação de Schemas (`app/database/models.py` e `app/database/tenancy.py`):**
   - **Schema `public`:** Armazena exclusivamente entidades globais de conta e cobrança: `advogados` (com `schema_name`) e `assinaturas` (planos, quotas e integração Asaas).
   - **Schemas `tenant_<32_hex>`:** Cada advogado recebe no cadastro (`gerar_nome_schema`) um schema próprio contendo suas tabelas isoladas: `clientes`, `contribuicoes`, `extraction_jobs` e `extractions_logs`.
   - **Prevenção contra SQL Injection:** `validar_nome_schema()` exige estritamente o padrão regex `^tenant_[0-9a-f]{32}$` antes de qualquer DDL ou comando `SET LOCAL`.

2. **Vinculação Request → Token JWT → Sessão SQL (`app/api/auth.py:206`):**
   - O advogado autenticado envia o cookie `access_token` (JWT assinado com `SECRET_KEY` obrigatória).
   - A dependência `obter_usuario_logado` decodifica o `sub` (`advogado_id`), carrega o registro em `public.advogados` e chama `ativar_schema_tenant(db, schema_name=advogado.schema_name, advogado_id=advogado.id)`.
   - Essa função grava `db.info["tenant_schema"] = alvo` e executa:
     ```sql
     SET LOCAL search_path TO "tenant_7a9fa9f6c161480d8aaf16f6673b49ec", public;
     ```

3. **Renovação Automática no Pool de Conexões (`app/database/tenancy.py:223`):**
   - Como `SET LOCAL` vale apenas para a transação corrente e o SQLAlchemy 2.0 devolve a conexão ao pool após `commit()`/`rollback()`, o listener `@event.listens_for(Session, "after_begin")` reaplica `SET LOCAL search_path TO "<schema_seguro>", public` em toda nova transação aberta naquela sessão, impedindo vazamento de contexto entre requisições concorrentes.
   - Ao final do request (`app/database/session.py:56`), `get_db()` chama `resetar_schema_sessao(db)` antes de fechar a sessão.

4. **Defesa em Profundidade na Camada HTTP (`app/api/cnis.py`):**
   - Além do isolamento por schema no PostgreSQL (e para manter isolamento total inclusive em ambientes SQLite de teste em memória), todas as rotas de leitura e exportação (`/cnis/jobs/{job_id}`, `/cnis/jobs/{job_id}/status`, `/cnis/jobs/{job_id}/csv`, `/cnis/clientes/{cliente_id}/csv`) verificam `if not job or job.advogado_id != usuario.id` e retornam **HTTP 404 Not Found**, negando inclusive a existência do UUID pertencente a outro escritório (comprovado em `tests/test_async_cnis_api.py:195` e `tests/test_export.py:238`).

5. **Ciclo de Cancelamento e Expurgo nos Backups (Política LGPD):**
   - **D+0 a D+30 (implementado):** Cancelamento *self-service* preserva o acesso até o fim do ciclo vigente (`app/api/billing.py`) e permite exportação dos dados em CSV.
   - **D+30 (procedimento operacional previsto):** Execução atômica de `DROP SCHEMA IF EXISTS "tenant_<32_hex>" CASCADE;` seguida de remoção da conta em `public.advogados`.
   - **D+60 (política de retenção em produção):** Com retenção FIFO de 30 dias nos snapshots diários do PostgreSQL, todos os backups contendo dados do tenant cancelado expiram definitivamente em até 60 dias do encerramento.

---

## Consequências

### Positivas
- **Viabilidade Financeira:** Custo fixo de infraestrutura rateado em **~R$ 3,04/escritório/mês** para 100 tenants, mantendo margem bruta > 85% até no plano de entrada (`autonomo`, R$ 49,90).
- **Isolamento Estrutural:** Consultas sem prefixo operam restritas ao namespace do tenant ativo; um bug em query não mistura linhas de outros escritórios no PostgreSQL.
- **Expurgo Limpo (LGPD):** Remoção instantânea via `DROP SCHEMA CASCADE` sem fragmentação de tabelas compartilhadas.

### Negativas / Riscos Mitigados
- **Crescimento do Catálogo do PostgreSQL:** Acima de ~5.000 schemas na mesma instância, `pg_class` e `pg_namespace` podem degradar tempo de planejamento/backup lógico.
  - *Mitigação:* Com meta inicial de 100 a 1.000 escritórios, o impacto no catálogo é irrelevante. Acima de 2.000 tenants, pode-se particionar por *shard* de banco sem alterar a camada de negócio.
- **Compatibilidade com SQLite em Testes:** SQLite não suporta múltiplos schemas nativos com `SET search_path`.
  - *Mitigação:* `app/database/tenancy.py` detecta o dialeto `sqlite` e delega a barreira lógica à validação explícita de `advogado_id` no repositório/API (`404 Not Found`), mantendo a suíte de 90+ testes executando em < 11 segundos sem depender de Postgres externo no CI.
