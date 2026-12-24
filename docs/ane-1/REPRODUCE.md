# Audit guide and technical appendices

[Technical report](REPORT.md) · [Bibliography](REFERENCES.md) · [R1 analysis inputs and source digests](inputs.sha256)

## A. Offline replay

Use CPython **3.11.18**, standard library only, and a clean copy of the repository. In the review bundle enter `repository/`. Git users can instead apply the proposed patch to the exact base described in the bundle. No hardware, networking or administrative access is involved.

```sh
python3.11 -B -m unittest discover -s analysis -p 'test_*.py'
python3.11 -IB docs/ane-1/analysis/reproduce.py
```

The verifier checks the input inventory, both original analyses and the separate reviewer calculation. It builds all six derived CSVs, summary JSON and three SVGs in temporary storage and compares their bytes. It checks planned order, attempts, work, warmup stability, idle controls, clock fields, figures, headline values and internal links. A changed result stops the check. To inspect the original energy rejection separately, run the following from the repository root.

```sh
python3.11 -IB analysis/fixed.py results/2026-12-23-m4-max
python3.11 -IB analysis/fixed.py docs/ane-1/evidence/energy
(cd docs/ane-1/evidence/energy && python3.11 -B replay.py)
(cd docs/ane-1/evidence/energy && python3.11 -B ../../analysis/decomp.py)
```

The second command returns the original rejected coverage under each request. The third emits both the original outcome and a post hoc analysis. The fourth is Astra's auxiliary check, which assumes original CSV order within arms. R1 separately binds block, position and arm. Run the helper scripts without `-O` so their historical assertions stay active. No changes to their tolerances are needed.

The repository analyzer and both exported fixed-work analyzers agree on the recorded totals. Python 3.11.18 reproduced the overnight JSON and morning reconstruction **byte for byte**, including the original morning rejection object. A separate CPython 3.12.16 morning replay changed nine numeric leaves by at most 3.552713678800501 × 10⁻¹⁵. It failed byte identity. This is consistent with summation-order effects. We retained the stricter 3.11 contract. The [reviewer output as supplied](analysis/analysis-results.txt) and [local 3.11 replay](analysis/astra-local.txt) differ in four final-digit values by at most 5.329070518200751 × 10⁻¹⁵. The original verifier and the auxiliary calculation are different tests.

### Optional prompt check

Supply an uncompressed Bash 5.3 `doc/bash.info` whose SHA-256 is `e64164b06027fad39355387b7c51c96a15610333b10c86c6d4ffe3e2f0f53670`. The reviewed installation was Bash 5.3.20. The offline archive omits this manual and the full prompt.

```sh
out=$(mktemp -d)
python3.11 -IB workload/make_prompt.py /path/to/doc/bash.info "$out/prompt.txt"
shasum -a 256 "$out/prompt.txt"
```

Expected UTF-8 digest is `1b3b1cfc2a3b4f13a1933a92b37f7950c8d685f5f02b89538d44701edbd27f4e`. Rehearsal-rendered text digest for both arms was `59e61a3ad644678ff48b615a1690ef55b3d78e38375d1e3d0c1c2fbc1a2b2864`. Rendered IDs digest was `c45f98860d263e2eff3b20f2742bfce3e67d7392ac8f81f14d94f39d4146aa0d`. A model-free replay can check the prompt if given the manual. It cannot rerender the historical token stream independently.

## B. Evidence map

- **Overnight originals.** [Requests](../../results/2026-12-23-m4-max/requests.csv), [analysis](../../results/2026-12-23-m4-max/fixed-work.json), [answers](../../results/2026-12-23-m4-max/unscored-answers.json) and [placement files](../../results/2026-12-23-m4-max/) belong to the unsampled job. Its header-only power CSV is an export placeholder. No power file was written by the overnight workers.
- **Morning originals.** [Requests](evidence/energy/requests.csv), [power rows](evidence/energy/power.csv), [source audit](evidence/energy/audit.json), [outcome](evidence/energy/cells.json) and [analysis](evidence/energy/results.json). The top-level `original_analysis` is frozen-method output. `posthoc`, `requests` and `sensitivity` describe the separate reconstruction. The repository CSV copies use LF endings. Original byte streams, original verifier and per-cell placement files are preserved in the supplied review ZIPs. Relative `placement_log` entries refer to the respective original records directory.
- **Source chronology.** [History](evidence/history/) retains plans, environment snapshots, receipt extracts and original dependencies. Read “pending” and “untested” fields as of their preparation date. Later booking, dispatch and closure evidence supersedes readiness language. The [source index](evidence/sources.json) maps logical labels to SHA-256 and local modification time, including morning controller pins. Timestamps on copies or ZIP members are not launch receipts.
- **Local checks.** [Controls](evidence/controls.json) reduces day and night logs without private process identities. We matched the raw morning stream hashes to the original audit, inspected its local field extraction and checked the exported rows. The prior capture audit compared each elapsed duration, timestamp offset and three converted powers against the raw XML. Reviewers receive the resulting receipts. They cannot independently authenticate private XML, scripts outside the package, device placement, host exclusivity or hidden token IDs. Morning hardware and library attribution relies on shared frozen inputs and the same host. There is no new separate hardware inventory.
- **Reviewer input.** The handoff manifest and auxiliary source were checked before running the auxiliary calculation. The two original sanitized archives and sidecars accompany the review bundle separately from the documentation patch. The morning report, raw-to-export audit source and independent reverse-integration check live in the energy archive. The overnight archive contains the original harness and controller sources. No historical launcher should be invoked to reproduce the tables.

## C. Data dictionary

| File or group | Row and fields |
|---|---|
| Both request CSVs | One recorded request. Composite key `phase-block-position-arm`. A = Metal, B = Core AI. Phase `latency` is overnight, `energy` is sampled morning. `scored`, `qualified`, `completed` refer to the fixed-work request. `quality_pass` and `exclusion` address summary quality. `stop_reason`, output digest and native ID counts audit the cap. Missing timestamps and ID hashes are unknown. |
| Timing columns | Integer monotonic nanoseconds. `submit_ns`, `first_chunk_ns`, `complete_ns` delimit application intervals. ID times and native prefill duration are blank. `native_reported_ttft_s` is seconds, `native_*_tps` report IDs/s. `pre_*` and `post_*` delimit loaded idle. Do not difference clocks across sessions. |
| Morning power and audit | Each row is one frame in original stream order within `request_id`. End minus start gives measured elapsed ns. Ends repeat because date precision is one second. Never sort these rows to reconstruct the clock. CPU, GPU and ANE in watts, combined column empty. Audit fields are stream SHA-256, frame count, wall minus monotonic offset ns and idle attempt counts. |
| Controls | Per-attempt `cpu-idle` and `pre-score-idle` arrays give number of tries, elapsed seconds, final one-minute load and highest average process CPU percent. `warm_ns` contains all discarded durations. `canary` has reference and current ns. Marker counts are begin and end. Gate-save times are file times. `drift_ns` is absolute clock-offset change. The failed attempt has no scored request. |
| [Ledger](tables/ledger.csv) | One row per planned position, including omissions. Flags are 0/1. Attempted means the process reached warmup. Durations for the two idle gates exclude cooldown. `canary_pct` is signed percent change. Blank denotes unavailable or inapplicable. |
| [Requests](tables/requests.csv) and [exploratory subset](tables/exploratory.csv) | Wall, chunk and remaining seconds, native TTFT and ID rates. Every joule or watt field here is exploratory. `width_ms` is compatible origin width. `longest_ms` is that request's longest interval. `left/right` use extreme origins. `earlier/later` translate the stream. `pre_only/post_only` replace mean idle. `front_first/rest` split at the observed chunk. `minus/plus` shift this split by the longest interval. |
| [Statistics](tables/statistics.csv) and [paired](tables/paired.csv) | Marginal counts, medians, extrema and IQRs by configuration. Paired rows use the ratio orientation shown. `blockN` is the block estimate. `omitN` is the median excluding that block. `ABBA/BAAB` are order-specific medians. `lo95/hi95` are bootstrap endpoints. Rate ratio B/A and duration or energy ratio A/B follow the frozen convention. Power A/B is descriptive. |
| [Matched](tables/matched.csv) and [summary](tables/summary.json) | First five blocks matched by position. Delta is sampled minus unsampled ms. Ratio is sampled/unsampled. Summary contains marginal distributions, output-length proxies and differences-of-medians shares. |

## D. Claim-to-evidence index

All new table and figure calculations use supplement **R1**. [Source pins](inputs.sha256) identify the exact code. Historical files are inputs. [derive.py](analysis/derive.py) validates and reduces them. [figures.py](analysis/figures.py) draws from those same rows.

| Claim | Source fields | Calculation and output |
|---|---|---|
| 24 primary observations and no completed summaries | Overnight counts, `qualified`, `quality_pass`, `output_sha256`, [rehearsal](evidence/history/rehearsal.json) | R1 ledger and [answer hashes](../../results/2026-12-23-m4-max/unscored-answers.json), also checked across the 20 morning rows |
| Metal 7.92% shorter, Figure 1 | Overnight `complete_ns − submit_ns` | Frozen [fixed.py](../../analysis/fixed.py) wall A/B, 100 × (1 − median block ratio), R1 paired `latency,wall_s` |
| First visible text advantage and Figure 2 | Overnight `first_chunk_ns`, `submit_ns`, `complete_ns` | R1 `chunk_s` and `remaining_s` per request. Difference of marginal chunk medians |
| Reported TTFT and rates | Native fields in each CSV | R1 `ttft_s`, `prefill_tps`, `decode_tps`. Direct ID metrics missing. Proxy uses `chunk_s` and native rates |
| Five recorded morning blocks, zero qualified energy | [Failure](evidence/energy/failure.log), power rows and original analyzer | R1 ledger and `original_analysis.requests.*.energy_unavailable` in [results](evidence/energy/results.json) |
| Exploratory 13.22×, net and gross medians, Figure 3 | Ordered elapsed ns, rail W, idle and request boundaries | Historical [alignment](evidence/energy/replay.py) and [integration](evidence/energy/analyze.py). R1 `net_j`, `gross_j`, `net_w`, extreme origins, shifts and single-bracket rows |
| Exploratory 93.56% | First chunk and net energy per segment | [Auxiliary analysis](analysis/decomp.py), independently integrated in R1. See `front_share`, `front_first_j` and `net_j` |
| Google comparison | [Source table transcription](../../results/2026-12-23-m4-max/reference.csv) and [bibliography](REFERENCES.md) | Printed figures only. No paired raw data for Google |
