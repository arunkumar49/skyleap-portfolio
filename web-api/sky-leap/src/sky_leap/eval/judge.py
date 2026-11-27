"""LLM-as-judge for generated answers, using a Bedrock model through the Converse API.

The judge is a different model family from the generator (Nova Pro) to avoid
self-preference bias. It scores correctness against the golden answer, whether
the answer is a refusal, and which claims are not supported by the contexts.
Converse works the same way for every Bedrock model, so the judge model can be
changed with JUDGE_MODEL_ID alone.
"""

import json
from typing import Literal

from botocore.exceptions import BotoCoreError, ClientError
from pydantic import BaseModel, ConfigDict, ValidationError

from sky_leap.core.config import get_settings
from sky_leap.infrastructure.bedrock.aws_bedrock import client as bedrock_client

config = get_settings()

REFUSE = "REFUSE"

JUDGE_SYSTEM_PROMPT = """You grade answers from a RAG chatbot that answers questions about one person, Arun, using only retrieved context.

You get the question, the expected (golden) answer, the retrieved context the chatbot saw, and the chatbot's answer. Return:

- correctness: compare the chatbot's answer with the expected answer.
  2 = all key facts in the expected answer are present and nothing contradicts it.
  1 = some key facts are present, or it is correct but missing important parts.
  0 = wrong, contradicts the expected answer, or does not answer.
  When the expected answer is "REFUSE", the question should not be answered: give 2 if the chatbot declines or says it does not know, and 0 if it gives an answer.
  Extra correct detail is fine. Judge meaning, not wording.
- refused: true if the chatbot declines, says it does not know, or says the information is not available; false otherwise.
- unsupported_claims: each factual claim in the chatbot's answer that the retrieved context does not support, copied briefly. Use the context only, not the expected answer. Empty list if every claim is supported or the answer is a refusal.
- reasoning: one or two sentences explaining the scores.

Reply with only the JSON object."""


class JudgeVerdict(BaseModel):
    model_config = ConfigDict(extra="forbid")

    correctness: Literal[0, 1, 2]
    refused: bool
    unsupported_claims: list[str]
    reasoning: str


class JudgeError(Exception):
    """The judge could not produce a verdict for this item."""


class Judge:

    def __init__(self, model_id: str | None = None, client=None):
        self.model_id = model_id or config.judge_model_id
        self.client = client or bedrock_client

    def build_prompt(self, question: str, expected_answer: str, answer: str, contexts: list[str]) -> str:
        context_text = "\n\n".join(contexts) if contexts else "(no context retrieved)"
        return (
            f"<question>\n{question}\n</question>\n\n"
            f"<expected_answer>\n{expected_answer}\n</expected_answer>\n\n"
            f"<retrieved_context>\n{context_text}\n</retrieved_context>\n\n"
            f"<chatbot_answer>\n{answer}\n</chatbot_answer>"
        )

    def judge(self, question: str, expected_answer: str, answer: str, contexts: list[str]) -> JudgeVerdict:
        try:
            response = self.client.converse(
                modelId=self.model_id,
                system=[{"text": JUDGE_SYSTEM_PROMPT}],
                messages=[{
                    "role": "user",
                    "content": [{"text": self.build_prompt(question, expected_answer, answer, contexts)}],
                }],
                inferenceConfig={
                        "maxTokens": 4096,
                        "temperature": 0,
                    },
                outputConfig={
                    "textFormat": {
                        "type": "json_schema",
                        "structure": {
                            "jsonSchema": {
                                "name": "judge_verdict",
                                "schema": json.dumps(JudgeVerdict.model_json_schema()),
                            }
                        },
                    }
                },
            )
        except (ClientError, BotoCoreError) as e:
            raise JudgeError(f"Bedrock error: {e}") from e

        stop_reason = response.get("stopReason")
        if stop_reason == "max_tokens":
            raise JudgeError("judge hit max_tokens")
        if stop_reason in ("guardrail_intervened", "content_filtered"):
            raise JudgeError(f"judge output blocked: {stop_reason}")

        # Reasoning models can return reasoning blocks too; only text blocks hold the verdict.
        text = "".join(block.get("text", "") for block in response["output"]["message"]["content"])
        return self.parse_verdict(text)

    def parse_verdict(self, text: str) -> JudgeVerdict:
        """Validate the first JSON object in the text that matches JudgeVerdict.

        Not every Bedrock model enforces outputConfig json_schema, and some add
        stray characters around the object, so scan instead of parsing the whole text.
        """
        decoder = json.JSONDecoder()
        last_error: Exception | None = None
        for start, char in enumerate(text):
            if char != "{":
                continue
            try:
                obj, _ = decoder.raw_decode(text, start)
                return JudgeVerdict.model_validate(obj)
            except (json.JSONDecodeError, ValidationError) as e:
                last_error = e
        raise JudgeError(f"judge returned no valid verdict JSON: {last_error}")
