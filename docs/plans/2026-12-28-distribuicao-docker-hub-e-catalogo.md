# Deep Research — Qualificar a imagem oficial e integrar ao Percival

**Data** 2026-12-28 · **Revisão** 2026-12-30 · **Estado** etapa 4 reconciliada · **Primeiro alvo** `linux/amd64`

A entrega de origem é uma imagem oficial no Docker Hub, homologada por
digest, com ficha e metadados candidatos para a fase 1 do Plano 18.
No fluxo a implementar, o gestor registra o app como **Aguardando
configuração** enquanto faltarem parâmetros obrigatórios e disponibiliza
as ferramentas após um teste de uso. O Plano 18 qualifica o runtime
gerenciado, o Plano 19 incorpora o pin ao bundle atestado do instalador
e o Plano 20 entrega a configuração
autenticada. A qualificação e a promoção na loja seguem os Planos 03 e 04
da IaC. Docker MCP Catalog, claim no MCP Registry oficial e `linux/arm64`
ficam para outro ciclo.

[Percival 18 — Runtime](../../../nanobot/docs/plans/18-2026-12-28-percival-runtime-mcps-incluidos.md) ·
[Percival 19 — Instalador](../../../nanobot/docs/plans/19-2026-12-28-percival-instalador-mcps-incluidos.md) ·
[Percival 20 — Configuração](../../../nanobot/docs/plans/20-2026-12-28-percival-skill-configuracao-mcps.md) ·
[Contrato dos apps MCP](../../../positronic-bean-IaC/docs/mcp-app-contract.md)

## Ponto de partida

No checkout `1f804e5`, o produto declara `3.0.1` e usa Python 3.12
na CI e na imagem. O Compose monta `/app/.env` somente leitura. A
configuração aceita chave literal com fallback para `OPENAI_API_KEY`.
O startup e o `/health` também admitem uma URL de inferência sem chave.
O índice tem um draft com `INFERENCE_API_KEY` e o bind obrigatório
`/app/reports`, ainda sem `server.json`. A CI tem conformance stdio,
smoke HTTP, build reproduzível, SBOM e triagem Trivy por ID contra o VEX
histórico. O remote local e o label OCI apontam para
`bill-kopp-ai-dev/percival-deep-research`. O `pyproject.toml` e o guia de
instalação contêm referências de origem ao monorepo.

O AgentMail publicou e homologou `0.5.1` pelo fluxo de GitHub Actions
por tag. Reusar o workflow de publicação validado nesse piloto e as
próprias verificações de produto do Deep Research.

[CI](../../.github/workflows/ci.yml) · [Perfil atual](../runtime-profile.md) ·
[Scan histórico](../security/2026-10-28-candidate-scan.md) ·
[Padrão AgentMail](../../../percival-agentmail-mcp/docs/plans/2026-12-28-distribuicao-docker-hub-e-catalogo.md#padrão-para-os-mcps-oficiais) ·
[Ficha AgentMail](../../../percival-agentmail-mcp/docs/plans/ficha-agentmail-0.5.1.md)

## Decisões de execução

- A origem canônica adotada é `p-bean-labs/percival-deep-research`.
- A primeira release oficial publicada é `3.1.2`. A etapa 1 exigiu
  alterações no código, e a tag `v3.1.1` foi enviada antes do scan de
  segredos da imagem reprovar o candidato. Essa ref Git permanece; a
  imagem correspondente não foi publicada. A versão seguinte excluiu o
  pacote que continha o achado. Verificar a disponibilidade das tags Git
  e OCI da versão aplicável antes de criá-las.
- Começar pela implementação e qualificação local. Push, publicação no
  Docker Hub e atualização do índice externo ficam para a etapa de
  publicação e dependem de autorização para essas ações externas.
- Bill autorizou o agente a preparar o repositório no Docker Hub quando
  pertinente, usando o acesso disponível na máquina. Verificar acesso,
  visibilidade e proteção de tags; a autorização de preparação não é
  publicação da imagem.
- Usar fixtures sintéticas na qualificação. Ensaio com provedor real e
  credenciais reais depende de solicitação específica de Bill.
- Manter o gate de publicação de zero HIGH/CRITICAL, inclusive achados
  sem correção. Se houver achados que não possam ser resolvidos,
  apresentar os resultados e alternativas a Bill antes de propor mudança
  no gate.

## Etapa 1 — Perfil de execução e evidência local

- [x] **Configuração.** Resolver `INFERENCE_API_KEY_FILE` na carga central.
  Depois do `load_dotenv(override=False)`, usar literal primário não
  vazio, arquivo e fallback legado, nessa ordem. Se o arquivo for a
  fonte selecionada, caminho vazio, arquivo ausente, ilegível ou conteúdo
  inválido devem produzir erro redigido antes de chamadas externas,
  inclusive quando houver endpoint ou fallback legado configurado.
  Preservar a configuração legada por URL sem chave quando nenhuma
  fonte de chave for fornecida. No perfil gerenciado, entregar a chave
  somente por `INFERENCE_API_KEY_FILE=/app/.secrets/inference_api_key`,
  com bind individual de arquivo regular, somente leitura e legível por
  UID 1000. Usar o mesmo resultado efetivo no startup, no `/health` e
  na ponte `llm_bridge.py` para o upstream. Hoje a ponte preserva um
  `OPENAI_API_KEY` já definido. Testar o caso de coexistência para que,
  quando o arquivo for a fonte selecionada, o valor legado não substitua
  a chave nas chamadas do upstream. Os workers herdam o ambiente e
  carregam a configuração no próprio processo. Provar pesquisa e
  relatório sem chaves literais auxiliares na receita, inclusive
  `OPENAI_API_KEY`. Fazer a fixture de inferência exigir o valor
  sintético do arquivo no cabeçalho de autorização. A fixture existente
  aceita qualquer cabeçalho, e o startup aceita apenas o endpoint.
  Manter valores fora de argv, diagnósticos e da configuração do gestor.
  Atualizar a documentação do perfil, da precedência e da configuração
  preservada do Positronic por `/app/.env`.
- [x] **Busca e rede.** Adotar `RETRIEVER=duckduckgo` inicialmente.
  O adaptador tenta DuckDuckGo e, em caso de falha ou resultado vazio,
  Yahoo, com 5 s de timeout de socket por tentativa. Exercitar seleção e
  fallback com doubles nos testes Python. No smoke Docker, usar SearX
  como buscador sintético, com páginas e inferência locais, conforme a
  fixture de pipeline existente. Esse ensaio comprova a cadeia de chamadas.
  Registrar o egress do perfil candidato para DuckDuckGo, Yahoo,
  páginas fonte e endpoint de inferência. Conferir o
  startup com a rede restrita às fixtures para detectar dependência de
  downloads externos de metadados. Um perfil Brave futuro precisa de
  `BRAVE_API_KEY_FILE` e suporte à exigência condicional no gestor e no
  índice.
- [x] **Receita.** Stdio com stdin aberto, stdout reservado a JSON-RPC,
  diagnóstico sanitizado em stderr, sem TTY, portas ou healthcheck HTTP.
  Aplicar UID/GID `1000:1000`, um init, raiz somente leitura, tmpfs de
  64 MiB em `/tmp` com `noexec,nosuid,nodev`, `cap_drop: ALL` e
  `no-new-privileges`. Começar com bridge e sem binds amplos do host.
  O entrypoint envia logs a stderr e a ferramenta devolve Markdown como
  texto. Testar a receita direta sem os binds de `/app/logs` e
  `/app/reports` do Compose. Se a prova confirmar que são dispensáveis,
  remover a exigência de `/app/reports` e ajustar `writable_data` no
  draft, preservando exportação opcional pelo cliente. Registrar na ficha
  que pesquisas, contexto e cache expiram e ficam em memória do processo.
  Medir consumo e parada com carga representativa. O relatório e a leitura
  de recurso em cache miss também iniciam workers e não passam pelo
  limitador compartilhado por pesquisa aprofundada e busca rápida.
  Entregar ao Plano 18 os limites de memória e processos e o prazo de
  parada comprovados. Declarar no YAML apenas campos aceitos pelo
  contrato do gestor.
- [x] **Pipeline e lifecycle.** Reusar os probes para comprovar
  `initialize`, `tools/list`, busca rápida, pesquisa aprofundada até
  `research_id`, contexto, fontes e relatório em fixture. Preservar os
  envelopes ou avisos de conteúdo externo nos caminhos correspondentes.
  O probe de conformance atual cobre handshake, descoberta e EOF. O de
  timeout usa stdio, SearX em rede do host e chave literal sintética. O
  de pipeline usa fixture semelhante e passa pelo broker auxiliar e
  pelos wrappers do Nanobot. Reaproveitar a fixture e as assertivas
  para um smoke direto que rode a imagem recebida em bridge, com o bind
  de segredo e sem checkout irmão. Reusar o probe atual de broker na
  investigação de transporte e na integração do Plano 18, conforme o
  perfil exercitado.
- [x] **Falhas, tempo e parada.** Verificar ausência de configuração,
  rejeição sanitizada do provedor, timeout e cancelamento com coleta do
  worker, e recuperação com nova chamada que inicia trabalho. Em falha
  no relatório, conferir que a sessão anterior continua disponível.
  Testar saturação da fila sem confundir sua admissão de até 30 s com
  os 90 s padrão por worker. Orçar também criação do subprocesso,
  limpeza e serialização dentro dos limites de 150 s no broker, 180 s no
  wrapper e 190 s na leitura HTTP a conferir no Plano 18. A busca rápida
  roda no processo principal e tem orçamento próprio de rede. Registrar
  EOF, SIGTERM e SIGINT conforme observados. Verificar diagnósticos com
  valores sintéticos em falhas. Corrigir os caminhos que exponham credenciais ou corpos
  sensíveis. Ensaio com provedor real depende de opt-in específico.

### Evidência local — 2026-12-30

- A imagem local `percival-deep-research:stage1-local` com ID
  `sha256:1839281630106f0deb7dcfeefad45faf2af98e895595beabdc93a69b9950bc45`
  passou no [probe direto](../../scripts/docker_direct_pipeline_probe.py):
  handshake, cinco ferramentas, pesquisa, fontes, contexto, relatório e
  recurso em cache, em rede interna com SearX, páginas e inferência
  sintéticos. O servidor de inferência exige o segredo do bind individual.
  A receita não montou logs nem reports; não houve porta publicada nem TTY.
  O smoke foi reexecutado com os nomes exatos das cinco ferramentas e
  verificou os avisos de conteúdo externo na busca rápida, no contexto
  incluído na pesquisa, nos getters de contexto e fontes e no recurso
  em cache. O relatório sintético foi entregue em Markdown.
- O [probe de conformidade](../../scripts/docker-ci-conformance.py) passou
  na mesma imagem, com UID 1000 e rede `none`: handshake, descoberta,
  stdout JSON-RPC e saída com código 0 após EOF. Esse ensaio usa chave
  sintética no ambiente; a prova do segredo por arquivo é a do smoke direto.
  O [probe via broker](../../scripts/pipeline_probe.py) permanece disponível
  para a investigação de transporte e a integração pelo Plano 18; essas
  verificações gerenciadas não foram executadas nesta task.
- A suíte Python passou com 466 testes, 3 skips e cobertura de 89,10%; os
  testes cobrem os backends, falha de relatório e coleta do worker cancelado.
  O probe anterior de timeout, na imagem anterior à validação adicional de
  placeholders, retornou em 2,029 s para limite de 2 s e encerrou por EOF.
- A receita direta e os limites da carga sintética, incluindo parada sob
  trabalho ativo, estão registrados no [perfil de runtime](../runtime-profile.md#direct-sizing-evidence-for-percival-18).
  O draft do índice foi corrigido no commit `64d7ca4`. O teto padrão de
  1 GiB do broker fica abaixo do pico observado e requer reconciliação no
  Plano 18; a medição não homologa o runtime gerenciado.
- O [probe de falhas](../../scripts/docker_failure_lifecycle_probe.py), na
  mesma imagem, rede bridge interna e segredo sintético por arquivo,
  confirmou startup recusado sem configuração, rejeição HTTP 401 sanitizada,
  timeout em 12,045 s com limite de 12 s e cancelamento MCP; ambos coletaram
  o worker. Após as falhas, uma nova pesquisa iniciou e terminou. A falha
  de relatório foi sanitizada, preservou a sessão e permitiu novo relatório.
  Consulta, chave e corpo de erro sintéticos não apareceram nos diagnósticos.
  Com concorrência configurada em 1, uma busca rápida esperou 30,009 s e
  recebeu ocupação enquanto a pesquisa ainda corria com limite de 60 s;
  após cancelamento e coleta, outra pesquisa completou.
- Na mesma receita, o probe de conformidade observou EOF com saída 0;
  SIGTERM em repouso terminou em 0,159 s com saída 143, e SIGINT deixou o
  contêiner ativo durante os 12 s observados. Sob carga, o ensaio anterior
  de `docker stop -t 10` terminou em 0,351 s com saída 143. Não se infere
  conclusão graciosa nem execução de hook. O comportamento dos sinais no
  gestor ainda deve ser qualificado no Plano 18.
- Orçamento de referência: até 30 s de admissão mais 90 s por worker e até
  5 s para coleta após timeout/cancelamento deixam 25 s dos 150 s do broker
  para criação de processo, comunicação e serialização; o wrapper de 180 s
  e a leitura HTTP de 190 s ficam acima. A criação do subprocesso ocorre
  antes do relógio de 90 s e não tem limite próprio; logo essa margem é um
  orçamento, não uma garantia de prazo fim a fim. A busca rápida tem limite
  de fila e orçamentos de rede próprios. O broker também serializa acesso e
  inclui sua própria espera no prazo de 150 s. Confirmar a composição real
  pelo gestor no Plano 18; o teste direto não a comprova.

[Configuração](../../config.py) · [Carga do ambiente](../../runtime_env.py) ·
[Ponte de inferência](../../llm_bridge.py) ·
[Health](../../percival_research/health.py) · [Worker](../../percival_research/research_worker_client.py) ·
[Busca limitada](../../percival_research/retrievers/bounded_duckduckgo.py) ·
[Compose](../../docker-compose.yml) · [Probe de pipeline](../../scripts/pipeline_probe.py) ·
[Probe de timeout](../../scripts/timeout_probe.py)

## Etapa 2 — Candidata e publicação por tag

### Prioridade — remediação antes da publicação

A [remediação de `orjson`](2026-12-30-remediacao-orjson.md) concluiu localmente
a migração direta para `meteorjson`, sem o adaptador de importação. A
[evidência](../security/2026-12-30-orjson-remediation.md) registra o SHA, o
image ID e o scan. Ela não fecha esta etapa: a CI do remoto, o registry, as
tags e os gates do artefato de release continuam pendentes, com o gate de
zero HIGH/CRITICAL preservado.

### Preparação parcial — 2026-12-30

O caller de release, a CI reutilizável, o smoke sintético e a identidade
`3.1.1` foram preparados. A candidata local passou no smoke direto e nos
testes, mas **não está qualificada para publicação**. O scan e seus limites
estão registrados em [evidência da candidata](../security/2026-12-30-release-preparation.md).
Dois achados de `orjson` sem correção conhecida reprovam o gate definido;
a CI também rejeita IDs ainda não registrados no VEX histórico. Não criar a
tag nem relaxar qualquer gate sem resolver esses bloqueios e seguir a decisão
de Bill sobre achados sem correção.

A consulta anônima ao Docker Hub retornou 404 para o repositório pretendido.
A tentativa de consultar a credencial do helper Docker ficou pendente; portanto
não se comprovou acesso de escrita, criação, visibilidade ou imutabilidade.
Os nomes dos dois secrets foram confirmados no repositório GitHub, mas não seus
valores. As tarefas abaixo permanecem abertas até a validação no SHA limpo e a
publicação e verificação reais, quando os bloqueios forem resolvidos.

### 2.1 · Preparar o SHA e o caller

- [x] Origem canônica verificada em 2026-12-30: o repositório público
  `p-bean-labs/percival-deep-research` tem `main` como branch padrão e o
  remote local é `git@github.com-pblabs:p-bean-labs/percival-deep-research.git`.
  README, `pyproject.toml` e os labels OCI `source` e `documentation`
  apontam para essa origem. A versão aplicável é `3.1.1` em
  `pyproject.toml`, `uv.lock`, fallback de `__version__`, README e
  CHANGELOG. Tag Git prevista: `v3.1.1`. Tag OCI prevista: `3.1.1`.
  A tag não é criada nesta etapa.
- [x] A CI é chamável por `workflow_call`. O caller `Release`, em tag
  `v*`, executa `qualify` e depois
  `publish-mcp-dockerhub.yml@b95c8959c2e638c1d36b7dab0c2a47056a99f6b1`,
  com `image: percival-deep-research`, os dois secrets encaminhados e
  permissões `contents: read`, `id-token: write` e `attestations: write`.
  O job Docker usa Python 3.12, que fornece `tomllib`. O run
  `52788778633` do SHA `3b94b1b` não iniciou o job Docker porque
  `aquasecurity/trivy-action@0.30.0` não é uma tag. O commit de
  `v0.30.0` também não serve: ele chama `setup-trivy@v0.2.2`, tag
  inexistente, e o run `52793547803` falhou nessa resolução. O pin
  vigente é o do workflow de publicação,
  `ed142fd0673e97e23eac54620cfb913e5ce36c25` (`v0.36.0`), que fixa
  `setup-trivy` por commit.
- [x] `scripts/docker-release-smoke.sh IMAGE VERSION` usa a imagem
  recebida, sem rebuild, e provisiona só o cliente `mcp==1.30.0`.
  Aceita tag local e `repo@sha256:…`. Confere o label OCI com `VERSION`
  e o probe confere `serverInfo.version`. Não usa `--version` do CLI.
  A imagem declara `EXPOSE 8000`; o probe verifica que o contêiner em
  execução não publicou portas no host.
- [x] O manifesto existente continua compatível com `--image`,
  `--source-sha` e `--lock`. As três bases do Dockerfile estão por
  digest e a CI mantém a comparação de dois builds limpos normalizados.
  Diferença para a ficha da etapa 3: o workflow pinado passa só
  `VERSION` e `GIT_SHA`. Com `SOURCE_DATE_EPOCH=0`, o Dockerfile não
  normaliza timestamps. A prova de reprodutibilidade da CI cobre o
  build normalizado. Os gates, a atestação e o pull anônimo cobrem a
  imagem produzida pelo workflow compartilhado. A ficha canônica ainda
  não existe; este parágrafo é o texto a copiar.
- [x] Checks locais desta correção e CI verde no SHA exato do remoto.
  O SHA qualificado é `95312b1fe8db82e32eba48bedde88688d0134ee4`.
  O run `52802609658` terminou `success` em 2026-12-30T17:37:21Z:
  job de teste e job Docker `success`, incluindo build reproduzível,
  SBOM, scan e `Publish scan result`. Este registro não altera esse
  SHA. Runs anteriores não servem: `52788778633` (`3b94b1b`) falhou
  no teste e não iniciou o Docker; `52794394850` (`661baa1`) falhou
  no build reproduzível; `52797545955` (`8e31bab`) passou esse passo
  e falhou porque o relatório do Trivy ficava dentro do container.

### 2.2 · Preparar o registry e os secrets

- [x] Bill configurou o environment `release` no repositório canônico.
  A captura de 2026-12-30 mostra nele os secrets `DOCKERHUB_USERNAME` e
  `DOCKERHUB_TOKEN`, sem revisores obrigatórios ou temporizador. Ela não
  comprova seus valores nem o cadastro como secrets de repositório.
- [x] Confirmar que `docker.io/pbeanlabs/percival-deep-research` é público
  e tem tags de versão imutáveis, e aplicar no fluxo compartilhado o ramo
  alternativo da task quando o destino não puder fornecê-las.
  Estado verificado em 2026-12-30: o repositório existe, `is_private: false`,
  `immutable_tags_settings: {enabled: true, rules: [".*"]}`, e responde 200
  à consulta anônima de repositório na API do Hub. O destino passou a
  fornecer a proteção de que o workflow pinado depende.
  O ramo alternativo foi aplicado de todo modo, porque a proteção do
  registry é por repositório e não é garantida por contrato. O passo **Guard
  the destination registry** em
  `publish-mcp-dockerhub.yml@9503c6720b2f5f6873a2bdb056e4b02d94ef2eab`
  prova a ausência da tag de forma inequívoca — só o `MANIFEST_UNKNOWN` do
  registry a comprova, e qualquer outra resposta (401, 403, 429, 5xx, rede)
  aborta a publicação. A prova é feita com as credenciais e sem elas: a
  leitura anônima é o que garante a leitura pública de que o pull do job
  `verify` depende. O passo roda no mesmo grupo de serialização por imagem
  (`mcp-dockerhub-<imagem>`, `cancel-in-progress: false`), de modo que a
  checagem e o push não se sobrepõem.
  A primeira versão do guard consultava a listagem de tags e foi corrigida:
  um repositório vazio responde `NAME_UNKNOWN` na listagem, exatamente como
  um repositório inexistente, e o guard reprovava a primeira release de um
  destino público recém-criado com diagnóstico errado. O endpoint de
  manifest separa os casos, e é nele que a ausência se prova.
  Evidência: 11 testes em `percival-agentmail-mcp/tests/test_registry_guard.py`
  contra um registry falso e a execução do guard contra o Docker Hub real em
  quatro destinos: o alvo público e vazio (aprovado), tag já existente
  (recusado), tag ausente em repositório público (aprovado) e repositório
  inexistente (recusado).
  O procedimento de administração do Hub ficou registrado em
  `percival-agentmail-mcp/docs/operations/docker-hub-administration.md`: a
  credencial do host administra o Hub por `POST /v2/users/login` com o PAT
  como senha, seguido de `Bearer <JWT>` nas escritas. Usar o PAT como
  `bearer` faz a API recusar com uma mensagem que parece indicar falta de
  escopo, e leva ao diagnóstico errado de que a credencial não administra o
  Hub. O mesmo registro documenta a semântica do registry que o guard usa e
  a política de imutabilidade do namespace `pbeanlabs`, verificada em
  2026-12-30: `percival-agentmail-mcp`, `percival-khan-calendar`,
  `percival-notes-mcp` e `percival-deep-research` com a regra `.*` e a
  proteção habilitadas; `pbeanlabs/percival` permanece fora do escopo, com
  a proteção desligada.
- [x] Criar `pbeanlabs/percival-deep-research` como **público** e habilitar
  `immutable_tags_settings` com a regra `.*`, no mesmo padrão de
  `pbeanlabs/percival-khan-calendar`. Em 2026-12-30, o repositório foi criado
  no Docker Hub e a proteção ativada. Consultas autenticada e anônima
  retornaram HTTP 200, `is_private: false` e
  `immutable_tags_settings: {enabled: true, rules: [".*"]}`; a conta
  autenticada confirmou permissões de leitura, escrita e administração.
  Isso substitui a limitação de acesso administrativo registrada na sondagem
  anterior. O guard permanece como segunda camada; nenhuma imagem foi publicada.
- [x] Cadastrar `DOCKERHUB_USERNAME` e `DOCKERHUB_TOKEN` em **Repository
  secrets** do Deep Research, com a conta `pbeanlabs` e o token adotado no
  AgentMail. Os secrets já cadastrados no environment `release` não são
  automaticamente encaminhados pelo caller planejado; confirmar o cadastro
  no escopo do repositório. `gh secret list` e captura de 2026-12-30
  confirmaram ambos os nomes; os valores e sua validade não são visíveis. A conta GitHub `p-bean-labs` é pessoal. Seguir
  a rotação definida no AgentMail, que atualiza cada repositório adotante e
  a sessão do host Percival. Usar os gates automatizados, sem environment por MCP,
  revisores obrigatórios ou proteção extra de `main`.

### 2.3 · Publicar o próprio artefato qualificado

- [x] Antes da tag, o scan local da imagem de remediação com Trivy 0.76.1
  e achados sem correção não tinha HIGH/CRITICAL. O `trivy.json` da CI
  de `e7cd6f8` existia, mas o download do artefato exige autenticação e
  não foi reutilizado. O verificador da CI só compara IDs com o VEX; a
  ausência de HIGH/CRITICAL veio do scan local da mesma árvore de
  dependências. Na tag `v3.1.1`, o gate do próprio artefato passou, e o
  scan de segredos da imagem falhou antes do push. A causa era o JWT
  público em `langgraph-cli`, não um achado HIGH/CRITICAL. A `3.1.2`
  remove esse pacote. O preflight local e o job `publish` da `3.1.2`
  passaram o gate de zero HIGH/CRITICAL com `ignore-unfixed: false`.
- [x] A CI de `e7cd6f8` estava verde e o registry público, com tags
  imutáveis e sem tags OCI. A consulta anônima de manifesto devolveu
  `MANIFEST_UNKNOWN` para `3.1.1`. A tag anotada `v3.1.1` foi enviada
  somente nessa ref. Depois da falha de segredo, a `3.1.2` foi criada em
  `b56612170b22d4d41168bb3304be1436685cd49f`; a tag OCI `3.1.2` também
  estava ausente (`MANIFEST_UNKNOWN`) antes do envio de `v3.1.2`.
- [x] O job `publish` do run
  [52854204811](https://github.com/p-bean-labs/percival-deep-research/actions/runs/52854204811)
  construiu e carregou `linux/amd64`, conferiu a identidade, executou o
  smoke e passou os gates de vulnerabilidade e de segredo antes do push.
  O source SHA é `b56612170b22d4d41168bb3304be1436685cd49f`. O scanner e
  a data do banco desse job não foram lidos: `trivy-version.txt` ficou
  no artefato não baixado. O scan complementar do mesmo digest, com
  Trivy 0.76.1 e banco v2 atualizado em 2026-12-30 19:15:57 UTC, não
  encontrou HIGH/CRITICAL nem segredo. Ele não substitui o relatório do
  job. O `image_id` do runner também está só no artefato.
- [x] O push e a confirmação no registry concluíram. A tag `3.1.2` e o
  manifesto de plataforma são o mesmo digest
  `sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd`,
  porque o registry devolve um manifesto v2 único, não um índice. A
  atestação GitHub cobre esse digest, o repositório canônico e o commit
  da tag. `release-record.json` e os relatórios do run não foram
  copiados; a leitura pública do manifesto e o enunciado da atestação
  estão em
  [release-evidence](../security/release-evidence-b56612170b22d4d41168bb3304be1436685cd49f/).
- [x] O job `verify` concluiu `success` em 2026-12-30T22:49:18Z. Pelo
  workflow pinado, o Engine estava limpo, o `DOCKER_CONFIG` vazio, e o
  pull anônimo por digest em `linux/amd64` repetiu identidade e smoke.
  Não houve HTTP 429 nem manifesto ausente. `verify-record.json` está no
  artefato `18284452829` e não foi baixado. O pull anônimo local do mesmo
  digest conferiu a identidade OCI e está em
  [release-verification](../security/release-verification-b56612170b22d4d41168bb3304be1436685cd49f/);
  esse pull não repetiu o smoke.
- [x] O push da `3.1.1` não ocorreu, então não há imagem publicada nessa
  versão. Os bytes precisaram mudar depois da tag, e a `3.1.2` foi aberta
  sem mover `v3.1.1`. A `3.1.2` não ficou em homologação pendente: o
  `verify` concluiu. A nota está em
  [2026-12-30-release-3.1.2.md](../security/2026-12-30-release-3.1.2.md).

## Etapa 3 — Homologar a origem e entregar a ficha

- [x] O job `verify` cobriu o pull anônimo pelo digest e o smoke, mas não
  o perfil direto completo nem a versão do Engine, então a prova foi refeita
  localmente. Em 2026-12-30, uma fixture Docker-in-Docker descartável com
  Engine Linux **29.10.1**, `linux/amd64`, armazenamento `overlay2` criado
  vazio e cliente Docker sem credenciais adquiriu anonimamente
  `docker.io/pbeanlabs/percival-deep-research:3.1.2@sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd`
  e executou a receita direta. O digest do registry e o manifesto da
  plataforma são esse mesmo valor, porque o registry devolve um manifesto v2
  único; o digest da configuração é
  `sha256:5c00aa78c75c1341b0446f33254f7689db2315a0f98224e84030e14d308f5607`
  e o Engine deste armazenamento representou o `.Id` como o digest do
  manifesto. Os três campos estão separados na ficha.
- [x] A [ficha de origem](ficha-percival-deep-research-3.1.2.md) registra
  ID `pblabs.percival-deep-research`, identidade MCP
  `io.github.p-bean-labs/percival-deep-research`, publicador, licença MIT,
  origem, SHA, versão, tag Git, runs, repositório e tag OCI, digests,
  plataforma, atestação e evidências sanitizadas. A receita comprovada
  traz cinco ferramentas, um recurso `research://{topic}` e quatro prompts,
  o bind individual do segredo, a rede, os limites observados, o orçamento
  de 90 s por worker e a evidência de lifecycle. A identidade de
  distribuição fica distinta do nome `percival_deep_research` anunciado pelo
  FastMCP. Retorno: primeira release oficial publicada neste repositório do
  Hub, sem digest anterior; a `v3.1.1` segue sem imagem.
- [x] A referência da ficha foi entregue à fase 1 do Plano 18, ao lado das
  fichas do Khan Calendar e do Notes. A conferência com o draft do índice
  encontrou versão `3.0.1` desatualizada e `server.json` ausente; o ajuste
  é trabalho da etapa 4, que ainda deve reconciliar os metadados antes de
  fechar a conferência. O Plano 18 verifica o broker e o lifecycle
  gerenciado e repassa o pin ao Plano 19.

### Resultado da etapa 3 — 2026-12-30

A [ficha de origem 3.1.2](ficha-percival-deep-research-3.1.2.md) é o
registro canônico do pin, do perfil, do contrato, dos limites e do
lifecycle. As provas do Engine descartável estão sanitizadas em
[evidências 3.1.2](evidencias/percival-deep-research-3.1.2/), com hashes.

No digest publicado e no mesmo Engine, o perfil direto passou: identidade
OCI, `initialize`, cinco ferramentas, quatro prompts, recurso em cache,
busca rápida, pesquisa, fontes, contexto, relatório, conformidade stdio com
UID 1000 e rede `none`, e os avisos de conteúdo externo nos caminhos de
leitura. Sete chamadas concorrentes sob teto de 2 GiB e 256 processos
atingiram pico de 918,9 MiB e 76 processos; `docker stop -t 10` encerrou em
0,272 s com saída 143 e sem OOM.

No lifecycle: startup sem configuração recusado com saída 1, rejeição 401
sanitizada, timeout de 12 s encerrado em 12,059 s com o worker coletado,
cancelamento MCP, sessão do relatório preservada após falha e nova chamada
iniciando trabalho; a fila esperou 30,012 s. EOF fechou com saída 0,
SIGTERM encerrou em 0,163 s com saída 143 e SIGINT deixou o contêiner no ar
por 12,058 s, como na etapa 1. A parada deve ser ancorada em SIGTERM.

Os artefatos do run não foram baixados: a API exige autenticação e os logs
exigem administrador. A lacuna e os IDs estão registrados, sem inventar
`release-record.json` nem `verify-record.json`. A data do banco Trivy do
job `publish` continua desconhecida; o scan complementar do mesmo digest
com Trivy 0.76.1 e banco v2 de 2026-12-30 19:15:57 UTC não achou
HIGH/CRITICAL nem segredo e é evidência própria.

## Etapa 4 — Reconciliar os metadados candidatos

- [x] Confirmar o remote do `pblabs-mcp-index` antes de escrever no
  checkout autorizado. Criar `server.json` pelo schema pinado
  `2025-12-11` com origem canônica e um pacote OCI stdio em
  `repo@sha256:…`, usando o digest homologado.
  O remote era `git@github.com:bill-kopp-ai-dev/pblabs-mcp-index.git`; o
  repositório foi transferido para `p-bean-labs` no curso da etapa, e o
  remote local passou a apontar para
  `git@github.com-pblabs:p-bean-labs/pblabs-mcp-index.git`. O checkout
  estava limpo e três commits à frente do `origin/main` na reconciliação. O
  `servers/deep-research/server.json` foi criado pelo schema pinado
  `2025-12-11` (SHA-256 `3fba0959…`), com a origem canônica
  `https://github.com/p-bean-labs/percival-deep-research` e um pacote OCI
  stdio em `docker.io/pbeanlabs/percival-deep-research@sha256:a5bc2bcb…`,
  o digest homologado na etapa 3.
- [x] Alinhar nome, versão, plataforma e perfil com `pblabs.app.yaml`
  0.2. Manter `INFERENCE_API_KEY` em `required_secrets`. No
  `server.json`, declarar o literal como secreto opcional e
  `INFERENCE_API_KEY_FILE` como `filepath` obrigatório e não secreto,
  sem valor preenchido. Declarar o mount individual obrigatório,
  `secret`, `read-only`, `installation-configured`, sem caminho de host.
  O basename `inference_api_key` é parte do pareamento no resolver.
  Declarar também os parâmetros não secretos que o perfil aceita, como
  `INFERENCE_BASE_URL` e `INFERENCE_LLM`, pois o gestor recusa variáveis
  ausentes das declarações do pacote. Indicar os defaults efetivos e a
  validação necessária de endpoint e modelo, sem embutir valores de uma
  instalação. Manter `RETRIEVER` no default DuckDuckGo no perfil inicial.
  Reconciliar mounts de dados, `writable_data`, rede e prazo de parada
  com a receita. Registrar a prova direta na ficha e deixar
  `lifecycle.observed` como não verificado pelo gestor até a prova do
  Plano 18, revisando as observações do draft atual.
  O draft passou a `3.1.2`, com nome MCP e plataforma inalterados.
  `INFERENCE_API_KEY` continua em `required_secrets`; no `server.json` o
  literal é segredo opcional sem valor e `INFERENCE_API_KEY_FILE` é
  `filepath` obrigatório e não secreto, também sem valor. O mount
  individual `/app/.secrets/inference_api_key` segue `secret`,
  `read-only`, `installation-configured`, sem caminho de host, e o basename
  casa com o literal minusculizado que o resolver usa no pareamento.
  `INFERENCE_BASE_URL`, `INFERENCE_LLM` e `RETRIEVER` foram declarados
  porque o gestor recusa variáveis ausentes; os defaults efetivos
  `openai:gpt-4o-mini` e `duckduckgo` estão explícitos, `INFERENCE_BASE_URL`
  ficou sem default porque o produto não tem um, e a validação de endpoint
  e modelo está descrita no README do draft, sem valor de instalação.
  Os mounts de dados saíram: `writable_data` é `false` e só o mount de
  segredo permanece, como a receita mostrou; `needs_network` segue `true`
  e o prazo de parada, 10 s, vem do `docker stop -t 10` da receita.
  `lifecycle.observed` foi revisado com a prova direta do digest
  publicado — `mcp-initialize`, EOF 0, SIGTERM 143, hook não verificado e
  SIGINT que não encerra — e o cabeçalho do draft registra que o gestor
  ainda não verificou esse bloco, cuja prova gerenciada é do Plano 18.
- [x] Vincular a ficha e a receita em `servers/deep-research/README.md`,
  com efeitos das ferramentas, configuração, atualização e retorno.
  Manter `manifest-approved`, sem `approved_release` e fora de
  `catalog.yaml`. Preservar os metadados independentes do Toolkit.
  O `servers/deep-research/README.md` vincula a ficha de origem e a receita
  da etapa 1, e descreve os efeitos das cinco ferramentas, a configuração
  pelo arquivo de segredo e pelos parâmetros não secretos, o perfil de
  execução, a atualização pelo digest do `server.json` e o retorno: primeira
  imagem publicada neste repositório do Hub, sem digest anterior
  homologado, com a reversão do bundle no Plano 19. O manifesto segue
  `manifest-approved`, sem `approved_release` e fora de `catalog.yaml`; os
  metadados do Toolkit em `docker/README.md` são independentes e não foram
  alterados.
- [x] Validar `server.json` diretamente contra o schema versionado no
  índice, conferir a coerência com o draft YAML, executar
  `catalog.py --check` e os testes aplicáveis do índice. O gerador cruza
  metadados de entradas promovidas e o loader do gestor também exige
  status `approved` para catálogo. O Plano 18 consome o draft com a
  ficha no percurso dos MCPs incluídos pelo bundle. A futura promoção
  precisa tratar no gerador a mesma divergência do AgentMail entre
  `required_secrets` e literais secretos opcionais associados a
  referências obrigatórias.
  O `server.json` passou no `Draft7Validator` contra o schema versionado
  no índice (SHA-256 `3fba0959…`), sem erros, e o draft passou no schema
  0.2. `python scripts/catalog.py --check` respondeu `catalog valid: 0
  entries` e `uv run python -m pytest -q` passou 13 testes: a linha de base
  dos mounts do Deep Research, que ainda esperava `/app/reports`, foi
  corrigida, e dois testes novos cobrem o pin do digest sem valor de
  segredo e o pareamento `required_secrets`, literal, `*_FILE` e mount que
  o resolver exige. Uma simulação fora do repositório, com um manifesto
  sintético em `approved`, carregou o draft pelo `load_catalog_snapshot` do
  gestor: o loader emparelhou `INFERENCE_API_KEY` com o `*_FILE`
  obrigatório e com o mount `read-only`, e o `resolve_app_profile`
  resolveu `bridge`, o `INFERENCE_API_KEY_FILE` injetado e o bind de
  leitura; a chave por variável e uma variável não declarada foram
  recusadas. A promoção continua fora deste ciclo: o gerador ainda exige
  igualdade entre `required_secrets` e literais secretos obrigatórios, e
  precisaria do mesmo tratamento que o AgentMail já exige — literal
  opcional associado a uma referência obrigatória.

### Resultado da etapa 4 — 2026-12-30

O draft do índice passou a descrever o artefato e o perfil comprovados na
etapa 3: `servers/deep-research/pblabs.app.yaml` na versão `3.1.2`, com o
mount do arquivo de segredo como única montagem, `writable_data: false`,
`needs_network: true` e o prazo de parada de 10 s da receita;
`servers/deep-research/server.json` com o schema pinado `2025-12-11`, a
origem canônica, o pacote OCI stdio no digest publicado e as cinco
declarações de ambiente, sem valor de segredo; e
`servers/deep-research/README.md` com a ficha, a receita, os efeitos das
ferramentas, a configuração, a atualização e o retorno.

O pareamento exigido pelo resolver do gestor está conferido por teste e
por simulação do `load_catalog_snapshot` e do `resolve_app_profile`, sem
promoção: o manifesto segue `manifest-approved`, fora de `catalog.yaml`, e
o catálogo continua vazio. As observações de lifecycle registradas são da
prova direta no digest publicado; a verificação pelo gestor é do Plano 18.

[Entrada Deep Research](../../../pblabs-mcp-index/servers/deep-research/pblabs.app.yaml) ·
[Gerador do índice](../../../pblabs-mcp-index/scripts/catalog.py) ·
[Resolver do gestor](../../../nanobot/nanobot/mcp_docker/catalog.py) ·
[Metadados Toolkit](../../docker/README.md)

## Aceite

- [x] **Origem entregue.** Digest público vinculado ao SHA, à plataforma,
  aos gates e à prova de pesquisa completa no perfil direto com segredo
  por arquivo. Falha e cancelamento encerram o worker e preservam a
  capacidade de atender novas chamadas. O Plano 18 referencia a ficha
  e o draft do índice reflete o artefato e o perfil comprovados.
  Cada cláusula tem evidência própria: o digest público
  `sha256:a5bc2bcb…` está ligado ao SHA `b5661217…`, à plataforma
  `linux/amd64` e aos gates do job `publish` na ficha de origem; a prova
  de pesquisa completa no perfil direto com o bind do arquivo de segredo,
  a falha e o cancelamento com coleta do worker e a chamada seguinte
  iniciando trabalho estão nas evidências sanitizadas; o Plano 18
  referencia a ficha desde o commit `c7fb2c98` do nanobot; e o draft do
  índice carrega o digest e o perfil medido desde o commit `d646a78`. A
  disposição de vulnerabilidade deste digest ficou registrada no F3
  canônico do índice, com o VEX reemitido como versão 3 e ligado às 32
  declarações aplicáveis.
- [ ] **Integração nos planos do Percival.** O Plano 18 comprova registro
  pendente, ativação, desativação e retorno pelo gestor. O Plano 19 prova
  instalação e recuperação do bundle fixado. O Plano 20 prova a entrega
  autenticada da configuração e a projeção do estado do app.
