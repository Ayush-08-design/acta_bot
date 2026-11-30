import json
import re
from dataclasses import dataclass


@dataclass
class EvalResult:
    """Result of a single evaluation"""

    check_name: str
    passed: bool
    score: float  # [0.0 to 1.0]
    details: str


class DeterministicEvaluator:
    """Fast, rule-based checks for LLM outputs."""

    def check_json_validity(self, output: str) -> EvalResult:
        """Verify the output is valid JSON when JSON is expected."""
        try:
            json.loads(output)
            return EvalResult("json_validity", True, 1.0, "Valid JSON")
        except json.JSONDecodeError as e:
            return EvalResult("json_validity", False, 0.0, f"Invalid JSON: {e}")

    def check_length_bounds(
        self, output: str, min_chars: int = 10, max_chars: int = 5000
    ) -> EvalResult:
        """Check that output length falls within acceptable bounds."""
        length = len(output)
        if length < min_chars:
            return EvalResult(
                "length_bounds",
                False,
                0.0,
                f"Too short: {length} chars (minimum: {min_chars})",
            )
        if length > max_chars:
            return EvalResult(
                "length_bounds",
                False,
                0.0,
                f"Too long: {length} chars (maximum: {max_chars})",
            )
        return EvalResult("length_bounds", True, 1.0, f"Length OK: {length} chars")

    def check_no_hallucinated_links(self, output: str) -> EvalResult:
        """Detect URLs in output that the model may have fabricated."""
        url_pattern = r"https?://[^\s\)\]\}\"\'<>]+"
        urls = re.findall(url_pattern, output)
        if urls:
            return EvalResult(
                "no_hallucinated_links",
                False,
                0.0,
                f"Found {len(urls)} URLs that may be hallucinated: {urls[:3]}",
            )
        return EvalResult("no_hallucinated_links", True, 1.0, "No URLs found")

    def check_no_refusal(self, output: str) -> EvalResult:
        """Detect if the model refused to answer when it should not have."""
        refusal_phrases = [
            "i cannot",
            "i can't",
            "i'm unable to",
            "as an ai",
            "i don't have access",
            "i'm not able to",
        ]
        output_lower = output.lower()
        for phrase in refusal_phrases:
            if phrase in output_lower:
                return EvalResult(
                    "no_refusal", False, 0.0, f"Possible refusal detected: '{phrase}'"
                )
        return EvalResult("no_refusal", True, 1.0, "No refusal detected")

    def run_all(self, output: str, config: dict | None = None) -> list[EvalResult]:
        """Run all deterministic checks and return results."""
        config = config or {}
        results = [
            self.check_length_bounds(
                output, config.get("min_chars", 10), config.get("max_chars", 5000)
            ),
            self.check_no_hallucinated_links(output),
            self.check_no_refusal(output),
        ]
        if config.get("expect_json"):
            results.append(self.check_json_validity(output))
        return results


evaluator = DeterministicEvaluator()


def evaluate_output(agent_output: str):
    results = evaluator.run_all(agent_output)
    return results
