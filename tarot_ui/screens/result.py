"""타로 해석 결과 화면입니다."""
import json

import streamlit as st
from tarot_ui.deck import card_image, shuffle_deck
from tarot_ui.state import navigate, reset
from tarot_backend.tarot_tools import CardSelectionError
from tarot_backend.tarot_ui_bridge import GENERAL_PERSONA, run_ui_consultation


def clear_consultation() -> None:
    """현재 상담 결과와 오류를 지워 다음 실행을 준비합니다."""
    st.session_state.pop("consultation_key", None)
    st.session_state.pop("consultation_result", None)
    st.session_state.pop("consultation_error", None)


def render() -> None:
    """선택한 카드에 대한 상담 결과와 실행 경로를 표시합니다."""
    if len(st.session_state.selected_cards) != 3:
        navigate("cards")
    st.markdown('<p class="eyebrow">✦ STEP 03 / 03</p>', unsafe_allow_html=True)
    st.title("당신을 위한 달빛의 메시지")
    st.caption("선택한 순서대로 펼쳐진 세 장의 카드입니다.")
    persona = st.session_state.get("persona", GENERAL_PERSONA)
    category = st.session_state.category
    question = st.session_state.question
    selected_cards = st.session_state.selected_cards
    key = json.dumps(
        [persona, category, question, selected_cards], ensure_ascii=False, sort_keys=True
    )
    if st.session_state.get("consultation_key") != key:
        st.session_state.consultation_key = key
        st.session_state.consultation_result = None
        st.session_state.consultation_error = None
        try:
            with st.spinner("카드에 담긴 이야기를 읽고 있어요 ✦"):
                st.session_state.consultation_result = run_ui_consultation(
                    persona, category, question, selected_cards
                )
        except CardSelectionError:
            st.session_state.consultation_error = "카드를 확인하고 서로 다른 카드 세 장을 다시 선택해 주세요."
        except Exception:
            st.session_state.consultation_error = "상담 결과를 불러오지 못했습니다. 설정과 연결 상태를 확인하고 다시 시도해 주세요."

    if st.session_state.consultation_error:
        st.error(st.session_state.consultation_error)
        if st.button("다시 시도하기"):
            clear_consultation()
            st.rerun()
        if st.button("카드 다시 선택하기"):
            clear_consultation()
            st.session_state.selected_cards = []
            st.session_state.deck = shuffle_deck()
            navigate("cards")
        return

    result = st.session_state.consultation_result
    with st.container(key="result_cards"):
        columns = st.columns(3, gap="small")
        for column, card in zip(columns, selected_cards, strict=True):
            with column:
                st.image(card_image(card), width="stretch")
    st.subheader("✦ 카드가 전하는 이야기")
    st.markdown(result["answer"])
    with st.expander("처리 정보"):
        st.write("지난 노드: " + (" → ".join(result["visited"]) or "없음"))
        st.write("호출한 도구: " + (", ".join(result["used_tools"]) or "없음"))
    left, right = st.columns(2)
    with left:
        if st.button("다시 뽑기", type="primary", use_container_width=True):
            clear_consultation()
            st.session_state.selected_cards = []
            st.session_state.deck = shuffle_deck()
            navigate("cards")
    with right:
        if st.button("처음으로", use_container_width=True):
            clear_consultation()
            reset()
            navigate("home")
