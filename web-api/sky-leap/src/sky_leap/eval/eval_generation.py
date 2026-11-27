import asyncio
import json
from datetime import datetime
from pathlib import Path

from sky_leap.core.config import get_settings
from sky_leap.eval.judge import REFUSE, Judge, JudgeError
from sky_leap.services.rag.generation import TOP_K, GenerateAnswer

config = get_settings()

GOLDEN_SET_PATH = Path(__file__).parent / "golden_set.json"
RESULTS_DIR = Path(__file__).parent / "results"


class EvalGeneration:

    def __init__(self, judge: Judge | None = None):
        self.generator = GenerateAnswer()
        self._judge = judge

    @property
    def judge(self) -> Judge:
        if self._judge is None:
            self._judge = Judge()
        return self._judge

    def load_golden_set(self) -> list[dict]:
        with open(GOLDEN_SET_PATH, "r", encoding="utf-8") as file:
            return json.load(file)

    async def evaluate_answer(self, item: dict) -> dict:
        generation = await self.generator.generate_answer(item["question"])

        result = {
            "id": item["id"],
            "type": item["type"],
            "question": item["question"],
            "expected_answer": item["expected_answer"],
            "answer": generation.answer,
            "contexts": generation.contexts,
            "gen_error": generation.error,
            "judge_error": None,
            "correctness": None,
            "refused": None,
            "unsupported_claims": None,
            "judge_reasoning": None,
        }

        # A failed generation returns the fallback text; scoring it would count an API error as a refusal.
        if generation.error:
            return result

        try:
            verdict = await asyncio.to_thread(
                self.judge.judge,
                item["question"],
                item["expected_answer"],
                generation.answer,
                generation.contexts,
            )
        except JudgeError as e:
            result["judge_error"] = str(e)
            return result

        result["correctness"] = verdict.correctness
        result["refused"] = verdict.refused
        result["unsupported_claims"] = verdict.unsupported_claims
        result["judge_reasoning"] = verdict.reasoning
        return result

    def _is_scored(self, result: dict) -> bool:
        return not result["gen_error"] and not result["judge_error"]

    def _average(self, results: list[dict]) -> dict:
        answerable = [r for r in results if r["expected_answer"] != REFUSE]
        unanswerable = [r for r in results if r["expected_answer"] == REFUSE]
        metrics: dict = {"count": len(results)}

        if answerable:
            count = len(answerable)
            # Faithfulness only applies to real answers; a refusal makes no claims.
            answered = [r for r in answerable if not r["refused"]]
            metrics["answerable"] = {
                "count": count,
                "mean_correctness": sum(r["correctness"] for r in answerable) / count,
                "fully_correct": sum(r["correctness"] == 2 for r in answerable) / count,
                "false_refusal_rate": sum(r["refused"] for r in answerable) / count,
                "faithful_rate": (
                    sum(not r["unsupported_claims"] for r in answered) / len(answered) if answered else None
                ),
                "mean_unsupported_claims": (
                    sum(len(r["unsupported_claims"]) for r in answered) / len(answered) if answered else None
                ),
            }

        if unanswerable:
            metrics["unanswerable"] = {
                "count": len(unanswerable),
                "refusal_accuracy": sum(r["refused"] for r in unanswerable) / len(unanswerable),
            }

        return metrics

    def compute_metrics(self, results: list[dict]) -> dict:
        scored = [r for r in results if self._is_scored(r)]

        by_type: dict[str, list[dict]] = {}
        for r in scored:
            by_type.setdefault(r["type"], []).append(r)

        return {
            "overall": self._average(scored) if scored else {"count": 0},
            "by_type": {question_type: self._average(items) for question_type, items in by_type.items()},
            "errors": {
                "generation": sum(1 for r in results if r["gen_error"]),
                "judge": sum(1 for r in results if r["judge_error"]),
            },
        }

    def _fmt(self, value: float | None) -> str:
        return f"{value:>10.3f}" if value is not None else f"{'-':>10}"

    def print_table(self, metrics: dict, results: list[dict]) -> None:
        header = (
            f"{'type':<14}{'count':>6}{'correct':>10}{'full':>10}"
            f"{'false_ref':>10}{'faithful':>10}{'refusal':>10}"
        )
        print()
        print(header)
        print("-" * len(header))

        rows = list(metrics["by_type"].items()) + [("overall", metrics["overall"])]
        for name, m in rows:
            if name == "overall":
                print("-" * len(header))
            a = m.get("answerable", {})
            u = m.get("unanswerable", {})
            line = f"{name:<14}{m['count']:>6}"
            line += self._fmt(a.get("mean_correctness"))
            line += self._fmt(a.get("fully_correct"))
            line += self._fmt(a.get("false_refusal_rate"))
            line += self._fmt(a.get("faithful_rate"))
            line += self._fmt(u.get("refusal_accuracy"))
            print(line)

        print("\ncorrect = mean correctness (0-2), full = share scored 2, false_ref = answerable but refused,")
        print("faithful = share of answers with no unsupported claims, refusal = unanswerable correctly refused.")

        errors = metrics["errors"]
        print(f"\nNot scored: {errors['generation']} generation errors, {errors['judge']} judge errors.")
        for r in results:
            if r["gen_error"] or r["judge_error"]:
                print(f"  {r['id']} {r['gen_error'] or r['judge_error']}")

        failures = [r for r in results if self._is_scored(r) and r["correctness"] < 2]
        print(f"\nNot fully correct: {len(failures)}")
        for r in failures:
            print(f"  {r['id']} [{r['type']}] score={r['correctness']} {r['question']}")
            print(f"      judge: {r['judge_reasoning']}")

    def save_results(self, metrics: dict, results: list[dict], run_at: datetime) -> Path:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        output_path = RESULTS_DIR / f"generation_{run_at.strftime('%Y-%m-%d_%H%M%S')}.json"

        output = {
            "run_at": run_at.isoformat(timespec="seconds"),
            "config": {
                "generator_model_id": config.bedrock_llm_model_id,
                "judge_model_id": self.judge.model_id,
                "top_k": TOP_K,
                "rrf_k": config.rrf_k,
                "retrieval_candidates": config.retrieval_candidates,
                "pinecone_namespace": config.pinecone_namespace,
            },
            "metrics": metrics,
            "results": results,
        }

        with open(output_path, "w", encoding="utf-8") as file:
            json.dump(output, file, indent=2, ensure_ascii=False)

        return output_path

    async def run(self) -> None:
        run_at = datetime.now()
        golden_set = self.load_golden_set()

        results = []
        for item in golden_set:
            results.append(await self.evaluate_answer(item))
            print(f"{item['id']} ... done")

        metrics = self.compute_metrics(results)
        self.print_table(metrics, results)

        output_path = self.save_results(metrics, results, run_at)
        print(f"\nSaved results to {output_path}")


if __name__ == "__main__":
    asyncio.run(EvalGeneration().run())
