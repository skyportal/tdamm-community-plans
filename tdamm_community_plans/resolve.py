"""Template and JSON ``$ref`` resolution for composable TDAMM observing plans.

Allows plans in ``plans/`` to reference reusable step or strategy templates in
``templates/`` (for example shared Rubin GRB Night 0/1 or GW Gold/Silver/Bronze
cadences) and override only the fields that differ per science case.
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
_PACKAGE_DATA_ROOT = Path(__file__).resolve().parent / "_data"
TEMPLATES_ROOT = (
    REPO_ROOT / "templates"
    if (REPO_ROOT / "templates").is_dir()
    else _PACKAGE_DATA_ROOT / "templates"
)

# Metadata keys allowed inside template files that are stripped when expanded
# into a concrete observing plan so strict schemas (additionalProperties: false)
# remain clean.
TEMPLATE_META_KEYS = frozenset(
    {"$schema", "$id", "$comment", "template_id", "template_description"}
)


class TemplateResolutionError(ValueError):
    """Raised when a ``$ref`` template cannot be located, parsed, or resolved."""


def _deep_merge(base: Any, override: Any) -> Any:
    """Recursively merge ``override`` onto ``base`` without mutating inputs."""
    if isinstance(base, dict) and isinstance(override, dict):
        merged = copy.deepcopy(base)
        unset_keys = override.get("$unset")
        if unset_keys is not None:
            if not isinstance(unset_keys, list) or not all(
                isinstance(k, str) for k in unset_keys
            ):
                raise TemplateResolutionError("'$unset' must be a list of property names")
            for k in unset_keys:
                merged.pop(k, None)
        for key, val in override.items():
            if key == "$unset":
                continue
            if key in merged and isinstance(merged[key], dict) and isinstance(val, dict):
                merged[key] = _deep_merge(merged[key], val)
            else:
                merged[key] = copy.deepcopy(val)
        return merged
    return copy.deepcopy(override)


def _resolve_pointer(doc: Any, fragment: str, ref: str) -> Any:
    """Resolve an RFC 6901 JSON Pointer fragment (e.g. ``/night0``)."""
    if not fragment:
        return doc
    if not fragment.startswith("/"):
        raise TemplateResolutionError(
            f"Unsupported JSON Pointer fragment in $ref '{ref}' (expected '#/path')"
        )
    current = doc
    for raw_part in fragment.lstrip("/").split("/"):
        part = raw_part.replace("~1", "/").replace("~0", "~")
        if isinstance(current, dict):
            if part not in current:
                raise TemplateResolutionError(
                    f"JSON Pointer segment '{part}' not found in $ref '{ref}'"
                )
            current = current[part]
        elif isinstance(current, list):
            try:
                idx = int(part)
                current = current[idx]
            except (ValueError, IndexError) as exc:
                raise TemplateResolutionError(
                    f"Invalid array index '{part}' in $ref '{ref}'"
                ) from exc
        else:
            raise TemplateResolutionError(
                f"Cannot traverse into scalar at '{part}' in $ref '{ref}'"
            )
    return current


def _locate_ref_file(
    file_part: str,
    *,
    base_dir: Path | None,
    templates_root: Path,
) -> Path:
    """Locate the target JSON file for a ``$ref`` path."""
    if file_part.startswith(("http://", "https://")):
        raise TemplateResolutionError(
            f"Remote HTTP(S) $ref '{file_part}' is not supported; use local relative or templates/ paths"
        )
    candidates: list[Path] = []
    rel = Path(file_part)
    if rel.is_absolute():
        candidates.append(rel)
    else:
        if base_dir is not None:
            candidates.append((base_dir / rel).resolve())
        if file_part.startswith("templates/"):
            suffix = file_part.removeprefix("templates/")
            candidates.append((templates_root / suffix).resolve())
        else:
            candidates.append((templates_root / rel).resolve())
            candidates.append((REPO_ROOT / rel).resolve())

    for cand in candidates:
        if cand.is_file():
            return cand
    raise TemplateResolutionError(
        f"Referenced template '{file_part}' not found (searched: {', '.join(str(c) for c in candidates)})"
    )


def _resolve_node(
    node: Any,
    *,
    base_dir: Path | None,
    templates_root: Path,
    seen: frozenset[tuple[Path, str]],
) -> Any:
    if isinstance(node, list):
        return [
            _resolve_node(item, base_dir=base_dir, templates_root=templates_root, seen=seen)
            for item in node
        ]
    if not isinstance(node, dict):
        return copy.deepcopy(node)

    if "$ref" in node:
        ref = node["$ref"]
        if not isinstance(ref, str) or not ref.strip():
            raise TemplateResolutionError("'$ref' must be a non-empty string")
        if "#" in ref:
            file_part, fragment = ref.split("#", 1)
        else:
            file_part, fragment = ref, ""
        if not file_part:
            raise TemplateResolutionError(
                f"Document-internal $ref '{ref}' requires a template file path"
            )
        target_path = _locate_ref_file(
            file_part, base_dir=base_dir, templates_root=templates_root
        )
        cycle_key = (target_path, fragment)
        if cycle_key in seen:
            raise TemplateResolutionError(
                f"Cyclic $ref detected involving '{ref}' ({target_path})"
            )
        try:
            raw_doc = json.loads(target_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise TemplateResolutionError(
                f"Failed to read template '{ref}' ({target_path}): {exc}"
            ) from exc

        target_node = _resolve_pointer(raw_doc, fragment, ref)
        resolved_base = _resolve_node(
            target_node,
            base_dir=target_path.parent,
            templates_root=templates_root,
            seen=seen | {cycle_key},
        )
        if isinstance(resolved_base, dict):
            resolved_base = {
                k: v for k, v in resolved_base.items() if k not in TEMPLATE_META_KEYS
            }

        overrides = {
            k: _resolve_node(v, base_dir=base_dir, templates_root=templates_root, seen=seen)
            for k, v in node.items()
            if k != "$ref"
        }
        if not overrides:
            return resolved_base
        if not isinstance(resolved_base, dict):
            raise TemplateResolutionError(
                f"Cannot merge override keys {sorted(overrides)} onto non-object $ref '{ref}'"
            )
        return _deep_merge(resolved_base, overrides)

    return {
        k: _resolve_node(v, base_dir=base_dir, templates_root=templates_root, seen=seen)
        for k, v in node.items()
    }


def resolve_plan(
    plan: dict[str, Any],
    *,
    base_dir: Path | None = None,
    templates_root: Path = TEMPLATES_ROOT,
) -> dict[str, Any]:
    """Expand all ``$ref`` templates in a plan dict, deep-merging local overrides."""
    resolved = _resolve_node(
        plan,
        base_dir=base_dir,
        templates_root=templates_root,
        seen=frozenset(),
    )
    if not isinstance(resolved, dict):
        raise TemplateResolutionError("Resolved plan root must be a JSON object")
    return resolved


def load_plan(
    path: Path | str,
    *,
    resolve: bool = True,
    templates_root: Path = TEMPLATES_ROOT,
) -> dict[str, Any]:
    """Read a plan JSON file and optionally resolve any ``$ref`` templates."""
    plan_path = Path(path)
    raw = json.loads(plan_path.read_text(encoding="utf-8"))
    if not resolve:
        return raw
    return resolve_plan(raw, base_dir=plan_path.parent, templates_root=templates_root)


def collect_template_refs(raw_plan: dict[str, Any]) -> dict[str, str]:
    """Return a mapping of step key (or index) -> ``$ref`` string for raw plans."""
    refs: dict[str, str] = {}
    for idx, step in enumerate(raw_plan.get("steps") or []):
        if isinstance(step, dict) and isinstance(step.get("$ref"), str):
            key = str(step.get("key") or f"steps[{idx}]")
            refs[key] = step["$ref"]
    return refs


def discover_template_paths(paths: list[Path] | None = None) -> list[Path]:
    """Discover all template JSON files under ``templates/``."""
    inputs = paths if paths else [TEMPLATES_ROOT]
    found: list[Path] = []
    seen: set[Path] = set()
    for p in inputs:
        if not p.exists():
            continue
        candidates = sorted(p.rglob("*.json")) if p.is_dir() else [p]
        for cand in candidates:
            key = cand.resolve()
            if key not in seen:
                seen.add(key)
                found.append(cand)
    return found


def main(argv: list[str] | None = None) -> int:
    from .validate import PLANS_ROOT, discover_plan_paths

    parser = argparse.ArgumentParser(
        description="Resolve $ref strategy templates in TDAMM observing plans into flat standalone JSON."
    )
    parser.add_argument(
        "plans",
        nargs="*",
        type=Path,
        help="Plan file(s) or directory (default: plans/).",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Write resolved JSON files into this directory (preserving subfolders under plans/).",
    )
    parser.add_argument(
        "--templates-root",
        type=Path,
        default=TEMPLATES_ROOT,
        help="Override path to templates/ directory.",
    )
    args = parser.parse_args(argv)
    plan_paths = discover_plan_paths(args.plans)

    if args.output_dir is None:
        if len(plan_paths) != 1:
            parser.error("Pass a single plan file when printing to stdout, or specify --output-dir.")
        resolved = load_plan(plan_paths[0], resolve=True, templates_root=args.templates_root)
        print(json.dumps(resolved, indent=2))
        return 0

    args.output_dir.mkdir(parents=True, exist_ok=True)
    base_root = (args.plans[0] if len(args.plans) == 1 and args.plans[0].is_dir() else PLANS_ROOT).resolve()
    for p in plan_paths:
        resolved = load_plan(p, resolve=True, templates_root=args.templates_root)
        try:
            rel = p.resolve().relative_to(base_root)
        except ValueError:
            rel = Path(p.name)
        out_path = args.output_dir / rel
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(resolved, indent=2) + "\n", encoding="utf-8")
        print(f"RESOLVED {out_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
