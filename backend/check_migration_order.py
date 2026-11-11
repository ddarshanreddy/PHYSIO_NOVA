"""Validate that migration create_table order satisfies FK dependencies.

Reads the generated Alembic migration and Base.metadata, then reports any
table created before a table it references (which PostgreSQL would reject).
Exit code 1 when the order is unsafe.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations" / "versions"


def migration_state() -> tuple[list[str], list[tuple[str, str]]]:
    """Return (create_table order, FK edges added later via ALTER)."""
    files = sorted(MIGRATIONS.glob("*.py"))
    if not files:
        sys.exit("no migration files found")
    src = files[0].read_text(encoding="utf-8")
    upgrade_src = src.split("def upgrade()")[1].split("def downgrade()")[0]

    order = re.findall(r"op\.create_table\('([^']+)'", upgrade_src)

    # FKs added after table creation: batch_op.create_foreign_key(name, referent, ...)
    deferred: list[tuple[str, str]] = []
    for m in re.finditer(
        r"batch_alter_table\('([^']+)'\)(.*?)batch_op\.create_foreign_key\(\s*"
        r"'[^']+',\s*'([^']+)'",
        upgrade_src,
        re.S,
    ):
        deferred.append((m.group(1), m.group(3)))
    return order, deferred


def metadata_order() -> tuple[list[str], list[tuple[str, str]]]:
    from app.database.base import Base
    import app.models  # noqa: F401

    tables = list(Base.metadata.tables)
    edges: list[tuple[str, str]] = []  # (table, referenced_table)
    for table in Base.metadata.tables.values():
        for fk in table.foreign_keys:
            ref = fk.target_fullname.split(".")[0]
            if ref != table.name:
                edges.append((table.name, ref))
    return tables, edges


def main() -> None:
    order, deferred = migration_state()
    tables, edges = metadata_order()

    print(f"migration create_table order ({len(order)} tables):")
    print("  " + ", ".join(order))
    print(f"\nmetadata tables ({len(tables)}): missing from migration: "
          f"{sorted(set(tables) - set(order))}")
    print(f"extra in migration: {sorted(set(order) - set(tables))}")

    position = {name: i for i, name in enumerate(order)}
    deferred_set = set(deferred)
    print(f"\ndeferred FKs added via ALTER: {sorted(deferred_set)}")

    print(f"\nFK edges ({len(edges)}):")
    bad = []
    for child, parent in sorted(edges):
        if child not in position or parent not in position:
            print(f"  ?? {child} -> {parent} (table missing from migration)")
            continue
        if (child, parent) in deferred_set:
            print(f"  ok  {child} -> {parent} (deferred ALTER after both exist)")
            continue
        ok = position[parent] < position[child]
        flag = "ok " if ok else "BAD"
        if not ok:
            bad.append((child, parent))
        print(f"  {flag} {child} (#{position[child]}) -> "
              f"{parent} (#{position[parent]})")

    # cycle detection among FK edges
    graph: dict[str, list[str]] = {}
    for child, parent in edges:
        graph.setdefault(child, []).append(parent)
    cycles = []
    visiting: set[str] = set()
    visited: set[str] = set()

    def dfs(node: str, path: list[str]) -> None:
        if node in visiting:
            idx = path.index(node)
            cycles.append(path[idx:] + [node])
            return
        if node in visited:
            return
        visiting.add(node)
        for nxt in graph.get(node, []):
            dfs(nxt, path + [node])
        visiting.discard(node)
        visited.add(node)

    for t in tables:
        dfs(t, [])

    print("\ncycles:")
    for c in cycles:
        print("  " + " -> ".join(c))
    if not cycles:
        print("  none")

    print(f"\nMISORDERED FKs: {len(bad)}")
    for child, parent in bad:
        print(f"  {child} created before {parent}")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
