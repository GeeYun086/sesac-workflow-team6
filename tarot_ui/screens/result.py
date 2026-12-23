"""타로 해석 결과 화면입니다."""
import streamlit as st
from tarot_ui.mock import interpret
from tarot_ui.deck import card_image, shuffle_deck
from tarot_ui.state import navigate, reset


def render() -> None:
    """선택한 카드와 임시 해석을 표시합니다."""
    if len(st.session_state.selected_cards) != 3:
        navigate("cards")
    st.markdown('<p class="eyebrow">✦ STEP 03 / 03</p>', unsafe_allow_html=True)
    st.title("당신을 위한 달빛의 메시지")
    st.caption("선택한 순서대로 펼쳐진 세 장의 카드입니다.")
    with st.spinner("카드에 담긴 이야기를 읽고 있어요 ✦"):
        reading = interpret(st.session_state.category, st.session_state.question, st.session_state.selected_cards)
    with st.container(key="result_cards"):
        columns = st.columns(3, gap="small")
        for number, card in enumerate(st.session_state.selected_cards, 1):
            with columns[number - 1]:
                st.image(card_image(card), width="stretch")
    st.subheader("✦ 카드가 전하는 이야기")
    st.info("아래 내용은 백엔드 연결 전의 임시 해석입니다.")
    st.write(reading)
    with st.expander("처리 정보"):
        st.write("지난 노드와 호출한 도구: 백엔드 연결 전")
    left, right = st.columns(2)
    with left:
        if st.button("다시 뽑기", type="primary", use_container_width=True):
            st.session_state.selected_cards = []
            st.session_state.deck = shuffle_deck()
            navigate("cards")
    with right:
        if st.button("처음으로", use_container_width=True):
            reset()
            navigate("home")
