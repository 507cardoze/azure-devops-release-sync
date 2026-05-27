#!/usr/bin/env python3
"""
Azure DevOps Release Pipeline Sync Tool
Syncs tasks y variable groups de un release fuente (ejemplo) a un release target.

Uso:
  python3 sync_release_pipeline.py \
    --source 100 \
    --target 200 \
    --org my-org \
    --project "My Project" \
    --pat YOUR_PAT \
    [--ext-from .yml --ext-to .yaml] \
    [--skip-tasks] \
    [--skip-vgroups]

Variables de entorno (alternativa a flags):
  AZURE_DEVOPS_PAT
  AZURE_DEVOPS_ORG
  AZURE_DEVOPS_PROJECT
"""

import argparse
import base64
import copy
import json
import sys
import urllib.error
import urllib.request
from urllib.parse import quote


# ---------------------------------------------------------------------------
# HTTP helpers
# ---------------------------------------------------------------------------

def _auth_header(pat: str) -> str:
    encoded = base64.b64encode(f":{pat}".encode()).decode()
    return f"Basic {encoded}"


def _request(method: str, url: str, pat: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={
            "Authorization": _auth_header(pat),
            "Content-Type": "application/json",
        },
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read())
    except urllib.error.HTTPError as e:
        body_text = e.read().decode()
        try:
            err = json.loads(body_text)
            msg = err.get("message") or body_text[:400]
        except Exception:
            msg = body_text[:400]
        print(f"  HTTP {e.code}: {msg}", file=sys.stderr)
        sys.exit(1)


def get_definition(org: str, project: str, def_id: int, pat: str) -> dict:
    url = (
        f"https://vsrm.dev.azure.com/{org}/{quote(project)}"
        f"/_apis/release/definitions/{def_id}?api-version=7.1"
    )
    return _request("GET", url, pat)


def put_definition(org: str, project: str, def_id: int, definition: dict, pat: str) -> dict:
    url = (
        f"https://vsrm.dev.azure.com/{org}/{quote(project)}"
        f"/_apis/release/definitions/{def_id}?api-version=7.1"
    )
    return _request("PUT", url, pat, body=definition)


# ---------------------------------------------------------------------------
# Variable groups sync
# ---------------------------------------------------------------------------

VG_MAP_BY_STAGE_NAME = {
    "INT-SCAN-IAC":           [818, 812],
    "INT-DEPLOY":             [818, 812],
    "INT-DEPLOY-DR":          [812, 772],
    "QA-SCAN-IAC":            [818, 813],
    "QA-DEPLOY":              [818, 813],
    "QA-DEPLOY-DR":           [772, 813],
    "QA-ACCEPT-TEST":         [813],
    "QA-FUNC-E2E-TEST":       [813],
    "QA-PERF-E2E-TEST":       [813],
    "APPROV-LEAD":            [814],
    "PROD-SCAN-IAC":          [818, 814],
    "PROD-DEPLOY":            [818, 814],
    "POST-DEPLOY-VALIDATION": [814],
    "VERSIONING":             [814],
    "APPROV-LEAD-ROLLBACK":   [814],
    "ROLLBACK":               [818, 814],
    "PROD-DEPLOY-DR":         [772, 814],
}


def sync_variable_groups(source: dict, target: dict) -> list[str]:
    """Reemplaza variable groups del target usando los del source como referencia."""
    log = []

    # Nivel definicion
    old = target.get("variableGroups", [])
    new = source.get("variableGroups", [])
    target["variableGroups"] = new
    log.append(f"  [definicion] VGs: {old} → {new}")

    # Nivel stage — derivar mapa dinámico desde source
    ex_vg_by_stage = {}
    for env in source.get("environments", []):
        ex_vg_by_stage[env["name"]] = env.get("variableGroups", [])

    for env in target.get("environments", []):
        name = env["name"]
        if name in ex_vg_by_stage:
            old_vgs = env.get("variableGroups", [])
            new_vgs = ex_vg_by_stage[name]
            env["variableGroups"] = new_vgs
            log.append(f"  [{name}] VGs: {old_vgs} → {new_vgs}")
        else:
            log.append(f"  [{name}] VGs: sin cambio (stage no existe en source)")

    return log


# ---------------------------------------------------------------------------
# Tasks sync
# ---------------------------------------------------------------------------

def apply_ext_substitution(tasks: list[dict], ext_from: str, ext_to: str) -> list[dict]:
    result = copy.deepcopy(tasks)
    for task in result:
        for k, v in task.get("inputs", {}).items():
            if isinstance(v, str) and ext_from in v:
                task["inputs"][k] = v.replace(ext_from, ext_to)
    return result


def sync_tasks(source: dict, target: dict, ext_from: str, ext_to: str) -> list[str]:
    """Reemplaza workflowTasks de cada stage del target con los del source."""
    log = []
    ex_envs = {e["name"]: e for e in source.get("environments", [])}

    for env in target.get("environments", []):
        name = env["name"]
        ex_env = ex_envs.get(name)

        if not ex_env:
            log.append(f"  [{name}] sin cambio (no existe en source)")
            continue

        tg_phases = env.get("deployPhases", [])
        ex_phases = ex_env.get("deployPhases", [])

        for i, ex_phase in enumerate(ex_phases):
            ex_tasks = apply_ext_substitution(
                ex_phase.get("workflowTasks", []), ext_from, ext_to
            )
            task_names = [t["name"] for t in ex_tasks]

            if i < len(tg_phases):
                old_names = [t["name"] for t in tg_phases[i].get("workflowTasks", [])]
                tg_phases[i]["workflowTasks"] = ex_tasks
                log.append(f"  [{name}] ph{i+1}: {old_names} → {task_names}")
            else:
                new_phase = copy.deepcopy(ex_phase)
                new_phase["workflowTasks"] = ex_tasks
                tg_phases.append(new_phase)
                log.append(f"  [{name}] ph{i+1} NUEVA: {task_names}")

        # Eliminar phases sobrantes del target
        while len(tg_phases) > len(ex_phases):
            removed = tg_phases.pop()
            log.append(f"  [{name}] eliminado phase extra: {[t['name'] for t in removed.get('workflowTasks', [])]}")

        env["deployPhases"] = tg_phases

    return log


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

def parse_args():
    parser = argparse.ArgumentParser(
        description="Sync Azure DevOps release pipeline tasks/VGs from source to target"
    )
    parser.add_argument("--source", type=int, required=True, help="ID del release de ejemplo")
    parser.add_argument("--target", type=int, required=True, help="ID del release a actualizar")
    parser.add_argument("--org", default=None, help="Organización Azure DevOps (o usar AZURE_DEVOPS_ORG)")
    parser.add_argument("--project", default=None, help="Nombre del proyecto (o usar AZURE_DEVOPS_PROJECT)")
    parser.add_argument("--pat", default=None, help="Personal Access Token (o usar AZURE_DEVOPS_PAT)")
    parser.add_argument("--ext-from", default=".yml", help="Extensión a reemplazar (default: .yml)")
    parser.add_argument("--ext-to", default=".yaml", help="Nueva extensión (default: .yaml)")
    parser.add_argument("--skip-tasks", action="store_true", help="No sincronizar tasks")
    parser.add_argument("--skip-vgroups", action="store_true", help="No sincronizar variable groups")
    parser.add_argument("--dry-run", action="store_true", help="Mostrar cambios sin aplicar")
    return parser.parse_args()


def main():
    args = parse_args()

    import os
    pat = args.pat or os.environ.get("AZURE_DEVOPS_PAT")
    if not pat:
        print("Error: PAT requerido (--pat o variable AZURE_DEVOPS_PAT)", file=sys.stderr)
        sys.exit(1)

    org = args.org or os.environ.get("AZURE_DEVOPS_ORG")
    if not org:
        print("Error: org requerido (--org o variable AZURE_DEVOPS_ORG)", file=sys.stderr)
        sys.exit(1)

    project = args.project or os.environ.get("AZURE_DEVOPS_PROJECT")
    if not project:
        print("Error: project requerido (--project o variable AZURE_DEVOPS_PROJECT)", file=sys.stderr)
        sys.exit(1)

    print(f"Leyendo source [{args.source}]...")
    source = get_definition(org, project, args.source, pat)
    print(f"  {source['name']} (rev {source['revision']})")

    print(f"\nLeyendo target [{args.target}]...")
    target = get_definition(org, project, args.target, pat)
    print(f"  {target['name']} (rev {target['revision']})")

    if not args.skip_vgroups:
        print("\n[Variable Groups]")
        logs = sync_variable_groups(source, target)
        for l in logs:
            print(l)

    if not args.skip_tasks:
        print(f"\n[Tasks] (sustitución: '{args.ext_from}' → '{args.ext_to}')")
        logs = sync_tasks(source, target, args.ext_from, args.ext_to)
        for l in logs:
            print(l)

    if args.dry_run:
        print("\n[DRY RUN] No se aplicaron cambios.")
        return

    print(f"\nAplicando PUT a [{args.target}]...")
    result = put_definition(org, project, args.target, target, pat)
    print(f"  OK — Revision: {result['revision']} | Modificado: {result['modifiedOn']}")

    if args.dry_run:
        print("\n[DRY RUN] No se aplicaron cambios.")
        return

    print(f"\nAplicando PUT a [{args.target}]...")
    result = put_definition(args.org, args.project, args.target, target, pat)
    print(f"  OK — Revision: {result['revision']} | Modificado: {result['modifiedOn']}")


if __name__ == "__main__":
    main()
