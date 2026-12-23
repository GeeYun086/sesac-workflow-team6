"""타로카드를 선택하는 화면입니다."""
import base64
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from tarot_ui.deck import shuffle_deck
from tarot_ui.state import navigate

_FAN = components.declare_component("tarot_card_fan", path=str(Path(__file__).parent.parent / "components" / "card_fan"))
_BACK = Path(__file__).parent.parent / "assets" / "card_back.jpeg"


def render() -> None:
    """부채꼴 카드 22장과 선택 상태를 표시합니다."""
    st.markdown('<p class="eyebrow">✦ STEP 02 / 03</p>', unsafe_allow_html=True)
    st.title("마음이 이끄는 카드 세 장")
    st.caption("카드를 눌러 선택하거나 다시 눌러 취소할 수 있어요.")
    if not st.session_state.get("deck"):
        st.session_state.deck = shuffle_deck()
    selected = st.session_state.selected_cards
    order = [card["index"] for card in selected]
    image = "data:image/jpeg;base64," + base64.b64encode(_BACK.read_bytes()).decode("ascii")
    deck_key = "fan_" + "_".join(str(card["id"]) for card in st.session_state.deck)
    positions = _FAN(image=image, selected=order, key=deck_key, default=order)
    if isinstance(positions, list) and len(positions) <= 3 and len(set(positions)) == len(positions) and all(isinstance(i, int) and not isinstance(i, bool) and 0 <= i < 22 for i in positions):
        selected = [{**st.session_state.deck[index], "index": index} for index in positions]
        st.session_state.selected_cards = selected
    st.markdown(f'**선택한 카드** &nbsp; <span class="gold">{len(selected)} / 3</span>', unsafe_allow_html=True)
    if selected:
        st.caption("선택 순서: " + " → ".join(f"카드 {card['index'] + 1:02d}" for card in selected))
    if st.button("리딩 결과 확인하기  ✦", type="primary", disabled=len(selected) != 3, use_container_width=True):
        navigate("result")
    if st.button("← 질문 수정하기"):
        navigate("question")
