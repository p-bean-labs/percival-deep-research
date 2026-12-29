# Deep Research — Preparar segredos por arquivo e a imagem oficial

**Data** 2026-12-28 · **Revisão** 2026-12-29 · **Estado** planejado · **Primeiro alvo** Linux x86-64

O instalador baixa a imagem do Deep Research e registra a integração como
**Aguardando configuração** até o cliente configurar a inferência. A busca segue o perfil homologado.
O mesmo digest oficial atende ao instalador e ao catálogo curado. A interface
`stdio` é o perfil inicial para esses dois consumidores.
[Plano 18 do Percival](../../../nanobot/docs/plans/18-2026-12-28-percival-runtime-mcps-incluidos.md) ·
[Plano 20 do Percival](../../../nanobot/docs/plans/20-2026-12-28-percival-skill-configuracao-mcps.md) ·
[Estratégia PBLabs](../../../positronic-bean-IaC/docs/PBLabs_MCP_Distribution_Services_Strategy_v2.0.md)

## Ordem de entrega

Concluir o perfil, publicar a imagem autorizada, homologar o pull por digest em
uma receita Docker independente e entregar a ficha e os metadados candidatos
à fase 1 do Plano 18. A etapa 3.2 é a entrega de origem. A integração pelo
gestor e pelo instalador usa a imagem já entregue. A qualificação e promoção da
loja, na etapa 3.3, seguem os Planos 3 e 4 da IaC e uma decisão separada de Bill.

## Ponto de partida

No checkout `1e3a17e`, o produto declara `3.0.1`. O Compose de referência monta
`/app/.env` somente leitura, e o código lê a chave de inferência do ambiente,
com fallback OpenAI. O manifesto PBLabs tem `INFERENCE_API_KEY` e
`/app/reports`, porém o índice ainda precisa de `server.json` para o app.
Os manifests em `docker/` integram o fluxo Docker MCP Toolkit e usam uma
referência própria. A CI já tem smoke stdio e HTTP, SBOM e triagem Trivy com
VEX existente. [Configuração](../../config.py) · [Perfil](../runtime-profile.md) ·
[CI](../../.github/workflows/ci.yml) · [Toolkit](../../docker/README.md) ·
[Manifesto PBLabs](../../../pblabs-mcp-index/servers/deep-research/pblabs.app.yaml)

## Perfil de execução e mudanças

- [ ] **1.1 · Implementar segredos por arquivo.** Acrescentar
  `INFERENCE_API_KEY_FILE` no carregamento central de configuração. Usar
  `/app/.secrets/inference_api_key` no perfil gerenciado e validar o
  acesso pelo UID 1000. Um arquivo declarado ilegível, inválido ou vazio
  deve produzir erro redigido e recusa explícita. Documentar a precedência
  entre configuração gerenciada, ambiente de desenvolvimento, `/app/.env`
  e fallback `OPENAI_API_KEY`. Conferir que o worker recebe a configuração
  pelo mecanismo existente, sem valores de credencial em argv, diagnóstico
  ou configuração do gestor.
- [ ] **1.2 · Declarar o perfil de busca.** Qualificar primeiro DuckDuckGo ou
  outro retriever já suportado que dispense chave, com uma fixture
  determinística para CI. Para perfis que requerem segredo, como Brave,
  mapear o equivalente `BRAVE_API_KEY_FILE` no carregador e no gestor e
  exercitar a exigência condicional quando esse perfil for entregue. O parser
  do índice atual trata arquivos
  que correspondem a `required_secrets`; se o perfil condicional ainda não
  for representável, publicar inicialmente apenas a configuração homologada
  sem chave de busca e manter o outro perfil pendente de suporte explícito.
  [Perfil de configuração](../../config.py:169) ·
  [Resolução de segredos do catálogo](../../../nanobot/nanobot/mcp_docker/catalog.py:255)
- [ ] **1.3 · Fechar mounts, recursos e rede.** Qualificar UID/GID 1000,
  `/app/reports` como destino persistente, e escolher para `/app/logs` o
  armazenamento mínimo que o runtime realmente exigir. Exercitar raiz
  somente leitura, scratch limitado, init único e limites de memória e
  processos na receita Docker. Entregar os valores para confirmação na
  configuração efetiva do broker durante o Plano 18. Verificar a rede para o
  endpoint de inferência e o retriever selecionados, incluindo ausência
  de downloads de metadados no startup. Registrar as saídas e os mounts
  que o cliente precisa provisionar. [Receita de referência](../../docker-compose.yml)
- [ ] **1.4 · Validar a pesquisa pelo caminho real.** Exercitar pesquisa
  controlada até `research_id`, leitura de fontes e geração de relatório
  pela imagem. Confirmar preservação de contexto e fontes como dados
  externos não confiáveis. Na origem, exercitar fila, worker, timeout da
  chamada, cancelamento e nova chamada sã. Entregar o orçamento do app
  para a prova de timeout de broker e cliente no Plano 18. Manter a execução em
  processo worker. Um handshake isolado e o `/health` do perfil HTTP não
  exercitam o pipeline. Reusar os probes de timeout e conformance e
  manter qualquer ensaio com credenciais reais em escopo autorizado.
  [Probes Docker](../../scripts/timeout_probe.py) · [Ferramentas e tempos](../../README.md)

## Publicação da imagem no Docker Hub

Adotar o workflow compartilhado depois do piloto do AgentMail. A tag
autorizada dispara o fluxo após a CI verde do SHA candidato. A publicação
usa gates automatizados e dispensa environment por MCP, revisão manual e
regras de proteção de `main`.
[Padrão adotado no AgentMail](../../../percival-agentmail-mcp/docs/plans/2026-12-28-distribuicao-docker-hub-e-catalogo.md#padrão-para-os-mcps-oficiais)

- [ ] **2.1 · Preparar a candidata.** Confirmar a origem canônica
  `p-bean-labs/percival-deep-research` e o destino público proposto
  `docker.io/pbeanlabs/percival-deep-research`. Alinhar o remote e o
  label OCI de origem antes de fixar o SHA. Usar `linux/amd64` e alinhar a
  versão de `pyproject.toml`, tag Git `vX.Y.Z` e tag OCI `X.Y.Z`.
  Se a tag Git ou OCI da versão já estiver ocupada, usar uma nova versão.
- [ ] **2.2 · Adotar o workflow e qualificar o SHA.** Manter a CI deste MCP
  como pré-requisito e chamar o workflow do AgentMail pelo SHA validado no
  piloto. Passar o nome da imagem e os dois secrets declarados. Preparar
  `scripts/docker-release-smoke.sh IMAGE VERSION` com pesquisa em fixture determinística e relatório sintético.
  Conferir o contrato de build e evidência documentado no padrão compartilhado.
  O operador habilita este repositório na lista de acesso aos secrets
  `DOCKERHUB_USERNAME` e `DOCKERHUB_TOKEN` da organização `p-bean-labs`.
  Os MCPs compartilham o token pessoal de amplo acesso usado pelo Percival.
  A rotação atualiza o secret da organização e a sessão do host do Percival,
  conforme o plano do AgentMail.
- [ ] **2.3 · Publicar a candidata autorizada.** Com CI verde, secrets
  disponíveis e tags Git e OCI livres, enviar a tag anotada para o SHA
  exato. Usar tags OCI imutáveis. Se o destino não oferecer essa proteção,
  aplicar a checagem de ausência e a serialização previstas no plano do
  AgentMail antes de habilitar o push. O workflow testa a candidata,
  gera SBOM e aplica os gates Trivy de vulnerabilidades e segredos antes
  de enviar a mesma imagem. Registrar scanner, banco, imagem e achados.
  Conferir os achados e o VEX existente no digest candidato. A triagem de
  outro artefato não libera o gate automatizado vigente.
  Reconciliar o digest publicado com a tag no registry e guardar a
  atestação, o digest do manifesto `linux/amd64` e o image ID.
- [ ] **2.4 · Homologar o pull público.** Em Engine limpo, puxar anonimamente
  pelo digest e plataforma, conferir o image ID e reusar o smoke sobre o
  mesmo artefato. Completar a prova de origem abaixo com o perfil aplicado
  diretamente no Engine e registrar a evidência. Para HTTP 429, repetir com
  backoff limitado no mesmo digest. Se o push ocorreu e falhou uma etapa
  posterior, registrar **publicada, homologação pendente** e recuperar
  somente a evidência ou verificação afetada, sem novo push.

## Metadados reutilizados pelo instalador e pela futura loja

- [ ] **3.1 · Fechar os metadados de distribuição.** Reusar as entradas no
  `pblabs-mcp-index`, o schema externo de `server.json` pinado em
  `2025-12-11` e a extensão operacional `pblabs.app.yaml` 0.2. Conferir
  identidade MCP e de catálogo, publisher, licença, versão, transporte `stdio`,
  pacote `oci` com referência por digest, plataforma e parâmetros do perfil.
  Manter os candidatos em `manifest-approved`, sem `approved_release`
  e fora de `catalog.yaml` até a autorização de promoção.
  Na ficha, documentar efeitos das tools, mounts, rede, segredos por
  referência, atualização e restauração. Registrar somente compatibilidade exercitada.
- [ ] **3.2 · Entregar a ficha de release ao Percival.** Registrar ID estável,
  referência OCI, versão, digest, plataforma, perfil efetivo e evidências da
  etapa 2. Entregar à fase 1 do Plano 18 antes da refatoração do runtime e
  manter a referência para o Plano 19. O bundle atestado por `positronic-apps`
  fixa o digest do Docker Hub diretamente.
- [ ] **3.3 · Qualificar e promover a entrada na loja.** Após a entrega de
  origem, provar a aquisição e a instalação pelo gestor com snapshot isolado
  e pinado, conforme os Planos 3 e 4 da IaC. Reusar as provas de runtime que
  se aplicarem ao mesmo digest e perfil. Mediante autorização específica
  de Bill, a promoção registra a versão
  homologada em `review.status: approved` e `approved_release`, atualiza
  `catalog.yaml` e valida `catalog.py --check`, os hashes e a suíte do índice.
  Docker MCP Catalog e GitHub Pages são canais opcionais.
  [Contrato do app](../../../positronic-bean-IaC/docs/mcp-app-contract.md) ·
  [Índice PBLabs](../../../pblabs-mcp-index/README.md) ·
  [Distribuição do bundle](../../../positronic-apps/README.md) ·
  [Plano 19](../../../nanobot/docs/plans/19-2026-12-28-percival-instalador-mcps-incluidos.md)

## Aceite específico

- [ ] **Origem.** O digest publicado passa o smoke stdio com referência de segredo por
  arquivo, `research_quick_search` em fixture e pesquisa com relatório.
  Falha e cancelamento deixam o worker encerrado, o servidor utilizável e
  os diagnósticos redigidos. Registrar tempos e pico de consumo.
- [ ] **Integração no Percival.** Na instalação Percival, o servidor permanece pendente até configurar o
  provedor, então publica suas ferramentas após o teste. Provar desativação
  e reativação sem perder os relatórios persistidos. Ensaiar a troca de
  versão com relatório sintético e documentar a política de retorno.
- [ ] **Metadados e loja.** Reconciliar o manifesto do índice com arquivos, volumes e perfil
  efetivamente suportados. Criar a entrada externa `server.json` para
  `pblabs.percival-deep-research` com o digest homologado, preservando
  o fluxo independente do Toolkit. Reavaliar achados e VEX da candidata
  publicada, vinculando a evidência ao artefato exato.
