"""Convert a Python launcher into a notebook without running its cells."""

import sys
import json

src = open(sys.argv[1]).read()
cells, cur, kind = [], [], None


def flush():
    if kind is None:
        return
    body = "\n".join(cur).strip("\n")
    if kind == "md":
        body = "\n".join(l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.splitlines())
    cells.append(
        {
            "cell_type": "markdown" if kind == "md" else "code",
            "metadata": {},
            "source": body,
            **({} if kind == "md" else {"outputs": [], "execution_count": None}),
        }
    )


for line in src.splitlines():
    if line.startswith("# %%"):
        flush()
        cur = []
        kind = "md" if "[markdown]" in line else "code"
    else:
        cur.append(line)
flush()
# Notebook format 4.5 requires unique cell identifiers. Sequential IDs keep diffs stable.
for number, cell in enumerate(cells):
    cell["id"] = f"stage-{number:03d}"
json.dump(
    {
        "cells": cells,
        "metadata": {
            "kernelspec": {
                "name": "python3",
                "display_name": "Python 3",
                "language": "python",
            }
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    },
    open(sys.argv[2], "w"),
    indent=1,
)
print("cells:", len(cells))
