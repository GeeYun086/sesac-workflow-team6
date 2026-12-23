"""Streamlit 결과 화면의 실제 카드 자료 연결을 검사합니다."""

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

import search_tarot

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def create_result_app() -> AppTest:
    """섞인 카드 세 장을 선택한 결과 화면 테스트를 준비합니다."""
    app = AppTest.from_file(str(APP_PATH), default_timeout=30)
    app.session_state["page"] = "result"
    app.session_state["persona"] = "일반 모드"
    app.session_state["category"] = "일과 진로"
    app.session_state["question"] = "앞으로 무엇을 살펴볼까요?"
    app.session_state["selected_cards"] = [
        {"id": 17, "index": 2, "name": "별", "orientation": "정방향"},
        {"id": 18, "index": 17, "name": "달", "orientation": "정방향"},
        {"id": 19, "index": 0, "name": "태양", "orientation": "정방향"},
    ]
    return app


class UiResultTests(unittest.TestCase):
    """실제 화면에 카드 순서와 근거가 표시되는지 확인합니다."""

    def test_result_shows_card_meanings_and_sources(self) -> None:
        """카드 세 장의 순서와 문단, 출처와 실행 정보를 표시합니다."""
        app = create_result_app().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 0)
        text = "\n".join(item.value for item in app.markdown)
        self.assertLess(text.index("과거 · 별"), text.index("현재 · 달"))
        self.assertLess(text.index("현재 · 달"), text.index("미래 · 태양"))
        self.assertEqual(text.count("[문단 1]"), 3)
        self.assertEqual(text.count("[문단 2]"), 3)
        self.assertIn("https://tarostarot.com/tarot-cards/the-star", text)
        self.assertIn("build_spread", text)
        self.assertIn("get_card_context", text)
        self.assertTrue(any("맞춤 해석은 준비 중" in item.value for item in app.info))

    def test_missing_evidence_is_shown_without_fabricated_meaning(self) -> None:
        """근거가 없을 때 실제 문서 부족과 원문 확인처를 안내합니다."""
        with patch.object(search_tarot, "DOCUMENTS_PATH", Path("missing_documents_for_test")):
            app = create_result_app().run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any("원문을 확인" in item.value for item in app.warning))
        self.assertFalse(any("[문단 1]" in item.value for item in app.markdown))

    def test_redraw_preserves_question_and_clears_cards(self) -> None:
        """다시 뽑을 때 질문을 유지하고 선택 카드를 초기화합니다."""
        app = create_result_app().run()
        next(button for button in app.button if button.label == "다시 뽑기").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state["page"], "cards")
        self.assertEqual(app.session_state["question"], "앞으로 무엇을 살펴볼까요?")
        self.assertEqual(app.session_state["selected_cards"], [])


if __name__ == "__main__":
    unittest.main()
