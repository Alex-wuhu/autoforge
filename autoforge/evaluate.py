"""Pluggable evaluation system for autoforge.

Usage:
    uv run -m autoforge.evaluate artifact.md --rubric rubric.md
    uv run -m autoforge.evaluate artifact.md --rubric rubric.md --model claude-sonnet-4-20250514
    uv run -m autoforge.evaluate artifact.md --script "python score.py {artifact}"
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class EvalResult:
    """Result of evaluating an artifact."""
    score: float  # aggregate score (higher is better)
    dimensions: dict[str, float] = field(default_factory=dict)  # per-dimension scores
    reasoning: str = ""  # evaluator's reasoning

    def to_json(self) -> str:
        return json.dumps({
            "score": round(self.score, 2),
            "dimensions": {k: round(v, 2) for k, v in self.dimensions.items()},
            "reasoning": self.reasoning,
        }, indent=2)


class Evaluator(ABC):
    """Base class for all evaluators."""

    @abstractmethod
    def evaluate(self, artifact_path: str) -> EvalResult:
        """Evaluate an artifact and return a score."""
        ...


class LLMJudgeEvaluator(Evaluator):
    """Uses an LLM to evaluate an artifact against a rubric."""

    def __init__(self, rubric_path: str, model: str = "claude-sonnet-4-20250514", provider: str = "anthropic"):
        self.rubric = Path(rubric_path).read_text()
        self.model = model
        self.provider = provider

    def evaluate(self, artifact_path: str) -> EvalResult:
        artifact = Path(artifact_path).read_text()
        prompt = self._build_prompt(artifact)

        if self.provider == "anthropic":
            return self._call_anthropic(prompt)
        elif self.provider == "openai":
            return self._call_openai(prompt)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

    def _build_prompt(self, artifact: str) -> str:
        return f"""You are an expert evaluator. Score the following artifact against the rubric below.

## Rubric
{self.rubric}

## Artifact to evaluate
{artifact}

## Instructions
1. Score each dimension in the rubric from 1-10.
2. Compute a weighted average as the overall score (scale 0-100).
3. Respond ONLY with valid JSON in this exact format:
{{
  "score": <float 0-100>,
  "dimensions": {{"dimension_name": <float 1-10>, ...}},
  "reasoning": "<brief explanation of scores>"
}}"""

    def _call_anthropic(self, prompt: str) -> EvalResult:
        import anthropic
        client = anthropic.Anthropic()
        response = client.messages.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._parse_response(response.content[0].text)

    def _call_openai(self, prompt: str) -> EvalResult:
        import openai
        client = openai.OpenAI()
        response = client.chat.completions.create(
            model=self.model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return self._parse_response(response.choices[0].message.content)

    def _parse_response(self, text: str) -> EvalResult:
        # Strip markdown code fences if present
        text = text.strip()
        if text.startswith("```"):
            text = text.split("\n", 1)[1]
        if text.endswith("```"):
            text = text.rsplit("```", 1)[0]
        text = text.strip()

        data = json.loads(text)
        return EvalResult(
            score=float(data["score"]),
            dimensions={k: float(v) for k, v in data["dimensions"].items()},
            reasoning=data.get("reasoning", ""),
        )


class ScriptEvaluator(Evaluator):
    """Runs an external command and parses its JSON output as a score.

    The command can contain {artifact} which will be replaced with the artifact path.
    Expected stdout: {"score": <float>, "dimensions": {...}, "reasoning": "..."}
    """

    def __init__(self, command: str):
        self.command = command

    def evaluate(self, artifact_path: str) -> EvalResult:
        cmd = self.command.replace("{artifact}", artifact_path)
        result = subprocess.run(cmd, shell=True, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"Evaluator script failed:\n{result.stderr}")
        data = json.loads(result.stdout.strip())
        return EvalResult(
            score=float(data["score"]),
            dimensions={k: float(v) for k, v in data.get("dimensions", {}).items()},
            reasoning=data.get("reasoning", ""),
        )


def main():
    parser = argparse.ArgumentParser(description="Evaluate an artifact")
    parser.add_argument("artifact", help="Path to the artifact to evaluate")
    parser.add_argument("--rubric", help="Path to rubric file (for LLM judge)")
    parser.add_argument("--model", default="claude-sonnet-4-20250514", help="LLM model to use")
    parser.add_argument("--provider", default="anthropic", choices=["anthropic", "openai"])
    parser.add_argument("--script", help="External evaluator command (alternative to LLM judge)")
    args = parser.parse_args()

    if args.script:
        evaluator = ScriptEvaluator(args.script)
    elif args.rubric:
        evaluator = LLMJudgeEvaluator(args.rubric, model=args.model, provider=args.provider)
    else:
        print("Error: provide either --rubric (for LLM judge) or --script (for external evaluator)", file=sys.stderr)
        sys.exit(1)

    result = evaluator.evaluate(args.artifact)
    print(result.to_json())


if __name__ == "__main__":
    main()
