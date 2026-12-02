# 🟪 Extension 5 · BRI workflow reruns

**Status:** All three benchmark runs have verified Tesla T4 evidence. The source-backed template accepted 32/32 drafts, with eight source-record fallbacks.

## ✅ Verified third run · Source-backed template

Protocol `bri-source-template-v3`, runner revision `ece71696d4d5bb23efb3d7308337b3b1569aced3`. The December 1, 2026 Pacific time run (December 2 UTC) used the same four synthetic fixtures, Tesla T4 GPU type, vLLM version, and model. The archived runner hash, all 32 response records, every rendered sentence, and the latency and throughput totals were checked.

![Exact model extractions and accepted drafts across the three BRI runs](../assets/bri-rerun-comparison.svg)

| Concurrent workflows | Exact model extractions | Source fallbacks | Accepted drafts | Accepted workflows/sec | p95 total latency |
|---:|---:|---:|---:|---:|---:|
| 1 | 12/16 | 4/16 | 16/16 | 1.05 | 1.55 s |
| 4 | 12/16 | 4/16 | 16/16 | 3.63 | 1.30 s |

All 32 final drafts matched the source fields and the fixed template. The same eight CEDAR-112 model responses still returned empty evidence, and all eight were recovered using the authoritative CI record. Correct model extraction remained **24/32**. Accepted throughput was **3.46×** higher at four concurrent workflows than at one in this run. Each setting was measured once on four repeated synthetic fixtures. With 16 workflows per setting, nearest-rank p95 is the maximum observation.

| Workflow | Exact model extractions | Accepted drafts | Treatment of invalid evidence |
|---|---:|---:|---|
| Original two-call baseline | 0/32 | 0/32 | Drafted from an empty record |
| Validated two-call rerun | 24/32 | 0/32 | Blocked eight records. All 24 generated drafts failed validation |
| Source-backed template | 24/32 | 32/32 | Recovered eight records using the validated source |

The template run uses one model call per workflow. Cross-protocol latency differences reflect a change in the number of model calls, along with any other run-to-run variation. The 32/32 acceptance result applies to synthetic fixtures with authoritative structured records.

[Third-run evidence, including raw failures and fallback provenance](bri-workflow-rerun-v3.json)

## 📊 Verified second run

Protocol `bri-validated-v2`, runner revision `133b01372a2f554386f68ee4b5614da17d2a35ec`. The Colab Tesla T4 run started December 1, 2026 Pacific time (December 2 UTC) with vLLM 0.12.0 and Qwen2.5-0.5B-Instruct. Timings and outcomes were checked against all 32 workflow records.

| Concurrency | No request error | Exact extractions | Drafts attempted | Drafts matching fields | Accepted | Workflows/sec | p95 total latency |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 16/16 | 12/16 | 12 | 0/12 | 0/16 | 0.71 | 2.40 s |
| 4 | 16/16 | 12/16 | 12 | 0/12 | 0/16 | 2.03 | 3.36 s |

Exact model extraction improved from 0/32 in the original run to 24/32. CEDAR-112 accounted for all eight extraction rejects. Its evidence was an empty string in each response. The other three cases passed extraction, but all 24 attempted drafts paraphrased the required wording. For example, MAPLE-207 used “an expired certificate” in place of “certificate expired.” Accepted workflow throughput was zero at both settings.

[Original report](BRI_WORKFLOW_RESULTS.md) · [Original evidence](bri-workflow-run.json) · [Second-run evidence, including all rejects](bri-workflow-rerun-v2.json)

## 🛠️ Source-backed template

Protocol `bri-source-template-v3` keeps the same model extraction request and strict response validation. For an invalid model record, the runner retains the raw response, failure category, and reason. If the authoritative fixture record passes validation, the runner renders from that record and counts it as a source fallback. Model request errors and invalid source evidence produce no accepted draft.

The renderer fills a fixed sentence with verified build, check, status, and evidence fields. It generates no extra claims. Offline replay of the 32 second-run model extractions produced 32 exact drafts, with 24 verified model records and eight source fallbacks. It also replayed all 32 original failures. This approach relies on the authoritative structured CI record supplied by the benchmark. The model's extraction accuracy remains a separate measure.

The live rerun repeated four fixtures four times at concurrency 1 and 4. Version 3 uses one measured model call per workflow. Earlier versions attempted a second model call when drafting. Compare timings within each protocol and report the difference in work performed across versions.

## 🚀 Rerun on Colab

1. Open the [extensions notebook in Colab](https://colab.research.google.com/github/anne500/vllm-agent-inference/blob/main/project12_vllm_extensions.ipynb). Select **Runtime → Change runtime type → T4 GPU** if needed.
2. Run **GPU check**. Run **Setup** once in a fresh runtime. Stop any existing baseline server on port 8000 before running the experiment.
3. Run **Extension 5 · BRI workflow benchmark**. The cell fast-forwards its checkout and prints the revision and both summaries. The runner saves each attempt in a separate directory.
4. Run **Export measured results** and retain the ZIP, including failed attempts and logs. Extensions 2–4 can be skipped.

## 🧪 Regression checks

With Requests installed, run `python -m unittest discover -s tests -p "test_bri_workflow.py"`. The tests check replay, strict parsing and validation, rejection on invalid source records and transport errors, and separate counts for model extraction and fallback.
