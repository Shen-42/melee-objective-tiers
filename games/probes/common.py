"""Shared paths and helpers for the Phase 0 probes. Not part of the final harness."""
import os
import sys
from pathlib import Path

LOCAL = Path(os.environ.get("MELEE_LOCAL", Path.home() / "melee-local"))
ISO = os.environ.get("MELEE_ISO", "")
DOLPHIN = LOCAL / "dolphin/mainline/squashfs-root/usr/bin/dolphin-emu"
FAYNT_SRC = LOCAL / "src/Faynt-Benchmarks/evaluation"
RUNS = LOCAL / "runs"

# Ubuntu packages unpacked without root (libasound, libusb).
_libs = str(LOCAL / "syslibs/usr/lib/x86_64-linux-gnu")
if _libs not in os.environ.get("LD_LIBRARY_PATH", ""):
    os.environ["LD_LIBRARY_PATH"] = _libs + ":" + os.environ.get("LD_LIBRARY_PATH", "")
# pins: melee 0.47.3 and numpy<2.2, the versions Faynt validated.
for _p in (str(FAYNT_SRC), str(LOCAL / "pins")):
    if _p not in sys.path[:2]:
        sys.path.insert(0, _p)

# libmelee internal ids. Sheik and Zelda are separate; Popo is Ice Climbers.
CHARACTERS = {
    "Mario": 0, "Fox": 1, "Captain Falcon": 2, "Donkey Kong": 3, "Kirby": 4, "Bowser": 5,
    "Link": 6, "Sheik": 7, "Ness": 8, "Peach": 9, "Ice Climbers": 10, "Pikachu": 12,
    "Samus": 13, "Yoshi": 14, "Jigglypuff": 15, "Mewtwo": 16, "Luigi": 17, "Marth": 18,
    "Zelda": 19, "Young Link": 20, "Dr. Mario": 21, "Falco": 22, "Pichu": 23,
    "Mr. Game & Watch": 24, "Ganondorf": 25, "Roy": 26,
}
STAGES = {"Final Destination": 25, "Battlefield": 24, "Pokemon Stadium": 18,
          "Dream Land": 26, "Fountain of Dreams": 8, "Yoshi's Story": 6}


def mem_available_gb():
    for line in open("/proc/meminfo"):
        if line.startswith("MemAvailable"):
            return int(line.split()[1]) / 1e6
    return 0.0
