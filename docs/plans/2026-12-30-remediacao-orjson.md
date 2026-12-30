# Deep Research — Remediação de `orjson`

**Data:** 2026-12-30 · **Estado:** remediação local concluída · **Prioridade:** anterior à publicação da imagem

Evidência: [2026-12-30-orjson-remediation.md](../security/2026-12-30-orjson-remediation.md).
A remediação não publica nem homologa a imagem.

## Objetivo e contexto

Eliminar da candidata os achados conhecidos de `orjson`, preservando o gate de
zero HIGH/CRITICAL e o comportamento do servidor. Concluir esta remediação antes
de retomar a qualificação e a publicação por tag no
[plano de distribuição](2026-12-28-distribuicao-docker-hub-e-catalogo.md#etapa-2--candidata-e-publicação-por-tag).
Este plano não autoriza criar tag, publicar imagem ou utilizar credenciais reais.

A [evidência da candidata](../security/2026-12-30-release-preparation.md)
registra `orjson 3.11.9`, os achados CVE-2026-120506 (CRITICAL) e
CVE-2026-111182 (HIGH), o scanner e o image ID. O JSON completo também
registra CVE-2026-111189 (MEDIUM) no mesmo pacote. A imagem foi construída de
um checkout modificado. A qualificação de publicação exige o SHA limpo e o
scan do artefato de release.

No lock atual, `gpt-researcher`, `langgraph-sdk` e `langsmith` declaram a
dependência de `orjson`. A presença da biblioteca está comprovada na candidata.
A revisão verificou os metadados e os imports, e a exposição aos caminhos
vulneráveis no perfil do MCP segue indeterminada. A solução deve alcançar os
processos do servidor e dos workers, inclusive imports indiretos, e preservar
o isolamento do worker e os envelopes ou avisos para conteúdo externo.

## Direção técnica

**Qualificar primeiro a migração direta para `meteorjson`.** Usar como
combinação inicial `langgraph-sdk 0.4.16`, `langsmith 0.18.4` e
`meteorjson 3.13.0`, preservando `gpt-researcher 0.16.0`.
As duas bibliotecas atualizadas já declaram `meteorjson` diretamente. O GPT
Researcher ainda declara `orjson>=3.10.18`, inclusive na versão `0.17.0`.
A inspeção dos arquivos Python das wheels `0.16.0` e `0.17.0` encontrou zero
referências a `orjson`. Usar temporariamente `exclude-dependencies = ["orjson"]`
em `[tool.uv]` enquanto esse requisito constar dos metadados upstream.
[Aviso da LangChain](https://trust.langchain.com/?requestAccessOpen=true&requestedResources=69b9c7ead644b960cd8476fe) ·
[LangGraph SDK 0.4.16](https://pypi.org/pypi/langgraph-sdk/0.4.16/json) ·
[LangSmith 0.18.4](https://pypi.org/pypi/langsmith/0.18.4/json) ·
[GPT Researcher 0.16.0](https://pypi.org/pypi/gpt-researcher/0.16.0/json) ·
[GPT Researcher 0.17.0](https://pypi.org/pypi/gpt-researcher/0.17.0/json).

**Usar `meteorjson[orjson]` como contingência** se as atualizações causarem
uma regressão que impeça a qualificação da candidata principal. O extra
instala `meteorjson-orjson`, que carrega o hook de importação via `.pth` na
inicialização do Python. A contingência também exige a exclusão do pacote
original da resolução. [Compatibilidade no PyPI](https://pypi.org/project/meteorjson/) ·
[Shim 0.1.0](https://pypi.org/project/meteorjson-orjson/0.1.0/).

Os avisos dos dois achados que bloqueiam a publicação incluem `orjson 3.11.9`
e `3.13.0` nas faixas afetadas e seguem sem versão corrigida do pacote
original na consulta de 30 de dezembro de 2026. Descartar downgrade como
solução. As fontes divergem na atribuição de IDs entre as falhas de
serialização. Conferir no artefato escolhido a cobertura das correções para
arrays aninhados, NumPy, troca de chaves e demais falhas relevantes.
[GHSA para CVE-2026-120506](https://github.com/advisories/GHSA-x24x-6cph-g679) ·
[GHSA para CVE-2026-111182](https://github.com/advisories/GHSA-8w9h-qcf8-jg86) ·
[GHSA para CVE-2026-111189](https://github.com/advisories/GHSA-xx49-6mph-j9xm) ·
[CERT/CC](https://www.kb.cert.org/vuls/id/691395) ·
[Changelog do fork](https://github.com/trailofbits/meteorjson/blob/main/CHANGELOG.md).

### Evidência preliminar de 30 de dezembro de 2026

- Em cópias temporárias, o `uv 0.9.30` do Dockerfile resolveu as duas
  variantes. A migração direta retirou `orjson` do lock, dispensou
  `meteorjson-orjson` e acrescentou `httpx2` e dependências. A exclusão por
  pacote funcionou no `uv 0.12.18` e foi rejeitada pelo `0.9.30`.
- As duas instalações de teste passaram nos imports do servidor e do worker,
  na inicialização MCP por stdio e na listagem das cinco ferramentas, com
  credenciais sintéticas. Com a migração direta, `import orjson` ficou
  indisponível. Na contingência, o import resolveu para `meteorjson`.
- O `uv pip check` identificou três requisitos de `orjson` insatisfeitos na
  contingência e apenas o do GPT Researcher na migração direta. As duas
  divergências de `filelock` já estavam presentes no ambiente de referência.
  O pipeline completo, a qualificação Docker e o scan da nova imagem seguem
  pendentes.

## Etapa 1 — Inventário e seleção da candidata

- [x] Reusar o inventário e os ensaios preliminares enquanto os insumos
  forem os mesmos. Confirmar os imports e usos relevantes no ambiente
  candidato e na imagem, incluindo dependências opcionais exercitadas.
- [x] Fixar a combinação escolhida no lock. Confirmar procedência, licença e
  correções da wheel de `meteorjson` para CPython 3.12 e `linux/amd64`.
  Conferir o pacote do adaptador se a contingência for escolhida.
- [x] Registrar a consequência do requisito remanescente de `orjson` no
  `uv pip check` ou em consumidores de metadados, como
  `importlib.metadata.version("orjson")`. Corrigir as incompatibilidades
  atribuíveis à mudança ou documentar seu efeito concreto.

## Etapa 2 — Implementação e compatibilidade

- [x] Aplicar a combinação escolhida e a exclusão compatível com o
  `uv 0.9.30`. Confirmar que o ambiente de desenvolvimento e os dois
  `uv sync` do Dockerfile usam o mesmo lock e que o pacote original está
  ausente dos estágios relevantes. Preservar as bases pinadas, a normalização
  e os controles existentes.
- [x] Revisar a instalação direta de desenvolvimento com
  `uv tool install --from .`, documentada no [README](../../README.md).
  Esse comando resolve dependências em um ambiente próprio e pode
  reinstalar `orjson`. Validar esse caminho ou orientar o uso de
  `uv sync --locked` e do executável do ambiente do projeto.
  [Comportamento do `uv tool install`](https://github.com/astral-sh/uv/issues/17636).
- [x] Após qualquer `uv sync`, executar
  `uv run python scripts/patch_gpt_researcher.py`, conforme as instruções do
  projeto. Preservar também os patches e verificações de cancelamento aplicados
  pelo Dockerfile. Não mover pesquisas para o processo principal.
- [x] Confirmar no ambiente local e na imagem a ausência da distribuição e
  dos binários originais. Em processos novos do servidor e do worker,
  confirmar que a migração direta funciona com `meteorjson` e sem
  `import orjson`. Na contingência, confirmar que `import orjson` resolve
  para `meteorjson` nos pontos de entrada reais, com o hook carregado.
- [x] Exercitar os usos e opções relevantes das dependências, inclusive
  serialização e desserialização, tipos, erros e APIs especiais em uso.
  Acrescentar testes de regressão quando cobrirem uma mudança concreta
  no contrato de serialização ou na resolução de imports. Usar fixtures
  locais e dados sintéticos.
- [x] Se nenhuma variante qualificar, registrar a evidência e investigar
  alternativas mantidas, como `json` quando compatível, ou uma correção
  pontual nas dependências. Preservar scanners e gates. A migração direta
  qualificou; a contingência não foi usada.

## Etapa 3 — Qualificação da remediação

- [x] Executar `uv run pytest -q`, `uv run --with ruff ruff check .` e
  `uv run --with ruff ruff format --check .`. Verificar que a cobertura mínima
  continua sendo aplicada pelo comando canônico.
- [x] Construir candidata `linux/amd64` identificada pelo SHA e image ID e
  executar os probes Docker pertinentes à mudança: conformance stdio e smoke
  direto de release com fixture, incluindo pesquisa, relatório, contexto e
  fontes. Exercitar os caminhos que usam as dependências HTTP atualizadas
  quando a migração direta for escolhida. Usar os probes existentes de
  timeout/cancelamento se a alteração afetar inicialização ou comportamento
  dos workers. Usar segredos sintéticos. Provedor real exige opt-in de Bill.
- [x] Executar scan de vulnerabilidades de OS e bibliotecas incluindo achados
  sem correção. Registrar versão do Trivy e data do banco, SHA de origem,
  image ID, comando e relatório. Confirmar os CVEs de `orjson` e a distribuição
  original ausentes. Incluir as novas dependências HTTP na avaliação e
  tratar todos os HIGH/CRITICAL restantes. Se não houver correção disponível,
  apresentar os achados e alternativas a Bill, mantendo o gate. Executar o
  gate de publicação no próprio artefato de release.
- [x] Avaliar os IDs ainda não registrados no VEX da CI com base no scan
  vigente e registrar decisões fundamentadas quando cabíveis. O verificador
  `scripts/check_trivy_findings.py` compara IDs em todas as severidades; ele
  não valida status nem vínculo com imagem. Preservar o controle existente e
  não usar o VEX para contornar o gate de zero HIGH/CRITICAL.
- [ ] Corrigir eventuais falhas de CI pertinentes e obter resultado verde para
  o SHA exato no remoto canônico, quando a publicação for retomada. Investigar
  a falha anterior de inicialização do job Docker com os logs disponíveis;
  não presumir sua causa. Reusar provas válidas quando seus insumos não mudarem.
  Os logs desse job não estavam disponíveis localmente; a causa não foi
  presumida. O resultado remoto continua pendente da retomada da publicação.

## Etapa 4 — Encerramento e retorno à publicação

- [x] Registrar uma evidência concisa da implementação, versões, testes, scan,
  limitações e caminho de migração futura; manter este plano como referência da
  decisão e vincular a evidência sem duplicar o relatório completo.
- [x] Confirmar que a candidata não contém o `orjson` vulnerável, que a
  compatibilidade foi comprovada nos caminhos exercitados e que o scan e os
  testes aplicáveis passaram. Documentar riscos ou bloqueios ainda abertos.
- [x] Retornar ao [plano de distribuição](2026-12-28-distribuicao-docker-hub-e-catalogo.md#etapa-2--candidata-e-publicação-por-tag)
  para fechar o SHA limpo, a CI, o registry, as tags e os gates do próprio
  artefato de release. Não considerar a remediação, por si só, publicação ou
  homologação da imagem. O retorno aponta a evidência; as tarefas de
  publicação permanecem abertas.
- [ ] Acompanhar a remoção do requisito de `orjson` nos metadados upstream
  do GPT Researcher. Retirar a exclusão do `uv` quando a dependência deixar
  de ser exigida e verificar a resolução pelos caminhos de instalação.
- [ ] Preparar a saída de `meteorjson` antes de **31 de maio de 2027**,
  quando termina o compromisso de correções da Trail of Bits. Acompanhar
  as alternativas adotadas pelas dependências, ou uma continuidade de
  manutenção confirmada. Reavaliar antes se surgirem novas vulnerabilidades
  ou se mudar a exposição.
  [Compromisso de suporte da Trail of Bits](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/).
