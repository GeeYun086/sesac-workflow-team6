"""고민과 질문을 입력하는 화면입니다."""
import streamlit as st
from tarot_ui.state import navigate
from tarot_ui.deck import shuffle_deck


def render() -> None:
    """고민 카테고리와 질문 입력란을 표시합니다."""
    st.markdown('<p class="eyebrow">✦ STEP 01 / 03</p>', unsafe_allow_html=True)
    st.title("마음속 이야기를 들려주세요")
    st.caption("어떤 고민이 당신의 마음에 머물고 있나요?")
    with st.form("question_form"):
        category = st.radio("고민 카테고리", ["사랑", "일과 진로", "금전", "인간관계", "나 자신"], index=["사랑", "일과 진로", "금전", "인간관계", "나 자신"].index(st.session_state.category), horizontal=True)
        question = st.text_area("당신의 질문", value=st.session_state.question, placeholder="예: 앞으로 나의 관계는 어떻게 흘러갈까요?", max_chars=500)
        submitted = st.form_submit_button("카드 선택하기  →", type="primary", use_container_width=True)
    if submitted:
        if not question.strip():
            st.warning("마음속 질문을 입력해 주세요.")
        else:
            st.session_state.category = category
            st.session_state.question = question.strip()
            st.session_state.selected_cards = []
            st.session_state.deck = shuffle_deck()
            navigate("cards")
    if st.button("← 이전으로"):
        navigate("home")
