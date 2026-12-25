"""The one-time models scored on every game of January to June 2024, not only the first of each set (decision D19). For information."""
import json

import numpy as np

from . import data
from .common import OUT, seed
from .final import chosen, fit_final
from .human import H1, Form, Human, loss, ratings
from .predict import CUT, END, scores
from .steps import interval


def main():
    d = data.load()
    day = d.tday[d.games.t]
    train, test = data.used(d) & (day < CUT), (day >= CUT) & (day < END)
    R = ratings(d, data.half(data.day(2023, 7)))
    rng = lambda n: np.random.default_rng(seed("predict all " + n))
    h = fit_final(d, R, rng("fit"), CUT, "before2024")
    r = h.predict(test, CUT, rng("final"))
    out = dict(final=scores(r.prob, r))
    for name, form in (("H1", H1), ("no characters", Form(walk=chosen()["walk"], level=False, online=False, matchups=False, wobble=False, chars=False))):
        q = Human(d, train, form, R).fit(rng(name)).predict(test, CUT, rng(name))
        out[name] = scores(q.prob, q)
        if name != "H1":
            m = r.known & r.off
            out["characters"] = dict(games=int(r.n[m].sum()), change=interval(d, r, loss(r) - loss(q), "characters", mask=m))
    (OUT / "predict_all_games.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
