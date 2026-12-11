# Visão do Produto — ParseApp

## 1. O Problema

Escritórios de advocacia especializados em Direito Previdenciário enfrentam um gargalo operacional crítico na fase pré-processual: a análise do **Extrato Previdenciário (CNIS - Cadastro Nacional de Informações Sociais)** emitido pelo portal Meu INSS / Gov.br.

### Dores do Cenário Atual:
- **Digitação Manual Extensa:** Um extrato CNIS típico contém entre 15 e 80 páginas, totalizando de 120 a mais de 450 competências salariais mensais distribuídas em múltiplos vínculos empregatícios desde 1982. A transcrição manual para planilhas ou sistemas de cálculo consome entre 40 minutos e 2 horas por cliente.
- **Risco de Erro Material:** A digitação de centenas de remunerações nominais está sujeita a erros humanos que distorcem o cálculo da Renda Mensal Inicial (RMI), comprometendo o valor da causa e a segurança jurídica de ações judiciais e requerimentos administrativos perante o INSS.
- **Custos Operacionais Elevados:** Escritórios de médio e grande porte necessitam de equipes dedicadas exclusivamente à triagem e digitação de documentos, encarecendo o custo de aquisição e atendimento por cliente atendido.
- **Complexidade de Indicadores do INSS:** O CNIS possui dezenas de siglas e indicadores (ex.: `IREC-INDPEND`, `PEXT`, `PREC-MENOR-MIN`, `IEAN`) e registros de benefícios por incapacidade temporária (auxílio-doença) que demandam validação analítica rápida para viabilizar teses como a Revisão da Vida Toda ou Concessão de Aposentadoria Especial.

---

## 2. A Solução: ParseApp

O **ParseApp** é uma plataforma SaaS B2B *multi-tenant* focada na ingestão, validação *fail-fast*, extração inteligente e estruturação automatizada de extratos CNIS em formato PDF.

### Proposta de Valor:
- **Extração em Segundos:** Redução do tempo de extração de horas para menos de 5 segundos por extrato via processamento assíncrono em segundo plano.
- **100% de Precisão dos Dados:** Extração direta da camada vetorial/textual do PDF governamental com integridade garantida de competências e remunerações.
- **Exportação Multi-Formato:** Geração imediata de planilhas estruturadas (CSV, XLSX) formatadas para importação direta em softwares de cálculos judiciais (ex.: Previdenciarista, CJ - Cálculo Jurídico, Tramitação Inteligente).
- **Isolamento e Segurança Multi-Tenant:** Arquitetura *schema-per-tenant* no PostgreSQL, garantindo que nenhum escritório acerte ou visualize dados de segurados de terceiros.

---

## 3. Modelo de Negócio e Clientes Fictícios

O modelo de monetização é **B2B SaaS por Assinatura Recorrente Mensal com Franquia de Extrações**:

| Plano / Tier | Preço Mensal | Franquia Mensal | Perfil de Escritório Atendido |
| :--- | :---: | :---: | :--- |
| **Degustação Inicial (`trial`)** | Gratuito | 3 extratos | Advogado avaliando a acurácia da ferramenta |
| **Advogado Autônomo (`autonomo`)** | R$ 49,90 / mês | 30 extratos | Advogado individual (demanda de ~1 novo caso/dia útil) |
| **Pequeno Escritório (`pequeno_escritorio`)** | R$ 129,90 / mês | 150 extratos | Sociedade de advogados com fluxo diário de planejamento e concessão |
| **Grande Escritório (`grande_escritorio`)** | R$ 299,90 / mês | 600 extratos | Bancas previdenciárias e processamento em lote |

### Clientes Fictícios (Casos de Estudo do Domínio):

1. **Escritório Silva & Associados Previdência**
   - **Perfil:** Sociedade com 3 advogados associados e 2 estagiários em Belo Horizonte/MG.
   - **Demanda:** Processa cerca de 90 novos extratos CNIS por mês.
   - **Plano Contratado:** *Pequeno Escritório* (`pequeno_escritorio` — R$ 129,90/mês).
   - **Objetivo:** Eliminar o tempo de digitação dos estagiários, liberando-os para atendimento e peças processuais.

2. **Dra. Mariana Vasconcelos Advocacia Individual**
   - **Perfil:** Advogada autônoma em Curitiba/PR especializada em concessão e planejamento de aposentadorias.
   - **Demanda:** Atende de 15 a 25 clientes por mês.
   - **Plano Contratado:** *Advogado Autônomo* (`autonomo` — R$ 49,90/mês).
   - **Objetivo:** Rapidez na reunião inicial com o cliente, gerando o relatório estruturado enquanto o cliente ainda está no escritório.

---

## 4. Personas de Tenant

### Persona 1: Dra. Mariana (Advogada Autônoma - Tenant Individual)
- **Papel:** Advogada titular e única operadora de sua conta.
- **Necessidades:**
  - Interface simples e imediata ("arrastar o PDF e baixar o CSV").
  - Previsibilidade de custos (não quer pagar por ferramentas complexas com custos em dólar).
  - Segurança jurídica de que dados de seus clientes não vazem para a concorrência.
- **Jornada no ParseApp:**
  1. Realiza login via Google OAuth 2.0 ou credenciais de e-mail.
  2. Arrasta o CNIS em PDF (o sistema identifica nome e CPF do segurado direto do cabeçalho).
  3. Acompanha a barra de progresso em tempo real (polling HTMX sem recarregar tela).
  4. Visualiza a tabela e gráficos na tela e faz o download em `.csv` para importar em seu sistema de cálculo.

### Persona 2: Dr. Roberto Silva (Sócio Administrador - Tenant Pequeno Escritório)
- **Papel:** Sócio gestor do escritório Silva & Associados.
- **Necessidades:**
  - Gerenciamento de cotas de uso do escritório.
  - Auditoria completa das extrações realizadas (quem processou qual extrato e quando).
  - Estabilidade operacional e processamento sem filas longas mesmo em dias de mutirão de atendimento.
- **Jornada no ParseApp:**
  1. Acompanha o consumo da cota mensal no painel do Dashboard (`32/150 extratos consumidos`).
  2. Gerencia pagamentos e faturas através da integração com o Gateway Asaas.
  3. Consulta histórico de auditoria e downloads passados organizados por cliente.
