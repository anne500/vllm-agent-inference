# 🟪 Extension 5 · Validated workflow rerun

**Status:** The corrected Tesla T4 rerun completed on December 1, 2026 Pacific time. The Colab console summary is recorded below. Verification against the saved per-workflow JSON is pending.

## 📊 Corrected rerun · Colab console summary

Runner revision `133b01372a2f554386f68ee4b5614da17d2a35ec`.

| Concurrency | No request error | Exact extractions | Drafts attempted | Drafts matching fields | Accepted | Workflows/sec | p95 total latency |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 16/16 | 12/16 | 12 | 0/12 | 0/16 | 0.71 | 2.40 s |
| 4 | 16/16 | 12/16 | 12 | 0/12 | 0/16 | 2.03 | 3.36 s |

Across both settings, eight extractions were blocked before drafting and all 24 attempted drafts were rejected. Exact extraction rose from 0/32 in the original run to 24/32 in the corrected rerun. Accepted workflow throughput remained zero. The console totals identify the failed stages. Diagnosing individual mismatches requires the saved JSON.

## 🔎 Diagnosis

The original run completed 32 workflows without request errors, with zero exact extractions and zero drafts matching the source fields. The model returned fenced JSON with a nested evidence object. The original parser rejected the fences and emitted an empty record. Drafting continued with that record and produced unsupported output. The baseline remains available in the [original report](BRI_WORKFLOW_RESULTS.md) and [raw evidence](bri-workflow-run.json). The original runner is [pinned to its benchmark revision](https://github.com/anne500/vllm-agent-inference/blob/eaebe475af42ab9672a33b0464301042c9ff6cb4/run_extensions.py).

## 🛠️ Corrected workflow

1. The extraction request specifies a vLLM JSON schema with four required string fields and an enumerated status. The parser accepts bare JSON or one complete JSON fence and rejects duplicate keys.
2. A deterministic check validates field names, types, and exact values against the source CI record used to construct the synthetic log. A failed check skips drafting and retains the raw response and reason.
3. Drafting consumes the validated extraction. Its result must match the requested sentence template filled with the verified source fields. The runner retains rejected drafts and records accepted outcomes separately from request errors and the original field-match score.

The exact evidence comparison uses the source record available for these synthetic fixtures. Applying it to unstructured production logs requires an independently established source or evidence checker.

## 🚀 Rerun on Colab

1. Open the [extensions notebook in Colab](https://colab.research.google.com/github/anne500/vllm-agent-inference/blob/main/project12_vllm_extensions.ipynb). Select **Runtime → Change runtime type → T4 GPU**.
2. Run **GPU check** and confirm that the output shows a Tesla T4. In a fresh runtime, run **Setup** once. Keep any existing vLLM server on port 8000 stopped.
3. Run **Extension 5 · BRI workflow benchmark**. The cell fast-forwards the checkout, prints its commit, and runs both settings. The runner prints both summaries and saves a timestamped attempt folder with the server log and result JSON.
4. Run **Export measured results** and retain the downloaded ZIP, even if it contains failures. Extensions 2–4 already have separate results, so their JSON files may be absent.

The corrected run repeats four fixtures four times at each of concurrency 1 and 4, with the same model, vLLM version, temperature, token caps, and server settings. A validation rejection can skip the second model call, so interpret total workflow rate alongside accepted workflow rate, stage outcomes, and the number of drafts attempted. Each setting is one batch. The original and corrected runs use different prompts and validation logic and may run in separate sessions.

## 🧪 Regression checks

In a Python environment with Requests installed, run \`python -m unittest discover -s tests -p "test_bri_workflow.py"\`. The tests replay all archived invalid extractions and simulate valid, malformed, unsupported, and transport-failure responses.
