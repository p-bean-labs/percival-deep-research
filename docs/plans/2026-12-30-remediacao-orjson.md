# Deep Research — Remediação de `orjson`

**Data:** 2026-12-30 · **Estado:** planejado · **Prioridade:** anterior à publicação da imagem

## Objetivo e contexto

Eliminar da candidata os achados conhecidos de `orjson`, preservando o gate de
zero HIGH/CRITICAL e o comportamento do servidor. Concluir esta remediação antes
de retomar a qualificação e a publicação por tag no
[plano de distribuição](2026-12-28-distribuicao-docker-hub-e-catalogo.md#etapa-2--candidata-e-publicação-por-tag).
Este plano não autoriza criar tag, publicar imagem ou utilizar credenciais reais.

A [evidência da candidata](../security/2026-12-30-release-preparation.md)
registra `orjson 3.11.9`, os achados CVE-2026-120506 (CRITICAL) e
CVE-2026-111182 (HIGH), o scanner e o image ID. Essa imagem foi construída de
checkout modificado e não representa o SHA final de publicação. O scan completo
também contém achados de outras severidades; não assumir que estes dois IDs
esgotam a avaliação de segurança.

`gpt-researcher`, `langgraph-sdk` e `langsmith` dependem de `orjson`; há imports
em código de terceiros. A presença da biblioteca é comprovada, mas a exploração
das falhas no perfil do servidor não foi demonstrada. A solução deve alcançar
os processos do servidor e dos workers, inclusive imports indiretos. O worker
isolado e os envelopes ou avisos para conteúdo externo devem ser preservados.

## Direção técnica

Adotar **`meteorjson` com seu extra de compatibilidade `orjson` como candidata
transitória**, desde que os testes comprovem compatibilidade, substituição real
e atendimento dos controles. A documentação do projeto indica instalar
`meteorjson[orjson]` e excluir `orjson` da resolução do `uv`. O fork declara
corrigir as falhas e manter compatibilidade com a API de `orjson 3.13`; isso
não prova, por si só, compatibilidade com todas as nossas dependências.

A solução de longo prazo é retirar a necessidade desse adaptador, acompanhando
as dependências e avaliando alternativas mantidas como o módulo `json`, quando
compatíveis. A Trail of Bits anuncia suporte de segurança ao fork até
**31 de maio de 2027**; revisar a situação antes dessa data. Não fazer downgrade
de `orjson` como correção: versões anteriores também podem ser vulneráveis.

Fontes: [divulgação da Trail of Bits](https://blog.trailofbits.com/2026/12/10/unpatched-critical-vulnerabilities-in-orjson/) ·
[meteorjson no PyPI: compatibilidade e configuração do uv](https://pypi.org/project/meteorjson/) ·
[aviso CVE-2026-111182](https://github.com/advisories/GHSA-8w9h-qcf8-jg86).
Há divergência entre fontes na atribuição de IDs a falhas de serialização;
verificar a cobertura das falhas em arrays aninhados e NumPy, além da troca de
chaves e das demais correções relevantes, sem tratar uma mudança de nome de
pacote como prova de correção.

## Etapa 1 — Inventário e seleção da candidata

- [ ] Confirmar no lock e na imagem quais distribuições exigem `orjson`, suas
  restrições de versão, imports e usos relevantes. Distinguir dependência
  declarada de caminho efetivamente executado; não afirmar ausência de risco
  apenas porque um caminho não apareceu no smoke.
- [ ] Verificar versão disponível do `meteorjson`, procedência, licença,
  artefatos para Python 3.12 e `linux/amd64`, dependências do extra e correções
  documentadas. Fixar a versão escolhida no lock e registrar as fontes e a
  data da consulta. Confirmar a configuração suportada pelo `uv` do projeto.
- [ ] Identificar consequências de excluir uma dependência declarada por
  terceiros, incluindo verificações de metadados como `pip check` e qualquer
  uso de `importlib.metadata.version("orjson")`. Resolver incompatibilidades
  observadas ou documentar sua consequência real; não mascarar falhas.

## Etapa 2 — Implementação e compatibilidade

- [ ] Adicionar `meteorjson[orjson]` e excluir a distribuição upstream
  `orjson` pela interface suportada do `uv`; atualizar `uv.lock` de modo
  reproduzível. Garantir que tanto o ambiente de desenvolvimento quanto os
  dois `uv sync` do Dockerfile recebam a mesma solução, sem instalar o pacote
  vulnerável em estágio ou imagem final relevante. Preservar as bases pinadas,
  a normalização e os controles de build existentes.
- [ ] Após qualquer `uv sync`, executar
  `uv run python scripts/patch_gpt_researcher.py`, conforme as instruções do
  projeto. Preservar também os patches e verificações de cancelamento aplicados
  pelo Dockerfile. Não mover pesquisas para o processo principal.
- [ ] Verificar em processos Python novos, no ambiente local e na imagem, que
  `import orjson` resolve para a implementação compatível esperada e que a
  distribuição e os binários originais não estão presentes. Cobrir o caminho de
  inicialização efetivamente usado pelo servidor e pelo worker; imports já
  carregados ou opções que desativem o carregamento do hook podem invalidar a
  substituição. Não inferir segurança apenas de metadados ou do nome importado.
- [ ] Exercitar os usos e opções relevantes das dependências, inclusive
  serialização e desserialização, tipos/erros e APIs especiais efetivamente
  usadas. Acrescentar teste de regressão para as falhas corrigidas e para a
  resolução do import quando esses testes demonstrarem o comportamento de
  segurança, sem depender de credenciais externas.
- [ ] Se o adaptador falhar ou não houver solução segura, interromper essa
  abordagem, registrar a evidência e investigar migração das dependências para
  alternativas mantidas ou um patch próprio. Não enfraquecer scanners nem
  gates para fazer a candidata passar.

## Etapa 3 — Qualificação da remediação

- [ ] Executar `uv run pytest -q`, `uv run --with ruff ruff check .` e
  `uv run --with ruff ruff format --check .`. Verificar que a cobertura mínima
  continua sendo aplicada pelo comando canônico.
- [ ] Construir candidata `linux/amd64` identificada pelo SHA e image ID e
  executar os probes Docker pertinentes à mudança: conformance stdio e smoke
  direto de release com fixture, incluindo pesquisa, relatório, contexto e
  fontes; usar os probes existentes de timeout/cancelamento se a alteração
  afetar inicialização ou comportamento dos workers. Usar apenas segredos
  sintéticos; provedor real exige opt-in específico de Bill.
- [ ] Executar scan de vulnerabilidades de OS e bibliotecas incluindo achados
  sem correção. Registrar versão do Trivy e data do banco, SHA de origem,
  image ID, comando e relatório. Confirmar os CVEs de `orjson` e a distribuição
  original ausentes, e avaliar todos os HIGH/CRITICAL restantes. Se não houver
  correção disponível, apresentar os achados e alternativas a Bill, mantendo o
  gate. O scan local não substitui o gate da imagem de release.
- [ ] Avaliar os IDs ainda não registrados no VEX da CI com base no scan
  vigente e registrar decisões fundamentadas quando cabíveis. O verificador
  `scripts/check_trivy_findings.py` compara IDs em todas as severidades; ele
  não valida status nem vínculo com imagem. Preservar o controle existente e
  não usar o VEX para contornar o gate de zero HIGH/CRITICAL.
- [ ] Corrigir eventuais falhas de CI pertinentes e obter resultado verde para
  o SHA exato no remoto canônico, quando a publicação for retomada. Investigar
  a falha anterior de inicialização do job Docker com os logs disponíveis;
  não presumir sua causa. Reusar provas válidas quando seus insumos não mudarem.

## Etapa 4 — Encerramento e retorno à publicação

- [ ] Registrar uma evidência concisa da implementação, versões, testes, scan,
  limitações e caminho de migração futura; manter este plano como referência da
  decisão e vincular a evidência sem duplicar o relatório completo.
- [ ] Confirmar que a candidata não contém o `orjson` vulnerável, que a
  compatibilidade foi comprovada nos caminhos exercitados e que o scan e os
  testes aplicáveis passaram. Documentar riscos ou bloqueios ainda abertos.
- [ ] Retornar ao [plano de distribuição](2026-12-28-distribuicao-docker-hub-e-catalogo.md#etapa-2--candidata-e-publicação-por-tag)
  para fechar o SHA limpo, a CI, o registry, as tags e os gates do próprio
  artefato de release. Não considerar a remediação, por si só, publicação ou
  homologação da imagem.
- [ ] Antes de 31 de maio de 2027, reavaliar suporte do `meteorjson`, a situação
  upstream e a substituição definitiva do adaptador. Reexaminar antes se mudar
  a exposição, surgirem novas vulnerabilidades ou uma alternativa sustentável.
