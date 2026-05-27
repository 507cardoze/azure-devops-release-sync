---
description: Sincroniza tasks y variable groups de un release pipeline de Azure DevOps (fuente) hacia otro (target), reemplazando la extensión .yml por .yaml donde corresponda.
argument-hint: --source <ID> --target <ID> [--dry-run] [--skip-tasks] [--skip-vgroups]
allowed-tools: Bash(python3:*), Bash(find:*), Bash(cat:*), Read
---

Sincroniza un release pipeline de Azure DevOps usando el script de sync.

## Pasos

1. Encuentra el script en el sistema:
```bash
find ~ -name "sync_release_pipeline.py" 2>/dev/null | head -1
```

2. Obtén el PAT de Azure DevOps:
   - Busca en los archivos de memoria del proyecto actual:
     ```bash
     find ~/.claude/projects -name "*.md" 2>/dev/null | xargs grep -l "PAT\|azure.*devops\|devops.*pat" 2>/dev/null | head -3
     ```
   - Lee el archivo encontrado y extrae el PAT
   - Si no hay PAT en memoria, pide al usuario que lo pase con `--pat <TOKEN>`

3. Parsea los argumentos del usuario: $ARGUMENTS
   - `--source <ID>` — ID del release de ejemplo (obligatorio)
   - `--target <ID>` — ID del release a actualizar (obligatorio)
   - `--pat <TOKEN>` — PAT de Azure DevOps (si no está en memoria)
   - `--org <ORG>` — Organización Azure DevOps (obligatorio si no está en env AZURE_DEVOPS_ORG)
   - `--project <PROJ>` — Proyecto Azure DevOps (obligatorio si no está en env AZURE_DEVOPS_PROJECT)
   - `--dry-run` — Muestra cambios sin aplicar
   - `--skip-tasks` — Solo sincroniza variable groups
   - `--skip-vgroups` — Solo sincroniza tasks
   - `--ext-from <ext>` — Extensión a reemplazar (default: .yml)
   - `--ext-to <ext>` — Extensión de destino (default: .yaml)

4. Ejecuta el script:
```bash
python3 <RUTA_SCRIPT> \
  --source <SOURCE_ID> \
  --target <TARGET_ID> \
  --org <ORG> \
  --project "<PROJECT>" \
  --pat <PAT> \
  <RESTO_DE_ARGUMENTOS>
```

5. Muestra al usuario:
   - Revisión nueva del release actualizado
   - Lista de stages modificados (tasks y/o VGs antes y después)
   - Si es `--dry-run`, indica claramente que no se aplicaron cambios
