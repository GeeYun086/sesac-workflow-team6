"""타로카드를 선택하는 화면입니다."""
import random

import streamlit as st
from tarot_ui.mock import CARDS
from tarot_ui.state import navigate


def toggle_card(index: int) -> None:
    """카드를 선택하거나 선택을 취소합니다."""
    selected = st.session_state.selected_cards
    existing = next((card for card in selected if card["index"] == index), None)
    if existing:
        selected.remove(existing)
    elif len(selected) < 3:
        selected.append({"index": index, "name": CARDS[index], "orientation": random.choice(["정방향", "역방향"])})


def render() -> None:
    """카드 22장과 선택 상태를 표시합니다."""
    st.markdown('<p class="eyebrow">✦ STEP 02 / 03</p>', unsafe_allow_html=True)
    st.title("마음이 이끄는 카드 세 장")
    st.caption("카드를 눌러 선택하거나 다시 눌러 취소할 수 있어요.")
    selected = st.session_state.selected_cards
    st.markdown(f'**선택한 카드** &nbsp; <span class="gold">{len(selected)} / 3</span>', unsafe_allow_html=True)
    for start in range(0, len(CARDS), 4):
        columns = st.columns(4)
        for index in range(start, min(start + 4, len(CARDS))):
            order = next((i + 1 for i, card in enumerate(selected) if card["index"] == index), None)
            label = f"✦ 선택 {order} ✦" if order else f"☾  {index + 1:02d}  ✧"
            with columns[index - start]:
                st.button(label, key=f"card_{index}", on_click=toggle_card, args=(index,), disabled=len(selected) >= 3 and order is None, use_container_width=True)
    if st.button("리딩 결과 확인하기  ✦", type="primary", disabled=len(selected) != 3, use_container_width=True):
        navigate("result")
    if st.button("← 질문 수정하기"):
        navigate("question")
