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
        .st-key-persona_menu [data-testid="stCaptionContainer"] {
            opacity: 1 !important;
        }
        .st-key-persona_menu [data-testid="stCaptionContainer"] p {
            color: #ffe3a1 !important;
            font-size: 0.95rem !important;
            font-weight: 700;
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
        [data-testid="stPopoverBody"]:has(.persona-options) .stButton button[kind="primary"] {
            background: #e7d483;
            border-color: #756125;
            color: #3d351d;
        }
        [data-testid="stPopoverBody"]:has(.persona-options) [data-testid="stColumn"] {
            overflow: visible;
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
            selected_name = "일반 모드" if st.session_state.persona == "일반 모드" else None
            with st.popover("페르소나 선택하기", use_container_width=True):
                st.markdown('<span class="persona-options"></span>', unsafe_allow_html=True)
                left, right = st.columns(2, gap="small", wrap=False)
                for column, name, persona, key, image_name in (
                    (left, "노홍철", "유재석", "yoo", "noh_hong_chul.png"),
                    (right, "박명수", "박명수", "park", "park_myung_soo.png"),
                ):
                    selected = st.session_state.persona == persona
                    if selected:
                        selected_name = name
                    with column:
                        image_data = base64.b64encode((ASSETS / image_name).read_bytes()).decode("ascii")
                        st.markdown(
                            f'<div class="persona-photo"><img src="data:image/png;base64,{image_data}" '
                            f'alt="{name}"></div>',
                            unsafe_allow_html=True,
                        )
                        label = f"✓ {name}" if selected else name
                        if st.button(label, key=f"persona_{key}", type="primary" if selected else "secondary", use_container_width=True):
                            st.session_state.persona = persona
                            st.rerun()
                normal_selected = st.session_state.persona == "일반 모드"
                normal_label = "✓ 일반 모드" if normal_selected else "일반 모드"
                if st.button(normal_label, key="persona_normal", type="primary" if normal_selected else "secondary", use_container_width=True):
                    st.session_state.persona = "일반 모드"
                    st.rerun()
            st.caption(f"현재 선택: {selected_name or '선택 정보 확인 필요'}")
    st.markdown('<div class="hero"><div class="moon">☾</div><h1>점(占)심(心)시간</h1><p>내 마음을 점쳐 보는 시간</p></div>', unsafe_allow_html=True)
    _, center, _ = st.columns([1, 1, 1])
    with center:
        if st.button("타로 리딩 시작하기  ✦", type="primary", use_container_width=True):
            navigate("question")
    st.markdown('<p class="footnote">✧ &nbsp; 당신의 순간을 위한 작은 안내 &nbsp; ✧</p>', unsafe_allow_html=True)
