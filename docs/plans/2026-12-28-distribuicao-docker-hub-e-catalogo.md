# Deep Research — Qualificar a imagem oficial e integrar ao Percival

**Data** 2026-12-28 · **Revisão** 2026-12-30 · **Estado** planejado · **Primeiro alvo** `linux/amd64`

A entrega de origem é uma imagem oficial no Docker Hub, homologada por
digest, com ficha e metadados candidatos para a fase 1 do Plano 18.
O gestor registra o app como **Aguardando configuração** até validar a
inferência. O Plano 18 qualifica o runtime gerenciado, o Plano 19 incorpora
o pin ao bundle atestado do instalador e o Plano 20 entrega a configuração
autenticada. A qualificação e a promoção na loja seguem os Planos 03 e 04
da IaC. Docker MCP Catalog, claim no MCP Registry oficial e `linux/arm64`
ficam para outro ciclo.

[Percival 18 — Runtime](../../../nanobot/docs/plans/18-2026-12-28-percival-runtime-mcps-incluidos.md) ·
[Percival 19 — Instalador](../../../nanobot/docs/plans/19-2026-12-28-percival-instalador-mcps-incluidos.md) ·
[Percival 20 — Configuração](../../../nanobot/docs/plans/20-2026-12-28-percival-skill-configuracao-mcps.md) ·
[Contrato dos apps MCP](../../../positronic-bean-IaC/docs/mcp-app-contract.md)

## Ponto de partida

O produto declara `3.0.1`. O Compose monta `/app/.env` somente leitura,
e a configuração aceita uma chave de inferência literal com fallback para
`OPENAI_API_KEY`. O índice tem uma entrada draft com `INFERENCE_API_KEY`
e `/app/reports`. A CI já exercita stdio e HTTP, build reproduzível e SBOM.
O scan de CI tria achados contra o VEX histórico. O remote local e o label
OCI ainda apontam para `bill-kopp-ai-dev/percival-deep-research`.

O AgentMail publicou e homologou `0.5.1` pelo fluxo de GitHub Actions
por tag. Reusar o workflow de publicação validado nesse piloto e as
próprias verificações de produto do Deep Research.

[CI](../../.github/workflows/ci.yml) · [Perfil atual](../runtime-profile.md) ·
[Scan histórico](../security/2026-10-28-candidate-scan.md) ·
[Padrão AgentMail](../../../percival-agentmail-mcp/docs/plans/2026-12-28-distribuicao-docker-hub-e-catalogo.md#padrão-para-os-mcps-oficiais) ·
[Ficha AgentMail](../../../percival-agentmail-mcp/docs/plans/ficha-agentmail-0.5.1.md)

## Etapa 1 — Perfil de execução e evidência local

- [ ] **Configuração.** Implementar `INFERENCE_API_KEY_FILE` no carregamento
  central. Seguir a precedência do AgentMail para desenvolvimento
  (literal primário não vazio, arquivo, fallback legado), considerando
  que `/app/.env` fornece valores ausentes via `override=False`. No perfil
  gerenciado, fornecer somente a referência
  `/app/.secrets/inference_api_key`, em mount individual somente leitura,
  legível pelo UID 1000. Sem literal primário, arquivo declarado ilegível,
  inválido ou vazio deve falhar com erro redigido antes de qualquer
  chamada externa. Preservar a compatibilidade com configurações atuais e
  conferir a propagação da chave ao worker pelo mecanismo existente, com
  argv, diagnósticos e configuração do gestor livres de valores secretos.
- [ ] **Busca e rede.** Qualificar primeiro DuckDuckGo, perfil sem chave,
  com fixtures locais de busca, páginas e inferência. Registrar as
  conexões necessárias ao buscador, às páginas fonte e ao endpoint de
  inferência. Conferir startup livre de downloads de metadados. Um perfil
  Brave futuro precisa de `BRAVE_API_KEY_FILE` e suporte explícito à
  exigência condicional no gestor e no índice.
- [ ] **Receita.** Stdio com stdin aberto, stdout reservado a JSON-RPC,
  diagnóstico sanitizado em stderr, sem TTY, portas ou healthcheck HTTP.
  Aplicar UID/GID `1000:1000`, um init, raiz somente leitura, tmpfs de
  64 MiB em `/tmp` com `noexec,nosuid,nodev`, `cap_drop: ALL` e
  `no-new-privileges`. Medir o consumo para fixar limites de memória e
  processos e o prazo de parada. Conferir o uso real de `/app/logs` e
  `/app/reports` antes de fechar a receita e reconciliar o mount de dados
  exigido pelo draft. O servidor devolve Markdown ao cliente. A ficha deve
  indicar quem persiste os relatórios quando houver exportação.
- [ ] **Pipeline e lifecycle.** Reusar os probes para comprovar
  `initialize`, `tools/list`, busca rápida, pesquisa aprofundada até
  `research_id`, contexto, fontes e relatório em fixture. Preservar os
  envelopes e avisos de conteúdo externo. Verificar ausência de
  configuração, fila, timeout, cancelamento, recuperação em nova chamada
  e encerramento por EOF e sinais. Manter pesquisa e relatório em
  workers isolados. Registrar tempos, consumo e orçamento para o Plano 18,
  considerando os padrões de até 30 s de admissão e 90 s por worker.
  Ensaio com provedor real depende de opt-in específico.

[Configuração](../../config.py) · [Carga do ambiente](../../runtime_env.py) ·
[Compose](../../docker-compose.yml) · [Probe de pipeline](../../scripts/pipeline_probe.py) ·
[Probe de timeout](../../scripts/timeout_probe.py)

## Etapa 2 — Candidata e publicação por tag

### 2.1 · Preparar o SHA e o caller

- [ ] Confirmar a origem canônica proposta no GitHub
  (`p-bean-labs/percival-deep-research`) e alinhar remote, documentação e
  label OCI. Fechar um SHA de checkout limpo em `main`. Alinhar a versão
  em `pyproject.toml`, lock, CLI, README, CHANGELOG e referências de
  desenvolvimento aplicáveis. Usar tag Git `vX.Y.Z` e tag OCI `X.Y.Z`.
- [ ] Tornar a CI existente chamável via `workflow_call`. O caller
  `Release`, acionado por tag, executa `qualify` com a CI local e chama
  `p-bean-labs/percival-agentmail-mcp/.github/workflows/publish-mcp-dockerhub.yml@b95c8959c2e638c1d36b7dab0c2a47056a99f6b1`
  após seu sucesso. Passar `image: percival-deep-research`, encaminhar
  explicitamente os dois secrets e conceder ao job `contents: read`,
  `id-token: write` e `attestations: write`.
- [ ] Conferir o contrato do workflow pinado para `Dockerfile`,
  `pyproject.toml`, `uv.lock`, `scripts/write_docker_ci_manifest.py`
  e `scripts/docker-release-smoke.sh IMAGE VERSION`. Implementar o smoke
  com dados sintéticos e os probes reutilizáveis da etapa 1. Preservar a
  prova de reproduzibilidade da CI. O workflow pinado passa `VERSION` e
  `GIT_SHA`. O build normalizado da CI passa também `SOURCE_DATE_EPOCH`.
  Vincular a evidência de release ao build efetivamente publicado e
  verificar a compatibilidade com o contrato de normalização antes de
  habilitar a tag. Se for necessário alterar o workflow compartilhado,
  qualificar a revisão no AgentMail e fixar o novo SHA.
- [ ] Rodar os checks locais aplicáveis e obter a CI de `main` verde no
  SHA exato do remoto canônico. Reusar o run existente daquele SHA.
  Corrigir falhas antes de criar a tag.

### 2.2 · Preparar o registry e os secrets

- [ ] Confirmar que `docker.io/pbeanlabs/percival-deep-research` é público
  e tem tags de versão imutáveis. O workflow pinado serializa releases
  por imagem e depende dessa proteção. Se o destino não puder fornecê-la,
  aplicar no fluxo compartilhado a checagem inequívoca de ausência da
  tag combinada com a serialização antes de habilitar a publicação.
- [ ] Cadastrar `DOCKERHUB_USERNAME` e `DOCKERHUB_TOKEN` em **Repository
  secrets** do Deep Research, com a conta `pbeanlabs` e o token adotado no
  AgentMail. A conta GitHub `p-bean-labs` é pessoal. Seguir a rotação
  definida no AgentMail, que atualiza cada repositório adotante e a sessão
  do host Percival. Usar os gates automatizados, sem environment por MCP,
  revisores obrigatórios ou proteção extra de `main`.

### 2.3 · Publicar o próprio artefato qualificado

- [ ] Antes da tag autorizada, confrontar a candidata com o gate de
  publicação de zero HIGH/CRITICAL em OS e bibliotecas, inclusive achados
  sem correção (`ignore-unfixed: false`). A CI atual aceita achados
  reconhecidos pelo VEX. Isso não satisfaz o gate do workflow compartilhado.
  Se houver bloqueio, corrigir dependências ou bases, atualizar o lock
  quando aplicável e requalificar a candidata. Usar o VEX histórico para
  triagem e rastreabilidade.
- [ ] Com CI verde, registry e secrets prontos, confirmar ausência das
  tags Git e OCI. Se a consulta falhar, diagnosticar antes de prosseguir.
  Criar a tag anotada no SHA exato e enviar somente essa ref.
- [ ] O job `publish` constrói e carrega a imagem `linux/amd64`, confere
  identidade OCI, executa o smoke e gera manifesto de build, SBOM CycloneDX
  e relatórios Trivy. Executa o gate de vulnerabilidades e os scans de
  segredos do repositório e da imagem. Registrar scanner, banco, source
  SHA e image ID. Se o run omitir a data do banco, registrar a lacuna e
  preservar eventual scan complementar do mesmo digest como evidência
  própria.
- [ ] Após os gates, o workflow envia a mesma imagem que testou. Reconciliar
  o digest do push com o da tag no registry, registrar também o manifesto
  de plataforma e verificar a atestação GitHub para o digest e repositório
  canônicos. Preservar `release-record.json`, `registry-manifest.json`
  e os demais arquivos do run em `release-evidence-<SHA>`.
- [ ] O job `verify` usa Engine limpo e `DOCKER_CONFIG` vazio, puxa
  anonimamente por digest em `linux/amd64`, confere identidade e repete
  o smoke. Preservar `verify-record.json` em
  `release-verification-<SHA>`. Para HTTP 429, aplicar o backoff
  limitado do workflow no mesmo pin. Em erro de acesso ou manifesto
  ausente, diagnosticar.
- [ ] Se o push passar e uma etapa posterior falhar, registrar
  **publicada, homologação pendente** e recuperar a atestação ou a
  verificação separadamente pelo digest existente. Se os bytes ou o SHA
  precisarem mudar após o envio da tag, abrir nova versão e preservar as
  refs publicadas.

## Etapa 3 — Homologar a origem e entregar a ficha

- [ ] Homologar o perfil direto da etapa 1 sobre o mesmo digest do job
  `verify`. Reusar a evidência desse job quando cobrir a combinação de
  Engine e perfil requerida. Para as lacunas, usar a fixture descartável
  Linux Engine 29.10.1 do Percival, sem cache e com `DOCKER_CONFIG` vazio.
  Adquirir por `repo:tag@sha256:…` em `linux/amd64` e executar a receita
  diretamente no Engine. Registrar versão e armazenamento do Engine,
  digest do manifesto e identidade da configuração da imagem em campos
  próprios, pois a apresentação de `.Id` pode variar conforme o store.
- [ ] Registrar uma ficha canônica neste repositório com ID
  `pblabs.percival-deep-research`, identidade MCP
  `io.github.p-bean-labs/percival-deep-research`, publisher, licença,
  origem, SHA, versão, tag Git e links dos runs. Incluir repositório OCI,
  tag, digest de registry, digest de plataforma, image ID, plataforma,
  atestação e evidências sanitizadas vinculadas ao artefato. Registrar
  receita comprovada, cinco ferramentas, um recurso e quatro prompts,
  mounts, rede, referências de segredo, limites, orçamento do worker,
  prazo de parada e evidência de lifecycle. Indicar o digest anterior
  utilizável ou a condição de primeira release oficial.
- [ ] Entregar a referência à ficha à fase 1 do Plano 18 e usar os
  metadados da etapa 4 para fechar a conferência. O Plano 18 verifica o
  broker e o lifecycle gerenciado e repassa o pin ao Plano 19.

## Etapa 4 — Reconciliar os metadados candidatos

- [ ] Confirmar o remote do `pblabs-mcp-index` antes de escrever no
  checkout autorizado. Criar `server.json` pelo schema pinado
  `2025-12-11` com origem canônica e um pacote OCI stdio em
  `repo@sha256:…`, usando o digest homologado.
- [ ] Alinhar nome, versão, plataforma e perfil com `pblabs.app.yaml`
  0.2. Manter `INFERENCE_API_KEY` em `required_secrets`; no
  `server.json`, declarar o literal como secreto opcional e
  `INFERENCE_API_KEY_FILE` como `filepath` obrigatório e não secreto,
  sem valor preenchido. Declarar o mount individual obrigatório,
  `secret`, `read-only`, `installation-configured`, sem caminho de host.
  Reconciliar mounts de dados, rede e prazo de parada com a receita.
  Registrar em `lifecycle.observed` apenas verificações do contexto
  correspondente. Atualizar as observações do gestor após o Plano 18.
- [ ] Vincular a ficha e a receita em `servers/deep-research/README.md`,
  com efeitos das ferramentas, configuração, atualização e retorno.
  Manter `manifest-approved`, sem `approved_release` e fora de
  `catalog.yaml`. Preservar os metadados independentes do Toolkit.
- [ ] Validar `server.json` diretamente contra o schema, conferir a
  coerência com o draft YAML, executar `catalog.py --check` e os testes
  aplicáveis do índice. A validação cruzada de `server.json` pelo gerador
  cobre entradas promovidas. A futura promoção deve tratar a mesma
  divergência registrada no AgentMail entre `required_secrets` e
  literais secretos opcionais associados a referências obrigatórias.

[Entrada Deep Research](../../../pblabs-mcp-index/servers/deep-research/pblabs.app.yaml) ·
[Gerador do índice](../../../pblabs-mcp-index/scripts/catalog.py) ·
[Metadados Toolkit](../../docker/README.md)

## Aceite

- [ ] **Origem entregue.** Digest público vinculado ao SHA, à plataforma,
  aos gates e à prova de pesquisa completa no perfil direto com segredo
  por arquivo. Falha e cancelamento encerram o worker e preservam a
  capacidade de atender novas chamadas. O Plano 18 referencia a ficha
  e o draft do índice reflete o artefato e o perfil comprovados.
- [ ] **Integração nos planos do Percival.** O Plano 18 comprova registro
  pendente, ativação, desativação e retorno pelo gestor. O Plano 19 prova
  instalação e recuperação do bundle fixado. O Plano 20 prova a entrega
  autenticada da configuração e a projeção do estado do app.
