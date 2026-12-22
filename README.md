# geoserver-assistant

Repositório do plugin Claude [`geoserver-assistant`](geoserver-assistant/README.md): skills e subagentes para implantar, configurar, estilizar, proteger, otimizar, depurar e contribuir com o GeoServer 2.27, 2.28 e 3.x.

Complementa o [`geonode-assistant`](https://github.com/nds-cprm/claude-geonode-assistant), mas funciona sozinho.

## Estrutura

```
geoserver-assistant/
├── .claude-plugin/plugin.json   # nome, versão, descrição
├── README.md                    # documentação do plugin
├── agents/                      # subagentes
└── skills/                      # skills
```

## Gerar o pacote

```bash
./build.sh        # → dist/geoserver-assistant-<versão>.zip
```

A versão vem de `geoserver-assistant/.claude-plugin/plugin.json`; incremente-a antes de gerar um novo pacote. Os zips não são versionados.

## Publicar uma release

O workflow [`.github/workflows/release.yml`](.github/workflows/release.yml) roda o `./build.sh` no GitHub Actions:

- **Pull requests e execução manual** (aba Actions → "Build e release do plugin" → *Run workflow*): confere o `plugin.json` e o frontmatter das skills e dos agentes, gera o zip e o guarda como artefato da execução.
- **Tag `v<versão>`**: faz o mesmo, confere se a tag bate com a versão do `plugin.json` e publica o zip numa [release](https://github.com/nds-cprm/claude-geoserver-assistant/releases), com notas geradas a partir dos PRs.

Para lançar uma versão, incremente `version` no `plugin.json`, integre na `main` e crie a tag:

```bash
git tag v0.1.0
git push origin v0.1.0
```

## Instalar como skills globais

```bash
./install-global.sh   # → ~/.claude/skills/<skill> e ~/.claude/agents/<agente>.md
```

Fora de um plugin não há `${CLAUDE_PLUGIN_ROOT}` nem o prefixo `geoserver-assistant:` nos agentes; o script ajusta isso nas cópias instaladas, sem alterar o repositório. Funciona no Linux e no macOS.
