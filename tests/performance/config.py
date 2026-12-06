from __future__ import annotations

from dataclasses import dataclass
from typing import Dict


@dataclass(frozen=True)
class SlaThresholds:
    """Immutable SRS Section 6.1 performance SLA gates."""

    crud_p95_ms: float = 250.0
    upload_p95_ms: float = 2000.0
    cached_result_p95_ms: float = 200.0
    pgvector_p95_ms: float = 150.0
    max_error_rate: float = 0.005
    pipeline_text_p90_s: float = 75.0
    pipeline_ocr_max_s: float = 120.0


class SlaGateEvaluator:
    """Evaluates Locust runtime statistics against SRS performance thresholds."""

    def __init__(self, thresholds: SlaThresholds | None = None) -> None:
        self._thresholds = thresholds or SlaThresholds()

    def evaluate(self, environment) -> Dict[str, object]:
        stats = environment.stats
        total = stats.total
        total_reqs = total.num_requests
        total_fails = total.num_failures
        error_rate = (total_fails / total_reqs) if total_reqs > 0 else 0.0

        violations = []
        if total_reqs == 0:
            violations.append("Zero HTTP requests recorded during Locust run.")
        if error_rate > self._thresholds.max_error_rate:
            violations.append(
                f"Aggregate error rate {error_rate:.3%} exceeds max {self._thresholds.max_error_rate:.2%}"
            )

        for entry in stats.entries.values():
            name = entry.name
            p95 = float(entry.get_response_time_percentile(0.95) or 0.0)
            if "[UPLOAD]" in name and p95 > self._thresholds.upload_p95_ms:
                violations.append(f"{name} p95={p95:.1f}ms > {self._thresholds.upload_p95_ms}ms")
            elif "[CACHED]" in name and p95 > self._thresholds.cached_result_p95_ms:
                violations.append(f"{name} p95={p95:.1f}ms > {self._thresholds.cached_result_p95_ms}ms")
            elif "[CRUD]" in name and p95 > self._thresholds.crud_p95_ms:
                violations.append(f"{name} p95={p95:.1f}ms > {self._thresholds.crud_p95_ms}ms")

        return {
            "total_requests": total_reqs,
            "total_failures": total_fails,
            "error_rate": error_rate,
            "overall_p95_ms": float(total.get_response_time_percentile(0.95) or 0.0),
            "violations": violations,
            "passed": len(violations) == 0,
        }
