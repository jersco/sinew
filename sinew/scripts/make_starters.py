#!/usr/bin/env python3
"""Writes starters.blood and test_scores.blood from the score folders.

starters.blood — the starter songs the app offers: EVERY `*.json` directly in `scores/`, Blood Vigil first (the default
the app opens with and START OVER returns to), then the rest by file name. Each song's title and subtitle come from the file.
test_scores.blood — the old test scores in `scores/old/`, embedded only for the unit tests.

Run before building the app:  python3 scripts/make_starters.py   (or scripts/build_web.sh, which runs it then
`vein build web`).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCORES = os.path.join(ROOT, "scores")
OLD = os.path.join(SCORES, "old")
OUT = ROOT


def esc_blood(s):
    return s.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def read_dir(folder, only=None):
    out = []
    if not os.path.isdir(folder):
        return out
    names = sorted(f for f in os.listdir(folder) if f.endswith(".json") and os.path.isfile(os.path.join(folder, f)))
    if only is not None:
        names = [n for n in names if n in only]
    if folder == SCORES:
        # Blood Vigil is the first starter (the default): the rest follow in file-name order.
        names.sort(key=lambda n: (0 if n == "blood_vigil.json" else 1, n))
    for name in names:
        path = os.path.join(folder, name)
        text = open(path, encoding="utf-8").read()
        assert '"##' not in text
        try:
            j = json.loads(text)
            title = str(j.get("title") or name[:-5].replace("_", " ").title())
            subtitle = str(j.get("subtitle") or "")
        except Exception:
            title, subtitle = name[:-5].replace("_", " ").title(), ""
        out.append((name[:-5], title, subtitle, text))
    return out


def main():
    songs = read_dir(SCORES)
    if not songs:
        print("no starter songs in scores/", file=sys.stderr)
        sys.exit(1)
    with open(os.path.join(OUT, "starters.blood"), "w", encoding="utf-8") as f:
        f.write("/// The starter songs, written by `scripts/make_starters.py` from the JSON files directly in `scores/`.\n"
                "/// The list comes from the folder: every song there is offered, Blood Vigil first, then in file-name order;\n"
                "/// default (first start and START OVER). Edit or add scores in `scores/` and run the script again.\n"
                "namespace sinew\n\n"
                "/// One starter song: its key (the file name without .json), its title and subtitle as written in it, and\n"
                "/// the whole score text.\n"
                "pub struct Starter {\n    pub key: str = \"\"\n    pub title: str = \"\"\n    pub subtitle: str = \"\"\n    pub text: str = \"\"\n}\n\n")
        f.write("/// Every starter song, in the order of `scores/`.\npub fn starters() -> Vec<Starter> {\n    let out: Vec<Starter> = []\n")
        for key, title, subtitle, text in songs:
            f.write('    out.push(Starter { key: "%s", title: "%s", subtitle: "%s", text: r##"%s"## })\n' % (esc_blood(key), esc_blood(title), esc_blood(subtitle), text))
        f.write("    out\n}\n\n/// The default starter: the first song of `scores/`.\npub fn starter_default() -> str {\n    let all = starters()\n    if all.len() == 0u64 { return \"\" }\n    all[0].text.clone()\n}\n\n/// The default starter's title.\npub fn starter_default_title() -> str {\n    let all = starters()\n    if all.len() == 0u64 { return \"\" }\n    all[0].title.clone()\n}\n")
    print("starters.blood:", ", ".join(f"{k} ({t})" for k, t, _s, _x in songs))

    old = read_dir(OLD)
    with open(os.path.join(OUT, "test_scores.blood"), "w", encoding="utf-8") as f:
        f.write("/// Test scores only: the retired starter songs from `scores/old/`, written by `scripts/make_starters.py`. The app\n/// does not offer them; the unit tests use them as sample scores.\nnamespace sinew\n\n")
        for key, title, subtitle, text in old:
            fn = key if key.startswith("starter_") else "old_" + key
            f.write('pub fn %s() -> str { r##"%s"## }\n\n' % (fn, text))
    print("test_scores.blood:", ", ".join(k for k, _t, _s, _x in old))


if __name__ == "__main__":
    main()
