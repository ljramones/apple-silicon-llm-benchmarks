# ANE-1 measurement protocol

## Machine and workload

The study uses an M4 Max with 16 CPU cores, 40 GPU cores and 128 GB of unified memory, on macOS 27.0.1 (26A434). Both arms use native arm64 Python 3.11.18 and LiteRT-LM nightly `0.22.0.dev20261222`. The Core AI path uses Apple Core AI SDK nightly `2.6.0.dev20261222` and `coreai-core==1.0.0`.

Submit one text request at a time, using the same prompt, greedy decoding (top-k 1, temperature 0, seed 0), a requested context capacity of 32,768 and an output cap of 128 IDs. Disable thinking, multi-token prediction and prefix reuse. Use a fresh conversation for every call. Verify native input counts, the effective context bucket and runtime evidence for both prefill and decode placement. Record any fallback. Capture model initialization and cache reopening separately.

## Order and eligibility

Run latency first, with sampling off. If the sampler qualifies, repeat the same order in a separate energy pass. Each pass attempts six four-request blocks alternating ABBA and BAAB. A is Metal, B is Core AI. Open a fresh process for each scored request. After a 90-second cooldown, require AC power, the prescribed power mode and a quiet host. The idle gate permits at most 20% CPU per process and a one-minute load average of 3.0. Recheck every 10 seconds for up to 180 seconds. A fixed CPU control workload checks for more than 5% drift from its clean baseline.

Discard the first full-context warmup. Require two consecutive warmup durations within 1% of each other, allowing up to six warmups including the first. Exclude the cell if the engine fails to stabilize. Retain valid slow observations, exclusions and partial blocks. Keep the authorized two-hour window bounded, with 30 minutes reserved for restoring the host. The number of completed blocks is an outcome. [Predeclared request order](schema/planned-order.csv)

## Fixed-work eligibility

On 23 December 2026, before scoring, the study adopted a fixed-work endpoint while retaining the frozen prompt, generation cap and order. Both rehearsals reached the cap with unfinished answers. Every qualifying timed request must successfully process exactly 16,000 native input IDs and generate exactly 128 native output IDs. Record the answer verbatim, its hash, native counts and reported finish reason. Keep early stops and excluded cells for inspection. Report the factual checks as diagnostics. Completed-summary efficiency is outside the scope of this comparison. [Factual checks](workload/checklist.md)

Report requested placement, runtime dispatch evidence and independent physical activity separately. A Core AI request or a selected NPU executor identifies a software path. Without an independently attributable hardware execution record, label the measurements provisional backend-plus-artifact results and withhold hardware-specific conclusions. A matched device event corroborates only the observed work. Verify Core AI compiled-cache reuse separately before arming.

## Timing and energy

Measure wall time from submission through completion using a monotonic clock. Time to first token requires an observed first generated ID. Report time to first text chunk separately because a chunk can contain several IDs. Native prefill throughput uses processed input IDs divided by measured prefill time. Decode throughput uses the intervals between generated IDs, computed as (output count − 1) divided by the time from the first ID to the last. Keep runtime-reported TTFT and token rates explicitly labelled as native metrics.

For each energy request, bracket the timed interval with at least 10 seconds of quiet, loaded-engine sampling on either side. Integrate a combined CPU + GPU + ANE channel once, or sum the three disjoint channels. Weight each interval by its overlap with the request. Subtract elapsed seconds times the mean of the pre- and post-request idle power. Preserve signed net joules. Missing rails, gaps or overlaps leave energy unavailable. The estimate covers only those three components. Report baseline drift and sensitivity to shifting the request boundary by one sample interval.

## Comparing arms

Pair positions 1–2 and 3–4 within each block. Use A/B for latency and joules, and B/A for throughput. Take the geometric mean of the two ratios in each complete block and report the median across blocks. Also report the order split, range, leave-one-block-out medians and an exact empirical whole-block bootstrap 95% interval when enough blocks qualify. Individual pairs from partial blocks remain visible separately. Ratios require positive observations. An interval spanning parity or conflicting order effects leaves the direction unresolved.
