"""타로 상담 그래프의 실행 경로와 근거 처리를 검사합니다."""

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from tarot_backend import tarot_graph
from tarot_backend.search_tarot import get_card_context
from tarot_backend.tarot_state import create_initial_state

CARD_IDS = ["the-star", "the-moon", "the-sun"]


class TarotGraphTests(unittest.TestCase):
    """실제 그래프와 대체 모델로 상담 분기를 확인합니다."""

    def setUp(self) -> None:
        """상담 입력과 대체 분류·해석·안내 기능을 준비합니다."""
        self.state = create_initial_state("현자", "진로", "무엇을 살펴볼까요?", CARD_IDS)
        self.classifier = MagicMock(return_value="in_scope")
        self.reader = MagicMock(return_value={
            "past": "과거를 살펴보세요.", "present": "현재 상황을 차분히 살펴보세요.",
            "future": "미래의 가능성을 살펴보세요.", "advice": "작은 행동을 해 보세요.",
        })
        self.guide = MagicMock(return_value="문서에서 확인하지 못했습니다. 원문을 확인해 주세요.")
        self.graph = tarot_graph.create_tarot_graph(self.classifier, self.reader, self.guide)

    def test_normal_reading_uses_three_cards_and_evidence(self) -> None:
        """정상 상담은 세 카드의 배치와 출처·문단을 표시합니다."""
        result = self.graph.invoke(self.state)
        self.assertEqual(
            result["visited"],
            ["classify_question", "arrange_cards", "search_card_meaning", "generate_reading", "write_response"],
        )
        self.assertEqual(result["used_tools"], ["build_spread", "get_card_context"])
        self.assertEqual([card["card_id"] for card in result["card_spread"]], CARD_IDS)
        self.assertEqual([doc["card_id"] for doc in result["documents"]], CARD_IDS)
        self.assertIn("[도구]", result["answer"])
        self.assertIn("미래를 확정하지 않습니다", result["answer"])
        self.assertIn("맹신하지 말고", result["answer"])
        for number in (18, 19, 20):
            self.assertIn(f"[문단 {number}]", result["answer"])
        self.assertIn("https://theemeraldtablet.com/books/waite-pictorial-key-tarot-1910/part-3-section-3/", result["answer"])
        self.guide.assert_not_called()

    def test_future_question_reaches_card_reading_when_classified_in_scope(self) -> None:
        """미래 질문이 상담 가능으로 분류되면 카드 근거와 주의 문구를 함께 반환합니다."""
        self.state["question"] = "내년에 연애하니?"
        result = self.graph.invoke(self.state)
        self.assertIn("search_card_meaning", result["visited"])
        self.assertIn("generate_reading", result["visited"])
        self.assertIn("미래를 확정하지 않습니다", result["answer"])
        self.reader.assert_called_once()

    def test_out_of_scope_skips_cards_and_reading(self) -> None:
        """문서 밖 질문은 카드 배치 없이 안내로 이동합니다."""
        self.classifier.return_value = "out_of_scope"
        result = self.graph.invoke(self.state)
        self.assertEqual(result["visited"], ["classify_question", "handle_out_of_scope", "write_response"])
        self.assertEqual(result["used_tools"], [])
        self.assertIn("확인하지 못했습니다", result["answer"])
        self.reader.assert_not_called()

    def test_default_guidance_points_to_hiring_page_for_result(self) -> None:
        """합격 여부 질문은 기본 안내로 공식 채용 공고를 확인하도록 합니다."""
        self.classifier.return_value = "out_of_scope"
        self.state["question"] = "이번 채용에 합격할까요?"
        graph = tarot_graph.create_tarot_graph(self.classifier, self.reader)
        result = graph.invoke(self.state)
        self.assertIn("확인하지 못했습니다", result["answer"])
        self.assertIn("공식 채용·공고 페이지", result["answer"])
        self.reader.assert_not_called()

    def test_default_guidance_points_to_official_market_quote(self) -> None:
        """주가 질문은 기본 안내로 공식 시세 확인을 제안합니다."""
        self.classifier.return_value = "out_of_scope"
        self.state["question"] = "현재 주가는 얼마인가요?"
        graph = tarot_graph.create_tarot_graph(self.classifier, self.reader)
        result = graph.invoke(self.state)
        self.assertIn("공식 시세", result["answer"])
        self.assertIn("확인하지 못했습니다", result["answer"])

    def test_default_guidance_for_lottery_and_health(self) -> None:
        """복권과 건강 질문에는 설계에 맞는 확인처를 안내합니다."""
        self.classifier.return_value = "out_of_scope"
        graph = tarot_graph.create_tarot_graph(self.classifier, self.reader)
        for question, destination in (("다음 로또 번호는?", "공식 복권"), ("맞는 약은 무엇인가요?", "의료 전문가")):
            with self.subTest(question=question):
                self.state["question"] = question
                self.assertIn(destination, graph.invoke(self.state)["answer"])
        self.reader.assert_not_called()

    def test_default_guidance_points_to_source_for_missing_card(self) -> None:
        """카드 해설이 없으면 기본 안내에서 실제 카드 자료 원문을 제시합니다."""
        documents = get_card_context("질문", CARD_IDS)
        documents[1].update(status="not_found", source_url=None, paragraphs=[])
        graph = tarot_graph.create_tarot_graph(self.classifier, self.reader)
        with patch.object(tarot_graph, "get_card_context", return_value=documents):
            result = graph.invoke(self.state)
        self.assertIn("문서에서 찾지 못했습니다", result["answer"])
        self.assertIn("https://theemeraldtablet.com/books/waite-pictorial-key-tarot-1910/part-3-section-3/", result["answer"])
        self.reader.assert_not_called()

    def test_invalid_selection_requests_reselection(self) -> None:
        """중복 카드는 검색하지 않고 재선택을 안내합니다."""
        self.state = create_initial_state("현자", "진로", "질문", ["the-star", "the-star", "the-sun"])
        result = self.graph.invoke(self.state)
        self.assertEqual(result["visited"], ["classify_question", "arrange_cards", "write_response"])
        self.assertEqual(result["used_tools"], ["build_spread"])
        self.assertIn("[도구]", result["answer"])
        self.assertIn("다시 선택", result["answer"])
        self.assertEqual(result["documents"], [])
        self.reader.assert_not_called()
        self.guide.assert_not_called()

    def test_other_invalid_selections_request_reselection(self) -> None:
        """카드 수량 오류와 없는 카드 ID도 재선택 경로로 보냅니다."""
        for card_ids in ([], ["the-star"], ["the-star", "the-moon", "unknown"]):
            with self.subTest(card_ids=card_ids):
                state = create_initial_state("현자", "진로", "질문", card_ids)
                result = self.graph.invoke(state)
                self.assertEqual(result["visited"], ["classify_question", "arrange_cards", "write_response"])
                self.assertIn("[도구]", result["answer"])
                self.assertIn("다시 선택", result["answer"])
        self.reader.assert_not_called()
        self.guide.assert_not_called()

    def test_missing_card_evidence_skips_reading(self) -> None:
        """한 장이라도 근거가 없으면 안내로 이동합니다."""
        documents = get_card_context("질문", CARD_IDS)
        documents[1].update(status="not_found", source_url=None, paragraphs=[])
        with patch.object(tarot_graph, "get_card_context", return_value=documents):
            result = self.graph.invoke(self.state)
        self.assertEqual(
            result["visited"],
            ["classify_question", "arrange_cards", "search_card_meaning", "handle_out_of_scope", "write_response"],
        )
        self.assertEqual(result["used_tools"], ["build_spread", "get_card_context"])
        self.reader.assert_not_called()
        self.guide.assert_called_once()

    def test_model_error_is_not_treated_as_missing_evidence(self) -> None:
        """분류 오류는 문서 밖 질문으로 위장하지 않고 호출자에게 전달합니다."""
        self.classifier.side_effect = TimeoutError("연결 시간 초과")
        with self.assertRaises(TimeoutError):
            self.graph.invoke(self.state)
        self.guide.assert_not_called()

    def test_reading_error_is_not_treated_as_missing_evidence(self) -> None:
        """해석 모델 오류를 자료 부족으로 바꾸지 않습니다."""
        self.reader.side_effect = TimeoutError("해석 시간 초과")
        with self.assertRaises(TimeoutError):
            self.graph.invoke(self.state)
        self.guide.assert_not_called()

    def test_invalid_reading_sections_are_rejected(self) -> None:
        """네 항목이 없거나 비어 있으면 해석을 임의로 채우지 않습니다."""
        for reading in ("자유 형식", {"past": "과거"}, {
            "past": "과거", "present": "현재", "future": "미래", "advice": " "
        }):
            with self.subTest(reading=reading):
                self.reader.return_value = reading
                with self.assertRaisesRegex(ValueError, "형식"):
                    self.graph.invoke(self.state)

    def test_lookup_error_is_not_treated_as_missing_evidence(self) -> None:
        """조회 기능의 실행 오류를 문서 밖 질문으로 바꾸지 않습니다."""
        with patch.object(tarot_graph, "get_card_context", side_effect=OSError("자료 읽기 실패")):
            with self.assertRaises(OSError):
                self.graph.invoke(self.state)
        self.reader.assert_not_called()
        self.guide.assert_not_called()

    def test_mismatched_card_results_do_not_reach_reading(self) -> None:
        """조회 결과의 카드가 배치 순서와 다르면 해석을 중단합니다."""
        documents = get_card_context("질문", CARD_IDS)
        documents[0], documents[1] = documents[1], documents[0]
        with patch.object(tarot_graph, "get_card_context", return_value=documents):
            with self.assertRaisesRegex(RuntimeError, "일치하지 않습니다"):
                self.graph.invoke(self.state)
        self.reader.assert_not_called()
        self.guide.assert_not_called()

    def test_wrong_orientation_does_not_reach_reading(self) -> None:
        """정방향이 아닌 조회 결과는 해석에 사용하지 않습니다."""
        documents = get_card_context("질문", CARD_IDS)
        documents[0]["orientation"] = "reversed"
        with patch.object(tarot_graph, "get_card_context", return_value=documents):
            with self.assertRaisesRegex(RuntimeError, "일치하지 않습니다"):
                self.graph.invoke(self.state)
        self.reader.assert_not_called()

    def test_incomplete_found_evidence_does_not_reach_reading(self) -> None:
        """조회 성공으로 표시된 자료에 출처나 문단이 없으면 해석을 중단합니다."""
        for field in ("source_url", "paragraphs"):
            with self.subTest(field=field):
                documents = get_card_context("질문", CARD_IDS)
                documents[0][field] = None if field == "source_url" else []
                with patch.object(tarot_graph, "get_card_context", return_value=documents):
                    with self.assertRaisesRegex(RuntimeError, "출처 또는 근거"):
                        self.graph.invoke(self.state)
        self.reader.assert_not_called()
        self.guide.assert_not_called()

    def test_short_lookup_response_is_not_disguised_as_absent_card(self) -> None:
        """조회 결과 자체가 세 건이 아니면 자료 누락 안내로 숨기지 않습니다."""
        documents = get_card_context("질문", CARD_IDS)[:2]
        with patch.object(tarot_graph, "get_card_context", return_value=documents):
            with self.assertRaisesRegex(RuntimeError, "수량"):
                self.graph.invoke(self.state)
        self.reader.assert_not_called()
        self.guide.assert_not_called()

    def test_corrupt_card_catalog_is_not_reselection(self) -> None:
        """카드 데이터가 손상된 경우 사용자에게 재선택을 요구하지 않습니다."""
        with patch.object(Path, "read_text", return_value="{"):
            with self.assertRaises(json.JSONDecodeError):
                self.graph.invoke(self.state)
        self.guide.assert_not_called()
        self.reader.assert_not_called()

    def test_unknown_classification_is_rejected(self) -> None:
        """예상하지 못한 분류 결과는 임의의 경로로 보내지 않습니다."""
        self.classifier.return_value = "unknown"
        with self.assertRaises(ValueError):
            self.graph.invoke(self.state)
        self.guide.assert_not_called()

    def test_invalid_classification_type_is_rejected(self) -> None:
        """문자열이 아닌 분류 결과도 유효성 오류로 처리합니다."""
        self.classifier.return_value = []
        with self.assertRaises(ValueError):
            self.graph.invoke(self.state)
        self.guide.assert_not_called()

    def test_invocation_does_not_modify_initial_state(self) -> None:
        """같은 초기 입력을 재사용해도 이전 실행 기록이 섞이지 않습니다."""
        first = self.graph.invoke(self.state)
        second = self.graph.invoke(self.state)
        self.assertEqual(self.state["visited"], [])
        self.assertEqual(first["visited"], second["visited"])
        self.assertEqual(first["used_tools"], second["used_tools"])

    def test_new_selection_does_not_reuse_old_reading_or_trace(self) -> None:
        """이전 결과로 다시 실행할 때 오래된 해석이나 실행 기록이 섞이지 않습니다."""
        previous = self.graph.invoke(self.state)
        previous["selected_cards"] = create_initial_state(
            "현자", "진로", "질문", ["the-star", "the-star", "the-sun"]
        )["selected_cards"]
        result = self.graph.invoke(previous)
        self.assertEqual(result["visited"], ["classify_question", "arrange_cards", "write_response"])
        self.assertEqual(result["used_tools"], ["build_spread"])
        self.assertIn("다시 선택", result["answer"])
        self.assertNotIn("차분히 살펴보세요", result["answer"])
        self.assertIsNone(result["reading"])
        self.assertEqual(result["documents"], [])


if __name__ == "__main__":
    unittest.main()
