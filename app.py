"""타로 서비스의 화면 진입점입니다."""
import base64
from pathlib import Path

import streamlit as st

from tarot_ui.screens import home, question, cards, result


def main() -> None:
    """공통 설정과 현재 화면을 표시합니다."""
    st.set_page_config(page_title="점(占)심(心)시간", page_icon="🌙", layout="wide")
    assets = Path(__file__).parent / "tarot_ui" / "assets"
    card_image = base64.b64encode((assets / "card_back.jpeg").read_bytes()).decode("ascii")
    css = (assets / "style.css").read_text(encoding="utf-8")
    css = css.replace("__CARD_BACK_IMAGE__", f"data:image/jpeg;base64,{card_image}")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)
    st.session_state.setdefault("page", "home")
    st.session_state.setdefault("selected_cards", [])
    st.session_state.setdefault("category", "사랑")
    st.session_state.setdefault("question", "")
    # 배포 전부터 진행 중인 상담에도 변경된 페르소나 이름을 적용합니다.
    if st.session_state.get("persona") == "유재석":
        st.session_state.persona = "노홍철"
    pages = {"home": home.render, "question": question.render, "cards": cards.render, "result": result.render}
    pages[st.session_state.page]()


if __name__ == "__main__":
    main()
