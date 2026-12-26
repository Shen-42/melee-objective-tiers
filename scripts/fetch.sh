#!/usr/bin/env bash
# Downloads the raw data into $MOT_DOWNLOADS (default ~/melee-local/downloads-mot), at pinned versions.
# About 2 GB. The data is not in this repository: it names players, and two sources have no licence.
set -euo pipefail
D="${MOT_DOWNLOADS:-${MELEE_LOCAL:-$HOME/melee-local}/downloads-mot}"
mkdir -p "$D/db" "$D/hf" "$D/repos"

get() {  # url, file
  [ -s "$2" ] || { curl -fsSL --retry 3 -o "$2.part" "$1" && mv "$2.part" "$2"; }
}

# The Player Database, release v2024.06.23
get https://github.com/smashdata/ThePlayerDatabase/releases/download/v2024.06.23/melee_player_database.zip "$D/db/melee.zip"
echo "f144adca343080c6987530e792047b2f19ae08101b02615236dd377b8d344bce  $D/db/melee.zip" | sha256sum -c -
[ -s "$D/db/melee_player_database/melee_player_database.db" ] || unzip -q "$D/db/melee.zip" -d "$D/db"

# Kasumovic's thesis data
[ -d "$D/repos/masters-thesis-2022" ] || git clone -q https://github.com/InvisiAU/masters-thesis-2022 "$D/repos/masters-thesis-2022"
git -C "$D/repos/masters-thesis-2022" checkout -q 56d183f4dd57d528d991781a4bf69230b32d0f17

# Codsi and Vetta's online games, for the side check. No licence, so only the 26 ranks made from it are kept here.
[ -d "$D/repos/MeleeMetagame" ] || git clone -q https://github.com/Codsilla/MeleeMetagame "$D/repos/MeleeMetagame"
git -C "$D/repos/MeleeMetagame" checkout -q 1038b9a12cc30051c09c6a9e9ad02d72f34af636

# Replay counts: metadata only, from the last revision that had it
HF=https://huggingface.co/datasets/erickfm/melee-ranked-replays
REV=94380d041f7d0702b6a26d1e59495349916781c3
for a in 1 2 3 4 5 6; do get "$HF/resolve/$REV/metadata/metadata_a$a.json" "$D/hf/metadata_a$a.json"; done
# A live answer whose key order varies, so it has no checksum. Only file names and sizes are used.
get "https://huggingface.co/api/datasets/erickfm/melee-ranked-replays/tree/ef54ddc230e01373ff2a179b49a7e559af788081?recursive=true" "$D/hf/tree.json"
(cd "$D/hf" && sha256sum -c - <<'SUMS'
ac733f28057f929476e007d22611bde7a346d18be198f59da79972f025f1ead0  metadata_a1.json
003c263afbe239c4efd9c0f79efdd01c15144cfe5b2d7c03301210c010e57cf0  metadata_a2.json
1dfef36518a7323d15ec6c841cf50574672c9835de17cf74d90701805543cf1e  metadata_a3.json
19d03e72c246797f5c443e476ee80bc9c0b84a4a2963d72800f76df93fe8abf7  metadata_a4.json
ed8a852da7d34f6cc5545855f9e9b85c589d67688dc636f909ee9ffc37eb1403  metadata_a5.json
f20a5a3b730cc6481d2abb49406a4c3a0e62283be9d1b7041d7f7368ea8bc7a0  metadata_a6.json
SUMS
)
echo "raw data ready in $D"
