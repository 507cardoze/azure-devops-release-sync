#!/bin/bash
# ============================================================
# install-skill.sh — Instala el skill /sync-release en Claude Code
# ============================================================
# Uso: bash install-skill.sh
# ============================================================

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_SRC="$SCRIPT_DIR/sync-release.skill.md"
COMMANDS_DIR="$HOME/.claude/commands"
SKILL_DST="$COMMANDS_DIR/sync-release.md"

echo "╔══════════════════════════════════════════╗"
echo "║   Instalador del skill /sync-release     ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# 1. Verificar que el archivo fuente existe
if [ ! -f "$SKILL_SRC" ]; then
  echo "❌ No se encontró: $SKILL_SRC"
  exit 1
fi

# 2. Crear directorio si no existe
if [ ! -d "$COMMANDS_DIR" ]; then
  echo "📁 Creando $COMMANDS_DIR ..."
  mkdir -p "$COMMANDS_DIR"
fi

# 3. Copiar skill
cp "$SKILL_SRC" "$SKILL_DST"
echo "✅ Skill instalado en: $SKILL_DST"

# 4. Verificar script Python
SCRIPT_PY="$SCRIPT_DIR/sync_release_pipeline.py"
if [ -f "$SCRIPT_PY" ]; then
  echo "✅ Script Python: $SCRIPT_PY"
else
  echo "⚠️  sync_release_pipeline.py no encontrado junto al instalador."
  echo "   El skill lo buscará con 'find' en el primer uso."
fi

echo ""
echo "──────────────────────────────────────────────────────"
echo "PRÓXIMO PASO: Reinicia Claude Code para activar /sync-release"
echo ""
echo "USO:"
echo "  /sync-release --source <ID_EJEMPLO> --target <ID_TARGET>"
echo "  /sync-release --source <ID> --target <ID> --dry-run"
echo "  /sync-release --source <ID> --target <ID> --skip-tasks"
echo ""
echo "OPCIONES:"
echo "  --org <ORG>         Organización Azure DevOps (o env AZURE_DEVOPS_ORG)"
echo "  --project <PROJ>    Proyecto Azure DevOps"
echo "  --pat <TOKEN>       PAT si no está guardado en memoria de Claude"
echo "  --skip-tasks        Solo sincroniza variable groups"
echo "  --skip-vgroups      Solo sincroniza tasks"
echo "  --dry-run           Ver cambios sin aplicar"
echo "──────────────────────────────────────────────────────"
