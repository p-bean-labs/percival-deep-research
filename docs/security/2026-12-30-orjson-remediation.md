# Remediação de `orjson` — evidência local

Em 2026-12-30, a migração direta qualificou. A contingência
`meteorjson[orjson]` não foi necessária. A imagem local
`percival-deep-research:orjson-remediation` foi construída em
`linux/amd64` a partir do checkout limpo
`9edaff194d38342fdf9053a3ce011298003233f0`. O image ID é
`sha256:624b16449a327fef2902579258b6a8aa2b5f6960e995ed4b59a990ab016403ef`.
O label OCI de revisão contém esse SHA. Esta evidência não é publicação
nem homologação da imagem.

## Combinação

- `meteorjson` 3.13.0, `langgraph-sdk` 0.4.16 e `langsmith` 0.18.4.
- `gpt-researcher` permanece em 0.16.0.
- `exclude-dependencies = ["orjson"]` é a exclusão global aceita pelo
  `uv 0.9.30` do Dockerfile. A tabela escopada por pacote continua
  incompatível com essa versão e não foi usada.
- A resolução acrescentou `httpx2` 2.18.4, `httpcore2` 2.18.4 e
  `truststore` 0.10.5. `meteorjson-orjson` não entrou.
- Os dois `uv sync --frozen` do Dockerfile e o ambiente de desenvolvimento
  usam o mesmo lock. O `uv lock --check` do `uv 0.9.30` aceitou o lock.

A wheel `meteorjson-3.13.0-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl`
está no lock com SHA-256
`2cebda4463266ab9fa4cb7d6131412c4d3f3e99575a324b26e14648a8c7f196d`,
publicada no PyPI em 2026-12-09 por Trail of Bits. A licença declarada é
`MPL-2.0 AND (Apache-2.0 OR MIT)`. O changelog 3.13.0 cobre o fechamento
de arrays aninhados, a reserva de buffer para NumPy, chaves com hash
colidente e erros de serialização aninhada. O pacote original `orjson`
não tem correção publicada para os CVEs que bloqueavam a publicação.

## Compatibilidade

No ambiente local e na imagem, a distribuição e os caminhos `orjson*`
estão ausentes. `import orjson` falha. `meteorjson` 3.13.0 atende o
servidor e o worker. LangSmith e LangGraph SDK importam `meteorjson`;
o cliente HTTP de LangSmith usa `httpx2`.

`uv pip check` continua reportando `gpt-researcher` exigindo
`orjson>=3.10.18` e as duas divergências anteriores de `filelock`.
`importlib.metadata.version("orjson")` levanta `PackageNotFoundError`.
O requisito residual é só de metadados: as fontes Python de
`gpt-researcher` 0.16.0 não importam `orjson`.

`uv tool install --from .`, em um diretório de ferramentas isolado,
reinstalou `orjson` 3.13.0. O README orienta `uv sync --locked` e o
executável do ambiente do projeto. Esse comando de ferramenta não é
caminho de runtime remediado.

## Verificação

A suíte passou com 471 testes, 3 skips e 89,10% de cobertura. Ruff
check e format passaram. Os probes da imagem, com segredos sintéticos,
passaram: conformance stdio, smoke direto de release (versão 3.1.1,
cinco ferramentas, pesquisa, contexto, fontes e relatório) e timeout
do worker em 2,034 s para limite de 2 s. Não houve provedor real.

Trivy **0.76.1**, banco v2 atualizado em **2026-12-30 13:14:57 UTC**,
analisou OS e bibliotecas com achados sem correção incluídos. Comando:

```bash
docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
  -v /tmp/trivy-orjson-remediation:/output \
  aquasec/trivy:0.76.1 image --scanners vuln \
  --format json --output /output/trivy.json \
  percival-deep-research:orjson-remediation
```

O relatório está em [JSON compactado](2026-12-30-orjson-remediation-trivy.json.gz)
(SHA-256 `1be30cd80fbbe8d97f68373df3e2c0c3799cb546806343ae586d4affedeb0b3d`).
Não há HIGH/CRITICAL. Os CVEs de `orjson` e a distribuição original não
aparecem. `meteorjson`, `httpx2`, `httpcore2` e `truststore` não tiveram
achados neste scan. Restaram 7 MEDIUM e 25 LOW, em `filelock` 4.2.1,
`pillow` 13.0.0 e `opentelemetry-api` 1.45.1. O VEX histórico recebeu
esses IDs como `under_investigation`; isso não aceita o risco nem altera
o gate de zero HIGH/CRITICAL.

## Limites

A CI verde do SHA no remoto canônico fica para a retomada da publicação.
Os logs do job Docker anterior não estavam disponíveis localmente; a
causa não foi presumida. A exclusão de `orjson` sai quando o metadado
do GPT Researcher deixar de exigi-lo. A saída de `meteorjson` precisa
estar preparada antes de 31 de maio de 2027.
