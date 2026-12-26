#!/usr/bin/env python3
"""Compare the tables and JSON blocks of the docs with the source files."""
import ast
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TREE = ast.parse((ROOT / "ovos_plugin_mpv" / "__init__.py").read_text())
PROJECT = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
CLASSES = {n.name: n for n in TREE.body if isinstance(n, ast.ClassDef)}
FUNCS = {n.name: n for n in TREE.body if isinstance(n, ast.FunctionDef)}
PAGES = {p.relative_to(ROOT).as_posix(): p.read_text()
         for p in [ROOT / "README.md", *sorted((ROOT / "docs").glob("*.md"))]}
ENGINES = ("MPVMediaService", "OVOSMPVService")
failures = []


def same(label, page, code):
    print(f"compared {label}: {code}")
    if page != code:
        failures.append(f"{label}: the docs say {page}, the code says {code}")


def rows(page, header):
    """Cells of the table whose header row starts with ``header``."""
    lines = iter(PAGES[page].splitlines())
    for line in lines:
        if line.startswith(header):
            next(lines)
            out = []
            for row in lines:
                if not row.startswith("|"):
                    break
                out.append([c.strip() for c in row.strip("|").split("|")])
            return out
    failures.append(f"{page}: no table {header!r}")
    return []


def ticks(text):
    return re.findall(r"`([^`]+)`", text)


def methods(cls):
    return {n.name: n for n in CLASSES[cls].body if isinstance(n, ast.FunctionDef)}


def config_keys(cls):
    return {n.args[0].value: n.args[1].value
            for n in ast.walk(CLASSES[cls])
            if isinstance(n, ast.Call) and ast.unparse(n.func) == "self.config.get"}


def timeout(cls):
    return next(n.value.value for n in ast.walk(CLASSES[cls])
                if isinstance(n, ast.Assign)
                and ast.unparse(n.targets[0]) == "self._seconds_to_error")


keys = config_keys(ENGINES[0])
same("config keys of the two engines", keys, config_keys(ENGINES[1]))
for page in ("README.md", "docs/configuration.md"):
    same(f"{page} key table",
         {ticks(r[0])[0]: int(ticks(r[1])[0]) for r in rows(page, "| Key | Default |")}, keys)

groups = {g: e for g, e in PROJECT["entry-points"].items()
          if g != "mycroft.plugin.audioservice.config"}
same("docs/configuration.md entry points",
     sorted((ticks(g)[0], ticks(n)[0], ticks(c)[0])
            for g, n, c in rows("docs/configuration.md", "| Group | Name |")),
     sorted((g, n, t.split(":")[-1]) for g, e in groups.items() for n, t in e.items()))

types = next([e.value for e in n.comparators[0].elts]
             for n in ast.walk(FUNCS["load_service"])
             if isinstance(n, ast.Compare) and isinstance(n.comparators[0], ast.List))
legacy = {r[0]: r[1] for r in rows("docs/legacy-audio.md", "| Item | Value |")}
same("legacy type values", ticks(legacy["Accepted `type` values"]), types)
same("legacy keys", {k: int(v) for k, v in
                     zip(ticks(legacy["Keys"])[::2], ticks(legacy["Keys"])[1::2])}, keys)

reqs = {r[0]: r[1] for r in rows("docs/requirements.md", "| Item | Value |")}
same("Python dependencies", ticks(reqs["Python dependencies"]), PROJECT["dependencies"])
for cls in ENGINES:
    uris = next(n for n in ast.walk(methods(cls)["supported_uris"])
                if isinstance(n, ast.Return))
    same(f"URI schemes of {cls}", ticks(reqs["URI schemes"]), ast.literal_eval(uris.value))

engine = CLASSES[ENGINES[0]]
reported = {n.attr for n in ast.walk(engine)
            if isinstance(n, ast.Attribute) and ast.unparse(n.value) == "PlaybackEvent"}
if "report_track_end" in ast.unparse(engine):
    reported |= {"END_OF_MEDIA", "STOPPED", "ERROR"}
events = rows("docs/events.md", "| Event | When |")
same("events", sorted({ticks(r[0])[0] for r in events}), sorted(reported))
for row in events:
    if ticks(row[3])[0] not in methods(ENGINES[0]):
        failures.append(f"docs/events.md: no method {row[3]}")

interval = next(n.comparators[0].value
                for n in ast.walk(methods(ENGINES[1])["update_playback_time"])
                if isinstance(n, ast.Compare) and "_last_sync" in ast.unparse(n.left))
fixed = {r[0]: int(ticks(r[1])[0])
         for r in rows("docs/configuration.md", "| Value | Seconds |")}
for cls in ENGINES:
    same(f"start timeout of {cls}", fixed.get("Start timeout"), timeout(cls))
same("position interval", fixed.get("Position message interval"), interval)
for page, text in PAGES.items():
    for number in re.findall(r"(\d+)(?:-second| seconds)", text):
        if int(number) not in (timeout(ENGINES[0]), interval):
            failures.append(f"{page}: {number} seconds is not a value of the code")

names = {n: g for g, e in groups.items() for n in e}
for page, text in PAGES.items():
    for block in re.findall(r"```json\n(.*?)```", text, re.S):
        data = json.loads(block)
        media = data.get("media", {})
        for kind in ("audio", "video"):
            known = {n for n, g in names.items() if g == f"opm.media.{kind}"}
            for entry in media.get(f"{kind}_players", {}).values():
                if entry["module"] not in known:
                    failures.append(f"{page}: {entry['module']} is not a {kind} plugin")
                if extra := set(entry) - set(keys) - {"module"}:
                    failures.append(f"{page}: keys that the code does not read: {extra}")
        for entry in data.get("Audio", {}).get("backends", {}).values():
            if entry["type"] not in types:
                failures.append(f"{page}: type {entry['type']} does not load")
            if extra := set(entry) - set(keys) - {"type", "active"}:
                failures.append(f"{page}: keys that the code does not read: {extra}")
        print(f"compared a JSON block of {page}")

listed = sorted(re.findall(r"^\| \[[^\]]+\]\(([a-z-]+\.md)\)", PAGES["docs/index.md"], re.M))
same("pages in docs/index.md", listed,
     sorted(Path(p).name for p in PAGES if p.startswith("docs/") and p != "docs/index.md"))

for failure in failures:
    print(f"FAIL {failure}")
print(f"failures: {len(failures)}")
sys.exit(1 if failures else 0)
