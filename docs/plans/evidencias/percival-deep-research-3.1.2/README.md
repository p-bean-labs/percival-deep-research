# Evidências de homologação da origem — Deep Research 3.1.2

Provas coletadas em 2026-12-30 na máquina do operador, sobre o digest
publicado `sha256:a5bc2bcbb1f8da32d16322d65a0f5541dd6a46672bd002aa0eed1b4c46af99cd`,
em Engine Linux descartável 29.10.1 com armazenamento `overlay2` criado
vazio, cliente Docker sem credenciais e aquisição anônima.

| Arquivo | Conteúdo |
| --- | --- |
| `engine-limpo-profile.txt` | Versão do Engine, armazenamento, contagem de imagens e configuração do cliente sem credenciais |
| `engine-limpo-pull.txt` | Aquisição anônima por `repo:tag@sha256:…` e identidade da imagem inspecionada |
| `engine-limpo-smoke.txt` | Probe de pipeline direto, conformidade stdio, medição de carga e superfície MCP |
| `engine-limpo-falhas.txt` | Falha fechada sem configuração, timeout, cancelamento, saturação de fila e sinais |
| `engine-limpo-contrato.json` | Ferramentas, prompts e resource template anunciados pelo digest |
| `controles-efetivos.txt` | Controles do contêiner em execução: usuário, raiz somente leitura, init, capabilities, tmpfs, mounts, rede e portas |
| `identidade-imagem.json` | Identidade da imagem com digest de manifesto e digest de configuração em campos separados |
| `artefatos-indisponiveis.md` | Artefatos do run que a API não entregou e o que ficou inacessível |

O segredo do ensaio é sintético, montado em arquivo temporário legível
por UID 1000 e exposto como bind individual somente leitura. Nenhum valor
de credencial, nem mesmo o sintético, aparece nos arquivos.

A narrativa está na
[ficha de origem](../../ficha-percival-deep-research-3.1.2.md) e os hashes
estão em [SHA256SUMS](SHA256SUMS).
