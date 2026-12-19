#!/usr/bin/env bash
set -uo pipefail

mkdir -p /logs/verifier
solution=""
for candidate in /app/submissions/solution.csv /app/submissions/solution.json /app/submissions/submissions/solution.csv /app/submissions/submissions/solution.json; do
  if [[ -f "${candidate}" ]]; then
    solution="${candidate}"
    break
  fi
done

if [[ -z "${solution}" ]]; then
  printf '{"feasible": false, "errors": ["No solution file found."], "error_count": 1}\n' > /logs/verifier/evaluation.json
  printf '0\n' > /logs/verifier/reward.txt
  printf '{"feasibility": 0.0, "quality": 0.0, "within_1pct": 0, "within_5pct": 0, "v2_pass": 0}\n' > /logs/verifier/reward.json
  printf '{"feasibility": 0.0, "quality": 0.0, "quality_status": "missing_solution", "relative_loss": null, "within_1pct": false, "within_5pct": false, "v2_pass": false, "v2_quality": 0.0}\n' > /logs/verifier/reward_details.json
  exit 0
fi

python /tests/evaluate_solution.py --solution "${solution}" --env-dir /app   > /logs/verifier/evaluation.json   2> /logs/verifier/test-stderr.txt
status=$?

python - <<'PY'
import json
import math
import re
from pathlib import Path

evaluation_path = Path("/logs/verifier/evaluation.json")
try:
    payload = json.loads(evaluation_path.read_text())
except Exception as exc:
    payload = {"feasible": False, "errors": [f"Could not parse evaluator JSON: {exc}"], "error_count": 1}
    evaluation_path.write_text(json.dumps(payload, indent=2) + "\n")

NUMERIC_TOLERANCE = 1e-5
NUMBER_RE = re.compile(r"(?<![A-Za-z0-9_])[-+]?(?:\d+\.\d*|\.\d+|\d+)(?:[eE][-+]?\d+)?(?![A-Za-z0-9_])")

def tolerance_numbers(text):
    values = []
    for match in NUMBER_RE.finditer(text):
        try:
            number = float(match.group(0))
        except ValueError:
            continue
        if math.isfinite(number):
            values.append(number)
    return values

def tolerance_delta(error):
    low = error.lower()
    values = tolerance_numbers(error)
    if len(values) >= 2:
        comparison_phrases = (
            "does not match",
            "mismatch",
            "must equal",
            "balance failed",
            "balance fails",
            "failed",
            "below reserve",
            "below target",
            "below required",
            "below minimum",
            "below min",
            "below safety",
            "above reserve",
            "above target",
            "above maximum",
            "above max",
            "exceeds",
            "exceeded",
            "earlier than",
            "less than",
            "greater than",
            "violated",
        )
        if any(phrase in low for phrase in comparison_phrases) or "<" in error or ">" in error:
            return abs(values[-1] - values[-2])
    if len(values) == 1 and " by " in f" {low} ":
        return abs(values[0])
    return None

def apply_numeric_tolerance(payload):
    errors = payload.get("errors")
    if not isinstance(errors, list):
        return payload
    kept = []
    filtered = []
    max_delta = 0.0
    for error in errors:
        if not isinstance(error, str):
            kept.append(error)
            continue
        delta = tolerance_delta(error)
        if delta is not None and delta <= NUMERIC_TOLERANCE:
            filtered.append(error)
            max_delta = max(max_delta, delta)
        else:
            kept.append(error)
    if not filtered:
        return payload
    payload = dict(payload)
    previous_errors = list(errors)
    payload["errors"] = kept
    payload["error_count"] = len(kept)
    payload["feasible"] = len(kept) == 0
    payload["errors_before_tolerance_filter"] = previous_errors
    payload["tolerance_filtered_errors"] = filtered
    payload["tolerance_filter"] = {
        "applied": True,
        "tolerance": NUMERIC_TOLERANCE,
        "max_delta": max_delta,
    }
    return payload

# Only v2 inferred tolerances from error message text. V3 uses the public
# validator's actual comparison tolerances, including for rounded diagnostics.
v2_payload = apply_numeric_tolerance(payload)


def numeric(value):
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None

def comparable_objective(data, objective_sense):
    if objective_sense == "maximize":
        for key in ("profit", "objective", "score"):
            value = numeric(data.get(key))
            if value is not None:
                return value, key
        return None, None
    for key in ("objective", "score", "total_cost"):
        value = numeric(data.get(key))
        if value is not None:
            return value, key
    return None, None

def fallback_gap_scale(reference_objective, mip_gap):
    gap = numeric(mip_gap)
    if gap is None or gap <= 0:
        gap = 0.0005
    return max(abs(reference_objective), 1e-8), gap

def directional_improvement(candidate_objective, reference_objective, objective_sense):
    if objective_sense == "maximize":
        return candidate_objective - reference_objective
    return reference_objective - candidate_objective

def clip_quality(value):
    return min(2.0, max(0.0, value))

reference_path = Path("/tests/reference_metrics.json")
reference = {}
if reference_path.exists():
    try:
        reference = json.loads(reference_path.read_text())
    except Exception as exc:
        reference = {"reference_error": f"Could not parse reference metrics: {exc}"}

objective_sense = reference.get("objective_sense", "minimize")
if objective_sense not in {"minimize", "maximize"}:
    objective_sense = "minimize"
agent_objective, objective_source = comparable_objective(payload, objective_sense)
reference_objective = numeric(reference.get("reference_objective"))
best_bound = numeric(reference.get("best_bound"))
signed_improvement = None
if agent_objective is not None and reference_objective is not None:
    signed_improvement = directional_improvement(agent_objective, reference_objective, objective_sense)

def legacy_quality():
    if not v2_payload.get("feasible"):
        return 0.0
    if reference_objective is None:
        return 2.0
    if signed_improvement is None:
        return 0.0
    scale, gap = fallback_gap_scale(reference_objective, reference.get("mip_gap"))
    if best_bound is None:
        return clip_quality(2.0 + signed_improvement / (scale / 24.0))
    width = max(scale * gap, 1e-9 * max(scale, abs(best_bound)))
    bound_gain = directional_improvement(best_bound, reference_objective, objective_sense)
    if bound_gain >= width:
        return clip_quality(1.0 + signed_improvement / bound_gain)
    d = signed_improvement / width
    return clip_quality(2.0 + d if d >= -1.0 else 1.5 + 0.5 * d)

v2_quality = legacy_quality()
v2_pass = v2_quality > 0.8
feasibility = 1.0 if payload.get("feasible") else 0.0
quality = 0.0
relative_loss = None
quality_status = "infeasible"
formula = "clip(2 - 24 * relative_loss, 0, 2)"
if feasibility:
    if reference_objective is None or agent_objective is None:
        quality_status = "missing_objective"
    else:
        # Avoid a pass at the strict 5% cutoff due to binary arithmetic.
        relative_loss = round(-signed_improvement / max(abs(reference_objective), 1e-8), 12)
        quality = clip_quality(round(2.0 - 24.0 * relative_loss, 12))
        quality_status = "scored_v3"

reward_payload = {
    "feasibility": feasibility,
    "quality": quality,
    "within_1pct": int(relative_loss is not None and relative_loss < 0.01),
    "within_5pct": int(relative_loss is not None and relative_loss < 0.05),
    "v2_pass": int(v2_pass),
}
if relative_loss is not None:
    reward_payload["relative_loss"] = relative_loss
Path("/logs/verifier/reward.json").write_text(json.dumps(reward_payload, indent=2, sort_keys=True) + "\n")
Path("/logs/verifier/reward.txt").write_text(f"{(feasibility + quality) / 3.0}\n")
Path("/logs/verifier/reward_details.json").write_text(json.dumps({
    "feasibility": feasibility,
    "quality": quality,
    "scalar_reward": (feasibility + quality) / 3.0,
    "scalar_reward_formula": "(feasibility + quality) / 3.0",
    "quality_status": quality_status,
    "relative_loss": relative_loss,
    "within_1pct": bool(reward_payload["within_1pct"]),
    "within_5pct": bool(reward_payload["within_5pct"]),
    "v2_quality": v2_quality,
    "v2_pass": v2_pass,
    "formula": formula,
    "objective_sense": objective_sense,
    "bound_sense": reference.get("bound_sense"),
    "agent_objective": agent_objective,
    "agent_objective_source": objective_source,
    "reference_objective": reference_objective,
    "best_bound": best_bound,
    "signed_improvement": signed_improvement,
    "reference_metrics": reference,
    "evaluation_diagnostics": {
        "objective": payload.get("objective"),
        "score": payload.get("score"),
        "total_cost": payload.get("total_cost"),
        "profit": payload.get("profit"),
        "error_count": payload.get("error_count"),
    },
}, indent=2, sort_keys=True) + "\n")
PY

exit 0
