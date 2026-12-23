"""화면의 카드 및 페르소나를 그래프 입력으로 연결하는지 확인합니다."""

import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from tarot_backend import tarot_ui_bridge


class TarotUiBridgeTests(unittest.TestCase):
    """선택한 페르소나와 카드가 상담에 전달되는지 검사합니다."""

    def test_personas_are_read_from_team_design(self) -> None:
        """설계 표의 상담 유형을 프롬프트에 연결합니다."""
        table = "| 선택A | 공감형 진행자 |\n| 선택B | 현실주의 팩폭러 |"
        with patch.object(Path, "read_text", return_value=table):
            prompts = tarot_ui_bridge.get_persona_prompts()
        self.assertEqual(prompts["선택A"], Path("prompts/persona_warm.md"))
        self.assertEqual(prompts["선택B"], Path("prompts/persona_direct.md"))
        self.assertEqual(prompts["일반 모드"], Path("prompts/persona_general.md"))

    def test_bridge_passes_card_ids_in_selected_order(self) -> None:
        """섞인 순번이 아닌 카드 ID와 상담 입력을 그래프에 전달합니다."""
        cards = [
            {"id": 17, "index": 2, "name": "별", "orientation": "정방향"},
            {"id": 18, "index": 17, "name": "달", "orientation": "정방향"},
            {"id": 19, "index": 0, "name": "태양", "orientation": "정방향"},
        ]
        graph = MagicMock()
        with patch.object(tarot_ui_bridge, "create_upstage_model"), \
             patch.object(tarot_ui_bridge, "create_model_providers", return_value=(MagicMock(), MagicMock())), \
             patch.object(tarot_ui_bridge, "create_tarot_graph", return_value=graph):
            tarot_ui_bridge.run_ui_consultation("일반 모드", "진로", "무엇을 점검할까요?", cards)
        state = graph.invoke.call_args.args[0]
        self.assertEqual([card["card_id"] for card in state["selected_cards"]], ["the-star", "the-moon", "the-sun"])
        self.assertEqual(state["persona"], "일반 모드")
        self.assertEqual(state["question"], "무엇을 점검할까요?")

    def test_unknown_persona_does_not_start_model(self) -> None:
        """정의되지 않은 페르소나는 모델을 호출하기 전에 거절합니다."""
        cards = [
            {"id": 17, "index": 2, "name": "별", "orientation": "정방향"},
            {"id": 18, "index": 17, "name": "달", "orientation": "정방향"},
            {"id": 19, "index": 0, "name": "태양", "orientation": "정방향"},
        ]
        with patch.object(tarot_ui_bridge, "create_upstage_model") as model:
            with self.assertRaises(ValueError):
                tarot_ui_bridge.run_ui_consultation("없는 선택", "진로", "질문", cards)
        model.assert_not_called()


if __name__ == "__main__":
    unittest.main()
