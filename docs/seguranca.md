# Checklist de Segurança e Defesa em Profundidade (E3 · Item 3.5)

Este documento consolida os controles de segurança implementados no **ParseApp**, mapeando cada requisito ao módulo exato do código-fonte e à sua respectiva comprovação em testes automatizados.

---

## 1. Checklist de Segurança (Controles Aplicados)

| Categoria | Controle de Segurança | Implementação no Código | Evidência em Teste | Status |
| :--- | :--- | :--- | :--- | :---: |
| **Gestão de Segredos** | **Recusa de subida sem `SECRET_KEY` válida** (sem fallback inseguro) | `app/core/config.py:carregar_secret_key` | `tests/test_security.py:test_carregar_secret_key_recusa_ausente_ou_padrao` | Implementado |
| **Senhas** | Hash adaptativo com sal aleatório por usuário (`bcrypt`) | `app/core/security.py:hash_password`, `verify_password` | `tests/test_security.py:test_hash_e_verificacao_senha` | Implementado |
| **Sessão / JWT** | Tokens JWT HS256 com expiração (`exp`) em cookies `HttpOnly` e `SameSite=Lax` | `app/core/security.py:create_access_token`, `app/api/auth.py:133` | `tests/test_security.py:test_geracao_e_decodificacao_jwt`, `test_token_expirado_retorna_none` | Implementado |
| **Isolamento Multi-Tenant (DB)** | Namespace exclusivo `tenant_<32_hex>` + `SET LOCAL search_path` + listener `after_begin` | `app/database/tenancy.py:validar_nome_schema`, `_aplicar_search_path_na_transacao` | `tests/test_tenancy_quotas.py:test_gerar_e_validar_nome_schema_seguro` | Implementado |
| **Prevenção SQL Injection em DDL** | Validação regex estrita `^tenant_[0-9a-f]{32}$` antes de qualquer `CREATE SCHEMA` / `SET LOCAL` | `app/database/tenancy.py:validar_nome_schema` | `tests/test_tenancy_quotas.py:64` | Implementado |
| **Isolamento Multi-Tenant (API)** | Validação explícita `advogado_id != usuario.id` retornando **HTTP 404** em jobs e exportações CSV (evita enumeração) | `app/api/cnis.py:427, 487, 522, 568, 607` | `tests/test_async_cnis_api.py:195`, `tests/test_export.py:238` | Implementado |
| **Rate Limiting & Brute-Force** | `slowapi` (`5/minute` no login, `3/minute` no cadastro) com extração de IP real (`CF-Connecting-IP`, `X-Forwarded-For`) | `app/core/limiter.py:obter_ip_cliente`, `app/api/auth.py:86, 141` | `tests/test_security_enhancements.py:63-208` | Implementado |
| **Proteção contra DoS em Upload** | Gravação por streaming com teto de `MAX_UPLOAD_SIZE_MB` (20 MB) retornando HTTP 413 e removendo arquivo parcial | `app/api/cnis.py:47` (`_salvar_arquivo_temporario_com_limite`) | `tests/test_security_enhancements.py:106-166` | Implementado |
| **Validação Fail-Fast & Minimização** | Rejeição de arquivos não-CNIS pelos primeiros bytes + exclusão física garantida em `finally:` (`os.unlink`) | `app/core/parser.py:validar_cabecalho_cnis_rapido`, `app/services/worker.py` | `tests/test_tenancy_quotas.py:120` | Implementado |
| **Webhooks Financeiros** | Verificação de token em tempo constante (`hmac.compare_digest`) + idempotência contra replay de pagamento | `app/services/asaas.py:validar_token_webhook_asaas`, `app/api/billing.py` | `tests/test_billing_oauth.py` | Implementado |
| **Conformidade LGPD & Logs** | Zero PII (CPF/salários) em logs técnicos; base legal de saúde sob Art. 11, II, "d"; ciclo de expurgo D+30 / D+60 | `docs/lgpd.md`, `app/services/worker.py` | Revisão de auditoria e testes sintéticos | Implementado |

---

## 2. Hardening Aplicado para a Entrega E4 (`SECRET_KEY` Obrigatória)

Anteriormente, `app/core/config.py:18` possuía um valor padrão para `SECRET_KEY` caso a variável de ambiente não fosse informada. Para eliminar o risco de a aplicação subir em produção assinando JWTs com chave previsível:
- `carregar_secret_key()` agora **interrompe a inicialização (`RuntimeError`)** se `SECRET_KEY` estiver ausente, vazia ou igual aos placeholders de exemplo (`parseapp-super-secret-key-change-in-production` e `sua-chave-secreta-super-segura-troque-em-producao`).
- O comportamento é validado automaticamente na suíte de testes (`tests/test_security.py`).

---

## 3. Pontos de Atenção Conhecidos (Ambiente de Produção)

Para deploy em nuvem atrás de terminação HTTPS (Cloudflare / Nginx / Traefik):
1. **Cookie `Secure` (`app/api/auth.py:135, 193, 333, 407`):** Atualmente configurado como `secure=False` para permitir testes locais em `http://localhost:8000` sem TLS. Em produção com HTTPS ativo, deve ser parametrizado via variável de ambiente (`COOKIE_SECURE=True`).
2. **`ASAAS_WEBHOOK_TOKEN` (`app/core/config.py:36`):** Em produção, configurar token aleatório dedicado no `.env` equivalente ao cadastrado no painel do Asaas, seguindo o mesmo padrão de geração com `openssl rand -hex 32`.
