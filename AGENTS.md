# AGENTS.md

Find recipes for a user: use `.agents/skills/local-inference-recipe-finder`. Download or install only from `allowlisted` links, and only after the user approves the command.

Change the data: edit `data/*.json`, then run `python3 scripts/gen_all.py --images`. CI (`.github/workflows/validate.yml`) enforces the mechanical rules and fails on stale generated files. These calls need judgment; no check makes them:

- **Scope** ([CONTRIBUTING](CONTRIBUTING.md#scope)): read the source for the machine count (at most 4), power (about 2 kW from at most two ordinary outlets) and switches (at most one). No modded GPU.
- **Original source only** (rule 7): link the post or page of whoever ran the test, with its numbers. No original source with numbers: do not add.
- **Source level** (rule 6, [docs/sources.md](docs/sources.md#source-levels)):
  - 官方: a vendor or big lab, or the author of their own engine, fork or recipe who has a real following and public credibility (the Strata author in Strata releases), with complete test data.
  - 实测: the poster ran it and shows a log or screenshot. An author testing their own engine or recipe who is not 官方 also needs raw benchmark data and reproduction steps. A single public run needs a credible author, unless it is complete tool-written raw records protected by hashes or a pinned commit.
  - A pinned commit counts only when it is merged into the default branch (a tag or release commit in the default branch's history), or when the maintainer recomputed the digest and wrote it into the row. An unmerged PR head never counts. A results.json with no hashes and no such commit is 宣称.
  - 宣称: everything else, including incomplete test data (quant, engine version, method, number of requests, whether it fits in VRAM), even from an official author. Add it as 宣称; do not drop it.
- Do not add a candidate whose headline speed is given only as a range or an approximate figure (e.g. 约 133 tok/s), even as 宣称.
- **Rule 8**: merge into an existing row only when the tester, machine, model and engine are all the same; the newest reliable value becomes the main value and older values go in the notes. A different tester's repeat is a separate row.
- **HOLD for maintainer review**: record the candidate and the reason in the nightly report; add it only after the maintainer approves. Hold: overclocked runs and power/voltage/frequency changes (for example a 390 W cap, XMP, LACT); possible server hosts or an unclear chassis; candidates whose only speed figures are aggregate totals (including Basalt "decode total") or TTFT-only or TTFT-inclusive figures; LocalMaxxing leaderboard rows.
- Write versions as the source writes them; never infer one.
