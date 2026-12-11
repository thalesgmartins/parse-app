# ADR 003: Armazenamento Efêmero em Volume Compartilhado e Minimização de Dados

## Status
Aprovado e Implementado

## Data
2026-10-06 (Proposta Inicial) | 2026-10-20 (Revisão para Etapa 2 - Esclarecimento de Armazenamento e Tolerância a Falhas)

## Contexto
O extrato CNIS contém dados pessoais e financeiros de alto impacto (CPF, NIT, remunerações nominais e registros de auxílio por incapacidade/saúde). 

Na proposta inicial do Checkpoint 1, cogitou-se manter os arquivos PDF "em memória RAM". No entanto, na análise técnica da implementação, identificou-se que reter dezenas de arquivos binários de 5 a 20 MB diretamente na memória RAM dos contêineres Uvicorn traria graves riscos:
1. **Risco de OOM (Out Of Memory Crash):** 30 uploads simultâneos poderiam consumir gigabytes de memória RAM, derrubando o processo web.
2. **Impossibilidade de Desacoplamento de Workers:** Um worker de extração rodando em processo ou contêiner separado não teria acesso à memória do processo web.
3. **Perda Irreversível em Quedas:** Se o processo reiniciasse, todos os arquivos em memória RAM desapareceriam instantaneamente.

Por outro lado, armazenar cópias permanentes dos PDFs em buckets de nuvem (Amazon S3 / Google Cloud Storage) criaria um passivo jurídico perpétuo sob a LGPD e custos desnecessários de armazenamento.

## Decisão

Adotamos a política de **Armazenamento Efêmero em Volume Compartilhado com Streaming**:

1. **Gravação por Streaming em Volume Temporário (Sem Carga em RAM):**
   Durante o upload (`POST /cnis/extrair-html`), a API lê o fluxo de bytes via streaming e grava diretamente em disco em blocos através de `shutil.copyfileobj`:
   - Caminho: `/tmp/uploads/parseapp/{job_id}.pdf`
   - O arquivo **NUNCA** é alocado inteiramente na memória RAM do contêiner.

2. **Montagem em Volume Docker Compartilhado (`parse_uploads`):**
   O diretório `/tmp/uploads/parseapp` é montado a partir de um volume Docker nomeado compartilhado (`parse_uploads:/tmp/uploads/parseapp`).
   - Isso permite que o contêiner web e eventuais contêineres de workers assíncronos acessem o mesmo sistema de arquivos físico.
   - Em caso de reinício abrupto do contêiner (`docker restart parse-app`), o sistema de arquivos efêmero **não é destruído**. Os 30 arquivos físicos continuam preservados no volume aguardando o processamento da fila recuperada pelo `lifespan`.

3. **Expurgo Físico Determinístico no Bloco `finally:`:**
   Assim que o motor conclui a extração dos dados tabulares (ou em caso de falha de validação ou exceção inesperada), a exclusão física do arquivo é compulsoriamente executada:
   ```python
   finally:
       if caminho_arquivo and os.path.exists(caminho_arquivo):
           try:
               os.unlink(caminho_arquivo)
           except OSError as exc:
               _LOGGER.warning("Falha ao remover arquivo temporário: %s", exc)
   ```
   Dessa forma, o ciclo de vida do arquivo binário limita-se estritamente ao tempo em que o job permanece na fila e em processamento (habitualmente menos de 5 segundos).

---

## Consequências

### Positivas
- **Conformidade Estrita com o Artigo 11 da LGPD:** Cumprimento rigoroso do princípio da minimização. O documento bruto deixa de existir assim que as tabelas são povoadas.
- **Pegada de Memória Previsível:** O consumo de RAM da API é plano e imune ao tamanho dos PDFs submetidos.
- **Resiliência a Reinícios:** Os arquivos pendentes na fila sobrevivem a reinícios do contêiner graças ao volume compartilhado persistente.
- **Zero Custo com Buckets de Nuvem:** Não há despesas com S3, egress de rede ou ciclo de vida de objetos em nuvem.

### Negativas / Riscos Mitigados
- **Impossibilidade de Reanálise Retroativa:** Se o parser for atualizado com novas regras de negócio, os PDFs antigos já foram destruídos e não podem ser reprocessados sem novo upload pelo usuário.
  - *Mitigação aceita:* No domínio jurídico previdenciário, extratos CNIS sofrem constantes atualizações pelo próprio INSS. Em qualquer nova petição ou cálculo judicial, o advogado obrigatoriamente solicita a emissão de um extrato recente do portal Meu INSS.
