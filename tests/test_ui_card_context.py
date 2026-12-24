"""화면의 카드 선택과 로컬 해설 연결을 검사합니다."""

import unittest
from pathlib import Path
from unittest.mock import patch

from tarot_backend import search_tarot
from tarot_backend.tarot_tools import CardSelectionError
from tarot_backend.ui_card_context import get_ui_card_context


class UiCardContextTests(unittest.TestCase):
    """화면의 섞인 카드와 실제 카드 ID가 정확히 연결되는지 확인합니다."""

    def setUp(self) -> None:
        """화면 위치와 실제 카드 번호가 다른 선택 결과를 준비합니다."""
        self.cards = [
            {"id": 17, "index": 2, "name": "별", "orientation": "정방향"},
            {"id": 18, "index": 17, "name": "달", "orientation": "정방향"},
            {"id": 19, "index": 0, "name": "태양", "orientation": "정방향"},
        ]

    def test_shuffled_position_does_not_change_card_identity(self) -> None:
        """화면 위치 대신 카드 번호를 사용하고 선택한 순서를 유지합니다."""
        result = get_ui_card_context("질문", self.cards)
        self.assertEqual([card["card_id"] for card in result["card_spread"]], ["the-star", "the-moon", "the-sun"])
        self.assertEqual([card["position"] for card in result["card_spread"]], ["과거", "현재", "미래"])
        self.assertEqual([doc["card_id"] for doc in result["documents"]], ["the-star", "the-moon", "the-sun"])
        self.assertTrue(all(doc["status"] == "found" for doc in result["documents"]))
        self.assertEqual(result["documents"][0]["source_url"], "https://theemeraldtablet.com/books/waite-pictorial-key-tarot-1910/part-3-section-3/")
        self.assertEqual([p["number"] for p in result["documents"][0]["paragraphs"]], [18])
        self.assertEqual(result["used_tools"], ["build_spread", "get_card_context"])
        self.assertIsNone(result["notice"])

    def test_missing_document_includes_source_guidance(self) -> None:
        """근거 문서가 없으면 해설을 만들지 않고 원문 확인처를 안내합니다."""
        with patch.object(search_tarot, "DOCUMENTS_PATH", Path("missing_documents_for_test")):
            result = get_ui_card_context("질문", self.cards)
        self.assertTrue(all(doc["status"] == "not_found" for doc in result["documents"]))
        self.assertIn("문서에서 찾지 못했습니다", result["notice"])
        self.assertIn("https://theemeraldtablet.com/books/waite-pictorial-key-tarot-1910/part-3-section-3/", result["notice"])

    def test_invalid_selections_are_rejected(self) -> None:
        """수량, 중복, 카드 이름과 정방향을 확인합니다."""
        cases = [
            [],
            [self.cards[0], self.cards[0], self.cards[2]],
            [self.cards[0], self.cards[1], {**self.cards[2], "id": True}],
            [self.cards[0], self.cards[1], {**self.cards[2], "name": "별"}],
            [self.cards[0], self.cards[1], {**self.cards[2], "orientation": "역방향"}],
        ]
        for cards in cases:
            with self.subTest(cards=cards):
                with self.assertRaises(CardSelectionError):
                    get_ui_card_context("질문", cards)

    def test_empty_question_is_rejected(self) -> None:
        """질문이 비었을 때 카드 해설을 상담 결과처럼 표시하지 않습니다."""
        with self.assertRaises(CardSelectionError):
            get_ui_card_context(" ", self.cards)


if __name__ == "__main__":
    unittest.main()
