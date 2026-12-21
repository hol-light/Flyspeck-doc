#!/usr/bin/env python3
"""Write Flyspeck's extra dependencies for hol-language-server.

Flyspeck's files use definitions from files they do not load: load_flyspeck.ml
loads HOL Light's Multivariate/flyspeck.ml and build/strictbuild.hl, then
every file of Build.build_sequence_full (build/build.hl) in order. This writes
that order as a chain, each file loading the one before it:

    python3 flyspeck_dependencies.py /path/to/Flyspeck > flyspeck-dependencies.json

Names are relative to the Flyspeck checkout (`$/` is the HOL Light
directory), as `--extra-dependencies` reads them.
"""

import json
import os
import re
import sys


def ocaml_string_list(path: str, name: str) -> list[str]:
    """The strings of `let name = [ "..."; ... ]` in the file, comments removed."""
    with open(path, encoding="utf-8", errors="replace") as f:
        text = f.read()
    m = re.search(r"\blet\s+" + re.escape(name) + r"\s*=\s*\[", text)
    if m is None:
        raise SystemExit(f"no list {name} in {path}")
    body = re.sub(r"\(\*.*?\*\)", "", text[m.end():text.index("]", m.end())], flags=re.S)
    return re.findall(r'"((?:[^"\\]|\\.)*)"', body)


def main() -> None:
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    flyspeck = os.path.abspath(sys.argv[1])
    formalization = os.path.join(flyspeck, "text_formalization")
    # strictbuild.hl's load_path: text_formalization/, then jHOLLight/.
    search = [formalization, os.path.join(flyspeck, "jHOLLight")]
    order = ["$/Multivariate/flyspeck.ml", "text_formalization/build/strictbuild.hl",
             "text_formalization/build/build.hl"]
    for name in ocaml_string_list(os.path.join(formalization, "build", "build.hl"), "build_sequence_full"):
        found = next((os.path.normpath(os.path.join(d, name)) for d in search
                      if os.path.isfile(os.path.join(d, name))), None)
        if found is None:
            print(f"skipped, not found: {name}", file=sys.stderr)
            continue
        rel = os.path.relpath(found, flyspeck)
        # `needs` loads a file once: a later mention changes nothing.
        if rel not in order:
            order.append(rel)
    chain = {later: [earlier] for earlier, later in zip(order, order[1:])}
    json.dump(chain, sys.stdout, indent=1)
    sys.stdout.write("\n")


if __name__ == "__main__":
    main()
