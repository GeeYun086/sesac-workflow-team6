"""타로 서비스의 화면 진입점입니다."""
from pathlib import Path

import streamlit as st

from tarot_ui.screens import home, question, cards, result


def main() -> None:
    """공통 설정과 현재 화면을 표시합니다."""
    st.set_page_config(page_title="달빛 타로", page_icon="🌙", layout="wide")
    css = Path(__file__).parent / "tarot_ui" / "assets" / "style.css"
    st.markdown(f"<style>{css.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)
    st.session_state.setdefault("page", "home")
    st.session_state.setdefault("selected_cards", [])
    st.session_state.setdefault("category", "사랑")
    st.session_state.setdefault("question", "")
    pages = {"home": home.render, "question": question.render, "cards": cards.render, "result": result.render}
    pages[st.session_state.page]()


if __name__ == "__main__":
    main()
