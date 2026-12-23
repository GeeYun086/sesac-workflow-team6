"""Streamlit 결과 화면과 상담 그래프의 연결을 검사합니다."""

import unittest
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest

from tarot_backend.tarot_graph import create_tarot_graph
from tarot_backend.tarot_state import create_initial_state

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


def create_result_app() -> AppTest:
    """섞인 카드 세 장을 선택한 결과 화면을 준비합니다."""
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


def graph_result(question_type: str = "in_scope") -> dict:
    """대체 모델을 사용하는 실제 그래프의 결과를 반환합니다."""
    graph = create_tarot_graph(lambda state: question_type, lambda state: "차분히 살펴보세요.")
    return graph.invoke(create_initial_state("일반 모드", "일과 진로", "앞으로 무엇을 살펴볼까요?", ["the-star", "the-moon", "the-sun"]))


class UiResultTests(unittest.TestCase):
    """그래프 결과와 세션별 재실행 동작을 확인합니다."""

    def test_result_displays_graph_evidence_and_caches_it(self) -> None:
        """선택 순서와 근거를 표시하고 화면 재실행 시 모델을 다시 호출하지 않습니다."""
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=graph_result()) as run:
            app = create_result_app().run()
            app.run()
            self.assertEqual(run.call_count, 1)
            self.assertEqual(run.call_args.args[3][0]["id"], 17)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(len(app.error), 0)
        text = "\n".join(item.value for item in app.markdown)
        self.assertLess(text.index("과거: 별"), text.index("현재: 달"))
        self.assertLess(text.index("현재: 달"), text.index("미래: 태양"))
        for number in (18, 19, 20):
            self.assertIn(f"[문단 {number}]", text)
        self.assertIn("theemeraldtablet.com", text)
        self.assertIn("build_spread", text)
        self.assertIn("get_card_context", text)

    def test_out_of_scope_displays_guidance(self) -> None:
        """범위 밖 질문은 해석 대신 안내와 실행 경로를 표시합니다."""
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=graph_result("out_of_scope")):
            app = create_result_app().run()
        self.assertEqual(len(app.exception), 0)
        text = "\n".join(item.value for item in app.markdown)
        self.assertIn("확인하지 못했습니다", text)
        self.assertIn("handle_out_of_scope", text)
        self.assertNotIn("[문단 18]", text)

    def test_redraw_preserves_question_and_clears_cards(self) -> None:
        """다시 뽑으면 질문을 유지하고 카드와 이전 상담 결과를 초기화합니다."""
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=graph_result()):
            app = create_result_app().run()
            next(button for button in app.button if button.label == "다시 뽑기").click().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state["page"], "cards")
        self.assertEqual(app.session_state["question"], "앞으로 무엇을 살펴볼까요?")
        self.assertEqual(app.session_state["selected_cards"], [])
        with self.assertRaises(KeyError):
            app.session_state["consultation_key"]

    def test_failure_can_be_retried_without_exposing_error(self) -> None:
        """연결 오류의 상세 내용은 숨기고 명시적으로 재시도할 수 있습니다."""
        with patch("tarot_ui.screens.result.run_ui_consultation", side_effect=[RuntimeError("민감한 오류 내용"), graph_result()]) as run:
            app = create_result_app().run()
            self.assertEqual(len(app.error), 1)
            self.assertNotIn("민감한 오류 내용", app.error[0].value)
            app.run()
            self.assertEqual(run.call_count, 1)
            next(button for button in app.button if button.label == "다시 시도하기").click().run()
            self.assertEqual(run.call_count, 2)
            self.assertEqual(len(app.error), 0)
            self.assertEqual(len(app.exception), 0)


if __name__ == "__main__":
    unittest.main()
