"""서비스 시작 화면입니다."""
import streamlit as st
from tarot_ui.state import navigate


def render() -> None:
    """메인 화면과 시작 버튼을 표시합니다."""
    st.markdown('<div class="hero"><p class="eyebrow">✦ &nbsp; MOONLIGHT TAROT &nbsp; ✦</p><div class="moon">☾</div><h1>달빛 아래, 당신의 이야기</h1><p>마음속 질문을 꺼내보세요.<br>세 장의 카드가 당신을 위한 이야기를 들려드릴게요.</p></div>', unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1, 1])
    with center:
        if st.button("타로 리딩 시작하기  ✦", type="primary", use_container_width=True):
            navigate("question")
    st.markdown('<p class="footnote">✧ &nbsp; 당신의 순간을 위한 작은 안내 &nbsp; ✧</p>', unsafe_allow_html=True)
