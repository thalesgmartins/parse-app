# Registro de Uso de Inteligência Artificial — ParseApp

Este documento registra de forma transparente como ferramentas de Inteligência Artificial foram utilizadas ao longo do desenvolvimento, documentação e validação do **ParseApp**, bem como os critérios humanos de revisão e as restrições de privacidade adotadas.

---

## 1. Ferramentas Utilizadas e Papéis

| Ferramenta | Finalidade de Uso no Projeto | Limite de Atuação |
| :--- | :--- | :--- |
| **Assistentes de Código (LLM / Agentic IDE)** | Estruturação inicial de endpoints FastAPI, refatoração de templates HTML/HTMX/Tailwind, criação de testes unitários em Pytest e revisão de tipagem estrita (`mypy` e `ruff`). | Todo código gerado passou por revisão manual, execução da suíte de testes e validação em ambiente local antes de ser incorporado. |
| **Revisão Arquitetural e Documental** | Apoio na redação e formatação de ADRs, diagramas Mermaid (C4 e DDD), planilhas de custo e cenários de SLO a partir das decisões definidas pelo autor. | Decisões de arquitetura, escolha de stack e premissas de negócio foram definidas pelo autor e ajustadas após feedbacks da disciplina. |

---

## 2. Onde Houve Apoio de IA vs Autoria e Validação Humana

### 2.1 Código de Aplicação e Testes
- **Geração assistida:** Esqueleto de rotas (`app/api/billing.py`, `app/api/auth.py`), scripts de carga (`script/load/k6_slo.js`, `script/load/preparar_dados_k6.py`) e cobertura de testes automatizados (`tests/test_tenancy_quotas.py`, `tests/test_billing_oauth.py`, `tests/test_export.py`).
- **Intervenção e validação humana obrigatória:**
  - Correção de regras específicas do parser de extratos CNIS do INSS (`app/core/parser.py`), testando layouts reais em múltiplas colunas com o gerador sintético (`script/gerar_cnis_ficticio.py`).
  - Ajuste manual da troca de contexto multi-tenant no SQLAlchemy (`app/database/tenancy.py`), garantindo a reaplicação do `SET LOCAL search_path` no evento `Session.after_begin` após identificar risco de perda de contexto em conexões retornadas ao pool.
  - Verificação contínua via `pytest` (93 testes), `ruff check .`, `ruff format --check .` e `mypy app`.

### 2.2 Documentação e Correções Pós-Devolutiva
- **Pontos em que a IA inicialmente divergiu ou precisou de correção humana:**
  - Na entrega inicial (E1), havia inconsistência entre o **ADR 001** (que descrevia modelo Pool com `advogado_id`) e a evolução do código para **Schema-per-Tenant** em `app/database/tenancy.py`.
  - Na base legal LGPD para indicativos de auxílio-doença, a redação inicial citava genericamente execução de contrato, sendo corrigida após devolutiva para o **Art. 11, II, alínea "d"** (dado sensível de saúde).
  - Na segurança de configuração (`app/core/config.py`), a definição inicial aceitava um valor padrão para `SECRET_KEY`; após apontamento na revisão, o carregamento foi endurecido para recusar inicialização sem chave válida.

---

## 3. Política de Privacidade e LGPD no Uso de IA

1. **Zero Dados Reais de Segurados em Prompts:** Nenhum extrato CNIS real de clientes, CPFs verdadeiros, nomes de trabalhadores ou históricos salariais reais foram submetidos a ferramentas de IA.
2. **Massa de Dados Sintética:** Todo desenvolvimento e validação do parser utilizou exclusivamente PDFs sintéticos gerados localmente via ReportLab pelo utilitário [`script/gerar_cnis_ficticio.py`](../script/gerar_cnis_ficticio.py).
3. **Zero Credenciais em Contexto:** Chaves de API (`ASAAS_API_KEY`, `GOOGLE_CLIENT_SECRET`, `SECRET_KEY`) permanecem restritas ao arquivo `.env` ignorado pelo Git (`.gitignore`).
