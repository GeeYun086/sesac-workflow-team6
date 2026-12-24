"""화면 이동과 선택 상태를 관리합니다."""
import streamlit as st


def navigate(page: str) -> None:
    """지정한 화면으로 이동합니다."""
    st.session_state.page = page
    st.rerun()


def reset() -> None:
    """상담 입력과 카드 선택을 초기화합니다."""
    st.session_state.selected_cards = []
    st.session_state.deck = []
    st.session_state.category = "사랑"
    st.session_state.question = ""
