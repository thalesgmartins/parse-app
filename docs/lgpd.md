# Mapeamento e Conformidade com a LGPD (Lei 13.709/2018)

Este documento estabelece a fundamentação jurídico-técnica do tratamento de dados pessoais no **ParseApp**, detalhando os papéis dos agentes de tratamento, as categorias de dados manipuladas por tenant, as bases legais rigorosas aplicáveis (com distinção expressa para dados sensíveis de saúde) e as salvaguardas técnicas implementadas por camada arquitetural.

---

## 1. Papéis dos Agentes de Tratamento

Na operação da plataforma SaaS ParseApp, as responsabilidades legais estão estritamente delimitadas conforme os arts. 5º, 39 e 42 da Lei 13.709/2018:

```mermaid
flowchart LR
    Titular["Titular dos Dados\n(Segurado da Previdência / Trabalhador)"]
    Controlador["Controlador dos Dados\n(Escritório de Advocacia / Tenant)"]
    Operador["Operador dos Dados\n(ParseApp SaaS)"]

    Titular -->|Outorga procuração judicial e entrega extrato CNIS| Controlador
    Controlador -->|Submete PDF para extração e cálculos processuais| Operador
    Operador -->|Processa tecnicamente e devolve dados tabulares| Controlador
```

- **Titular dos Dados:** O trabalhador ou segurado da Previdência Social, pessoa natural a quem se referem os dados cadastrais, vínculos empregatícios, salários e eventuais afastamentos por incapacidade contidos no extrato CNIS.
- **Controlador:** O **Escritório de Advocacia ou Advogado Autônomo** (inquilino da plataforma). É o agente a quem competem privativamente as decisões sobre o tratamento dos dados pessoais de seus clientes, incluindo a coleta do documento junto ao INSS, a escolha da tese jurídica e a instrução de processos.
- **Operador:** O **ParseApp**. A plataforma atua exclusivamente como operadora técnica de software, realizando a desestruturação e a persistência estritamente sob as ordens e instruções do Controlador, sem destinação própria ou compartilhamento com terceiros.

---

## 2. Categorias de Dados Tratados por Tenant e Nível de Sensibilidade

O extrato CNIS reúne um espectro detalhado de dados do cidadão, exigindo classificação técnica individualizada:

| Categoria de Dados | Campos Específicos do CNIS | Classificação Legal | Justificativa de Uso no SaaS |
| :--- | :--- | :---: | :--- |
| **Identificação Cadastral** | Nome completo, CPF, NIT/PIS, data de nascimento, filiação. | Dado Pessoal Ordinário | Identificação unívoca do titular para emissão do cálculo e da petição. |
| **Histórico Ocupacional** | Empregadores, CNPJ/CEI, datas de admissão e demissão, cargo. | Dado Pessoal Ordinário | Apuração de tempo de contribuição e carência do benefício. |
| **Histórico Financeiro** | Remunerações mensais históricas desde 1982, salários de contribuição. | Dado Pessoal Financeiro | Base de cálculo da Renda Mensal Inicial (RMI) e evolução contributiva. |
| **Indicativos Previdenciários de Saúde** | Registros de auxílio por incapacidade temporária (auxílio-doença), aposentadoria por incapacidade permanente (invalidez) e indicadores periciais (`IREC-INDPEND`). | **Dado Pessoal Sensível (Art. 5º, II - Saúde)** | Identificação de períodos de incapacidade e períodos intercalados de recebimento de benefício para cômputo previdenciário. |

---

## 3. Finalidade e Bases Legais Aplicáveis

A fundamentação legal do tratamento no ParseApp observa estritamente o rol taxativo da LGPD:

### 3.1 Tratamento de Dados Ordinários (Cadastrais e Financeiros)
- **Base Legal do Controlador:**
  - **Execução de Contrato de Prestação de Serviços Jurídicos (Art. 7º, V da LGPD):** O titular contrata formalmente o escritório de advocacia para promover o planejamento ou pedido de sua aposentadoria.
  - **Exercício Regular de Direitos em Processo Judicial ou Administrativo (Art. 7º, VI da LGPD):** Necessidade de instrução de petições iniciais, requerimentos de revisão e recursos no INSS ou na Justiça Federal.

### 3.2 Tratamento de Dados Sensíveis de Saúde (Auxílio-Doença e Invalidez)
> [!IMPORTANT]
> **Distinção Jurídica Crítica (Artigo 11 da LGPD):**
> A hipótese de "execução de contrato" ordinária do Artigo 7º, V **NÃO se aplica** a dados sensíveis de saúde. Para os registros de benefícios por incapacidade e auxílio-doença presentes no CNIS, o tratamento fundamenta-se privativamente no:
> - **Artigo 11, II, alínea "d" da LGPD:** *Tratamento de dados sensíveis indispensável para o exercício regular de direitos, inclusive em contrato e em processo judicial, administrativo e arbitral.*
> 
> O histórico de auxílio-doença e afastamentos médicos constante no extrato CNIS é peça essencial e insubstituível para comprovar a incapacidade laboral pretérita ou para requerer o cômputo de períodos em benefício como tempo de contribuição na Justiça.

### 3.3 Diretriz de Minimização do Operador (ParseApp)
O ParseApp não comercializa, não expõe e não utiliza dados dos segurados para publicidade, enriquecimento de base ou treinamento de inteligência artificial de terceiros. A atuação limita-se à conversão do binário em dados tabulares requeridos pelo advogado.

---

## 4. Medidas Técnicas e de Segurança por Camada Arquitetural

As salvaguardas de conformidade estão distribuídas pelas quatro camadas do sistema:

```
┌────────────────────────────────────────────────────────────────────────┐
│ 1. Camada de Apresentação e Rede: TLS 1.3, CSP, HSTS, SameSite Cookies │
├────────────────────────────────────────────────────────────────────────┤
│ 2. Camada de Aplicação (API): Auth JWT, Validação Fail-Fast, Logs Limpos │
├────────────────────────────────────────────────────────────────────────┤
│ 3. Camada de Dados: Schema-per-Tenant, Expurgo Efêmero no finally:     │
├────────────────────────────────────────────────────────────────────────┤
│ 4. Camada de Infraestrutura: Contêineres Isolados, Rotação de Backups  │
└────────────────────────────────────────────────────────────────────────┘
```

### 4.1 Camada de Apresentação e Rede
- **Criptografia em Trânsito:** Toda a comunicação entre o navegador do usuário e o sistema ocorre sob HTTPS forçado via TLS 1.3 com certificado automatizado e cabeçalhos `Strict-Transport-Security` (HSTS).
- **Proteção de Sessão:** Tokens de autenticação armazenados em cookies com `HttpOnly` e `SameSite=Lax` (e atributo `Secure` habilitado em produção sob terminação HTTPS, conforme registrado em [`docs/seguranca.md`](seguranca.md)).
- **Política de Conteúdo (CSP):** Bloqueio de injeção de scripts externos inline.

### 4.2 Camada de Aplicação e API
- **Autenticação e Escopo Obrigatório:** Cada requisição HTTP valida a assinatura e a validade temporal do JWT (`app.core.security.decode_access_token`).
- **Validação Fail-Fast de Arquivos:** Verificação dos bytes iniciais do arquivo para rejeitar documentos corrompidos ou alheios antes de qualquer persistência durável.
- **Sanitização Estrita de Logs (Zero PII):** O sistema de logs (`logging.getLogger`) nunca imprime CPF, nome de titular, valores de salários ou identificadores nominais. Apenas o status da operação, UUID do job e código de erro são auditados.

### 4.3 Camada de Dados e Persistência
- **Isolamento Físico-Lógico por Schema:** Cada escritório possui um schema isolado no PostgreSQL (`tenant_<uuid>`). Uma transação configurada para o tenant A não enxerga nem interage com tabelas do tenant B.
- **Armazenamento Efêmero com Expurgo Determinado:** O arquivo PDF original nunca é gravado permanentemente em buckets de nuvem. Permanece unicamente em volume efêmero durante a extração e é excluído deterministicamente via `os.unlink` dentro de um bloco `finally:`.
- **Integridade Relacional:** Exclusões em cascata (`ON DELETE CASCADE`) garantem que a remoção de um cliente remova todos os seus históricos contributivos e logs correlacionados.

### 4.4 Camada de Infraestrutura e Backups
- **Segregação de Recursos:** Execução em contêineres Docker independentes (`parse-app` e `postgres`), sem privilégios de root no host e com volumes montados de forma restrita.
- **Criptografia em Repouso (Encryption at Rest):** Dados armazenados no volume persistente do PostgreSQL utilizam criptografia de disco no host (LUKS / AES-256).

---

## 5. Ciclo de Vida do Tenant: Cancelamento e Expiração nos Backups

Uma exigência central de conformidade é o tratamento seguro dos dados quando um escritório cliente encerra o contrato com a plataforma:

```mermaid
flowchart TD
    Cancel["Cancelamento da Assinatura\n(Pelo Usuário ou Inadimplência)"]
    Fase1["Fase 1: Carência e Exportação (D+0 a D+30)\n- Preservação de acesso até o fim do ciclo vigente\n- Exportação integral em formato aberto (CSV)\n- Encerramento de novas cobranças recorrentes"]
    Fase2["Fase 2: Expurgo Operacional (D+30 — Política Operacional)\n- Execução de DROP SCHEMA 'tenant_<id>' CASCADE\n- Remoção de credenciais e metadados no schema public\n- Dados deixam de existir no banco de dados ativo"]
    Fase3["Fase 3: Expiração em Backups Físicos (D+60)\n- Backups diários possuem retenção máxima de 30 dias (FIFO)\n- Imagens antigas de backup são destruídas e sobrescritas\n- Expurgo total e irreversível de qualquer mídia"]

    Cancel --> Fase1
    Fase1 --> Fase2
    Fase2 --> Fase3
```

1. **Fase 1 — Carência e Exportação de Dados (D+0 a D+30 — implementado em `app/api/billing.py`):**
   - Ao cancelar a assinatura pelo portal (ou via webhook de cancelamento do Asaas), a renovação recorrente é encerrada e o acesso permanece ativo até o fim do ciclo vigente.
   - Durante o período de carência, o advogado titular pode exportar os históricos cadastrados de seus clientes em formato aberto (CSV).

2. **Fase 2 — Expurgo no Banco de Dados Operacional (D+30 — procedimento operacional previsto):**
   - Decorrido o prazo regulamentar de carência, o procedimento de encerramento de conta executa:
     ```sql
     DROP SCHEMA IF EXISTS "tenant_<advogado_id_hex>" CASCADE;
     DELETE FROM public.advogados WHERE id = '<advogado_id>';
     ```
   - O schema isolado do inquilino e todas as tabelas e dados de clientes são fisicamente destruídos da base de produção.

3. **Fase 3 — Expiração nos Backups e Destruição Definitiva (D+60):**
   - Os backups automatizados do banco de dados (WAL archiving e snapshots lógicos) operam com **política de retenção máxima de 30 dias com rotação FIFO** (*First In, First Out*).
   - Todos os arquivos de backup são cifrados com AES-256 e protegidos por chave assimétrica.
   - Decorridos 30 dias da execução do `DROP SCHEMA` na base ativa, o último snapshot contendo os dados daquele tenant atinge seu prazo de validade e é sobrescrito e destruído, garantindo que em no máximo **60 dias a contar do cancelamento**, nenhum vestígio do tenant persista em qualquer ambiente ou mídia da infraestrutura.
