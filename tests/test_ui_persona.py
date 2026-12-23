"""화면의 페르소나 선택 표시와 상담 연결을 검사합니다."""

import unittest
from pathlib import Path

from streamlit.testing.v1 import AppTest

from tarot_backend.tarot_ui_bridge import get_persona_prompts

APP_PATH = Path(__file__).resolve().parents[1] / "app.py"


class UiPersonaTests(unittest.TestCase):
    """기본값과 선택 변경이 화면 및 상담 설정에 반영되는지 확인합니다."""

    def test_selection_is_visible_and_uses_matching_persona(self) -> None:
        """세 모드를 전환하면 선택 표시와 실제 프롬프트 연결이 함께 바뀝니다."""
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        self.assertEqual(len(app.exception), 0)
        self.assertTrue(any(caption.value == "현재 선택: 일반 모드" for caption in app.caption))
        self.assertTrue(next(button for button in app.button if button.key == "persona_normal").label.startswith("✓ "))

        modes = (
            ("persona_noh", Path("prompts/persona_warm.md")),
            ("persona_park", Path("prompts/persona_direct.md")),
            ("persona_normal", Path("prompts/persona_general.md")),
        )
        for widget_key, expected_prompt in modes:
            with self.subTest(widget_key=widget_key):
                button = next(button for button in app.button if button.key == widget_key)
                display_name = button.label.removeprefix("✓ ")
                button.click().run()
                self.assertEqual(len(app.exception), 0)
                self.assertTrue(any(caption.value == f"현재 선택: {display_name}" for caption in app.caption))
                self.assertEqual(
                    next(button for button in app.button if button.key == widget_key).label,
                    f"✓ {display_name}",
                )
                self.assertEqual(get_persona_prompts()[app.session_state["persona"]], expected_prompt)
                self.assertEqual(app.session_state["persona"], display_name)
                app.run()
                self.assertTrue(any(caption.value == f"현재 선택: {display_name}" for caption in app.caption))

    def test_previous_session_persona_is_migrated(self) -> None:
        """기존 이름을 가진 세션도 새 이름과 프롬프트로 이어집니다."""
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.session_state["persona"] = "유재석"
        app.run()
        self.assertEqual(len(app.exception), 0)
        self.assertEqual(app.session_state["persona"], "노홍철")
        self.assertEqual(get_persona_prompts()[app.session_state["persona"]], Path("prompts/persona_warm.md"))


if __name__ == "__main__":
    unittest.main()
