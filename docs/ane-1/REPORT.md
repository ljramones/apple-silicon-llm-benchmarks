# Gemma 4 E2B on Apple M4 Max
## Latency, throughput and exploratory energy measurements with LiteRT Metal and Core AI

**ANE-1 · Technical report R1 · 24 December 2026 · Draft for independent review**
[Study records](#4-what-ran) · [Latency](#5-overnight-latency) · [Energy failure](#7-why-the-original-energy-endpoint-failed) · [Reconstruction](#8-exploratory-energy-reconstruction) · [Audit guide](REPRODUCE.md) · [References](REFERENCES.md)

### Abstract

For a reader waiting for text, the Core AI configuration delivered the first nonempty text chunk about **1.05 seconds earlier**. For a caller waiting for the full 128-ID response, **Metal used 7.92% less wall time** in the paired overnight analysis. Both findings concern one fixed workload on one 128 GB M4 Max. We compared two LiteRT-LM configurations of Gemma 4 E2B using the same prompt, 16,000 native input token identifiers (IDs) and 128 generated IDs. All 24 unsampled requests qualified. The median block ratio of Metal to Core AI wall time was 0.92081 (empirical 95% block bootstrap interval 0.92028–0.92235). Both answers were truncated.

**Zero energy observations qualified under the original protocol.** A second session captured 20 requests before a sampler authorization failure. Whole-second timestamps prevented direct integration of the subsecond samples. A separate post hoc reconstruction suggests a Metal/Core AI ratio of **13.22×** for above-idle component energy under explicit timing assumptions. This estimate is exploratory. The latency result stands independently. Different model files and incomplete physical placement evidence limit every comparison to the two deployed configurations.

| Endpoint and status | A · Metal | B · Core AI | Interpretation |
|---|---:|---:|---|
| Unsampled request time, qualified | 6.042 s | 6.558 s | A finished sooner in 12 of 12 pairs |
| Unsampled first text, qualified | 4.805 s | 3.750 s | B returned visible content earlier |
| Unsampled native prefill | 3,360 IDs/s | 4,347 IDs/s | B processed the prompt faster |
| Unsampled native decode | 101.83 IDs/s | 44.71 IDs/s | A generated subsequent text faster |
| Original net energy | Unavailable | Unavailable | 0 qualified on either arm |
| Exploratory net energy | 339.64 J | 25.94 J | Reconstructed from five morning blocks |

Table entries are marginal medians for 12 requests per arm overnight and 10 per arm in the reconstruction. Paired comparisons below use a different estimator. [Source table](tables/statistics.csv) · [Paired estimates](tables/paired.csv)

## 1. Questions and scope

1. Which configuration reaches the first text, handles the prompt, generates IDs and completes the fixed request sooner? Does run order change the direction?
2. What survives the original energy acceptance test? What depends on reconstructing the sample clock or choosing an idle baseline?
3. Where do these results agree with Google's M4 Pro experiment, and what prevents a direct replication claim?
4. Which measurements would inform a future Java 25 runtime?

**Prefill** processes input context. **Decode** generates subsequent output using stored attention state. A token ID is a tokenizer index, not a word. The user-facing boundaries are submission, first streamed content and completion. Work inside those boundaries can include template processing, queueing, backend computation, sampling and text delivery. The two application intervals do not cleanly separate model stages.

## 2. Evidence and decisions

All times below use Toronto EST (UTC−05:00). File modification times document local chronology with lower evidentiary weight than acquisition receipts. The [source inventory](evidence/sources.json) gives exact digests and times. The repository snapshot for this draft is [bae9464](https://github.com/ljramones/apple-silicon-llm-benchmarks/commit/bae9464cd7a794a3c4fee175faf150e9b91b1039).

| Local time | Evidence and decision |
|---|---|
| Dec 23, before rehearsal | The [preparatory plan](evidence/history/preparatory-plan.md) sought long-context summary comparisons. A binary-only package intake failed because the Core AI SDK was distributed as source. The retained source-built environment supplied the SDK. No measurements came from the failed intake. |
| 14:22–14:25 | [Rehearsals](evidence/history/rehearsal.json) ran full and reopen checks on each path. Two unfinished answers invalidated the intended completed-summary comparison. The [earlier execution appendix](evidence/history/plan-before-fixed-work.md) still required natural completion by default. |
| 14:56:44 and 15:02:03 | The [amended local plan](evidence/history/PLAN.md) and [repository amendment](https://github.com/ljramones/apple-silicon-llm-benchmarks/commit/cfb1a5fa2893a95c18a61d74e72546e0d19790f9) made unsampled wall time for fixed work primary before scoring. Input, cap, order and rejected answers stayed fixed. Rehearsal outcomes informed this choice. There was no public preregistration. |
| 15:19–15:20 | Initial attempts could not verify Core AI cache reuse or a shared booking. Attributed diagnostic evidence and manual host coordination resolved those gates. The final kit and date-bound job were recorded. |
| 23:00:03–23:55:18 | [Lock acquisition](evidence/history/acquisition.json) for ANE-1-20261223T2300-0500 through [successful disposition](evidence/history/disposition.json). Six latency blocks completed. The conditional energy phase was skipped for lack of noninteractive permission. |
| Dec 24, 08:51:52 | The repository recorded the unsampled study before the morning run. Its CSV and analyzer provide the primary timing inputs. |
| 08:56:03–09:54:15 | Separate [morning booking](evidence/energy/booking.txt), ANE-1-energy-20261224-morning. The Terminal controller reused the fixed workload and processed five blocks. The sixth stopped before scoring. End time comes from the restoration receipt's file time. |
| After capture | Offline application of the frozen coverage test rejected every morning energy interval set. The controller stopped before its normal analysis step. The reconstruction, Astra's decomposition and R1 sensitivity calculations followed capture. No result from an ANE-3 cache investigation enters this study. |

The kit's [plan digest](evidence/history/disposition.json) is `1d452de6653670dd7aded31837e1de19dd485a7401a8cfbefb3ec65b92aed92f`. We recovered the two exports separately, matched original rows and per-request records, and kept the original failure result alongside the post hoc analysis. [Verification and provenance](REPRODUCE.md)

## 3. System, artifacts and input

### Environment

The [host record](evidence/history/environment.json) describes a MacBook Pro with Apple M4 Max, 16 CPU cores (12 performance, four efficiency), 40 GPU cores, 128 GB unified memory, arm64, macOS 27.0.1 build 26A434, AC and High Power mode. The original thermal command could not read the thermal state. Admission used a separate nominal-state check through NSProcessInfo. The same Mac, private environment, checked model pins and host gates served the morning pass. The later controller changed the time bounds, sampling authorization, worker process grouping and idle padding. We have no independent second complete machine inventory or proof that all background conditions stayed constant.

Both paths used CPython 3.11.18, LiteRT-LM nightly, API and builder 0.22.0.dev20261222, Apple Core AI SDK nightly 2.6.0.dev20261222, coreai-core 1.0.0 and NumPy 2.4.6. The [historical dependency lock](evidence/history/requirements.lock) pins the full environment. Offline report generation uses the Python 3.11 standard library alone.

### What the labels mean

Both files came from [litert-community/gemma-4-E2B-it-litert-lm](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm/tree/c6a1202a829ddd234650c1adaebfa7215c935c8b), revision `c6a1202a829ddd234650c1adaebfa7215c935c8b`. Full digests were verified during intake. The launchers checked the frozen inputs. This review used the records and did not rescan weights.

| Arm | Requested path and file | Bytes | SHA-256 |
|---|---|---:|---|
| A | LiteRT GPU through Metal, `gemma-4-E2B-it.litertlm` | 2,481,831,936 | `3bbd6af6e175fec302cf1a0ebbbf13a0dd15a446215e20abec980042d9f27415` |
| B | LiteRT NPU through Apple Core AI, `gemma-4-E2B-it_coreai_4k_32k.litertlm` | 3,199,664,784 | `219d577d9d0b4c41a73af8adeb9a1762ddab1326183daaf543f8c39bc71a3772` |

The [model card and CLI](REFERENCES.md) support the ordinary file for desktop Metal. The GPU-suffixed web file was excluded. The model family uses mixed 2-, 4- and 8-bit weight quantization. The per-tensor weight and activation formats, converter equivalence and exact match to Google's INT4 description remain unverified. The [bundle inventory](evidence/history/bundle-inspection.json) shows different embedding and prefill/decode sections. Different kernels, representations, graphs, memory traffic and dispatch can all affect the comparison.

Both constructors requested 32,768 positions. A's metadata advertises dynamic context with a 4,096 field. Logs list `decode`, `verify`, `prefill_1024` and `prefill_128`, plus a 32,003 to 32,000 graph adjustment. A's actual per-call prefill split and exact active capacity were not exposed. B's fixed metadata lists 32,768. Logs show increasing context buckets ending at 16,384, with `prefill_128_cache_16384` and `decode_cache_16384`. Neither the request setting nor graph inventory proves a 32K measurement.

### Prompt reconstruction and the meaning of completion

Google's exact source document and instruction were unavailable. The fallback uses the GNU Bash Reference Manual, edition 5.3, 18 May 2025, Free Software Foundation, GNU FDL 1.3 or later. The pinned Info file was produced with makeinfo 7.2. The [builder](../../workload/make_prompt.py) reads UTF-8 nodes from “Basic Shell Features” up to “Shell Builtin Commands,” removes each menu and trims whitespace. It joins sections with blank lines and prepends the [instruction](../../workload/instruction.txt) and a blank line to a 66,953-byte chapter prefix. Calibration selected a whole-word boundary for the target count. The instruction requests one concise factual paragraph of about 90 words on command execution, quoting and combinations.

The resulting 67,181 bytes have SHA-256 `1b3b1cfc2a3b4f13a1933a92b37f7950c8d685f5f02b89538d44701edbd27f4e`. The review rebuilt and matched these bytes. Both artifacts contain the same tokenizer digest but different embedded template digests. Rendering the single user turn with the model-turn opening produced byte-identical rehearsal text and 15,999 identical exposed IDs packed as little-endian unsigned 32-bit integers. The runtime reported 16,000 input IDs. The extra ID's identity was not observed. Each scored worker checked the text digest and native counts. Exact scored input sequences were not exported. Equal lengths alone cannot establish identical sequences.

Each call used a fresh conversation, batch one, top-k 1, temperature 0, seed 0, no automatic tools, thinking disabled with zero budget, and multi-token prediction (MTP) disabled in engine and conversation. No prior conversation or explicit prefix state was supplied. The record cannot exclude internal optimization. The compiled engine cache was deliberately reused within an arm.

[Verbatim outputs](../../results/2026-12-23-m4-max/unscored-answers.json) and [rubric](../../workload/checklist.md) show why the endpoint matters. Both texts describe execution order and quoting. B reaches command combinations. A breaks off during backslash handling and B during a list of conditional constructs. Neither is a complete coherent paragraph. The rubric required completion, at least two supported items and no material contradiction. The reported finish reason `stop` does not prove a natural end-of-sequence ID. There was no independent blinded quality evaluation. Every one of 22 recorded requests per arm matched its rehearsal text digest across both sessions.

| Arm | SHA-256 of UTF-8 response | Completed summaries |
|---|---|---:|
| A | `4f122e02fa8b9385f99dfa6cf0a39de50483bab8f144676d0324e77fefdcf276` | 0/22 |
| B | `8cbbe3c30609af431409b9ca255e4ff0313b10ad96d239dbc4483035d84c8e29` | 0/22 |

## 4. What ran

| Pass | Planned | Entered warmup | Recorded fixed requests | Primary latency | Qualified energy | Exploratory energy |
|---|---:|---:|---:|---:|---:|---:|
| Overnight, unsampled | 24 | 24 | 24 | 24 | 0 | 0 |
| Morning, sampled | 24 | 21 | 20 | 0 | 0 | 20 |

The conditional overnight power phase never began. The ledger covers the 24 unsampled slots and the 24 slots of the separately authorized morning pass. [All 48 positions](tables/ledger.csv) · [Reduced gate records](evidence/controls.json) · [Overnight lifecycle](evidence/history/restoration.json) · [Morning lifecycle](evidence/energy/restoration.json)

| Planned control and purpose | Observed implementation and limits |
|---|---|
| Exclusive execution and cleanup | Both controllers used the shared CPU/GPU wrapper, nonblocking file lock, inherited descriptor and owner marker. The overnight process checked the manual booking and date-bound timer. Morning used a new foreground booking and checked prior closure. Wake and backup checks, process scans, and temporary stops of previously active runner services reduced interference. This cannot exclude every unrelated task. |
| Time budget | Night window 23:00–01:00, work cutoff 00:30. Morning reservation 08:56–10:56, work cutoff about 10:26, within the noon limit. Each reserved 30 minutes for restoration. Both reported workers closed and host restored. Overnight lock closure has a receipt. Morning closure is recorded separately with a later free-lock observation. |
| Quiet and power gates | Code requested a 90 s cooldown before each cell, AC High Power, nominal thermal state and display sleep, then verified the display state. Five 1 s CPU intervals, at most 20% per process and one-minute load at most 3.0, with 10 s between failed checks for up to 180 s. A second idle gate followed warmup. Saved passing observations peaked at 10.2% and load 2.81 across the two passes. There is no continuous thermal trace or separate timer receipt for each sleep. |
| CPU stability | Median of five trials, each 32 CRC32 scans over a fixed 8 MiB input. Maximum absolute drift from pass baseline was 0.72% overnight and 1.41% in the morning, inside 5%. This controls one CPU operation only. |
| Warm state and process isolation | A new process and engine per cell. Up to six discarded full calls. The last two durations had to satisfy max/min ≤ 1.01. The first discarded call could count toward this test. All attempts used two warmups except overnight block 6 position 1 (three). The scored call used a fresh conversation in the warmed engine. No retries or slow-value trimming. |

**Placement evidence.** A initialized Metal and reopened serialized inference contexts. A logs included KV buffer-requirement warnings. CPU delegates were also present. B selected Core AI dispatch and NPU signatures. Early reopen logs showed JIT caching enabled and a large temporary directory, insufficient proof of a hit. Later [attributed diagnostics](evidence/history/assessment.json) identified the same specialized resource across fresh processes and ANE activity during those diagnostics. No scored worker triggered the compilation or explicit fallback rejection patterns. Positive dispatch strings can come from initialization or warmup. Negative log searches cannot exclude internal fallback. Power rails aggregate the machine. The physical share of each stage remains unknown.

## 5. Overnight latency

The primary clock starts just before the Python streaming call, after engine opening, warmups, checks and conversation construction. It stops after stream exhaustion, before retrieving benchmark counters or writing records. The first nonempty content string sets the first-chunk clock. This includes application delivery overhead. The runtime's time to first token (TTFT) is a separate counter. Neither the first nor last individual generated ID was independently timestamped. The direct formula (N−1)/(last ID time − first ID time) is unavailable. No native prefill-duration timestamp was exported. Rates below are runtime reports.

| Qualified overnight metric | Metal median [range] | Core AI median [range] | Paired ratio [95% interval] |
|---|---:|---:|---:|
| Wall s | 6.042 [6.021–6.073] | 6.558 [6.487–6.603] | 0.92081 [0.92028–0.92235] |
| First chunk s | 4.805 [4.784–4.836] | 3.750 [3.687–3.795] | 1.27959 [1.27819–1.28261] |
| Native TTFT s | 4.772 [4.761–4.788] | 3.703 [3.640–3.733] | 1.28838 [1.28609–1.29209] |
| Native prefill IDs/s | 3,360 [3,349–3,367] | 4,347 [4,312–4,423] | 1.29353 [1.29122–1.29728] |
| Native decode IDs/s | 101.83 [101.75–102.05] | 44.71 [44.67–44.97] | 0.43944 [0.43877–0.43987] |

![Twelve adjacent overnight pairs, all with shorter Metal times](figures/pairs.svg)

**Figure 1. Qualified fixed-work latency.** Each horizontal segment joins two adjacent observations. The expanded seconds axis makes within-arm spread visible. Block ordering never reversed the direction. [Individual values](tables/requests.csv) · [Block ratios](tables/paired.csv)

![Each request split into time to first text and remaining time](figures/segments.svg)

**Figure 2. Qualified overnight application intervals.** Each bar uses one request's actual boundaries. B gained 1.055 s at the first chunk by marginal medians. From that point to completion A took 1.237 s versus B's 2.808 s. The larger difference after first text explains the reversal. Separately computed medians need not sum to the median wall time. [Source rows](tables/requests.csv)

### Paired estimator and uncertainty

Within each block we paired positions 1–2 and 3–4. Use A/B for positive times and energy and B/A for positive throughput, so ratios above one favor B. Exponentiate the mean of the two log ratios, then take the median over complete blocks. In block 1 (ABBA), 6.020780/6.524132 = 0.922848 and 6.047601/6.582711 = 0.918710. Their geometric mean is 0.920776. The ratio of the two overall wall medians is about 0.92122. The reported reduction uses 100 × (1 − 0.9208103).

| Block | 1 ABBA | 2 BAAB | 3 ABBA | 4 BAAB | 5 ABBA | 6 BAAB |
|---|---:|---:|---:|---:|---:|---:|
| Qualified wall A/B | 0.92078 | 0.92084 | 0.92057 | 0.92294 | 0.92175 | 0.91998 |
| Wall median omitting this block | 0.92084 | 0.92078 | 0.92084 | 0.92078 | 0.92078 | 0.92084 |
| Exploratory net J A/B | 13.913 | 12.989 | 13.166 | 13.321 | 13.217 | Missing |
| Exploratory median omitting this block | 13.191 | 13.269 | 13.269 | 13.191 | 13.244 | — |

Wall interquartile ranges (IQRs) were 0.02852 s and 0.04772 s. The paired IQR was 0.000901, with ABBA and BAAB medians 0.92078 and 0.92084. Alternating order balances some smooth drift and order effects. Common thermal history, serial dependence and fixed ordering remain. The [full tables](tables/statistics.csv) retain sample sizes, medians, ranges and IQRs. [Paired rows](tables/paired.csv) include every block, order split and leave-one-out calculation.

We reproduced the [frozen analyzer](../../analysis/analyze.py). Enumerate every ordered resample of n whole blocks with replacement, preserving repeats and ties (6⁶ = 46,656 or 5⁵ = 3,125). For even n the median averages the middle two. Percentiles interpolate linearly between adjacent sorted values at zero-based index (N−1)q, including quartiles and the 2.5% and 97.5% endpoints. An incomplete pair contributes no ratio. A lone valid pair remains descriptive. Nonpositive signed energy is preserved but excluded from log ratios. A direction requires both order medians and the entire interval strictly on the same side of one. Parity, missing order coverage or disagreement leaves it unresolved.

The intervals describe resampling these observed blocks. They cannot establish independent sampling, correct a clock or unit error, or support inference over other models, prompts or machines. Secondary comparisons were descriptive and had no multiplicity adjustment.

## 6. Morning timing under sampling

These are secondary timing observations from the 20 recorded morning calls. None substitutes for an overnight latency observation. Their independent monotonic application clocks remain usable despite the power timestamp problem.

| Sampled metric, n = 10 per arm | A median | B median |
|---|---:|---:|
| Wall s | 6.043 | 6.567 |
| First text s | 4.806 | 3.749 |
| Remaining s | 1.236 | 2.815 |
| Native TTFT s | 4.774 | 3.696 |
| Native prefill IDs/s | 3,358 | 4,355 |
| Native decode IDs/s | 101.90 | 44.60 |

Matching block, position and arm in the first five blocks gives [morning/overnight wall ratios](tables/matched.csv) with medians 0.99991 for A and 0.99804 for B. Median differences were −0.56 and −12.92 ms. The paired morning A/B ratio was 0.92086. Time of day, host state, previous cache use, sample collection, loaded-idle waits and omission of block six changed together. These numbers cannot identify sampler overhead.

## 7. Why the original energy endpoint failed

**Zero qualified observations.** The [original per-request rejection results](evidence/energy/results.json) are retained under `original_analysis`. All 20 recorded calls failed with “gap/overlap in sampler coverage”. A separate authorization failure prevented the final block.

1. **Coverage.** The sampler requested CPU, GPU and Apple Neural Engine (ANE) power at 100 ms intervals, using unbuffered property-list output. The preflight checked that all channels appeared. In 4,595 delta frames, the XML dates were only precise to a whole second. Median actual duration was 125.694 ms. The controller converted each timestamp to a monotonic end using a wall-minus-monotonic offset and subtracted that frame's elapsed nanoseconds. Consecutive ends often coincide, then jump by a second. A naive sum can double-count some time while skipping other time. The frozen integrator requires exact coverage of both idle intervals and the request. It correctly refused these rows.
2. **Missing block.** The controller refreshed authorization before the 90 s cooldown. Block 6 position 1 (B) passed a 70.3 s initial idle check, two warmups of 6.361 and 6.340 s and a 134.6 s final idle check. Before scoring, [the sampler reported](evidence/energy/failure.log) that a password was required. The stream had zero bytes and neither score marker appeared. A credential timeout is plausible. The records do not establish its cause. The controller treated the worker failure as terminal, recorded the exclusion, restored the host and skipped positions 2–4. No retry, imputation or substitute block entered the analysis.

The original wall and power protocols are separable. Abandoning the reconstruction would remove all quantitative local energy claims and leave the qualified overnight result unchanged.

## 8. Exploratory energy reconstruction

**The following estimates do not pass the original gate.** They quantify what the recorded values imply if the clock and continuity assumptions hold. The [original reconstruction](evidence/energy/replay.py) and [R1 checks](analysis/derive.py) retain both analyses.

### Clock model

Let Eᵢ be the recorded whole-second end converted to monotonic nanoseconds and Dᵢ the running sum of reported elapsed nanoseconds through frame i. Assume adjacent frames are contiguous, durations describe the same timeline, the wall-to-monotonic offset is stable and XML stores a **truncated end**. A common origin t₀ must then satisfy

> Eᵢ − Dᵢ ≤ t₀ < Eᵢ + 1,000,000,000 − Dᵢ for every frame.

Intersect these ranges separately for each request. The lower bound is the largest left endpoint. For integer nanoseconds the last compatible origin is the smallest right endpoint minus one. Choose the integer midpoint. Assign frame i the interval [t₀ + Dᵢ₋₁, t₀ + Dᵢ), starting with D₀ = 0. All 20 intersections were nonempty, with widths 0.372–17.847 ms and median 5.001 ms. The maximum observed change in clock offset was 0.466 ms, below the controller's 1 ms drift gate. A nonempty intersection cannot prove truncation rather than rounding, exclude dropped samples, detect a common shift or establish how the provider labels intervals. The readings themselves were never interpolated.

### From watts to joules

The parser treats each processor field `cpu_power`, `gpu_power` and `ane_power` as milliwatts and divides by 1,000. We checked that mapping against the raw-to-export audit. Absolute calibration and the field-unit convention were not independently measured. A common scale error would change joules even if a ratio survived. Channels are treated as disjoint and summed once. No combined channel is added. This is system-wide component telemetry, excluding display and other unreported system loads.

For each nonoverlapping reconstructed frame, sum watts Pᵢ and weight by seconds Δtᵢ overlapping the interval. Gross energy G = Σ PᵢΔtᵢ joules. Compute time-weighted power separately for each loaded-engine idle bracket (nominal 10.25 s, every bracket ≥10 s, with additional capture padding). For request length T seconds:

> Net J = G − T × (idle W before + idle W after) / 2. Mean net W = net J / T.

Keep signed net energy. For [energy-1-1-A](tables/exploratory.csv), T = 6.050506 s, G = 340.90769 J, pre = 0.30886 W and post = 0.68336 W. The estimated idle contribution is 3.00174 J, leaving 337.90595 J or 55.85 W. Across calls, post minus pre ranged from −1.135 to +0.375 W (median +0.044 W). Residual work during a bracket could bias the subtraction.

| Exploratory endpoint | A median [range] | B median [range] | Paired A/B |
|---|---:|---:|---:|
| Net energy, J | 339.64 [337.47–341.35] | 25.94 [22.76–26.27] | 13.217 |
| Gross energy, J | 342.04 [339.29–343.20] | 28.03 [27.19–28.20] | 12.214 |
| Mean net power per request, W | 56.21 [55.83–56.54] | 3.95 [3.44–4.00] | 14.353 |

The exact B median is 25.944961526 J, which rounds directly to 25.94 J. Net IQRs were 1.81 and 0.91 J. The paired ratio IQR was 0.156, with order medians 13.217 (ABBA) and 13.155 (BAAB). The conditional empirical 95% interval was 12.989–13.913. With only five blocks this reaches both observed extremes. It excludes clock-model and systematic power uncertainty. These data cannot yield battery life, cost, wall-plug consumption or joules per completed summary.

![Exploratory block ratios and sensitivity variants with zero qualified energy observations](figures/energy.svg)

**Figure 3. Exploratory reconstruction only, zero qualified energy measurements.** [Paired data](tables/paired.csv) and [per-request estimates](tables/exploratory.csv). Moving all frames to their earliest or latest feasible origin yields 13.214× or 13.218×. Shifting the entire stream by each request's longest measured interval (132–139 ms) yields 13.106× earlier or 13.271× later. Pre-only and post-only subtraction give 13.172× and 12.986×. The original output also records shifting just the request by the nominal 100 ms. These tests address distinct timing assumptions. None validates the absolute clock.

### How much of the difference precedes first text?

Astra split each request at its own first visible chunk, keeping the same idle estimate for both pieces. We independently integrated both pieces and verified that the signed energies sum to total net energy for every request within 10⁻⁸ J, including when the split moves by the longest frame in either direction.

| Exploratory application interval | A median net J | B median net J | A median net W | B median net W |
|---|---:|---:|---:|---:|
| Submission to first text | 312.87 | 19.36 | 65.08 | 5.17 |
| First text to completion | 25.91 | 6.43 | 20.97 | 2.28 |

The difference between the two **front-interval medians**, divided by the difference between the two **full-request medians**, is (312.8651 − 19.3623)/(339.6397 − 25.9450) ≈ 93.56%. Moving the split earlier or later yields 90.91% or 94.56%. This ratio of differences is neither a median of per-request fractions nor a kernel-level attribution. Stream buffering and first-token work cross these application boundaries. Separate medians need not add. See [Astra's supplied analysis](analysis/decomp.py) and [R1 boundary checks](tables/summary.json).

## 9. Comparison with Google's M4 Pro study

We inspected the archived [Google Developers article](https://developers.googleblog.com/en/run-gemma-4-faster-on-desktop-with-new-litert-accelerators/) and its [original table](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Gemma_4_E2B_on_Apple_Neural_Engine_updated.original.jpg). The table below separates their published values from our observations. [Transcription](../../results/2026-12-23-m4-max/reference.csv) · [Source hashes](evidence/history/official-reference-intake.json)

| Measurement | Google M4 Pro, GPU / NPU | Local M4 Max, A / B |
|---|---:|---:|
| TTFT, s | 7.42 / 3.10 | 4.772 / 3.703, native counters |
| Total, s | 9.06 / 5.95, summary | 6.042 / 6.558, qualified fixed work |
| Prefill, IDs/s | 2,158 / 5,153 | 3,360 / 4,347, native |
| Decode, IDs/s | 77.8 / 45.0 | 101.83 / 44.71, native |
| Incremental component energy, J | 300.3 / 22.6, per summary | 0 qualifying observations. Exploratory 339.64 / 25.94 per fixed request |

Both experiments favor Core AI for input throughput and Metal for generation throughput. Google's displayed TTFT difference is 4.32 s, compared with 1.068 s here. A smaller initial advantage is easier to lose during generation. Google's table labels its energy contrast 13.2×, while dividing the displayed joules gives about 13.29×. We lack Google's unrounded values, estimator and block data. Our 13.22× uses a paired statistic and reconstructed timestamps. Numerical proximity is insufficient evidence of replication.

Google reports a 48 GB M4 Pro MacBook Pro, macOS 27.2.1, INT4 per-channel quantization-aware training, default Metal versus Core AI, roughly 24 pages, 16,000 tokens and about 128 generated tokens, MTP off, and above-idle CPU + GPU + ANE power via powermetrics. The article discusses first-load specialization and cache reuse. It does not establish a matched warmup schedule, exact model hashes, tokenizer boundaries, runtime build, output texts, factual rubric, number of trials, sampler alignment or baseline integration for comparison here. We used different files on macOS 27.0.1, a specified Bash excerpt, and a fixed cap with incomplete outputs. Hardware resources and memory traffic are plausible contributors. These two machines cannot identify GPU scaling, equal ANE performance, or a causal chip effect. Apple's power-tool caveat further limits cross-machine comparisons.

## 10. Implications and limits

### Output length is a hypothesis

The frozen crossover requires first and last ID timestamps in complete blocks. There were **zero eligible blocks** for it. An exploratory application proxy uses time T to the first text chunk and a constant native decode rate r, with total time T + (N−1)/r seconds. Solving for equality gives

> N = 1 + (T_A − T_B)/(1/r_B − 1/r_A).

With overnight medians 4.805034 and 3.750435 s and rates 101.8320 and 44.7142 IDs/s, N ≈ 85.07 IDs. Morning medians give 84.86. Substituting native TTFT instead gives about 86.16 overnight. Google's displayed TTFT and rates give about 462. These figures depend on the chosen boundary. A chunk can contain several IDs and rates may change with length. Only 128 IDs were observed here. No crossover or hybrid run was measured.

### Questions for a future Java 25 runtime

- Would streaming policy change perceived delay? Log first generated ID, first decoded string and first application delivery separately on a validated common clock. Measure tokenizer and callback overhead.
- Can multiple backends share state correctly? Establish tensor ownership, layout, precision, lifetime, coherency and synchronization, then verify a dependent continuation against a reference. Include copies, conversion, synchronization and duplicated weights in any later comparison.
- Does using a warmed JVM change the ordering? Separate class loading, compilation, garbage collection, native calls and steady inference. Check repeated processes and fresh conversations. No Java runtime was tested here.

### Prospective confirmation

1. Freeze versions, hashes, prompts and statistical units before collecting confirmatory data. Use multiple prompt classes and lengths, several output caps spanning the proposed crossover, a separate uncapped completion task, blinded factual grading and explicit stop criteria. Vary machines and days. Balance order across independent sessions.
2. Issue separate readiness decisions for each requested job, metric and identity. Rehearse with the actual unattended launch identity, longest permitted waits and full cleanup path. Verify bounded power access survives those waits without prompts or persistent privilege changes. Run the real analyzer on rehearsal data before admitting energy.
3. Establish monotonic sample boundaries with known transitions and calibrated units. Test missing, duplicate, overlapping, reordered and shifted frames, discontinuous clocks and inadequate idle brackets. Reject unverifiable coverage. Predefine permissible uncertainty and sensitivity analysis.
4. Separate placement diagnostics from unsampled latency and matched power sessions. Predefine the minimum number of complete blocks, what constitutes a failed attempt, whether retries are allowed and how partial evidence will be published. Preserve all rows and failures. Verify service restoration and lock release independently.

## Reproducibility statement

[Offline instructions, data dictionary and claim map](REPRODUCE.md) · [Bibliography and rights](REFERENCES.md). R1 can be regenerated from the exported evidence without a Mac, network, model, or administrator privileges. Only the original machine holds the private raw plists and full system logs. Export replay establishes internal consistency and cannot authenticate those sources independently. No further experiment or publication is part of this report.
