"""Upstage 모델과 팀 프롬프트 연결을 검사합니다."""

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from langchain_upstage import ChatUpstage
from pydantic import ValidationError

from tarot_backend import tarot_models
from tarot_backend.tarot_graph import create_tarot_graph
from tarot_backend.tarot_state import TarotState, create_initial_state


class TarotModelTests(unittest.TestCase):
    """모델 입력과 프롬프트 파일의 연결을 확인합니다."""

    def setUp(self) -> None:
        """모델 호출을 대체하고 상담 입력을 준비합니다."""
        self.model = MagicMock(spec=ChatUpstage)
        self.classifier = MagicMock()
        self.reader = MagicMock()
        self.classifier.invoke.return_value = tarot_models.QuestionClassification(
            question_type="in_scope"
        )
        self.reader.invoke.return_value = tarot_models.TarotReading(
            past="과거 해석", present="차분히 살펴보세요.", future="미래 해석", advice="오늘의 행동"
        )
        self.model.with_structured_output.side_effect = lambda schema: (
            self.classifier if schema is tarot_models.QuestionClassification else self.reader
        )
        self.state = create_initial_state("현자", "진로", "무엇을 살펴볼까요?", ["the-star", "the-moon", "the-sun"])
        self.classify, self.generate = tarot_models.create_model_providers(
            self.model,
            Path("prompts/classification.md"),
            Path("prompts/reading.md"),
            {"현자": Path("prompts/sage.md")},
        )

    def test_classifier_uses_team_prompt_and_question(self) -> None:
        """질문과 고민 주제를 외부 프롬프트와 함께 분류합니다."""
        with patch.object(tarot_models, "read_prompt", return_value="테스트") as read:
            self.assertEqual(self.classify(self.state), "in_scope")
        read.assert_called_once_with(Path("prompts/classification.md"))
        messages = self.classifier.invoke.call_args.args[0]
        self.assertEqual(json.loads(messages[1].content)["question"], self.state["question"])
        self.model.with_structured_output.assert_any_call(tarot_models.QuestionClassification)
        self.model.with_structured_output.assert_any_call(tarot_models.TarotReading)

    def test_reading_uses_selected_persona_and_evidence(self) -> None:
        """선택한 페르소나와 카드별 근거를 해석 모델에 전달합니다."""
        self.state["card_spread"] = [{"position": "과거", "card_id": "the-star"}]
        self.state["documents"] = [{"card_id": "the-star", "paragraphs": [{"number": 1, "text": "희망"}]}]
        with patch.object(tarot_models, "read_prompt", side_effect=["테스트", "테스트"]) as read:
            self.assertEqual(self.generate(self.state)["present"], "차분히 살펴보세요.")
        self.assertEqual(read.call_args_list[0].args[0], Path("prompts/sage.md"))
        messages = self.reader.invoke.call_args.args[0]
        data = json.loads(messages[1].content)
        self.assertEqual(data["card_spread"][0]["card_id"], "the-star")
        self.assertEqual(data["documents"][0]["paragraphs"][0]["number"], 1)

    def test_missing_persona_is_rejected_before_model_call(self) -> None:
        """선택한 페르소나의 프롬프트가 없으면 임의로 대체하지 않습니다."""
        self.state["persona"] = "미등록"
        with self.assertRaises(ValueError):
            self.generate(self.state)
        self.reader.invoke.assert_not_called()

    def test_invalid_classifier_output_is_rejected(self) -> None:
        """예상한 구조가 아닌 모델 분류 결과를 거부합니다."""
        self.classifier.invoke.return_value = {"question_type": "in_scope"}
        with patch.object(tarot_models, "read_prompt", return_value="테스트"):
            with self.assertRaises(ValueError):
                self.classify(self.state)

    def test_invalid_reading_is_rejected(self) -> None:
        """모델이 항목을 빠뜨리거나 빈 내용을 반환하면 실패합니다."""
        with self.assertRaises(ValidationError):
            tarot_models.TarotReading(past="과거", present="현재", future="미래")
        with self.assertRaises(ValidationError):
            tarot_models.TarotReading(past="과거", present="현재", future="미래", advice=" ")
        self.reader.invoke.return_value = {"past": "과거"}
        with patch.object(tarot_models, "read_prompt", return_value="테스트"):
            with self.assertRaises(ValueError):
                self.generate(self.state)

    def test_prompt_must_be_markdown_inside_prompt_folder(self) -> None:
        """프롬프트 폴더 밖 파일이나 다른 형식을 읽지 않습니다."""
        for path in (Path("design.md"), Path("prompts/../design.md"), Path("prompts/example.txt")):
            with self.subTest(path=path):
                with self.assertRaises(ValueError):
                    tarot_models.read_prompt(path)
        with patch.object(Path, "read_text", return_value="테스트"):
            self.assertEqual(tarot_models.read_prompt(Path("prompts/example.md")), "테스트")

    def test_model_providers_connect_to_graph(self) -> None:
        """팀 프롬프트를 읽는 모델 제공자가 그래프의 정상 경로와 연결됩니다."""
        def guidance(state: TarotState) -> str:
            """검증용 문서 밖 질문 안내를 반환합니다."""
            return "문서에서 확인하지 못했습니다. 원문을 확인해 주세요."

        graph = create_tarot_graph(self.classify, self.generate, guidance)
        with patch.object(tarot_models, "read_prompt", return_value="테스트"):
            result = graph.invoke(self.state)
        self.assertIn("차분히 살펴보세요.", result["answer"])
        self.assertEqual(result["visited"][-1], "write_response")
        self.assertEqual(result["used_tools"], ["build_spread", "get_card_context"])


if __name__ == "__main__":
    unittest.main()
