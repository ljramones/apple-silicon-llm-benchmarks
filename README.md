# Apple Silicon LLM Benchmarks

ANE-1 compares two LiteRT-LM deployments of Gemma 4 E2B on one M4 Max. The workload processes exactly 16,000 native input IDs and generates exactly 128 native output IDs. The primary measure is wall seconds per fixed request. A separate sampled pass estimates incremental CPU + GPU + ANE joules per fixed request when coverage qualifies. Scored results are pending.

| Arm | Requested backend | Model file |
| --- | --- | --- |
| A | GPU through Metal | `gemma-4-E2B-it.litertlm` |
| B | NPU through Core AI | `gemma-4-E2B-it_coreai_4k_32k.litertlm` |

The two arms use different model artifacts. Any measured difference applies to the backend and artifact together. The model manifest pins the byte sizes, SHA-256 digests and shared upstream revision. [Model manifest](workload/models.json) · [Upstream model files](https://huggingface.co/litert-community/gemma-4-E2B-it-litert-lm/tree/c6a1202a829ddd234650c1adaebfa7215c935c8b)

## Reproduce the input

ANE-1 uses an excerpt from “Basic Shell Features” in the GNU Bash 5.3 manual. From the repository root, run the following commands with the distribution's uncompressed `doc/bash.info`. The builder verifies the manual and the finished prompt. [GNU Bash 5.3 source archive](https://ftp.gnu.org/gnu/bash/bash-5.3.tar.gz)

```sh
python3 workload/make_prompt.py /path/to/bash-5.3/doc/bash.info prompt.txt
shasum -a 256 prompt.txt
```

Expected SHA-256 for the 67,181-byte prompt is `1b3b1cfc2a3b4f13a1933a92b37f7950c8d685f5f02b89538d44701edbd27f4e`. This identifies the UTF-8 input before the model applies its chat template. Each measured request must also report 16,000 native input IDs.

## Audit the comparison

The protocol specifies run order, timing boundaries, energy coverage and inclusion rules. The two CSV templates contain column headers. Once reviewed observations are available, point the fixed-work analyzer at the directory containing the populated `requests.csv` and `power.csv`. For a latency-only run, supply a header-only `power.csv`. Both commands use the Python standard library. [Protocol](METHODOLOGY.md) · [Planned order and CSV templates](schema/) · [Summary grading rubric](workload/checklist.md)

```sh
python3 -B -m unittest discover -s analysis -p 'test_*.py'
python3 -B analysis/fixed.py /path/to/reviewed/records
```
