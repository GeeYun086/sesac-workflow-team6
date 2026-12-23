"""타로 해석 결과 화면입니다."""
import streamlit as st
from tarot_ui.deck import card_image, shuffle_deck
from tarot_ui.state import navigate, reset
from tarot_tools import CardSelectionError
from ui_card_context import get_ui_card_context


def render() -> None:
    """선택한 카드의 정방향 배치와 확인된 의미를 표시합니다."""
    if len(st.session_state.selected_cards) != 3:
        navigate("cards")
    st.markdown('<p class="eyebrow">✦ STEP 03 / 03</p>', unsafe_allow_html=True)
    st.title("당신을 위한 달빛의 메시지")
    st.caption("선택한 순서대로 펼쳐진 세 장의 카드입니다.")
    try:
        with st.spinner("카드에 담긴 이야기를 읽고 있어요 ✦"):
            context = get_ui_card_context(st.session_state.question, st.session_state.selected_cards)
    except CardSelectionError as error:
        st.warning(str(error))
        if st.button("카드 다시 선택하기"):
            st.session_state.selected_cards = []
            st.session_state.deck = shuffle_deck()
            navigate("cards")
        return
    except (OSError, ValueError, KeyError, RuntimeError, TypeError):
        st.error("카드 자료를 불러오지 못했습니다. 잠시 후 다시 시도해 주세요.")
        return

    st.subheader("[도구] 카드 배치와 기본 의미")
    with st.container(key="result_cards"):
        columns = st.columns(3, gap="small")
        for column, card, placement, document in zip(
            columns, st.session_state.selected_cards, context["card_spread"], context["documents"], strict=True
        ):
            with column:
                st.image(card_image(card), width="stretch")
                st.markdown(f"**{placement['position']} · {placement['name_ko']} (정방향)**")
                if document["status"] == "found":
                    for paragraph in document["paragraphs"]:
                        st.markdown(f"[문단 {paragraph['number']}] {paragraph['text']}")
                    st.markdown(f"[카드 원문 보기]({document['source_url']})")
                else:
                    st.warning("이 카드의 해설을 문서에서 찾지 못했습니다.")
    if context["notice"]:
        st.warning(context["notice"])
    st.info("카드의 기본 의미입니다. 질문을 반영한 맞춤 해석은 준비 중입니다.")
    with st.expander("처리 정보"):
        st.write("지난 노드: 그래프 실행 전")
        st.write("호출한 도구: " + ", ".join(context["used_tools"]))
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
