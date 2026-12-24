"""Per-player deaths from a replay, with what is needed to call one a self-destruct."""
import struct

import common  # noqa: F401  (sets sys.path)
from melee_rl.slp import DYING_ACTION_MAX, POST_FRAME, _raw_section, iter_events


def deaths(path):
    """[{port, frame, percent, last_hit_by (0-3 or 6), since_damage (frames, None = no damage this stock)}]"""
    out, prev, dmg_at = [], {}, {}
    for cmd, e in iter_events(_raw_section(open(path, "rb").read())):
        if cmd != POST_FRAME or e[6] == 1:  # skip Nana
            continue
        frame, port = struct.unpack_from(">i", e, 1)[0], e[5] + 1
        action, pct = struct.unpack_from(">H", e, 8)[0], struct.unpack_from(">f", e, 0x16)[0]
        pa, pp, lhb = prev.get(port, (999, 0.0, 6))
        if pct > pp:
            dmg_at[port] = frame
        if action <= DYING_ACTION_MAX < pa:
            out.append(dict(port=port, frame=frame, percent=round(pp, 1), last_hit_by=e[0x20], prev_lhb=lhb,
                            since_damage=frame - dmg_at[port] if port in dmg_at else None, x=round(struct.unpack_from(">f", e, 0xA)[0])))
            dmg_at.pop(port, None)
        prev[port] = (action, pct, e[0x20])
    return out
