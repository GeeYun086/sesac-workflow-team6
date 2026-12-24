"""Streamlit 결과 화면과 상담 그래프의 연결을 검사합니다."""

import json
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from openai import APIConnectionError, APITimeoutError, AuthenticationError
from streamlit.testing.v1 import AppTest

from tarot_backend.tarot_graph import create_tarot_graph
from tarot_backend.tarot_models import AdviceRevision, QuestionClassification, TarotReading, read_prompt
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
    graph = create_tarot_graph(lambda state: question_type, lambda state: {
        "past": "과거 해석", "present": "현재 해석", "future": "미래 해석", "advice": "종합 조언 내용"
    })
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

    def test_card_evidence_matches_reading_order(self) -> None:
        """각 해설에 사용된 요약과 원문을 선택 순서대로 한 번씩 표시합니다."""
        result = graph_result()
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=result):
            app = create_result_app().run()
        self.assertFalse(app.exception)
        self.assertEqual([item.label for item in app.expander], ["해설 근거 보기"] * 3 + ["처리 정보"])
        for index, doc in enumerate(result["documents"]):
            content = "\n".join(item.value for item in app.expander[index].markdown)
            for paragraph in doc["paragraphs"]:
                self.assertIn(f"한국어 요약 · [문단 {paragraph['number']}]", content)
                self.assertIn(paragraph["text"], content)
            self.assertIn(f"]({doc['source_url']})", content)
        self.assertNotIn("[문단", "\n".join(item.value for item in app.expander[3].markdown))

    def test_selected_persona_reaches_full_card_reading(self) -> None:
        """화면의 세 모드가 각 말투 지침과 카드 근거를 함께 모델에 전달합니다."""
        modes = (
            ("persona_normal", "prompts/persona_general.md"),
            ("persona_noh", "prompts/persona_warm.md"),
            ("persona_park", "prompts/persona_direct.md"),
        )
        for widget_key, prompt_path in modes:
            with self.subTest(widget_key=widget_key):
                model = MagicMock()
                classifier = MagicMock()
                reader = MagicMock()
                advice_writer = MagicMock()
                classifier.invoke.return_value = QuestionClassification(
                    question_type="in_scope"
                )
                reader.invoke.return_value = TarotReading(
                    past="과거 카드 해석", present="현재 카드 해석", future="미래 카드 해석", advice="종합 조언 내용"
                )
                advice_writer.invoke.return_value = AdviceRevision(
                    opening="생각이 많을 수 있어요.",
                    action="지금 살펴볼 일 하나를 메모해 보세요.",
                    closing="오늘은 그 정도면 충분해요.",
                )
                model.with_structured_output.side_effect = {
                    QuestionClassification: classifier,
                    TarotReading: reader,
                    AdviceRevision: advice_writer,
                }.__getitem__
                with patch("tarot_backend.tarot_ui_bridge.create_upstage_model", return_value=model):
                    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
                    next(button for button in app.button if button.key == widget_key).click().run()
                    app.session_state["page"] = "result"
                    app.session_state["category"] = "일과 진로"
                    app.session_state["question"] = "앞으로 무엇을 살펴볼까요?"
                    app.session_state["selected_cards"] = [
                        {"id": 17, "index": 2, "name": "별", "orientation": "정방향"},
                        {"id": 18, "index": 17, "name": "달", "orientation": "정방향"},
                        {"id": 19, "index": 0, "name": "태양", "orientation": "정방향"},
                    ]
                    app.run()
                self.assertEqual(len(app.exception), 0)
                self.assertEqual(len(app.error), 0)
                messages = reader.invoke.call_args.args[0]
                self.assertIn(read_prompt(Path(prompt_path)), messages[0].content)
                self.assertIn("각 카드의 뜻과 상황 해석, 종합 조언", messages[0].content)
                data = json.loads(messages[1].content)
                self.assertEqual([doc["card_id"] for doc in data["documents"]], ["the-star", "the-moon", "the-sun"])
                advice_data = json.loads(advice_writer.invoke.call_args.args[0][1].content)
                self.assertEqual(advice_data["style"], Path(prompt_path).stem)
                self.assertEqual(advice_data["present"], "현재 카드 해석")
                self.assertEqual(
                    [item.value for item in app.subheader][-4:], ["과거", "현재", "미래", "종합 조언"]
                )
                self.assertEqual(
                    [item.value for item in app.text],
                    [
                        "과거 카드 해석",
                        "현재 카드 해석",
                        "미래 카드 해석",
                        "생각이 많을 수 있어요.\n\n지금 살펴볼 일 하나를 메모해 보세요.\n\n오늘은 그 정도면 충분해요.",
                    ],
                )

    def test_out_of_scope_displays_guidance(self) -> None:
        """범위 밖 질문은 해석 대신 안내와 실행 경로를 표시합니다."""
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=graph_result("out_of_scope")):
            app = create_result_app().run()
        self.assertEqual(len(app.exception), 0)
        text = "\n".join(item.value for item in app.markdown)
        self.assertIn("확인하지 못했습니다", text)
        self.assertIn("handle_out_of_scope", text)
        self.assertNotIn("[문단 18]", text)
        self.assertEqual([item.label for item in app.expander], ["처리 정보"])

    def test_model_text_cannot_change_fixed_sections(self) -> None:
        """모델이 제목 모양을 반환해도 정해진 구역과 글자 형식을 유지합니다."""
        result = graph_result()
        result["reading"] = {
            "past": "# 모델이 쓴 제목", "present": "현재 해석",
            "future": "미래 해석", "advice": "---\n종합 조언 내용",
        }
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=result):
            app = create_result_app().run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual([item.value for item in app.subheader][-4:], ["과거", "현재", "미래", "종합 조언"])
        self.assertEqual(
            [item.value for item in app.text],
            ["# 모델이 쓴 제목", "현재 해석", "미래 해석", "---\n종합 조언 내용"],
        )

    def test_old_unstructured_session_is_recomputed(self) -> None:
        """이전 버전의 문자열 해석은 고정 구역에 넣지 않고 다시 생성합니다."""
        app = create_result_app()
        app.session_state["consultation_key"] = json.dumps(
            [app.session_state["persona"], app.session_state["category"],
             app.session_state["question"], app.session_state["selected_cards"]],
            ensure_ascii=False, sort_keys=True,
        )
        app.session_state["consultation_result"] = {"reading": "이전 자유 형식 해석"}
        app.session_state["consultation_error"] = None
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=graph_result()) as run:
            app.run()
        self.assertEqual(run.call_count, 1)
        self.assertEqual(len(app.exception), 0)
        self.assertEqual([item.value for item in app.subheader][-4:], ["과거", "현재", "미래", "종합 조언"])

    def test_previous_persona_name_is_migrated_before_result(self) -> None:
        """진행 중인 이전 세션도 결과 호출에는 새 이름을 전달합니다."""
        app = create_result_app()
        app.session_state["persona"] = "유재석"
        with patch("tarot_ui.screens.result.run_ui_consultation", return_value=graph_result()) as run:
            app.run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(run.call_args.args[0], "노홍철")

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

    def test_api_error_guidance(self) -> None:
        """인증 실패와 시간 초과, 연결 실패를 구분하고 내부 오류는 숨깁니다."""
        request = MagicMock()
        response = MagicMock(status_code=401, request=request)
        for error, guidance in (
            (APITimeoutError(request), "응답 시간"),
            (AuthenticationError("민감한 오류 내용", response=response, body=None), "관리자에게 문의"),
            (APIConnectionError(message="민감한 오류 내용", request=request), "서버에 연결"),
        ):
            with self.subTest(error=type(error).__name__):
                with patch("tarot_ui.screens.result.run_ui_consultation", side_effect=error):
                    app = create_result_app().run()
                self.assertFalse(app.exception)
                self.assertIn(guidance, app.error[0].value)
                self.assertNotIn("민감한 오류 내용", app.error[0].value)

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
