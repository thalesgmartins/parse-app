# ADR 005: Ambiente de Execução Multi-Serviços (Docker Compose vs Kubernetes/Kind vs Provedor Gerenciado)

## Status
Aprovado e Implementado

## Data
2026-10-18 (Implementação da Etapa 2)

## Contexto
O requisito 2.2 da Etapa 2 exige a operação de **2 ou mais serviços ativos e interconectados** no ambiente de execução do SaaS, sem obrigatoriedade de contratação de contas pagas de nuvem.

A equipe precisava decidir sobre a estratégia de orquestração e ambiente de execução para sustentar a entrega técnica, considerando três caminhos viáveis:
1. **Cluster Kubernetes Local (Kind / K3s):** Provisionamento de nós locais com manifestos YAML (Deployments, Services, Ingress, PersistentVolumeClaims).
2. **Provedores Gerenciados Gratuitos (Vercel / Supabase / Render / Neon):** Deploy da aplicação em plataforma serverless conectada a banco de dados PostgreSQL remoto.
3. **Orquestração Multi-Contêiner com Docker Compose:** Execução local de múltiplos serviços de infraestrutura e aplicação com redes isoladas e volumes nomeados compartilhados.

---

## Comparativo das Alternativas

| Critério de Decisão | Opção 1: Kubernetes Local (Kind) | Opção 2: Provedor Gerenciado Gratuito (Supabase / Render) | Opção 3: Docker Compose Multi-Serviços (Adotada) |
| :--- | :--- | :--- | :--- |
| **Consumo de Recursos de Máquina** | Alto (> 2.5 GB RAM para rodar o control plane do Kind + kubelet) | Zero na máquina local (executa em nuvem) | **Baixo / Otimizado** (< 400 MB de RAM no total) |
| **Confiabilidade da Defesa Técnica ao Vivo** | Média (risco de lentidão ou conflitos de porta em máquinas de apresentação) | Baixa (dependência crítica de conexão de internet durante a banca; limites de hibernação / cold start) | **Máxima (100% determinístico e offline-capable)** |
| **Complexidade Operacional da Equipe** | Alta (dezenas de manifests YAML, gerenciamento de ingress e DNS local) | Baixa (deploy via git push), mas com restrições de extensões de banco | **Ideal (um único comando `docker compose up -d`)** |
| **Custo Financeiro** | Zero | Zero (tier gratuito sujeito a expiração) | **Zero permanente** |

---

## Decisão

Adotamos a **Opção 3: Orquestração Multi-Serviços via Docker Compose**, estruturada em **2 serviços principais em rede dedicada** com possibilidade de segregação adicional:

1. **Serviço 1 (`parse-app`):**
   - Aplicação web e gateway HTTP FastAPI rodando sob Python 3.12 e servidor ASGI Uvicorn.
   - Responsável pelo front-end reativo (Jinja2 + HTMX), rotas REST, autenticação JWT, integração com o gateway Asaas e despache de workers.

2. **Serviço 2 (`postgres`):**
   - Banco de dados relacional PostgreSQL 16 (imagem oficial Alpine enxuta).
   - Sustenta o isolamento por schema dos inquilinos (`tenant_<uuid>`), a fila transacional concorrente via `SKIP LOCKED` e as políticas de auditoria.

3. **Interconexão e Isolamento de Rede:**
   - Os serviços comunicam-se através de uma rede bridge interna gerenciada pelo Compose (`parse-net`).
   - A saúde da conexão é fiscalizada via `healthcheck` (`pg_isready`), impedindo que a aplicação inicie antes da disponibilidade completa do banco de dados (`condition: service_healthy`).
   - O volume `parse_uploads` conecta os processos para troca de arquivos efêmeros sem expor o disco local.

*(Nota de Compatibilidade: A arquitetura e o `Dockerfile` gerado são 100% compatíveis para deploy direto no Supabase/Neon + Render/Fly.io caso a produção em nuvem seja ativada).*

---

## Consequências

### Positivas
- **Defesa Técnica Blindada:** A apresentação e demonstração ao vivo da Etapa 2 funcionam com garantia absoluta de 0 falhas decorrentes de instabilidades de rede Wi-Fi na sala de aula.
- **Reproducibilidade em 1 Passo:** Qualquer avaliador ou colega pode clonar o repositório e executar a stack completa com apenas:
  ```bash
  docker compose up -d
  ```
- **Fidelidade ao Ambiente de Produção:** Utilização do PostgreSQL 16 idêntico ao ambiente corporativo em nuvem, com total suporte a schemas isolados e operadores transacionais.

### Negativas / Riscos Mitigados
- **Escalabilidade Horizontal de Nós:** Docker Compose roda em um único nó de computação (single-host).
  - *Mitigação:* Plenamente aderente e suficiente para os requisitos da Etapa 2. Caso a demanda evolua para múltiplos nós, os contêineres e configurações de ambiente (`.env`) migram para manifestos Kubernetes ou Docker Swarm sem necessidade de refatoração do código-fonte.
