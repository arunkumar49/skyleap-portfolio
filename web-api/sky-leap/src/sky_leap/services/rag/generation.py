from dataclasses import dataclass, field

from sky_leap.infrastructure.bedrock.aws_bedrock import invoke_converse
from sky_leap.core.config import get_settings
from sky_leap.services.rag.retrieval import retrieve

config = get_settings()

TOP_K = 3
FALLBACK_ANSWER = "The quesion you asked is not in the context, please contact the owner Arun."


@dataclass
class GenerationResult:
    answer: str
    contexts: list[str] = field(default_factory=list)
    error: str | None = None


class GenerateAnswer():

    async def generate_answer(self, query: str) -> GenerationResult:

        chunks = retrieve(query, TOP_K)

        # 2. Build a context string from the matched chunks
        contexts = [
            f"[{i + 1}] ({chunk.section_path}) {chunk.chunk_text}" if chunk.section_path
            else f"[{i + 1}] {chunk.chunk_text}"
            for i, chunk in enumerate(chunks)
        ]
        context = "\n\n".join(contexts)

        response = await invoke_converse(context, query, config.bedrock_llm_model_id)

        if response is not None:
            return GenerationResult(
                answer=response["output"]["message"]["content"][0]["text"],
                contexts=contexts,
            )

        return GenerationResult(answer=FALLBACK_ANSWER, contexts=contexts, error="bedrock_invoke_failed")

# if __name__ == "__main__":
#     generate_answer("Does he read books?")
