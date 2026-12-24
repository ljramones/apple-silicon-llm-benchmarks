# Apple Silicon LLM Benchmarks

[Full technical report](docs/ane-1/REPORT.md) · [Audit and reproduce](docs/ane-1/REPRODUCE.md) · [Measurement protocol](METHODOLOGY.md) · [Sources](docs/ane-1/REFERENCES.md)

## Gemma 4 E2B on a 128 GB M4 Max

**Core AI returned the first text about 1.05 seconds earlier. Metal finished the fixed request sooner in every overnight pair.** Across six alternating blocks, Metal used **7.92% less wall time** (paired A/B ratio 0.92081, empirical 95% interval 0.92028–0.92235). This is a qualified result for one prompt and two LiteRT-LM configurations with different model files. Physical execution by stage remains unresolved.

| Overnight, 23 December 2026 · 12 requests per arm | Metal A | Core AI B |
|---|---:|---:|
| Median wall time, qualified fixed work | **6.042 s** | 6.558 s |
| Median first text chunk | 4.805 s | **3.750 s** |
| Median native prefill | 3,360 IDs/s | **4,347 IDs/s** |
| Median native decode | **101.83 IDs/s** | 44.71 IDs/s |

Every recorded call processed 16,000 input IDs and generated 128 output IDs. Both [responses](results/2026-12-23-m4-max/unscored-answers.json) ended mid-sentence. The comparison measures fixed work. Google's [M4 Pro experiment](https://developers.googleblog.com/en/run-gemma-4-faster-on-desktop-with-new-litert-accelerators/) favored Core AI for total summary time. Different hardware, software, inputs and completion criteria limit the comparison.

**Morning energy pass, 24 December — zero qualified energy observations.** The sampler's timestamps failed coverage checks for 20 requests. Authorization failed before block six. A [post hoc reconstruction](docs/ane-1/REPORT.md#8-exploratory-energy-reconstruction) suggests 13.22× as much above-idle CPU + GPU + ANE energy for Metal as for Core AI. That exploratory ratio depends on unverified timing assumptions.

[24 overnight observations](results/2026-12-23-m4-max/requests.csv) · [Both passes and failures](docs/ane-1/tables/ledger.csv) · [Model pins](workload/models.json) · [Prompt builder](workload/make_prompt.py)

## Offline verification

Run from the repository root with CPython 3.11.18. No model, administrator access or additional packages are required.

```sh
python3.11 -B -m unittest discover -s analysis -p 'test_*.py'
python3.11 -IB docs/ane-1/analysis/reproduce.py
```
