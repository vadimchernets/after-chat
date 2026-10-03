# After Chat: teaching code

Companion code for the paper **"After Chat: The Three Transitions Between Non-Programmers and Agentic AI"**
(Vadym Chernets, September 2026). Each file is a listing of the paper's Appendix C, byte for byte.

| | |
|---|---|
| **Paper, version of record** | [SSRN 7520019](https://ssrn.com/abstract=7520019) · DOI [10.2139/ssrn.7520019](https://doi.org/10.2139/ssrn.7520019) |
| **Paper, archived** | [10.5281/zenodo.22943313](https://doi.org/10.5281/zenodo.22943313) |
| **Paper, full text on GitHub** | [vadimchernets/papers/after-chat](https://github.com/vadimchernets/papers/tree/main/after-chat) |
| **This code, archived** | [10.5281/zenodo.22944451](https://doi.org/10.5281/zenodo.22944451) |

The code teaches generic patterns that already exist in many open-source tools: putting one question to several
agent command-line tools, keeping partial answers, showing who said what, estimating how much agreement among
correlated models is worth, recording level transitions for research, and configuring an agent safely. Python
standard library only. No API keys: the patterns use the vendors' own command-line tools, signed in with your own
subscriptions. This is independent work, not affiliated with or endorsed by Anthropic, OpenAI, Google, xAI or
any other maker of the tools it calls.

## Files

| File | Paper | What it teaches |
|---|---|---|
| `fanout.py` | C1 | One question to several agent CLIs: a quick probe that skips dead or quota-walled tools, a time ceiling, each tool in its own empty working folder, answers streamed to files, partial answers kept |
| `second-opinion/SKILL.md` | C2 | The smallest CLI orchestration: an agent asks a different vendor's agent and shows the difference instead of merging it away |
| `provenance.py` | C3 | A table of claims by source, claims made by one source only, and claims whose numbers or dates differ |
| `neff.py` | C4 | Effective number of independent opinions, N_eff = N / (1 + (N - 1) rho), with rho estimated from items with known answers |
| `crossings.py`, `crossings.schema.json` | C5 | A record format for level transitions and a strict checker: an installation is not a crossing, a completion needs an agent-produced artefact, a stop needs the person's own words, skipped levels are listed |
| `safety/` | C6 | Example settings for Claude Code and Codex (plan mode, destructive and network commands denied, secrets unreadable) and a pre-flight checklist |
| `jsonl_log.py` | C7 | Supervision traces as an append-only JSON Lines log |
| `tests/test_patterns.py` | | 28 tests: `python3 -m unittest tests/test_patterns.py` |

## Quick start

```sh
python3 neff.py --demo                      # four models worth about 1.6 independent opinions
python3 crossings.py --demo                 # the checker refusing records that would count an install as use
python3 fanout.py "Your question" --out run # needs at least two agent CLIs installed and signed in
python3 provenance.py run                   # who said what, and where they disagree
```

Check each tool's `--help` on your installed version first: flags change between releases. Work in a folder of
copies, never originals, and read `safety/PREFLIGHT.md` before letting any agent act on your files. Process-group
stopping in `fanout.py` is POSIX; on Windows use WSL.

## A live run (21 September 2026)

Question: "In one sentence: what is the capital of Australia, and in what year did it become the capital?"
Four tools, all probed live in 4 to 10 seconds, all answered within 25 seconds. `provenance.py` then reported:

```
Same claim, different numbers
- ... chosen as the capital site in 1908 and officially founded and named in 1913 ...: claude=1908,1913,1927; gemini=1908,1913
- Canberra is the capital of Australia, and it became the capital in 1927.: codex=1927; grok=1913
```

Four models agreed on the city and split three ways on the year, because "became the capital" has three defensible
dates (site chosen, city named, parliament moved). That is the paper's point in miniature: agreement is cheap,
the disagreement is where a person has to look.

## What is deliberately not here

No teaching materials, installation prompts, curricula, learner diagnostics or routing logic. The paper describes a
preregistered research programme (OSF, DOI 10.17605/OSF.IO/X4EGQ) by its design only; this repository contains
research instruments and generic patterns, not the programme's materials.

## Related

Working Claude Code plugins built on these patterns: [Sidecall](https://github.com/vadimchernets/sidecall) asks the
agent command-line tools on your computer, and [Roundcall](https://github.com/vadimchernets/roundcall) asks the chat
sites in your browser.

## Licence and citation

MIT (see `LICENSE`). Please cite the paper (see `CITATION.cff`). The author develops multi-model orchestration
methods and has filed related patent applications (pending; no patent has been granted).
