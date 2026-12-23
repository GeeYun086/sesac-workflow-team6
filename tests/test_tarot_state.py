"""타로 그래프의 초기 상태와 화면 입력을 검사합니다."""

import unittest

from tarot_backend.tarot_state import create_initial_state


class TarotStateTests(unittest.TestCase):
    """초기 상태가 입력과 그래프 분기 요구를 유지하는지 확인합니다."""

    def test_preserves_input_and_card_order_as_upright(self) -> None:
        """페르소나와 질문 및 카드 선택 순서를 정방향으로 보존합니다."""
        cards = ["the-star", "the-moon", "the-sun"]
        state = create_initial_state("현자", "진로", "무엇을 살펴볼까요?", cards)
        self.assertEqual(state["persona"], "현자")
        self.assertEqual(state["category"], "진로")
        self.assertEqual(state["question"], "무엇을 살펴볼까요?")
        self.assertEqual([card["card_id"] for card in state["selected_cards"]], cards)
        self.assertTrue(all(card["orientation"] == "upright" for card in state["selected_cards"]))
        self.assertEqual(state["question_type"], "")
        self.assertEqual(state["card_spread"], [])
        self.assertEqual(state["documents"], [])
        self.assertEqual(state["tool_results"], [])
        self.assertEqual(state["reading"], "")
        self.assertEqual(state["answer"], "")
        self.assertEqual(state["visited"], [])
        self.assertEqual(state["used_tools"], [])

    def test_invalid_card_selection_is_preserved_for_graph_branch(self) -> None:
        """카드 개수와 중복은 배치 단계가 처리할 수 있도록 보존합니다."""
        for cards in ([], ["the-star"], ["the-star", "the-star", "the-sun"]):
            with self.subTest(cards=cards):
                state = create_initial_state("현자", "진로", "질문", cards)
                self.assertEqual([card["card_id"] for card in state["selected_cards"]], cards)

    def test_rejects_missing_or_wrongly_shaped_inputs(self) -> None:
        """필수 입력 누락과 카드 ID가 아닌 입력은 거부합니다."""
        for persona, category, question, cards in (
            (" ", "진로", "질문", ["the-star"]),
            ("현자", "", "질문", ["the-star"]),
            ("현자", "진로", "  ", ["the-star"]),
            ("현자", "진로", "질문", [""]),
            ("현자", "진로", "질문", [{"card_id": "the-star", "orientation": "reversed"}]),
        ):
            with self.subTest(persona=persona, category=category, question=question, cards=cards):
                with self.assertRaises(ValueError):
                    create_initial_state(persona, category, question, cards)

    def test_states_do_not_share_mutable_values(self) -> None:
        """상담별 카드와 실행 기록이 서로 섞이지 않습니다."""
        cards = ["the-star", "the-moon", "the-sun"]
        first = create_initial_state("현자", "진로", "질문", cards)
        second = create_initial_state("현자", "진로", "질문", cards)
        first["selected_cards"][0]["card_id"] = "the-fool"
        first["visited"].append("classify_question")
        self.assertEqual(second["selected_cards"][0]["card_id"], "the-star")
        self.assertEqual(second["visited"], [])
        self.assertEqual(cards[0], "the-star")


if __name__ == "__main__":
    unittest.main()
