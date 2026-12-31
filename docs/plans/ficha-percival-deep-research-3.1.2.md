# Ficha de origem — Deep Research 3.1.2

Revisão: 2026-12-30. Imagem pública para `linux/amd64`, com o perfil direto
homologado sobre o mesmo digest publicado. A prova pelo gestor e a promoção
na loja têm aceite próprio.

| Campo | Valor |
| --- | --- |
| ID / nome MCP | `pblabs.percival-deep-research` / `io.github.p-bean-labs/percival-deep-research` |
| Publicador / licença | Positronic Bean Labs / MIT |
| Origem | [p-bean-labs/percival-deep-research](https://github.com/p-bean-labs/percival-deep-research), SHA `b56612170b22d4d41168bb3304be1436685cd49f`, tag Git `v3.1.2`, versão `3.1.2` |
| CI / release | [CI de main 52820415876](https://github.com/p-bean-labs/percival-deep-research/actions/runs/52820415876) (SHA `e7cd6f8f`, anterior à correção) / [release 52854204811](https://github.com/p-bean-labs/percival-deep-research/actions/runs/52854204811), com `qualify / test`, `qualify / Docker`, `publish / Gate and publish the candidate` e `publish / Anonymous pull by digest and smoke` em `success` |
| Aquisição | `docker.io/pbeanlabs/percival-deep-research:3.1.2@sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd` |
| Referência para o índice | `docker.io/pbeanlabs/percival-deep-research@sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd` |
| Repositório / tag OCI | `docker.io/pbeanlabs/percival-deep-research` / `3.1.2` |
| Digest do registry | `sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd` |
| Manifesto da plataforma `linux/amd64` | `sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd` (manifesto v2 único, sem índice de plataforma) |
| Digest da configuração / image ID na CI | `sha256:5c00aa78c75c1341b0446f33254f7689db2315a0f98224e84030e14d308f5607` |
| Image ID inspecionado no Engine 29.10.1 | `sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd` — neste armazenamento o Engine representa o ID como o digest do manifesto; é o mesmo valor do digest do registry e não substitui o digest da configuração |
| Plataforma | `linux/amd64`, usuário `percival` (UID 1000), entrypoint `percival-deep-research`, `WORKDIR /app` |
| Atestação | Proveniência SLSA v1 na API de atestações do GitHub, sujeito `docker.io/pbeanlabs/percival-deep-research@sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd`, workflow `.github/workflows/release.yml` em `refs/tags/v3.1.2`, dependência resolvida `b56612170b22d4d41168bb3304be1436685cd49f` |
| Retorno | Primeira release oficial publicada neste repositório do Docker Hub; não existe digest anterior homologado. A tag Git `v3.1.1` permanece em `e7cd6f8f58814f5c269223f6d766e82614a38848` sem imagem correspondente: o run [52849898736](https://github.com/p-bean-labs/percival-deep-research/actions/runs/52849898736) falhou no scan de segredos da imagem antes do push. Reversão do bundle pertence ao Plano 19. |

Identidades distintas, para não confundi-las: a identidade de distribuição é
`pblabs.percival-deep-research` com o nome MCP
`io.github.p-bean-labs/percival-deep-research`; o label OCI
`io.modelcontextprotocol.server.name` é `percival-deep-research`; e o nome
anunciado pelo FastMCP no transporte, `percival_deep_research`, é o nome do
servidor na sessão MCP, não a identidade do app. O gestor deve preservar o
nome MCP externo ao associar o ID interno.

## Perfil direto homologado

Executar a receita da
[etapa 1](2026-12-28-distribuicao-docker-hub-e-catalogo.md#etapa-1--perfil-de-execução-e-evidência-local)
com a referência de aquisição acima. O processo usa stdio, stdin aberto, sem
TTY, stdout reservado a JSON-RPC e diagnóstico em stderr; um único init
fornecido pelo runtime, porque a imagem não embute init. A imagem declara
`EXPOSE 8000`, mas o contêiner em execução não publica portas
(`PortBindings` vazio) e não tem healthcheck HTTP.

| Controle | Valor | Observação |
| --- | --- | --- |
| Usuário | `1000:1000` | UID/GID do usuário `percival` da imagem |
| Raiz | somente leitura | `ReadonlyRootfs=true` |
| Capabilities | `cap_drop=ALL` | nenhuma adicionada |
| Escalonamento | `no-new-privileges` | |
| Init | um, do runtime | `Init=true` |
| `/tmp` | tmpfs 64 MiB, `noexec,nosuid,nodev` | |
| Rede | bridge interna no ensaio | egress só para o endpoint de inferência, o recuperador e as páginas fonte |
| Limites observados | 2 GiB de memória, 256 processos | valores do ensaio, não exigência do produto |

Montar **um arquivo** regular, somente leitura, em
`/app/.secrets/inference_api_key`, legível por UID 1000, e passar
`INFERENCE_API_KEY_FILE=/app/.secrets/inference_api_key`. O perfil gerenciado
não monta `/app/logs` nem `/app/reports`: o ensaio direto não os precisou e o
servidor entrega logs em stderr e o relatório como texto. Não é preciso
mount de dados persistentes: sessões, contextos e cache ficam em memória do
processo e expiram.

Contrato anunciado pelo digest: **cinco ferramentas**
(`research_quick_search`, `research_deep`, `research_get_context`,
`research_get_sources`, `research_write_report`), **um recurso**
(`research://{topic}`, template) e **quatro prompts** (`research_query`,
`research_quick_brief`, `research_synthesis`, `research_health_diagnose`).
Conteúdo externo lido continua protegido: os getters e o recurso devolvem
`[SECURITY WARNING:...]`, e a busca rápida e o contexto embutido na pesquisa
trazem o mesmo envelope.

## Limites, orçamento e parada

No digest publicado, com teto de 2 GiB e 256 processos, sete chamadas
concorrentes (três pesquisas, dois relatórios e duas leituras de recurso em
cache) atingiram pico de **918,9 MiB** e **76 processos** em seis amostras.
A amostragem pode perder picos. O `docker stop -t 10` durante a segunda
carga concluiu em **0,272 s**, com saída 143 e sem OOM; isso é terminação por
SIGTERM, não prova de conclusão graciosa nem de hook de shutdown. O teto
padrão de 1024 MiB do broker fica acima deste pico e abaixo do pico de
1,150 GiB medido na etapa 1; a reconciliação de política do broker é do
Plano 18.

Orçamento do worker: **90 s** por worker de pesquisa e de relatório
(`PERCIVAL_RESEARCH_TIMEOUT_S`), com admissão em fila de até **30 s** e o
limitador compartilhado de **3 posições**
(`PERCIVAL_MAX_CONCURRENT_RESEARCH`). O relatório e a leitura de recurso em
cache miss iniciam workers fora desse limitador. O orçamento de referência
deixa 25 s dos 150 s do broker para criação do subprocesso, comunicação e
serialização; o wrapper de 180 s e a leitura HTTP de 190 s ficam acima. A
criação do subprocesso não tem prazo próprio, então essa margem é um
orçamento, não uma garantia de prazo fim a fim. A composição real é do
Plano 18.

Parada observada no digest publicado: **EOF** com saída 0; **SIGTERM** em
0,163 s, saída 143; **SIGINT** não encerrou o contêiner em 12,058 s
observados e o processo seguiu no ar. A parada deve ser ancorada em SIGTERM,
com escalonamento e prazo limitado; SIGINT não é sinal de parada.

## Lifecycle e falhas

No mesmo digest e perfil, o startup sem configuração é recusado com saída 1 e
mensagem sanitizada; a rejeição HTTP 401 do provedor é sanitizada; o timeout
de 12 s encerrou em 12,059 s com o worker coletado; o cancelamento MCP
coletou o worker; a falha de relatório preservou a sessão anterior e permitiu
um novo relatório; uma nova chamada iniciou trabalho depois das falhas. Com
concorrência 1, uma busca rápida esperou 30,012 s e recebeu ocupação
enquanto a pesquisa ainda corria com worker de 60 s; após cancelamento e
coleta, outra pesquisa completou. Nenhum valor de credencial ou corpo
sintético apareceu nos diagnósticos.

## Evidência

O job `publish` do run `52854204811` construiu, examinou e enviou a mesma
imagem, e passou os gates de vulnerabilidade HIGH/CRITICAL e de segredos
antes do push; a data do banco Trivy desse job ficou no artefato não
baixado. Como prova complementar, Trivy **0.76.1** escaneou o mesmo digest
com banco v2 atualizado em 2026-12-30 19:15:57 UTC e não achou HIGH/CRITICAL
nem segredo; é evidência própria, não o relatório do job. Um segundo scan
complementar, Trivy **0.77.0** com banco v2 de 2026-12-31 01:11:15 UTC,
rodou em 2026-12-31T02:32Z sobre o mesmo digest: 0 achados no gate
`[HIGH, CRITICAL]`, 0 em pacotes do OS, 0 segredos e 32 achados abaixo do
gate (7 MEDIUM, 25 LOW), todos já declarados no VEX, que foi reemitido como
versão 3 com este digest ligado. O relatório bruto está em
[`docs/security/2026-12-30-published-digest-trivy.json.gz`](../../docs/security/2026-12-30-published-digest-trivy.json.gz)
e o registro F3 do índice, em
[`security-scan-b5661217-a5bc2bcb.json`](../../../pblabs-mcp-index/servers/deep-research/security-scan-b5661217-a5bc2bcb.json),
fixa a disposição de vulnerabilidade para este digest.

Em 2026-12-30, uma fixture Docker-in-Docker descartável com Engine Linux
29.10.1 `linux/amd64`, armazenamento `overlay2` criado vazio e cliente Docker
sem credenciais adquiriu anonimamente `repo:tag@sha256:…`. O digest do
registry e do manifesto da plataforma é o registrado acima; o Engine
representou o ID como o mesmo digest de manifesto. O perfil direto passou
nesse Engine: identidade OCI, controles efetivos, `initialize`, cinco
ferramentas, quatro prompts, recurso, busca rápida, pesquisa, fontes,
contexto, relatório, conformidade stdio com UID 1000 e rede `none`, e as
provas de falha, timeout, cancelamento e sinais. A fixture foi removida ao
fim da prova.

Os registros sanitizados, com hashes, estão em
[evidências 3.1.2](evidencias/percival-deep-research-3.1.2/). Os artefatos
do run não foram baixados — a API exige autenticação e os logs exigem
administrador — e a lacuna está registrada em
[artefatos indisponíveis](evidencias/percival-deep-research-3.1.2/artefatos-indisponiveis.md).

## O que esta ficha não comprova

A verificação pelo gestor, o lifecycle gerenciado, o broker, a instalação
pelo Plano 19 e a promoção na loja pertencem a outros ciclos. O draft do
índice foi reconciliado com esta ficha em 2026-12-30 — ver o
[`pblabs.app.yaml`](../../../pblabs-mcp-index/servers/deep-research/pblabs.app.yaml),
o [`server.json`](../../../pblabs-mcp-index/servers/deep-research/server.json)
e a [ficha curta](../../../pblabs-mcp-index/servers/deep-research/README.md)
— sem promoção: o manifesto segue `manifest-approved`, fora do catálogo, e
as observações de lifecycle registradas são da prova direta, não do gestor.
A promoção na loja continua fora do escopo deste plano.
