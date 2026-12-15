# Changelog

## [0.12.3](https://github.com/thalesgmartins/parse-app/compare/v0.12.2...v0.12.3) (2026-12-15)


### Documentation

* limpar duplicatas da E4, resolver conflitos no README, adiciona… ([a7cb159](https://github.com/thalesgmartins/parse-app/commit/a7cb15977e72ddf19cb5cce837ca5c44f0ecaffc))
* limpar duplicatas da E4, resolver conflitos no README, adicionar slides e resultados reais do k6 ([ee09cc7](https://github.com/thalesgmartins/parse-app/commit/ee09cc7b12f617fb09618b097f53848e8a613186))

## [0.12.2](https://github.com/thalesgmartins/parse-app/compare/v0.12.1...v0.12.2) (2026-12-11)


### Bug Fixes

* adiciona imagens no empacotamento da package ([ba5e704](https://github.com/thalesgmartins/parse-app/commit/ba5e7047050a6c8aec82c25378402f622c3073fe))
* adiciona imagens no empacotamento da package ([ca04dd4](https://github.com/thalesgmartins/parse-app/commit/ca04dd43ba2197d95bea9c056ef0a6fdc3044f7f))

## [0.12.1](https://github.com/thalesgmartins/parse-app/compare/v0.12.0...v0.12.1) (2026-11-04)


### Documentation

* atualizar README com novas funcionalidades e arquitetura da v0.12.0 ([cf7fece](https://github.com/thalesgmartins/parse-app/commit/cf7fecedc21ac3bc13b406611e2fbf6f09ced24d))
* atualizar README com novas funcionalidades e arquitetura da v0.12.0 ([40f3390](https://github.com/thalesgmartins/parse-app/commit/40f339090e2baeece9a1b0c10a9b291a4f2067ef))

## [0.12.0](https://github.com/thalesgmartins/parse-app/compare/v0.11.0...v0.12.0) (2026-11-03)


### Features

* **billing:** adicionar cancelamento self-service com preservacao do ciclo vigente ([fbbd350](https://github.com/thalesgmartins/parse-app/commit/fbbd350e18ada5d02c563b6c863fb65609d5d973))
* **scripts:** adicionar script para conceder plano cortesia ([14e79c6](https://github.com/thalesgmartins/parse-app/commit/14e79c6561fc17057a1ed536ed733874c4c72699))
* **ui:** implementar responsividade mobile completa em todas as telas ([18fd415](https://github.com/thalesgmartins/parse-app/commit/18fd4150347d596121e21a8f77877aca5c65b936))


### Bug Fixes

* **billing,ui:** seguranca financeira no asaas, cortesia e responsividade mobile ([0c73550](https://github.com/thalesgmartins/parse-app/commit/0c73550f177e5755e3e3fe1213b6385170c23e04))
* **billing:** protecao financeira contra cobranca duplicada e expiracao de ciclo ([6095279](https://github.com/thalesgmartins/parse-app/commit/6095279a38547f37f8369ea40baaf62b7ab64283))
* **ui:** corrigir posicionamento e abertura/fechamento da sidebar mobile com regras css explicitas e cache-busting ([4c22a94](https://github.com/thalesgmartins/parse-app/commit/4c22a941a7807fc056b823e7c69cac98c7182bd7))

## [0.11.0](https://github.com/thalesgmartins/parse-app/compare/v0.10.0...v0.11.0) (2026-11-02)


### Features

* **billing,auth:** simplificar modal de planos, evitar duplicacao no Asaas e priorizar login Google ([78a2c6c](https://github.com/thalesgmartins/parse-app/commit/78a2c6cafd0db798ed25a5a2391f4e2c435f1aff))


### Bug Fixes

* **billing:** corrigir cache de CSS do modal de planos e CPF/CNPJ no Asaas ([232bf6f](https://github.com/thalesgmartins/parse-app/commit/232bf6f038f557f6f04eaaf1fcadb0f0f004183c))

## [0.10.0](https://github.com/thalesgmartins/parse-app/compare/v0.9.0...v0.10.0) (2026-11-02)


### Features

* **auth:** implementar login Google OAuth 2.0 e provisionamento automatico de tenant ([9ccd3bb](https://github.com/thalesgmartins/parse-app/commit/9ccd3bb2cae04468193358b7dfa4fbf3eecec089))
* **billing:** adicionar 3 tiers de planos, quotas atomicas, fail-fast CNIS e integracao Asaas ([f89046a](https://github.com/thalesgmartins/parse-app/commit/f89046a53ae1034ce6b2f22a4d76ebfc8db7e013))
* **database:** implementar isolamento multi-tenant por schema e modelos de assinatura ([a959cb3](https://github.com/thalesgmartins/parse-app/commit/a959cb3ecb26593f6f933528ced9a05237b2c697))
* **ui:** migrar icones para Material Design Icons e adicionar modal de planos ([6bb64bf](https://github.com/thalesgmartins/parse-app/commit/6bb64bfdc1f1e4e81ebe8057a1049ca605b93e25))


### Bug Fixes

* **tenancy:** preservar search_path entre transacoes no processamento em lote ([95d215c](https://github.com/thalesgmartins/parse-app/commit/95d215c4f11faff4cc0417c550e235ddf1344e9e))

## [0.9.0](https://github.com/thalesgmartins/parse-app/compare/v0.8.0...v0.9.0) (2026-11-01)


### Features

* **ui:** reestruturacao completa do frontend em modo escuro ([#27](https://github.com/thalesgmartins/parse-app/issues/27)) ([b0d9a72](https://github.com/thalesgmartins/parse-app/commit/b0d9a72de511d39bfd0be6707f8e405feea5d764))

## [0.8.0](https://github.com/thalesgmartins/parse-app/compare/v0.7.0...v0.8.0) (2026-10-09)


### Features

* **docker:** persistir volume de uploads temporarios entre reinicios ([795406a](https://github.com/thalesgmartins/parse-app/commit/795406abe3379e4ba63b7aa7f73c02e52ae6bd86))
* **security:** implementar rate limiting com slowapi, suporte a cloudflare e limite de upload ([545981a](https://github.com/thalesgmartins/parse-app/commit/545981af5c29f3bc870296511a54d9dd72431ece))
* **web:** adicionar redirecionamento da rota raiz para dashboard ou login ([54a0132](https://github.com/thalesgmartins/parse-app/commit/54a01324cbbc49d4d6e0b030281786ac69f7c140))

## [0.7.0](https://github.com/thalesgmartins/parse-app/compare/v0.6.0...v0.7.0) (2026-10-09)


### Features

* **database:** adicionar constraint de unicidade e migracao para competencias ([5ea72e1](https://github.com/thalesgmartins/parse-app/commit/5ea72e1540f860e6092799a046f7ad0fa18bdbbe))
* **parser:** extrair nome e cpf do segurado a partir do cabecalho cnis ([97224ae](https://github.com/thalesgmartins/parse-app/commit/97224ae5e7322a1ba9d5b5750440814b2164b081))
* **parser:** identificacao automatica de clientes e consolidacao de competencias ([1344a99](https://github.com/thalesgmartins/parse-app/commit/1344a998e1b4f26b00ce9c2ced1d341f30e59390))
* **repository:** resolucao automatica de clientes e upsert de competencias ([545b2a8](https://github.com/thalesgmartins/parse-app/commit/545b2a85b9e5969a787c7db39e6b53cb76a3a50d))
* **web:** exibir e exportar historico consolidado do segurado ([5e9b6d8](https://github.com/thalesgmartins/parse-app/commit/5e9b6d8aa409fbd6b9123be63769ae3a0658c7e2))
* **worker:** identificar segurado automaticamente no processamento de jobs ([832c67e](https://github.com/thalesgmartins/parse-app/commit/832c67e120e30530fea7021fe8ae390979c06cc4))

## [0.6.0](https://github.com/thalesgmartins/parse-app/compare/v0.5.1...v0.6.0) (2026-10-09)


### Features

* **export:** adiciona exportacao csv, copia de dados e historico de extracoes ([8a5ac14](https://github.com/thalesgmartins/parse-app/commit/8a5ac14a9107fe5dbef60f3c74d15e9599039d86))
* **export:** adiciona exportacao csv, copia de dados e historico de extracoes ([1be4e29](https://github.com/thalesgmartins/parse-app/commit/1be4e29199af324de5881c81b40f75b62a09007d))


### Bug Fixes

* **parser:** correcao na extracao de competencias em multiplas colunas no cnis ([71dae70](https://github.com/thalesgmartins/parse-app/commit/71dae704eea7f38c2995315f5e1aabd80f02f475))
* **parser:** corrige extracao de competencias em multiplas colunas no cnis ([fc552cc](https://github.com/thalesgmartins/parse-app/commit/fc552ccc864b741813b43ed971a7208c53f3206f))
* **parser:** ordena competencias em ordem cronologica ascendente no banco e na web ([803b938](https://github.com/thalesgmartins/parse-app/commit/803b93873c3ff6b34885ec58447436eedbfa4a4f))
* **parser:** ordena competencias em ordem cronologica ascendente no banco e na web ([8a880b6](https://github.com/thalesgmartins/parse-app/commit/8a880b61757f826d845bde5e586b406a7b8c4d63))

## [0.5.1](https://github.com/thalesgmartins/parse-app/compare/v0.5.0...v0.5.1) (2026-10-08)


### Documentation

* **arch:** adiciona modelo C4, ADRs e mapeamento de conformidade LGPD ([c737a3b](https://github.com/thalesgmartins/parse-app/commit/c737a3b0af46223c46690940b0dcfabbd9b02d92))
* atualiza README principal com arquitetura, setup e logica de extracao do cnis ([5d95723](https://github.com/thalesgmartins/parse-app/commit/5d9572390c0e08c51a75e07b21e1f8d2f5739ed5))
* documentacao completa do projeto, modelo C4, ADRs e conformidade LGPD ([5005f49](https://github.com/thalesgmartins/parse-app/commit/5005f49f201f37fb23114b9415995f3174aaf7fc))

## [0.5.0](https://github.com/thalesgmartins/parse-app/compare/v0.4.0...v0.5.0) (2026-10-08)


### Features

* **api:** implement async cnis pdf processing with htmx polling ([393d422](https://github.com/thalesgmartins/parse-app/commit/393d4222527288310d1cdbd2ef5cd36990ece82a))
* **async-queue:** processamento assincrono de extratos com fila nativa postgresql e volume efemero ([33ea44e](https://github.com/thalesgmartins/parse-app/commit/33ea44e35a00377dc3ecc528f787b553c240acdc))
* **db:** add JobExtracao model and alembic migration for async queue ([e437d21](https://github.com/thalesgmartins/parse-app/commit/e437d217d93ac3779aa88ddd4aa5d306d9d11fab))
* **queue:** implement postgres skip locked job repository and worker ([720ecec](https://github.com/thalesgmartins/parse-app/commit/720ecec9534c7f12a0a70ebdc95043cafcc94d6d))

## [0.4.0](https://github.com/thalesgmartins/parse-app/compare/v0.3.0...v0.4.0) (2026-10-08)


### Features

* **branding:** adiciona paleta oficial do parseapp, logos vazadas e favicon ([bec215b](https://github.com/thalesgmartins/parse-app/commit/bec215b41c94e2c681e2536f354bc79370d4187b))
* **database:** adiciona contagem de extratos auditados por advogado ([87f5522](https://github.com/thalesgmartins/parse-app/commit/87f55221506dd2d61ae10f2bfb81beacde47979a))
* **ui:** redesenha login em split-card e adiciona dropzone no dashboard ([f155239](https://github.com/thalesgmartins/parse-app/commit/f15523957ddc6ef8414c3d25fd1f6bef99b778b1))


### Bug Fixes

* **auth:** redireciona erros de login no navegador para exibicao visual ([c2e445e](https://github.com/thalesgmartins/parse-app/commit/c2e445e7c9370f50c339450d72dfab8d8acc74c9))

## [0.3.0](https://github.com/thalesgmartins/parse-app/compare/v0.2.0...v0.3.0) (2026-10-07)


### Features

* **ui:** adiciona logout, indicador de loading htmx e tratamento de erros visuais ([8c34054](https://github.com/thalesgmartins/parse-app/commit/8c34054d7832049556941916daca484b29b88f6d))
* **web:** adiciona suporte e arquivos estaticos locais para tailwind e htmx ([274124b](https://github.com/thalesgmartins/parse-app/commit/274124b5cc56c65cac262b043e151749d653e8f8))

## [0.2.0](https://github.com/thalesgmartins/parse-app/compare/v0.1.2...v0.2.0) (2026-10-07)


### Features

* **auth:** implementa autenticacao nativa com bcrypt e jwt em cookie httponly ([e50026c](https://github.com/thalesgmartins/parse-app/commit/e50026c3f276784d7617833a8c740c31ba9e1e15))
* **database:** adiciona execucao automatica de migracoes do alembic no lifespan ([09fc4d2](https://github.com/thalesgmartins/parse-app/commit/09fc4d2dc839fce5b51764c36a0a240f0cfac30f))
* **database:** cria modelos relacionais sqlalchemy 2.0 e migracao inicial do alembic ([bc49964](https://github.com/thalesgmartins/parse-app/commit/bc49964a40420fdd30696e69d478cfb01f1f0fc8))
* **infra:** adiciona configuracao do postgres no docker-compose e dependencias ([4c7dea5](https://github.com/thalesgmartins/parse-app/commit/4c7dea5db51ba19eaf41dbce1440d8bd9ab82371))


### Bug Fixes

* **deps:** adiciona httpx2 nas dependencias de dev para execucao do TestClient ([93874e8](https://github.com/thalesgmartins/parse-app/commit/93874e8117913794b09167ab44dd6156ffb27a81))
* **lint:** define alembic como third-party e organiza imports ([7b36a12](https://github.com/thalesgmartins/parse-app/commit/7b36a1258b8130ec84d6eb93a674ffe0dcb5fafd))
* **test:** ignora migracoes do alembic durante execucao do pytest ([9f6948e](https://github.com/thalesgmartins/parse-app/commit/9f6948ec6c6368c852847a615db7362c155d4f51))

## [0.1.2](https://github.com/thalesgmartins/parse-app/compare/v0.1.1...v0.1.2) (2026-10-06)


### Bug Fixes

* **docker:** corrige caminho do codigo fonte e adiciona dockerignore ([79c38a1](https://github.com/thalesgmartins/parse-app/commit/79c38a189959405829e4c16e12feefebcb167922))

## [0.1.1](https://github.com/thalesgmartins/parse-app/compare/v0.1.0...v0.1.1) (2026-10-06)


### Bug Fixes

* melhoria na configuração de logs e removida pasta com logs em arquivo ([748c63b](https://github.com/thalesgmartins/parse-app/commit/748c63b678d2679d0ece58c8f29fe45f26840020))

## 0.1.0 (2026-10-06)


### Bug Fixes

* adequações as exigencias do ruff ([46ca208](https://github.com/thalesgmartins/parse-app/commit/46ca2089bdd2c695a30246ae19e6bd6c07b72651))
