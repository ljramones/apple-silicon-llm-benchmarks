# Apple Silicon LLM Benchmarks

**On our M4 Max, Core AI produced the first text about a second earlier, but Metal finished the 128-ID response sooner in all six blocks.** Metal used **7.92% less wall time** in the paired analysis. Google's M4 Pro benchmark reported the opposite ordering for total time.

## Gemma 4 E2B on M4 Max

On 23 December 2026 we measured 24 requests on a 128 GB M4 Max with a 40-core GPU running macOS 27.0.1. Each request processed exactly **16,000 native input IDs** and generated **128 output IDs**. Both configurations used LiteRT-LM with multi-token prediction disabled. The table shows medians over 12 requests per configuration.

| Metric | Metal (A) | Core AI (B) |
| --- | ---: | ---: |
| **Wall time per fixed request** | **6.042 s** | 6.558 s |
| First streamed text chunk | 4.805 s | **3.750 s** |
| Time to first token, runtime-reported | 4.772 s | **3.703 s** |
| Prefill, runtime-reported | 3,360 IDs/s | **4,347 IDs/s** |
| Decode, runtime-reported | **101.83 IDs/s** | 44.71 IDs/s |
| Energy per fixed request | Unmeasured | Unmeasured |

Core AI processed the prompt at **1.29×** Metal's rate. Metal generated output at **2.28×** Core AI's rate. With this prompt and generation cap, the faster decode more than offset the slower prefill.

We alternated ABBA and BAAB blocks. All 24 requests qualified for the [predeclared fixed-work comparison](https://github.com/ljramones/apple-silicon-llm-benchmarks/commit/cfb1a5fa2893a95c18a61d74e72546e0d19790f9). The median paired Metal/Core AI wall-time ratio was **0.92081** (95% empirical block-bootstrap interval **0.92028–0.92235**). This estimate uses paired times within blocks, so it differs slightly from dividing the two arm medians. The interval describes variation within this run on one machine.

**Both answers ended mid-sentence.** Every scored output matched its arm's [truncated rehearsal text](results/2026-12-23-m4-max/unscored-answers.json) by SHA-256. The CSV's quality flags describe summary completion. We measured fixed work and draw no conclusions about completed-summary efficiency.

## How this compares with Google's M4 Pro result

[Google's benchmark](https://developers.googleblog.com/en/run-gemma-4-faster-on-desktop-with-new-litert-accelerators/) used a 48 GB M4 Pro running macOS 27.2.1, a 16,000-token prompt and roughly 128 generated tokens. [Original table](https://storage.googleapis.com/gweb-developer-goog-blog-assets/images/Gemma_4_E2B_on_Apple_Neural_Engine_updated.original.jpg) · [Transcribed values](results/2026-12-23-m4-max/reference.csv)

| Google M4 Pro metric | Metal | Core AI |
| --- | ---: | ---: |
| End-to-end summary time | 9.06 s | **5.95 s** |
| Time to first token | 7.42 s | **3.10 s** |
| Prefill | 2,158 tokens/s | **5,153 tokens/s** |
| Decode | **77.8 tokens/s** | 45.0 tokens/s |
| Above-idle energy per summary | 300.3 J | **22.6 J** |

Both studies favor Core AI for prefill and Metal for decode. Google's reported time-to-first-token advantage for Core AI was 4.32 s, compared with 1.07 s here. The machines, operating systems and completion criteria differ. We cannot isolate the effect of the chip or assume identical prompts, model builds or timing boundaries.

**Energy remains open.** The unattended run lacked permission to sample power. Google's joule figures apply only to its M4 Pro experiment. Measuring our M4 Max requires a separate pass with CPU, GPU and ANE power samples and idle baselines.

### What might change with output length?

A simple projection uses runtime-reported time to first token plus `(output IDs − 1) / decode rate`. Holding the prompt fixed and assuming constant rates, the two M4 Max curves cross near **86 output IDs**, compared with about **462** using Google's figures. Only the 128-ID workload was measured here.

Combining Core AI's reported first-token time with Metal's decode rate gives **4.95 s** for 128 IDs before any switching cost. That leaves about **1.09 s** relative to measured Metal wall time for cache transfer and all other overhead. This is a hypothesis for a future experiment. No hybrid inference ran, and cache compatibility remains unproven.

## What ran

| Arm | Requested backend | Model file |
| --- | --- | --- |
| A | GPU through Metal | `gemma-4-E2B-it.litertlm` |
| B | NPU through Core AI | `gemma-4-E2B-it_coreai_4k_32k.litertlm` |

The two arms use different model artifacts. Any measured difference applies to the backend and artifact together. The model manifest pins the byte sizes, SHA-256 digests and shared upstream revision. [Model manifest](workload/models.json) · [Upstream model files](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm/tree/c6a1202a829ddd234650c1adaebfa7215c935c8b)

The [diagnostic evidence](results/2026-12-23-m4-max/assessment.json) confirms Core AI compiled-cache reuse and corroborates ANE activity during diagnostics. Physical placement for every scored stage and any internal fallback remain unresolved. Treat these as provisional backend-plus-artifact results.

## Reproduce the input

ANE-1 uses an excerpt from “Basic Shell Features” in the GNU Bash 5.3 manual. From the repository root, run the following commands with the distribution's uncompressed `doc/bash.info`. The builder verifies the manual and the finished prompt. [GNU Bash 5.3 source archive](https://ftp.gnu.org/gnu/bash/bash-5.3.tar.gz)

```sh
python3 workload/make_prompt.py /path/to/bash-5.3/doc/bash.info prompt.txt
shasum -a 256 prompt.txt
```

Expected SHA-256 for the 67,181-byte prompt is `1b3b1cfc2a3b4f13a1933a92b37f7950c8d685f5f02b89538d44701edbd27f4e`. This identifies the UTF-8 input before the model applies its chat template. Each measured request must also report 16,000 native input IDs.

## Audit the comparison

[24 request records](results/2026-12-23-m4-max/requests.csv) · [Analysis and block ratios](results/2026-12-23-m4-max/fixed-work.json) · [Protocol](METHODOLOGY.md) · [Planned order](schema/planned-order.csv) · [Summary grading rubric](workload/checklist.md)

Each request row links to its placement record. The power CSV contains only a header. From the repository root, run the tests and regenerate the analysis using the Python standard library.

```sh
python3 -B -m unittest discover -s analysis -p 'test_*.py'
python3 -B analysis/fixed.py results/2026-12-23-m4-max
```
