"""서비스 시작 화면입니다."""
import base64
from pathlib import Path

import streamlit as st
from tarot_ui.state import navigate

ASSETS = Path(__file__).resolve().parents[1] / "assets"


def render() -> None:
    """메인 화면과 시작 버튼을 표시합니다."""
    st.session_state.setdefault("persona", "일반 모드")
    st.markdown(
        '''<style>
        .st-key-persona_menu [data-testid="stPopover"] button,
        [data-testid="stPopoverBody"]:has(.persona-options) {
            background-color: #fff5c9;
            color: #666666;
        }
        .st-key-persona_menu [data-testid="stPopover"] button p,
        [data-testid="stPopoverBody"]:has(.persona-options) p {
            color: #666666 !important;
        }
        [data-testid="stPopoverBody"]:has(.persona-options) .stButton button {
            background: #fff9df;
            border-color: #e4d9a8;
            color: #666666;
            justify-content: center;
            min-height: 2.1rem;
            height: 2.1rem;
            padding: 0.2rem 0.5rem;
        }
        [data-testid="stPopoverBody"]:has(.persona-options) .stButton button:hover {
            border-color: #b5a56c;
            color: #555555;
        }
        [data-testid="stPopoverBody"]:has(.persona-options) [data-testid="stColumn"] {
            overflow: visible;
        }
        [data-testid="stPopoverBody"]:has(.persona-options) :is(.st-key-persona_yoo, .st-key-persona_park) button:hover {
            box-shadow: 0 4px 12px -4px #8055D955;
        }
        .persona-photo {
            position: relative;
            width: 100%;
            aspect-ratio: 1 / 1;
            margin-bottom: 0.5rem;
            overflow: hidden;
        }
        .persona-photo img {
            position: absolute;
            inset: 0;
            width: 100%;
            height: 100%;
            object-fit: cover;
            object-position: center bottom;
        }
        </style>''',
        unsafe_allow_html=True,
    )
    with st.container(key="persona_menu"):
        _, mode_column = st.columns([3, 2])
        with mode_column:
            with st.popover("페르소나 선택하기", use_container_width=True):
                st.markdown('<span class="persona-options"></span>', unsafe_allow_html=True)
                left, right = st.columns(2, gap="small", wrap=False)
                for column, name, key, image_name in (
                    (left, "유재석", "yoo", "yoo_jae_suk.png"),
                    (right, "박명수", "park", "park_myung_soo.png"),
                ):
                    with column:
                        image_data = base64.b64encode((ASSETS / image_name).read_bytes()).decode("ascii")
                        st.markdown(
                            f'<div class="persona-photo"><img src="data:image/png;base64,{image_data}" '
                            f'alt="{name}"></div>',
                            unsafe_allow_html=True,
                        )
                        if st.button(name, key=f"persona_{key}", use_container_width=True):
                            st.session_state.persona = name
                            st.rerun()
                if st.button("일반 모드", key="persona_normal", use_container_width=True):
                    st.session_state.persona = "일반 모드"
                    st.rerun()
    st.markdown('<div class="hero"><div class="moon">☾</div><h1>점(占)심(心)시간</h1><p>내 마음을 점쳐 보는 시간</p></div>', unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1, 1])
    with center:
        if st.button("타로 리딩 시작하기  ✦", type="primary", use_container_width=True):
            navigate("question")
    st.markdown('<p class="footnote">✧ &nbsp; 당신의 순간을 위한 작은 안내 &nbsp; ✧</p>', unsafe_allow_html=True)
