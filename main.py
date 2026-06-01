#!/usr/bin/env python3
"""Generate a nested JSON tree of git diff line counts per file/directory.

Default output: JSON to stdout (or -o file).
With --html: a self-contained interactive HTML viewer (D3 treemap + rankings).
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path


RENAME_BRACE_RE = re.compile(r"\{([^{}]*) => ([^{}]*)\}")

HTML_TEMPLATE_PATH = Path(__file__).resolve().parent / "template.html"


def run_git(base_dir: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", "-C", str(base_dir), *args],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        msg = result.stderr.strip() or result.stdout.strip()
        raise RuntimeError(f"git {' '.join(args)} failed: {msg}")
    return result.stdout


def normalize_rename(path: str) -> str:
    """Resolve rename notation `dir/{old => new}/file` to the new path."""
    new_path = RENAME_BRACE_RE.sub(lambda m: m.group(2), path)
    return re.sub(r"/+", "/", new_path).strip("/")


def parse_numstat(output: str) -> list[tuple[int, int, str]]:
    entries: list[tuple[int, int, str]] = []
    for line in output.splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added_raw, removed_raw, path = parts[0], parts[1], "\t".join(parts[2:])
        if added_raw == "-" or removed_raw == "-":
            continue
        try:
            added, removed = int(added_raw), int(removed_raw)
        except ValueError:
            continue
        entries.append((added, removed, normalize_rename(path)))
    return entries


def build_tree(entries: list[tuple[int, int, str]]) -> dict:
    root: dict = {"add": 0, "sub": 0, "children": {}}
    for added, removed, path in entries:
        segments = [s for s in path.split("/") if s]
        if not segments:
            continue
        node = root
        node["add"] += added
        node["sub"] += removed
        for i, segment in enumerate(segments):
            is_leaf = i == len(segments) - 1
            children = node["children"]
            if segment not in children:
                children[segment] = (
                    {"add": 0, "sub": 0}
                    if is_leaf
                    else {"add": 0, "sub": 0, "children": {}}
                )
            child = children[segment]
            child["add"] += added
            child["sub"] += removed
            if not is_leaf:
                node = child
    return root["children"]


def validate_repo(base_dir: Path) -> None:
    if not base_dir.exists():
        raise RuntimeError(f"base_dir does not exist: {base_dir}")
    if not base_dir.is_dir():
        raise RuntimeError(f"base_dir is not a directory: {base_dir}")
    try:
        run_git(base_dir, "rev-parse", "--is-inside-work-tree")
    except RuntimeError as e:
        raise RuntimeError(f"not a git repository: {base_dir}") from e


def validate_branch(base_dir: Path, branch: str) -> None:
    try:
        run_git(base_dir, "rev-parse", "--verify", branch)
    except RuntimeError as e:
        raise RuntimeError(f"branch not found: {branch}") from e


def render_html(tree: dict) -> str:
    payload = json.dumps(tree, indent=2, ensure_ascii=False)
    # Prevent embedded "</script>" inside JSON from breaking the host <script> tag.
    payload = payload.replace("</", "<\\/")
    template = HTML_TEMPLATE_PATH.read_text(encoding="utf-8")
    return template.replace("__TREE_DATA_JSON__", payload)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build a nested JSON tree of git diff line counts per path."
    )
    parser.add_argument("base_dir", help="Path to the git repository.")
    parser.add_argument("branch_main", help="Base branch to diff against.")
    parser.add_argument(
        "-o", "--output", help="Output file (default: stdout)."
    )
    parser.add_argument(
        "--two-dot",
        action="store_true",
        help="Use two-dot diff (full diff vs branch tip). Default is three-dot (only what this branch changed since divergence).",
    )
    parser.add_argument(
        "--html",
        action="store_true",
        help="Output a self-contained interactive HTML viewer instead of JSON.",
    )
    args = parser.parse_args()

    base_dir = Path(args.base_dir).resolve()

    try:
        validate_repo(base_dir)
        validate_branch(base_dir, args.branch_main)
        spec = args.branch_main if args.two_dot else f"{args.branch_main}...HEAD"
        raw = run_git(base_dir, "diff", "--numstat", spec)
    except RuntimeError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    tree = build_tree(parse_numstat(raw))
    payload = render_html(tree) if args.html else json.dumps(tree, indent=2, ensure_ascii=False)

    if args.output:
        Path(args.output).write_text(payload + ("" if args.html else "\n"), encoding="utf-8")
    else:
        print(payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
