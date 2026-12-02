# 🟪 Extension 5 · Validated workflow rerun

**Status:** Fixes verified in software tests, including replay of all 32 archived extractions. A fresh Tesla T4 run of the corrected workflow is pending.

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
