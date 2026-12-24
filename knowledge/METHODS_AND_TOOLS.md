# METHODS_AND_TOOLS.md — reusable recipes for TH-Lab studies

Zero-cost, CPU-only recipes. Dependencies: Python 3 (standard library + `numpy`/`scipy`
where the study already uses it, `pytest`); PDF page counts and text checks use optional
`pymupdf`; LaTeX is built with **Tectonic** (`tectonic -X compile latex/main.tex`).
No paid service, no external CDN, no LLM API in the reproducible path.

---

## 1. Study skeleton

```
studies/<YYYY-MM>-<slug>/
├── README.md              # English: question, artefacts, validation status, reproduce, limitations
├── README.ko.md           # Korean mirror of README.md
├── AUDIT_CHECKLIST.md     # tick every item before release
├── src/                   # code (regenerable pipeline)
│   ├── check_numbers.py   # number audit, exit 0 only on zero mismatches
│   └── code_hash.py       # AST-normalized code hash (docstrings/comments ignored)
├── tests/                 # pytest tests for every theoretical identity and update rule
├── results/               # merged JSON + parts/<condition>.json (resumable)
├── figures/               # PNG previews
├── latex/ or paper/       # main.tex, macros.tex, tables/, figures/, main.pdf
├── manuscript_kr.md       # Korean summary of the manuscript
└── <slug>_package.zip     # public package, byte-identical to the folder's package files
```

Create one with `python3 platform/new_study.py --slug <slug> --title "<title>"`.

---

## 2. Deterministic simulation pipeline

1. **One condition = one part JSON.** Name it after the condition (`algo_logit_N2_q.json`,
   `cs_0.25.json`, ...). Write immediately when finished so a run is resumable.
   Record `code_sha256` per part with the **AST-normalized hash** (`src/code_hash.py`
   written by `platform/new_study.py`; same code as `platform/normalized_hash.py`):
   comments and module/class/function docstrings are removed before `ast.unparse`, so
   editing a docstring or comment does not change the hash and does not force a
   `--force` re-run, while any semantic change still changes it. Studies finished
   before 2026-12-23 keep their raw-byte hash; do not rewrite their experiments.py.
2. **Common random stream.** One seed (e.g. `20261216`) per condition; advance all S seeds
   (S = 30 in the studies) simultaneously in a vectorised numpy loop. This reduces
   Monte-Carlo noise across conditions — say so, and note that bootstrap intervals then
   are slightly narrower than independent streams would give.
3. **Store raw per-seed arrays** (`delta_seed`, `cs_index_seed`, `price_mean_seed`, block
   trajectories). Merge with a separate `--merge` step; the merged file must be
   byte-identical on re-run.
4. **Bootstrap CIs.** Percentile bootstrap over seeds, B = 2000 (2.5/97.5%), report the
   mean with [lo, hi]. Keep clipped and unclipped index (`delta_raw_mean`) side by side.
5. **Benchmarks first.** Compute exact Nash/collusive fixed points (Brent, tolerance
   1e-15) and the uniform-random-play benchmark by enumerating K^N profiles; validate the
   simulator against the benchmark (e.g. ε_floor = 1 reproduces Δ_rand).
6. **Metrics from code, tested.** Every index normalises between two explicit benchmarks;
   evaluate it at both to catch sign errors (see LESSONS L-10, L-11).

---

## 3. Number pipeline: JSON → macros/tables → LaTeX → PDF audit

- `src/build_tables.py` reads `results/<merged>.json` and emits:
  - `latex/macros.tex` — one `\newcommand` per number, formatted by a fixed precision
    rule (`f0`, `f2`, `f3`, `pct:`, `derived:`, `max@`, `min@`, `ratio:`);
  - generated tables under `latex/tables/*.tex`;
  - `results/macro_claims.json` — the resolving spec of every macro.
- The manuscript uses **only macros** for numbers (`\DeltaBase`, `\DirDepth`, ...); hand
  typed numbers in prose are avoided. Brace every macro before a following digit
  (`\DeltaBase{}`), see LESSONS L-07.
- `src/check_numbers.py` has four checks (all must pass, exit 0):
  1. **Regeneration** — re-run `build_tables.py`, compare macros and tables byte for byte.
  2. **Claim resolution** — re-evaluate every spec against the results JSON and re-format.
  3. **PDF extraction** — extract `latex/main.pdf` text with PyMuPDF and require every
     macro value to appear.
  4. **Control-word typo scan** — flag any `\Macro` immediately followed by a digit.
  Print `--json` with a `verdict: PASS (0 mismatches)` field for the platform gate.
- Changes to prose that mention numbers/definitions: check by hand or add a test/audit
  needle in `docs/validate_site.py` if the number appears on the site.

---

## 4. pytest recipes (minimum test set)

- Equilibrium FOCs: closed-form vs finite differences; root residuals < 1e-12.
- Closed-form derivatives vs finite differences (`∂CS/∂p_i = −q_i`).
- Hand-computed one-step update (Bellman/Q-update with penalty and fine) matched to 1e-12.
- Index definitions and ranges (Δ∈[0,1]), Δ_rand reproduced by the simulator.
- Metric boundary cases (e.g. DIR depth includes t=0; return time definition).
- Determinism: same seed → identical arrays.
- Result integrity: JSON schema, seeds count, part files ↔ condition registry.
- Invariants such as counterfactual payoffs agreeing with the realised payoff on the
  diagonal.
- Run per component from its folder: `python3 -m pytest -q tests` (~5–25 s each).

### Comparative statics and interior-optimum boundaries (2026-12-22, Study 20 M1/M2)

Two checks are mandatory for every proposition — each catches a defect an independent
audit found only after release:

1. **All proposition parameters.** Run a finite-difference sign check for *every*
   parameter that appears in the proposition; omitting one (e.g. `beta`) is a FAIL.
   Never check only the parameters you happened to vary.
2. **Both sides of a boundary.** When a sign holds only under a condition such as
   `h >= v`, cross-sample inside and outside it (`h >= v` AND `h < v`), not only the
   baseline regime (`h > v*kappa` misses an increasing branch).

`platform/new_study.py` writes these helpers into `src/verify_theory.py`:

```python
def central_diff(f, x, i, rel=1e-6):
    h = rel * max(1.0, abs(x[i]))
    xp = list(x); xp[i] += h
    xm = list(x); xm[i] -= h
    return (f(xp) - f(xm)) / (2.0 * h)

def check_param_signs(f, x0, names, expected, rel=1e-6):
    missing = [n for n in names if n not in expected]
    assert not missing, f"missing finite-difference sign check: {missing}"
    for i, name in enumerate(names):
        d = central_diff(f, x0, i, rel=rel)
        got = 1 if d > 1e-8 else (-1 if d < -1e-8 else 0)
        assert got == expected[name], (name, d, expected[name])

def both_sides(boundary_side, eps=1e-3):
    # e.g. h >= v: boundary_side = lambda d: [v + d, ...] -> v+eps and v-eps
    return [(+eps, boundary_side(+eps)), (-eps, boundary_side(-eps))]
```

Example: `check_param_signs(f, x0, ["alpha", "beta", "p"], {"alpha": -1, "beta": -1, "p": 1})`
and `for _, x in both_sides(lambda d: [v + d, kappa, ...]): ...`.

### Semantic pins shipped by default in the skeleton (2026-12-24, Study 26-27 audits)

`platform/new_study.py` writes `tests/test_semantic_pins.py` and the hook functions into
the new study; replace the synthetic TODO examples with the study's own values:

1. **P1 derived-only macros** — `check_derived_macros(emitted, recomputed)` in
   `src/check_numbers.py`: recompute every macro with no condition field behind it from
   the raw records by plain arithmetic (never by calling `derived()` again; LESSONS L-181)
   and compare with the emitted macro string (negative control: edit one emitted value).
2. **P2 direction phrases and inequalities** — in `src/verify_theory.py`:
   `check_direction_phrase(f, x0, names, parsed)` compares the direction map read off a
   printed sentence with central finite differences (an omitted parameter is a FAIL);
   `negative_control_directions(...)` flips one direction and requires a FAIL;
   `pin_literal_with_negative_control(text, phrase, old, new)` pins a full sentence or an
   inequality literal as a unique string (`'rises'->'falls'`, `'<'->'>'`).
3. **P3 document tokens** — `check_required_document_tokens(texts, required)` and
   `REQUIRED_DOC_TOKENS` in `src/check_numbers.py`: every required headline numeric token
   must appear in `README.md` / `manuscript_kr.md` (digit/dot boundary match, so a token
   cannot hide inside another number; negative control: substitute one token).

---

## 5. LaTeX with Tectonic

- Build command, from the study root: `tectonic -X compile latex/main.tex`
  (portable; no absolute path). It writes `latex/main.pdf`; remove generated
  `main.log` / `main.blg` / `main.aux` before committing (and `.gitignore` covers them).
- `main.tex` inputs relative paths (`\input{macros}`, `\input{tables/...}`,
  `\includegraphics{figures/...}`); Tectonic resolves them against the main file's folder.
- Standard preamble: `article` 10pt, `geometry` 1in, `booktabs`, `graphicx`, `amsmath`,
  `amsthm`, `natbib` (`plainnat`), `hyperref`, `microtype`. With Tectonic/XeTeX omit
  `inputenc[utf8]` (it is ignored and prints a warning).
- Compile check: zero Overfull boxes (rephrase the line; see LESSONS L-13) and no
  undefined citation/reference warnings.
- Number audit must be re-run **after** each recompile because check 3 reads the new PDF.
- Keep tables generated from JSON; set table widths with `\small` and plain `tabular`
  (`table-scroll` not needed in print).

---

## 6. Independent adversarial verification loop

1. Freeze a copy of the package in an isolated temp directory (do not edit the original).
2. Re-run: tests, number audit, Tectonic compile, and at least 5 representative conditions
   for **all saved seeds**; diff arrays (expect max abs difference 0.0) and compare the
   merged JSON hash.
3. Adversarial checks:
   - bibliography vs Crossref/arXiv API (authors, title, year, DOI/arXiv number);
   - index definitions at both benchmarks (direction, range);
   - prose definitions vs code (DIR, exception lists, counts);
   - privacy/internal-path scan of text, PDF text and ZIP entries;
   - ZIP byte-identity vs folder, `zipfile.testzip()`.
4. Get a third-party agent (not the author of the code) to score the package /10 and
   list fatal / major / minor defects.
5. Fix all of them, regenerate ZIP, re-run tests + audit + compile, then record each
   defect here in `LESSONS_LEARNED.md` and in `RESEARCH_INDEX.json`.

---

## 7. Privacy, path and package hygiene

```bash
# text files (skip binaries/caches)
grep -rnE "[/]workspace|[/]Users/|[/]home/|C:.{0,2}Users|@(gmail|naver)[.]com|010-[0-9]{4}-[0-9]{4}" \
  --exclude-dir=.git --exclude-dir=__pycache__ --exclude="*.pdf" --exclude="*.png" --exclude="*.zip" .
```

- Also extract PDF text (PyMuPDF) and every ZIP text entry and scan the same regex.
- ZIP: build with a single top-level prefix folder, sorted file list, excluding
  `__pycache__`, `.pytest_cache`, logs, internal verification drafts; verify all entry
  bytes equal the folder files, `testzip() is None`.
- Author credit is always `TechforHuman (@NewtechforLife)` · `Independent Researcher`.

---

## 8. Publishing a study on the static site (`docs/`)

1. After writing `docs/papers/<slug>.html` (bilingual page, Scholar meta, figures referenced
   as `../assets/figures/<prefix>-figN-<label>.png`), run
   `python3 platform/publish_study.py --id S<N> --dry-run` to see the plan, then
   `python3 platform/publish_study.py --id S<N> --nav-ko "<짧은 국문 라벨>" --nav-en "<short label>"
   --footer-label "<Short name>"` to publish. The single CLI:
   - copies the PDF, package ZIP and figure PNGs into `docs/assets/` (byte-compare, only on change);
   - adds the paper page URL to `docs/sitemap.xml`;
   - inserts the hub card draft, headline-stat draft, nav link (hub + paper page), cite-section
     button and footer links into `docs/index.html` (items already present are left untouched,
     so a second run prints `up_to_date` — idempotent).
   Review the drafts marked `publish_study:draft` and the manual prose fields it lists
   (hub `<title>`/description, 20-sentence summary, verification-status table). The hero
   `<h1>` and `<p class="lede">` are short fixed text (2026-12-24) and are never
   appended to by the script.
2. Create `docs/papers/<slug>.html` from an existing paper page. Requirements checked by
   `docs/validate_site.py`:
   - English default (`<html lang="en">`, `<body class="lang-en">`) and a language toggle
     button with `data-lang-toggle`, `site.js` loaded;
   - **equal counts** of `t-ko`/`only-ko` and `t-en`/`only-en` classes;
   - Google Scholar Highwire meta tags (`citation_title`, `citation_author`,
     `citation_publication_date`, `citation_pdf_url` — absolute `https://` URL matching
     the PDF filename);
   - every internal link resolves, every `<img>` has alt, width and height;
   - no external resource loads (zero-cost rule).
3. Run `python3 docs/validate_site.py --strict` → 0 errors, 0 warnings. `validate_site.py`
   registers new studies automatically from `knowledge/RESEARCH_INDEX.json` (PAPERS, PDF list,
   ZIP list and the sitemap page set/count are derived — no manual edit needed); optionally
   add spot-check numbers for the new page to `check_citations_consistency`.
4. Sync `research/website/` with `docs/` if both exist (`diff -rq` must be empty).
5. Commit (`study(<slug>): ...` / `docs: ...`), push `main`, wait for the Pages build,
   then check the live hub, paper page, PDF and Korean toggle in a browser and save
   screenshots under `evidence/` (outside the public repo).

---

## 9. Platform gate

```bash
python3 platform/new_study.py --help
python3 platform/publish_study.py --list      # publish / sync a study to docs/ (idempotent)
python3 platform/audit_repo.py      # runs: all studies tests, RESEARCH_INDEX schema,
                                    # static pre-audit gates G1–G4 (vacuous test assertions,
                                    # manuscript status vs index, figures vs make_figures.py /
                                    # latex/figures, owner-name/privacy/path scan), 
                                    # docs validator --strict (0 errors/0 warnings),
                                    # privacy/path scan (text + PDF + ZIP) = 0 hits
```

Run it before every commit/push. Do not commit on FAIL.

---

## 10. Quick command card (S2 study)

```bash
cd studies/2026-12-multi-agent-collusion
python3 -m pytest -q tests/test_collusion.py     # 38 passed, ~5 s
python3 src/experiments.py --group algo --workers 4   # ~30–40 min all groups
python3 src/experiments.py --merge
python3 src/build_tables.py                       # 134 macros + 11 tables
python3 src/make_figures.py                       # 5 figures
tectonic -X compile latex/main.tex                # 17-page PDF
python3 src/check_numbers.py --json               # PASS, 0 mismatches
```
