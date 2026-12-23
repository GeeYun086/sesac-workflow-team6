"""정방향 카드 배치 도구를 검사합니다."""

import unittest
from pathlib import Path
from unittest.mock import patch

from tarot_backend import tarot_tools
from tarot_backend.tarot_state import create_initial_state


class BuildSpreadTests(unittest.TestCase):
    """카드 배치의 순서와 입력 검증을 확인합니다."""

    def test_places_three_cards_in_selected_order(self) -> None:
        """선택한 세 카드의 이름과 정방향을 과거·현재·미래에 배치합니다."""
        ids = ["the-star", "the-moon", "the-sun"]
        state = create_initial_state("현자", "진로", "질문", ids)
        spread = tarot_tools.build_spread(state["selected_cards"])
        self.assertEqual([card["position"] for card in spread], ["과거", "현재", "미래"])
        self.assertEqual([card["card_id"] for card in spread], ids)
        self.assertEqual([card["name_ko"] for card in spread], ["별", "달", "태양"])
        self.assertTrue(all(card["orientation"] == "upright" for card in spread))
        self.assertEqual(state["selected_cards"][0]["card_id"], "the-star")

    def test_rejects_missing_duplicate_or_unknown_cards(self) -> None:
        """수량 오류, 중복과 없는 카드 ID를 재선택 대상으로 구분합니다."""
        for ids in (
            [],
            ["the-star"],
            ["the-star", "the-star", "the-sun"],
            ["the-star", "the-moon", "unknown"],
            ["the-star", "the-moon", "the-sun", "the-fool"],
        ):
            with self.subTest(ids=ids):
                cards = create_initial_state("현자", "진로", "질문", ids)["selected_cards"]
                with self.assertRaises(ValueError):
                    tarot_tools.build_spread(cards)

    def test_rejects_invalid_card_formats_and_direction(self) -> None:
        """카드 형식과 정방향이 아닌 입력을 거부합니다."""
        valid = create_initial_state("현자", "진로", "질문", ["the-star", "the-moon", "the-sun"])["selected_cards"]
        for invalid in (
            [valid[0], valid[1], {"card_id": "the-sun", "orientation": "reversed"}],
            [valid[0], valid[1], {"card_id": "the-sun"}],
            [valid[0], valid[1], "the-sun"],
        ):
            with self.subTest(cards=invalid):
                with self.assertRaises(ValueError):
                    tarot_tools.build_spread(invalid)

    def test_missing_catalog_is_not_reported_as_invalid_selection(self) -> None:
        """카드 데이터 파일 오류를 사용자 선택 오류와 구별합니다."""
        cards = create_initial_state("현자", "진로", "질문", ["the-star", "the-moon", "the-sun"])["selected_cards"]
        with patch.object(tarot_tools, "CARD_DATA_PATH", Path("missing_card_data_for_test")):
            with self.assertRaises(FileNotFoundError):
                tarot_tools.build_spread(cards)


if __name__ == "__main__":
    unittest.main()
