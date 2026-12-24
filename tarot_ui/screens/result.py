"""타로 해석 결과 화면입니다."""
import json
from pathlib import Path

import streamlit as st
from openai import APIConnectionError, APITimeoutError, AuthenticationError
from tarot_ui.deck import card_image, shuffle_deck
from tarot_ui.state import navigate, reset
from tarot_backend.feedback_store import save_feedback
from tarot_backend.tarot_tools import CardSelectionError
from tarot_backend.tarot_ui_bridge import GENERAL_PERSONA, run_ui_consultation


def render_reading(result: dict) -> None:
    """구조화된 해석을 고정된 네 구역에 표시합니다."""
    st.markdown(
        '<style>[data-testid="stMain"] [data-testid="stText"] span '
        '{ color: #f5f0e8; line-height: 1.7; }</style>',
        unsafe_allow_html=True,
    )
    reading = result["reading"]
    for position, key, card, doc in zip(
        ("과거", "현재", "미래"), ("past", "present", "future"),
        result["card_spread"], result["documents"], strict=True,
    ):
        st.subheader(position)
        st.markdown(f"**{card['name_ko']} (정방향)**")
        st.text(reading[key])
        with st.expander("해설 근거 보기"):
            for paragraph in doc["paragraphs"]:
                st.markdown(f"**한국어 요약 · [문단 {paragraph['number']}]**")
                st.markdown(paragraph["text"])
            st.markdown(f"**원문** · [The Pictorial Key to the Tarot]({doc['source_url']})")
    st.divider()
    st.subheader("종합 조언")
    st.text(reading["advice"])
    st.caption(result["answer"].rsplit("\n\n", 1)[-1])


@st.dialog("타로 경험은 어떠셨나요? ✦")
def show_feedback() -> None:
    """피드백을 입력받아 저장하고 결과를 안내합니다."""
    image_path = Path(__file__).resolve().parents[1] / "assets" / "feedback_cat.png"
    st.markdown(
        """<style>
        [data-testid="stDialog"] [role="dialog"] {
            background: #1c1535;
            color: #f5f0e8;
            border: 1px solid #8055d9;
        }
        [data-testid="stDialog"] h2,
        [data-testid="stDialog"] p,
        [data-testid="stDialog"] label,
        [data-testid="stDialog"] button { color: #f5f0e8; }
        [data-testid="stDialog"] [data-testid="stForm"] {
            background: #17112d;
            border: 1px solid #8055d980;
        }
        [data-testid="stDialog"] [data-testid="stAlertContainer"] {
            background: #302354;
            border: 1px solid #8055d980;
        }
        [data-testid="stDialog"] [data-testid="stMultiSelect"] [role="group"],
        [data-testid="stDialog"] textarea {
            background: #0d0b1a;
            color: #f5f0e8;
            border-color: #8055d9;
        }
        [data-testid="stDialog"] [data-testid="stMultiSelect"] input {
            color: #f5f0e8;
        }
        [data-testid="stDialog"] [data-testid="stMultiSelect"] input::placeholder {
            color: #b8aecf;
            opacity: 1;
        }
        [data-testid="stDialog"] [data-testid="stFormSubmitButton"] button {
            background: #8055d9;
            border-color: #8055d9;
            color: #f5f0e8;
        }
        [data-testid="stDialog"] .feedback_bubble {
            position: relative;
            padding: 0.9rem 0.65rem;
            background: #4b3479;
            border: 1px solid #a985ec;
            border-radius: 16px;
            color: #f5f0e8;
            line-height: 1.6;
            font-size: clamp(0.62rem, 1.7vw, 0.85rem);
            white-space: nowrap;
        }
        [data-testid="stDialog"] .feedback_bubble::after {
            content: "";
            position: absolute;
            right: -9px;
            top: 50%;
            width: 16px;
            height: 16px;
            background: #4b3479;
            border-top: 1px solid #a985ec;
            border-right: 1px solid #a985ec;
            transform: translateY(-50%) rotate(45deg);
        }
        </style>""",
        unsafe_allow_html=True,
    )
    message, cat = st.columns([3, 1], vertical_alignment="center")
    with message:
        st.markdown(
            '<div class="feedback_bubble">더 나은 서비스를 위해 피드백을 남겨주세요!</div>',
            unsafe_allow_html=True,
        )
    with cat:
        st.image(str(image_path), width="stretch")
    if st.session_state.get("feedback_submitted"):
        st.success("소중한 피드백을 남겨주셔서 감사합니다!")
        return
    st.caption("만족도와 의견, 선택한 상담가와 주제가 저장됩니다. 개인정보나 고민 내용은 적지 말아 주세요.")
    with st.form("feedback_form"):
        rating = st.radio("전체 만족도", [1, 2, 3, 4, 5], index=None, horizontal=True, format_func=lambda score: f"{score}점")
        improvements = st.multiselect(
            "개선이 필요한 부분 (선택, 복수 선택 가능)",
            ["카드 해석", "고민과의 관련성", "조언의 실용성", "말투", "답변 길이", "기타"],
            placeholder="항목을 선택해 주세요",
        )
        comment = st.text_area(
            "추가 의견 (선택)",
            max_chars=300,
            placeholder="개인정보나 고민 내용은 적지 말아 주세요.",
        )
        submitted = st.form_submit_button("제출", use_container_width=True)
    if submitted:
        if rating is None:
            st.warning("만족도 점수를 선택해 주세요.")
        else:
            try:
                save_feedback(
                    rating, improvements, comment,
                    st.session_state.get("persona", GENERAL_PERSONA),
                    st.session_state.category,
                )
            except Exception:
                st.error("피드백을 저장하지 못했어요. 잠시 후 다시 시도해 주세요.")
            else:
                st.session_state.feedback_submitted = True
                st.success("소중한 피드백을 남겨주셔서 감사합니다!")


def clear_consultation() -> None:
    """현재 상담 결과와 오류를 지워 다음 실행을 준비합니다."""
    st.session_state.pop("consultation_key", None)
    st.session_state.pop("consultation_result", None)
    st.session_state.pop("consultation_error", None)
    st.session_state.pop("feedback_submitted", None)


def run_consultation() -> None:
    """입력이 달라진 경우에만 상담을 실행하고 결과나 오류를 세션에 보관합니다."""
    persona = st.session_state.get("persona", GENERAL_PERSONA)
    category = st.session_state.category
    question = st.session_state.question
    selected_cards = st.session_state.selected_cards
    key = json.dumps(
        [persona, category, question, selected_cards], ensure_ascii=False, sort_keys=True
    )
    cached_result = st.session_state.get("consultation_result")
    if isinstance(cached_result, dict) and isinstance(cached_result.get("reading"), str) and cached_result["reading"]:
        clear_consultation()
    if st.session_state.get("consultation_key") != key:
        st.session_state.pop("feedback_submitted", None)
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
        except (APITimeoutError, TimeoutError):
            st.session_state.consultation_error = "상담 응답 시간이 길어지고 있어요. 잠시 후 다시 시도해 주세요."
        except AuthenticationError:
            st.session_state.consultation_error = "상담 서비스 인증에 문제가 발생했어요. 관리자에게 문의해 주세요."
        except (APIConnectionError, ConnectionError):
            st.session_state.consultation_error = "상담 서버에 연결할 수 없어요. 잠시 후 다시 시도해 주세요."
        except Exception:
            st.session_state.consultation_error = "상담 결과를 불러오지 못했어요. 잠시 후 다시 시도해 주세요."


def redraw_cards() -> None:
    """질문을 유지하고 카드를 다시 섞어 선택 화면으로 이동합니다."""
    clear_consultation()
    st.session_state.selected_cards = []
    st.session_state.deck = shuffle_deck()
    navigate("cards")


def render_error(message: str) -> None:
    """상담 오류와 재시도 및 카드 재선택 버튼을 표시합니다."""
    st.error(message)
    if st.button("다시 시도하기"):
        clear_consultation()
        st.rerun()
    if st.button("카드 다시 선택하기"):
        redraw_cards()


def render_result(result: dict) -> None:
    """선택한 카드와 상담 해석 또는 안내문을 표시합니다."""
    selected_cards = st.session_state.selected_cards
    with st.container(key="result_cards"):
        columns = st.columns(3, gap="small")
        for column, card in zip(columns, selected_cards, strict=True):
            with column:
                st.image(card_image(card), width="stretch")
    st.subheader("✦ 카드가 전하는 이야기")
    if result.get("reading"):
        render_reading(result)
    else:
        st.markdown(result["answer"])


def render_process_info(result: dict) -> None:
    """카드 배치와 실행 경로를 접어서 표시합니다."""
    with st.expander("처리 정보"):
        if result.get("reading"):
            st.markdown("**[도구] 카드 배치**  \n" + "  \n".join(
                f"{card['position']}: {card['name_ko']} (정방향)"
                for card in result.get("card_spread", [])
            ))
        st.write("지난 노드: " + (" → ".join(result["visited"]) or "없음"))
        st.write("호출한 도구: " + (", ".join(result["used_tools"]) or "없음"))


def render_actions() -> None:
    """상담 후 카드 재선택, 처음으로 이동, 피드백 제출 버튼을 표시합니다."""
    left, middle, right = st.columns(3)
    with left:
        if st.button("다시 뽑기", type="primary", use_container_width=True):
            redraw_cards()
    with middle:
        if st.button("처음으로", use_container_width=True):
            clear_consultation()
            reset()
            navigate("home")
    with right:
        if st.button("피드백 남기기", use_container_width=True):
            show_feedback()


def render() -> None:
    """선택한 카드에 대한 상담 결과와 실행 경로를 표시합니다."""
    if len(st.session_state.selected_cards) != 3:
        navigate("cards")
    st.markdown('<p class="eyebrow">✦ STEP 03 / 03</p>', unsafe_allow_html=True)
    st.title("당신을 위한 달빛의 메시지")
    st.caption("선택한 순서대로 펼쳐진 세 장의 카드입니다.")
    run_consultation()
    if st.session_state.consultation_error:
        render_error(st.session_state.consultation_error)
        return

    result = st.session_state.consultation_result
    render_result(result)
    render_process_info(result)
    render_actions()
