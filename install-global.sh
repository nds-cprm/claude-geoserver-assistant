#!/usr/bin/env bash
# Instala as skills e os subagentes de um plugin deste repositório como
# skills/agentes globais do Claude Code (~/.claude/skills e ~/.claude/agents).
#
# Fora de um plugin não existe ${CLAUDE_PLUGIN_ROOT} nem o prefixo
# "<plugin>:" nos nomes dos agentes; as cópias instaladas são ajustadas:
#   ${CLAUDE_PLUGIN_ROOT}/skills/  ->  <CLAUDE_HOME>/skills/
#   <plugin>:<agente>             ->  <agente>
# O repositório não é alterado.
#
# Uso: ./install-global.sh [plugin]     # padrão: geoserver-assistant
#      CLAUDE_HOME=/outro/dir ./install-global.sh
set -euo pipefail
cd "$(dirname "$0")"

plugin="${1:-geoserver-assistant}"
plugin="${plugin%/}"
dest="${CLAUDE_HOME:-$HOME/.claude}"
[ -f "$plugin/.claude-plugin/plugin.json" ] || { echo "plugin não encontrado: $plugin" >&2; exit 1; }

mkdir -p "$dest/skills" "$dest/agents"

rewrite() {
  # Ajusta caminhos e nomes de agentes nos arquivos de texto instalados.
  find "$1" -type f \( -name '*.md' -o -name '*.sh' -o -name '*.py' \) -print0 |
    xargs -0 sed -i.bak \
      -e "s#\${CLAUDE_PLUGIN_ROOT}/skills/#$dest/skills/#g" \
      -e "s#\$CLAUDE_PLUGIN_ROOT/skills/#$dest/skills/#g" \
      -e "s#$plugin:\\(geoserver-[a-z-]*\\)#\\1#g"
  # -i.bak funciona no sed do GNU e no do macOS; remove as cópias geradas.
  if [ -d "$1" ]; then find "$1" -name '*.bak' -exec rm -f {} +; else rm -f "$1.bak"; fi
}

for skill in "$plugin"/skills/*/; do
  name="$(basename "$skill")"
  target="$dest/skills/$name"
  rm -rf "$target"
  cp -r "$skill" "$target"
  find "$target" \( -name '__pycache__' -o -name '*.pyc' \) -prune -exec rm -rf {} +
  rewrite "$target"
  echo "skill  $name -> $target"
done

if [ -d "$plugin/agents" ]; then
  for agent in "$plugin"/agents/*.md; do
    [ -f "$agent" ] || continue
    cp "$agent" "$dest/agents/"
    rewrite "$dest/agents/$(basename "$agent")"
    echo "agente $(basename "$agent" .md) -> $dest/agents/$(basename "$agent")"
  done
fi
