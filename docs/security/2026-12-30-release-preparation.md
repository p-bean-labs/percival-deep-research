# Candidata local 3.1.1 — preparação e scan

Em 2026-12-30, a imagem local `percival-deep-research:release-preparation`
foi construída em `linux/amd64` a partir do checkout **modificado** baseado
em `66e0b64fe812156f2067a47307856fd962d60ed3`; o label de revisão contém
esse SHA-base e não identifica todas as alterações locais. Esta evidência
não substitui a qualificação do SHA limpo nem a do artefato de publicação.
O image ID é `sha256:1a895a87c0d72089f3127653e0a9db60184f905c1f5e29734ae844fde54e1983`.
O build usou o lock atualizado e `SOURCE_DATE_EPOCH=0`, como o workflow
compartilhado; o teste de reproducibilidade da CI usa timestamps normalizados.

O smoke direto usou fixture e segredo sintéticos, bridge interna e a imagem
construída sem rebuild: versão MCP e label `3.1.1`, cinco ferramentas,
pesquisa rápida e aprofundada, contexto, fontes, relatório e leitura de
recurso passaram; nenhuma porta estava publicada. A suíte com dependências
atualizadas passou: 466 testes, 3 skips, 89,10% de cobertura; Ruff check e
format passaram.

Trivy **0.77.0**, banco v2 atualizado em **2026-12-30 13:14:57 UTC**,
analisou OS e bibliotecas com achados sem correção incluídos. O relatório
integral está em [JSON compactado](2026-12-30-release-preparation-trivy.json.gz)
(SHA-256 `c4321c0d0114b33e9659edf3b3454a9561eb084899a6dd63b349e1f10e68b3c7`).
Após atualizar `dnspython` 2.9.1 → 2.9.2, `pypdf` 6.21.4 → 7.4.2 e
`soupsieve` 2.9.1 → 4.1.6, restaram dois achados HIGH/CRITICAL:

| ID | Severidade | Pacote instalado | Correção informada pelo scanner |
| --- | --- | --- | --- |
| CVE-2026-120506 | CRITICAL | orjson 3.11.9 | nenhuma |
| CVE-2026-111182 | HIGH | orjson 3.11.9 | nenhuma |

`orjson` é exigido diretamente por `gpt-researcher` e por outras dependências.
Não foi demonstrada uma substituição segura. O verificador da CI também
identificou IDs ausentes do VEX histórico em várias severidades; deve-se
avaliá-los antes de atualizar o registro, sem presumir que o verificador
ateste exposição ou vínculo com a imagem. O gate definitivo usa Trivy 0.76.1
no próprio artefato do workflow compartilhado; este scan exploratório usa
0.77.0 e não prova o resultado desse gate. Não foi executado provedor real.
