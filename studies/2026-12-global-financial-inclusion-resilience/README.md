# Study 31 (S31) — Global financial inclusion, digital gaps and household resilience

**Status:** local-complete (`measured`, not published). First-round third-party independent
adversarial verification (TH-Lab rule 5) was completed on 2026-12-25 by a separate agent:
**8.5 / 10, publishable** (0 critical, 0 major, 10 minor m1–m10 closed;
`independent_verification_report.md`). A second-round re-audit, human peer review and the remaining
sealed-tamper gate reinforcement (15 kinds) have not been performed. DOI: none (not published).

**Question.** Where are the blind spots in global financial-inclusion data, how long are reporting
lags, and how are mobile-money/digital-payment diffusion and household saving, borrowing and
emergency-fund resilience associated across economies and within economies over time? All estimates
are observational associations, not causal effects.

## Headline results (associated, not causal)

- **Two-sided data blind spot.** Findex 2024 account data cover **141 of 162** real economies
  (87.0%; 96.8% of their adult population), while 20 economies (12.3%) lag more than two years and
  low-income coverage is only 64.0% (16 of 25). The 2024 detailed saving/borrowing/emergency module
  exists for only **98 of 141** economies; **42 of 48** high-income economies lack it (6 of 48 have
  it), against 16 of 16 low-income and 40 of 40 lower-middle-income economies. The mobile-money
  indicator is missing for 60 economies, mostly high-income.
- **Unbanked adults.** Population-weighted account ownership is **78.0%** in 2024 (country mean
  70.6%), leaving **1269.0 million** unbanked adults; 56.1% of them live in lower-middle-income
  economies and 21.5% in Sub-Saharan Africa. Mean within-country account gaps are 6.24 pp (gender),
  11.62 pp (richest 60% vs poorest 40%) and 18.44 pp (secondary vs primary education).
- **Saving and borrowing are strongly associated with digital diffusion; emergency resilience is
  not, once income and telecom controls are included.** Cross-section (standardised β, HC1): mobile
  money is associated with 0.670 SD of saving any money and 0.777 SD of formal saving; digital
  account with 0.717 and 0.803 SD. Emergency-fund ease is associated mainly with digital merchant
  payments (0.303 SD, 95% CI 0.101–0.505); mobile money (−0.028) and digital account (0.113) are
  indistinguishable from zero.
- **Within-country panel (two-way FE, 2014–2024).** Digital payment is associated with 0.214 pp of
  emergency possibility per pp (95% CI 0.050–0.378; 6.05 pp per SD) and 0.371 pp of saving any money;
  mobile money with 0.355 pp of saving any money and 0.471 pp of formal saving.
- **Nonlinearity and channels.** Formal borrowing vs digital account is convex: squared term 0.0040
  (p<0.001), hinge slope change 0.3161 pp per pp at the 47.5% median (p=0.002), slope above 0.4575.
  In the same 76 economies, mobile money has a stronger conditional association with saving any
  money than a bank account (difference 0.502 SD, p<0.001) and with formal saving (0.326 SD,
  p=0.004), but not with formal borrowing (difference −0.067 SD, p=0.667).
- **Gap accounting (descriptive).** The high-income minus low-income account gap is 46.11 pp;
  log GDP per capita carries 43.96 pp (95.3% of the gap) and the endowment component 45.86 pp
  (99.5%). Gender gaps are 6.24 pp in account ownership and 8.14 pp in emergency-fund ease;
  gender gaps in internet use and mobile-phone ownership account for 33.7% (same-country controls)
  to 62.6% (covariates only) of the account gap and 56.4% to 37.9% of the emergency gap.

## Data sources (public, zero-cost)

All raw files are public World Bank products fixed by SHA-256 in `data/manifest.json`
(21 files, 33.4 MB). Three legacy World Bank API endpoints (`FX.SAV.TOTL.ZS`,
`FX.BOR.TOTL.ZS`, `FX.EMER.TOTL.ZS`) answered HTTP 200 with an "Invalid value" body and are
recorded as **failed probes** in `data/data_inventory.json`; the official Findex 2025 CSV is used
instead. No paid API, no private data, no personal data.

- `GlobalFindexDatabase2025.csv` (country-level Findex 2025 indicators), glossary XLSX,
  questionnaire PDF, Little Data Book on Financial Inclusion 2025 PDF.
- 15 WDI series (2010–2024), 3,990 records each: GDP per capita PPP, internet users, mobile
  subscriptions, urban share, population, female labour-force participation, secondary enrolment,
  $3/day poverty, Gini, electricity access, private credit, GDP growth, inflation, fixed broadband,
  population 15–64, plus World Bank country metadata.

## Layout

```
src/                 fetch_data, build_data, stats_utils, analysis, build_tables,
                     make_figures, verify_bib, check_numbers, build_package, empirical_checks
data/                manifest.json, data_inventory.json, raw/, processed/
results/             analysis_results.json, macro_claims.json, bib_verification.json
paper/               main.tex, main.pdf, refs.bib, macros.tex, tables/, figures/
figures/             six PNG figures (same bytes as paper/figures/)
tests/               pytest suite (stats, data, analysis, tables, pins, gates)
manuscript_kr.md     Korean plain-language summary (three-item format)
AUDIT_CHECKLIST.md   measured / not-run / estimate separation and gate results
global_financial_inclusion_package.zip   reproducible package
```

## Reproduce

From this folder:

```bash
python3 src/fetch_data.py --force      # downloads raw public files
python3 src/build_data.py              # processed CSV + inventory
python3 src/analysis.py                # results/analysis_results.json
python3 src/build_tables.py            # macros.tex + 14 tables
python3 src/make_figures.py            # six figures
python3 src/verify_bib.py              # live Crossref + URL verification
python3 -m pytest -q tests
python3 src/check_numbers.py --json    # full audit; must print PASS (0 mismatches)
python3 src/build_package.py           # deterministic ZIP
```

Tectonic (v0.17.0) compiles `paper/main.tex` to a 21-page PDF with **zero TeX warnings** (the
container prints a Fontconfig environment notice that is not a document warning; the kept
`paper/main.log` contains no Overfull/Underfull/LaTeX/Package warnings). Our build was compiled
with `SOURCE_DATE_EPOCH=1798174391` (2026-12-25 04:53:11 UTC); set the same epoch to reproduce the
recorded `paper/main.pdf` bytes. Without it only the PDF `creationDate` differs, so re-run
`python3 src/build_package.py` after compiling (otherwise G9's ZIP byte check fails).

## Validation status

| Claim | Status | Evidence / bound |
|---|---|---|
| Raw files fixed by SHA-256 | **measured** | `data/manifest.json` (21 files, 33.4 MB); G2 re-hashes every file |
| Findex 162 economies, 141 in 2024, 98 detailed, 81 mobile money | **measured** | raw CSV -> `data/processed/`; G7 re-derives every Findex cell |
| Account 78.0% pop-weighted, 1269.0m unbanked | **measured** | `results/analysis_results.json`; cross-section 141 economies; compared with Little Data Book 78.7% (coverage caveat) |
| Cross-section and panel associations | **measured (observational)** | 24 cross-section + 28 panel models; HC1/CR1 CIs; no causal identification |
| Quadratic/hinge nonlinearities | **measured (descriptive)** | 10 pairs; turning points sample-specific, not policy thresholds |
| Mobile-vs-bank horse race | **measured (same 76 economies)** | joint model; not a global ranking |
| Oaxaca and gender gap accounting | **measured (descriptive)** | covariate contributions, not causal decomposition |
| Third-party independent verification | **done (Round 1)** | 2026-12-25 separate agent, isolated copy: 8.5/10 publishable; 0 critical, 0 major; 10 minor m1–m10 closed; `independent_verification_report.md`; no second-round re-audit |
| Publication / indexing | **not done** | `status: measured`, not in `published` list |
| External peer review | **not run** | no journal submission |

## Known limitations

1. All results are observational; omitted variables, reverse causality and measurement error remain.
2. Findex is self-reported survey data; sampling error and mode differences (including abridged
   telephone surveys in some economies) are not modelled here.
3. The 2024 detailed module excludes 42 of 48 high-income economies, and mobile money is undefined
   in 60 economies; saving/borrowing/resilience results describe 98 economies and mobile-money
   results describe 81, not the global 141.
4. 21 of 162 economies have no 2024 account observation, mostly low-income.
5. WDI poverty and Gini are stale or missing for about half of economies; poverty+Gini models are
   sensitivities.
6. Extreme-value thresholds are explicit but judgemental; main and extreme-excluded estimates are
   both reported.
7. Gap accounting is descriptive and covariate contributions are correlated.

## AI use disclosure

This study was carried out under the author's direction with the assistance of an AI agent
(model formulation, implementation, analysis, figures, tables, drafting and number verification).
The author reviewed the results and limitations and takes full responsibility for the content.

## Citation

TechforHuman (@NewtechforLife). 2026. *Banking the excluded, connecting the unconnected:
financial-inclusion blind spots, digital-payment associations and household resilience across
economies*. Study 31 (S31), TH-Lab-Pickle. Local study; not published.
