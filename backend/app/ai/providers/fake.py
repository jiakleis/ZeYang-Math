from copy import deepcopy
from typing import Any

from app.ai.commands import ProviderRequest
from app.ai.errors import AIProviderError, AIProviderRateLimitError, AIProviderTimeoutError
from app.ai.results import ProviderHealthResult, ProviderResponse, ProviderUsage


STRUCTURED_MODES = {
    "validQuestions",
    "partialQuestions",
    "emptyQuestions",
    "invalidJsonShape",
    "missingRequiredField",
    "invalidQuestionType",
    "duplicateOptions",
    "wrongChoiceAnswer",
    "scoreMismatch",
    "unexpectedFields",
}


class FakeProvider:
    """Deterministic, network-free provider for tests and local development."""

    name = "fake"

    def __init__(
        self,
        model: str = "fake-question-model",
        mode: str = "success",
        response_fixture: dict[str, Any] | None = None,
    ) -> None:
        self.model = model
        self.mode = mode
        self._response_fixture = deepcopy(response_fixture)
        self.call_count = 0
        self.last_request: ProviderRequest | None = None
        self.requests: list[ProviderRequest] = []

    def _raise_for_mode(self) -> None:
        if self.mode == "timeout":
            raise AIProviderTimeoutError("Fake provider timeout")
        if self.mode == "rateLimit":
            raise AIProviderRateLimitError("Fake provider rate limited")
        if self.mode == "failure":
            raise AIProviderError("Fake provider failure")

    async def health_check(self) -> ProviderHealthResult:
        self.call_count += 1
        self._raise_for_mode()
        return ProviderHealthResult(
            healthy=True, provider=self.name, model=self.model, latency_ms=0,
        )

    async def generate_structured(self, request: ProviderRequest) -> ProviderResponse:
        self.call_count += 1
        recorded_request = deepcopy(request)
        self.last_request = recorded_request
        self.requests.append(recorded_request)
        self._raise_for_mode()

        if self._response_fixture is not None:
            data = deepcopy(self._response_fixture)
        elif self.mode in STRUCTURED_MODES:
            data = self._structured_output(request)
        else:
            # Preserve the Phase 3.1 generic success contract.
            data = {"operation": request.operation, "payload": deepcopy(request.payload)}

        return ProviderResponse(
            data=data,
            provider=self.name,
            model=self.model,
            request_id=f"fake-{self.call_count}",
            finish_reason="stop",
            usage=ProviderUsage(input_tokens=0, output_tokens=0),
        )

    def _structured_output(self, request: ProviderRequest) -> dict[str, Any]:
        if self.mode == "invalidJsonShape":
            return {"questions": "not-an-array"}
        if self.mode == "emptyQuestions":
            return {"schemaVersion": "question-generation.v1", "questions": []}

        count = max(0, int(request.payload.get("count", 1)))
        if self.mode == "partialQuestions":
            count = min(count, 3)
        requested_types = request.payload.get("questionTypes", ["choice"])
        question_types = list(requested_types) if requested_types else ["choice"]
        difficulty = str(request.payload.get("difficulty", "medium"))
        questions = [
            self._candidate(index + 1, str(question_types[index % len(question_types)]), difficulty)
            for index in range(count)
        ]

        if questions:
            if self.mode == "missingRequiredField":
                questions[0].pop("stem")
            elif self.mode == "invalidQuestionType":
                questions[0]["questionType"] = "unknown_type"
            elif self.mode == "duplicateOptions":
                questions[0] = self._candidate(1, "choice", difficulty)
                questions[0]["options"][1]["content"] = questions[0]["options"][0]["content"]
            elif self.mode == "wrongChoiceAnswer":
                questions[0] = self._candidate(1, "choice", difficulty)
                questions[0]["standardAnswer"] = "E"
            elif self.mode == "scoreMismatch":
                questions[0] = self._candidate(1, "solution", difficulty)
                questions[0]["totalScore"] = 5
            elif self.mode == "unexpectedFields":
                questions[0]["unknownField"] = "unexpected"

        return {"schemaVersion": "question-generation.v1", "questions": questions}

    @staticmethod
    def _candidate(sequence: int, question_type: str, difficulty: str) -> dict[str, Any]:
        candidate: dict[str, Any] = {
            "questionType": question_type,
            "difficulty": difficulty,
            "stem": f"Fake题目{sequence}：计算 1 + {sequence} 的值。",
            "standardAnswer": str(sequence + 1),
            "explanation": f"1 + {sequence} = {sequence + 1}。",
            "keySteps": [],
            "commonMistakes": ["计算时遗漏加数1"],
            "totalScore": 4,
        }
        if question_type == "choice":
            candidate["options"] = [
                {"key": "A", "content": str(sequence)},
                {"key": "B", "content": str(sequence + 1)},
                {"key": "C", "content": str(sequence + 2)},
                {"key": "D", "content": str(sequence + 3)},
            ]
            candidate["standardAnswer"] = "B"
        elif question_type in {"calculation", "solution"}:
            candidate["keySteps"] = ["列式", "完成计算"]
            candidate["scoringCriteria"] = [
                {"criterionId": "step-1", "description": "列式正确", "score": 2},
                {"criterionId": "step-2", "description": "结果正确", "score": 2},
            ]
        return candidate
