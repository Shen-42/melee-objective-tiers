"""Turns a libmelee game state into slippi-ai's own Game structure, packed as three flat arrays for sending."""
import sys

import numpy as np

import common

sys.path.insert(0, str(common.LOCAL / "src/slippi-ai"))
from slippi_ai import utils  # noqa: E402
from slippi_ai.types import Game, reify_tuple_type  # noqa: E402
from slippi_db.parse_libmelee import Parser  # noqa: E402, F401

KINDS = (np.float32, np.int32, np.bool_)
KIND = []  # for each leaf, in order: which array it is in, and its own type


def _leaf(t):
    KIND.append((2 if t is np.bool_ else 0 if issubclass(t, np.floating) else 1, t))
    return 0


utils.map_nt(_leaf, reify_tuple_type(Game))


def leaves(x):
    if isinstance(x, tuple):
        for y in x:
            yield from leaves(y)
    else:
        yield x


def pack(game):
    out = ([], [], [])
    for (k, _), v in zip(KIND, leaves(game), strict=True):
        out[k].append(v)
    return dict(zip(("float", "int", "bool"), (np.array(v, t) for v, t in zip(out, KINDS))))


def unpack(arrays):
    """Arrays with one row per value and one column per player's view -> a batched Game."""
    at = [0, 0, 0]

    def leaf(_):
        i = leaf.i
        leaf.i += 1
        k, t = KIND[i]
        v = arrays[k][at[k]].astype(t)
        at[k] += 1
        return v

    leaf.i = 0
    return utils.map_nt(leaf, reify_tuple_type(Game))


def swap_index():
    """Row order, for each array, that turns port 1's view into port 2's: the two players change places."""
    n = [sum(k == i for k, _ in KIND) for i in range(3)]
    # Number every leaf inside its array, build the structure with those numbers, swap p0 and p1, read it back.
    seen = [0, 0, 0]
    num = []
    for k, _ in KIND:
        num.append(seen[k])
        seen[k] += 1
    it = iter(num)
    g = utils.map_nt(lambda _: next(it), reify_tuple_type(Game))
    g = g._replace(p0=g.p1, p1=g.p0)
    out = ([], [], [])
    for (k, _), v in zip(KIND, leaves(g), strict=True):
        out[k].append(v)
    assert [len(x) for x in out] == n
    return [np.array(x) for x in out]
