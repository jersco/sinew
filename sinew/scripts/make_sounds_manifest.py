#!/usr/bin/env python3
"""Writes assets/sounds/manifest.json and assets/sounds/sounds.json for the Sounds page.

Reads the WAV files beside it (the Foundry's output copied from progress/foundry/), measures each sound's base file
(length, integrated loudness in LUFS, peak in dBFS), and records for each sound the files that belong to it: the base
file first, then its variations (NAME-1.wav ... NAME-5.wav). Sets and names follow SOUNDS.md; loop points are written
for the sounds that loop (portal, build_tick): the whole file, start 0 to length.

Run:  python3 scripts/make_sounds_manifest.py            (inside sinew/, after copying the WAVs)
"""
import array
import glob
import json
import os
import re
import struct
import subprocess
import sys
import wave

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "assets", "sounds")

# Sets in the order of SOUNDS.md, with their display names and glass colour.
SETS = [
    ("fight", "Fight"),
    ("magic", "Magic"),
    ("creatures", "Creatures"),
    ("building", "Building"),
    ("city", "City"),
    ("nature", "Nature"),
    ("music", "Music"),
]
SET_OF = {
    "sword_clash": "fight", "sword_slide": "fight", "sword_flesh": "fight", "great_blow": "fight",
    "shield_guard": "fight", "knife_throw": "fight", "arrow_volley": "fight", "arrow_hit": "fight",
    "gore": "fight", "riders": "fight", "blast": "fight",
    "spell_fire": "magic", "spell_ice": "magic", "spell_lightning": "magic", "spell_heal": "magic",
    "spell_curse": "magic", "spell_shield": "magic", "vanish": "magic", "summon": "magic", "portal": "magic",
    "spell_medley": "magic",
    "wolf": "creatures", "troll": "creatures", "dead_rise": "creatures", "kings_call": "creatures",
    "build_place": "building", "build_stone": "building", "build_tick": "building", "build_done": "building",
    "build_upgrade": "building", "build_wrong": "building", "castle_rises": "building", "door_barred": "building",
    "build_groove": "building",
    "city_day": "city", "city_night": "city", "smith": "city", "market": "city", "church_bell": "city",
    "crowd_cheer": "city",
    "forest_day": "nature", "forest_night": "nature", "river": "nature", "wind_hill": "nature", "rain": "nature",
    "storm": "nature",
    "theme": "music", "town": "music", "night": "music", "battle": "music", "victory": "music", "defeat": "music",
}
TITLE_OF = {
    "sword_clash": "Sword clash", "sword_slide": "Sword slide", "sword_flesh": "Sword flesh",
    "great_blow": "Great blow", "shield_guard": "Shield guard", "knife_throw": "Knife throw",
    "arrow_volley": "Arrow volley", "arrow_hit": "Arrow hit", "gore": "Gore", "riders": "Riders",
    "blast": "Blast",
    "spell_fire": "Spell: fire", "spell_ice": "Spell: ice", "spell_lightning": "Spell: lightning",
    "spell_heal": "Spell: heal", "spell_curse": "Spell: curse", "spell_shield": "Spell: shield",
    "vanish": "Vanish", "summon": "Summon", "portal": "Portal", "spell_medley": "Spells medley",
    "build_place": "Build place", "build_tick": "Build tick", "build_done": "Build done",
    "build_upgrade": "Build upgrade", "build_groove": "Build groove",
}
# Loops: the whole file repeats without a seam (SOUNDS.md: portal is a loop; build_tick is a one-bar loop).
LOOPS = {"portal", "build_tick"}
DRY = re.compile(r"^(.*)_dry$")


def title_of(name):
    base = name
    m = DRY.match(name)
    if m:
        base = m.group(1)
    t = TITLE_OF.get(base, base.replace("_", " ").capitalize())
    if m:
        t += " (dry)"
    return t


def main():
    EXCLUDE = {"spell_medley", "build_groove"}
    files = sorted(os.path.basename(p) for p in glob.glob(os.path.join(OUT, "*.wav")) if p[:-4] not in EXCLUDE)
    groups = {f: [] for f in files if not re.match(r"^.*-\d+\.wav$", f) and not DRY.match(f[:-4])}
    for f in files:
        m = re.match(r"^(.*)-(\d+)\.wav$", f)
        if m and (m.group(1) + ".wav") in groups:
            groups[m.group(1) + ".wav"].append(f)
    sounds = []
    for base in sorted(groups.keys()):
        name = base[:-4]
        plain = DRY.sub(r"\1", name)
        st = SET_OF.get(plain, "magic")
        variations = sorted(groups[base], key=lambda f: int(re.search(r"-(\d+)\.wav$", f).group(1)) if re.search(r"-(\d+)\.wav$", f) else 0)
        entries = [base] + variations
        seconds, lufs, peak, peaks = measure_file(os.path.join(OUT, base))
        # The build ships the OGG copies only (15 MB instead of 344 MB of WAV); the WAVs stay beside them for
        # measuring and for whoever forges the sounds. Export makes WAVs again in the browser.
        oggs = [ogg_name(f) for f in entries]
        for o in oggs:
            if not os.path.exists(os.path.join(OUT, o)):
                raise SystemExit(f"missing OGG copy {o} beside {base}")
        snd = {
            "name": name,
            "title": title_of(name),
            "set": st,
            "files": oggs,
            "length": round(seconds, 3),
            "loudness": round(lufs, 1) if lufs is not None else 0.0,
            "peak": round(peak, 2) if peak is not None else 0.0,
            "peaks": peaks,
            "seed": 0,
            "source": "foundry",
            "licence": "Sinew original, rendered by the Foundry",
        }
        if name in LOOPS:
            snd["loop_points"] = {"start": 0.0, "end": round(seconds, 4)}
        # A dry version of a spell sits on the same window behind a wet/dry switch, not as a window of its own.
        dryf = name + "_dry.wav"
        if dryf in files:
            if not os.path.exists(os.path.join(OUT, ogg_name(dryf))):
                raise SystemExit(f"missing OGG copy {ogg_name(dryf)} beside {base}")
            snd["dry"] = [ogg_name(dryf)]
        if DRY.match(name):
            continue
        sounds.append(snd)

    order = {sid: i for i, (sid, _) in enumerate(SETS)}
    # Sets in SOUNDS.md order; inside a set the forged sounds alphabetically by name.
    sounds.sort(key=lambda s: (order.get(s["set"], 99), s["name"]))
    used = {s["set"] for s in sounds}
    manifest = {
        "version": 1,
        "generator": "scripts/make_sounds_manifest.py (OGG files shipped from assets/sounds, measured from their WAV sources)",
        "sets": [{"id": sid, "name": title} for sid, title in SETS if sid in used],
        "sounds": sounds,
    }
    with open(os.path.join(OUT, "manifest.json"), "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=1, ensure_ascii=False)
        f.write("\n")
    total = sum(len(s["files"]) + len(s.get("dry", [])) for s in sounds)
    print(f"manifest: {len(sounds)} sounds, {total} files, sets: {[s['name'] for s in manifest['sets']]}")
    for s in sounds:
        print(f"  {s['set']:9s} {s['name']:18s} {s['length']:6.2f}s  {s['loudness']:6.1f} LUFS  peak {s['peak']:5.1f} dBFS  files {len(s['files'])}" + (" + dry" if s.get("dry") else "") + ("  loops" if "loop_points" in s else ""))


PEAK_BINS = 128


def ogg_name(f):
    return (f[:-4] if f.lower().endswith(".wav") else f) + ".ogg"


def measure_file(path):
    out = subprocess.run(
        ["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-filter_complex", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, timeout=60,
    ).stderr
    with wave.open(path, "rb") as w:
        seconds = w.getnframes() / w.getframerate()
        channels, width, frames = w.getnchannels(), w.getsampwidth(), w.getnframes()
        peaks = waveform_peaks(w, channels, width, frames)
    l = re.search(r"Integrated loudness:\s*\n\s*I:\s*(-?[0-9.]+)\s*LUFS", out)
    p = re.search(r"True peak:\s*\n\s*Peak:\s*(-?[0-9.]+)\s*dBFS", out)
    lufs = float(l.group(1)) if l else None
    peak = float(p.group(1)) if p else None
    return seconds, lufs, peak, peaks


def waveform_peaks(w, channels, width, frames, bins=PEAK_BINS):
    """`bins` peak heights (0..1) across the WAV, so the Sounds page can draw the waveform without decoding it."""
    if frames <= 0 or channels <= 0 or width not in (1, 2, 3, 4):
        return [0.0] * bins
    raw = w.readframes(frames)
    out = [0.0] * bins
    step = max(1, frames // (bins * 96))
    for b in range(bins):
        f0 = (b * frames) // bins
        f1 = max(f0 + 1, ((b + 1) * frames) // bins)
        mx = 0.0
        for f in range(f0, min(f1, frames), step):
            at = f * channels * width
            for c in range(channels):
                o = at + c * width
                if width == 1:
                    v = abs((raw[o] - 128) / 128.0)
                elif width == 2:
                    v = abs(struct.unpack_from("<h", raw, o)[0] / 32768.0)
                elif width == 3:
                    n = raw[o] | (raw[o + 1] << 8) | (raw[o + 2] << 16)
                    if n & 0x800000:
                        n -= 0x1000000
                    v = abs(n / 8388608.0)
                else:
                    v = abs(struct.unpack_from("<i", raw, o)[0] / 2147483648.0)
                if v > mx:
                    mx = v
        out[b] = mx
    top = max(out) or 1.0
    return [round(min(1.0, v / top), 3) for v in out]


if __name__ == "__main__":
    main()
