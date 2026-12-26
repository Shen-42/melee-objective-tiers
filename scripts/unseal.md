# Opening the sealed 14th official list

Do this once, and only when the final ranking is committed **and pushed**.

1. Check: `git status` is clean, `git fetch && git status -sb` shows no difference from `origin/main`. Write the commit hash of the ranking here and in `docs/decisions.md`. **Done: `367f6ac`, pushed 2026-12-26 14:33. The search began after that.**
2. Search for the 14th official Melee tier list (the community vote that follows the 13th, of 2021). Accept only the list itself or a page that reproduces it in full with its source.
3. Transcribe it twice, apart from each other, into `data/official_list_14.csv` with the columns of `data/official_lists.csv`. The two copies must agree.
4. Run `python -m mot.unseal`. It reports rank correlation and the largest differences for the strength ranking, and the same for the 13th list and the expert average as yardsticks.
5. Report beside the result the three near misses in decisions D9 and D11.
6. Change nothing in the ranking.

If the list cannot be found, or is not out yet, the test is reported as not run.
