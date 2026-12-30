# Artefatos do run que não foram baixados

O run [52854204811](https://github.com/p-bean-labs/percival-deep-research/actions/runs/52854204811)
publicou o digest `sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd`.
Os artefatos desse run não foram baixados: a API de artefatos responde HTTP 401
sem autenticação e o download dos logs responde HTTP 403 com
`Must have admin rights to Repository`. O `gh` desta máquina não está
autenticado.

| Artefato | ID | Conteúdo que ficou inacessível |
| --- | --- | --- |
| `release-evidence-b56612170b22d4d41168bb3304be1436685cd49f` | `18285010038` | `release-record.json`, `trivy-version.txt`, manifesto de build, SBOM, relatórios de scan e `image_id` do runner |
| `release-verification-b56612170b22d4d41168bb3304be1436685cd49f` | `18284452829` | `verify-record.json` do pull anônimo e do smoke do job `verify` |
| `docker-evidence-deep-research-b56612170b22d4d41168bb3304be1436685cd49f` | `18284520414` | artefato da CI com o `trivy.json` do build do SHA |

O que está nesta pasta **não** são cópias desses artefatos. São as leituras
independentes do mesmo digest, feitas nesta máquina: manifesto do registry e
enunciado da atestação em
[docs/security/release-evidence](../../../security/release-evidence-b56612170b22d4d41168bb3304be1436685cd49f/),
acquisição anônima e execução do perfil direto no Engine descartável. A data
do banco Trivy usada pelo job `publish` permanece desconhecida; o scan
complementar do mesmo digest, com Trivy 0.76.1 e banco v2 de 2026-12-30
19:15:57 UTC, está registrado na
[nota da release](../../../security/2026-12-30-release-3.1.2.md) e é
evidência própria, não o relatório do job.
