"""타로 해석 결과 화면입니다."""
import json
import re
from pathlib import Path

import streamlit as st
from tarot_ui.deck import card_image, shuffle_deck
from tarot_ui.state import navigate, reset
from tarot_backend.feedback_store import save_feedback
from tarot_backend.tarot_tools import CardSelectionError
from tarot_backend.tarot_ui_bridge import GENERAL_PERSONA, run_ui_consultation


def split_reading(reading: str, future_card: str | None = None) -> dict[str, str] | None:
    """도입 문장과 카드별 해석, 구분 가능한 종합 조언을 나눕니다."""
    pattern = re.compile(
        r"^[ \t]*(?:#{1,6}[ \t]*)?(?:\d+[.)][ \t]*)?"
        r"(?P<bold>\*\*)?(?P<title>과거|현재|미래|종합[ \t]*(?:조언|해석))"
        r"(?:\*\*)?[ \t]*(?:[:：\-–—](?:\*\*)?[ \t]*|(?=$))",
        re.MULTILINE,
    )
    matches = list(pattern.finditer(reading))
    titles = [re.sub(r"\s+", "", match.group("title")) for match in matches]
    expected = (["과거", "현재", "미래"], ["과거", "현재", "미래", "종합조언"], ["과거", "현재", "미래", "종합해석"])
    items: list[tuple[str, int, int, bool]] = []
    if titles in expected:
        items = [
            (title, match.start(), match.end(), bool(match.group("bold") and match.group(0).count("**") == 1))
            for title, match in zip(titles, matches, strict=True)
        ]
    else:
        natural_pattern = re.compile(
            r"^[ \t]*(?:\*\*)?(과거|현재|미래)(?=(?:는|에는|에|에서|로|를|의|부터|가)(?:\s|[가-힣]))",
            re.MULTILINE,
        )
        natural = list(natural_pattern.finditer(reading))
        if [match.group(1) for match in natural] != ["과거", "현재", "미래"]:
            return None
        items = [(match.group(1), match.start(), match.start(), False) for match in natural]
        advice_titles = [
            match for match in matches
            if re.sub(r"\s+", "", match.group("title")) in ("종합조언", "종합해석")
            and match.start() > natural[-1].start()
        ]
        if len(advice_titles) > 1:
            return None
        if advice_titles:
            match = advice_titles[0]
            items.append(("종합조언", match.start(), match.end(), False))
    sections = {"도입": reading[:items[0][1]].strip()}
    for index, (title, start, content_start, open_bold) in enumerate(items):
        name = "종합조언" if index == 3 else title
        end = items[index + 1][1] if index + 1 < len(items) else len(reading)
        content = reading[content_start:end].strip()
        if open_bold:
            content = "**" + content
        sections[name] = content
    if not all(sections[name] for name in ("과거", "현재", "미래")):
        return None
    future = sections["미래"]
    for separator in re.finditer(r"\n[ \t]*\n", future):
        first_part = future[:separator.start()].strip()
        remainder = future[separator.end():].strip()
        if first_part == future_card or re.fullmatch(r"\*\*[^\n*]+\*\*", first_part):
            continue
        if first_part and remainder:
            sections["미래"] = first_part
            sections["종합조언"] = "\n\n".join(
                part for part in (remainder, sections.get("종합조언", "")) if part
            )
            break
    if "종합조언" not in sections:
        advice = re.search(r"(?m)^[ \t]*(?:종합하면|종합적으로|전체적으로|종합해\s*보면)", future)
        if advice and future[:advice.start()].strip():
            sections["종합조언"] = future[advice.start():].strip()
            sections["미래"] = future[:advice.start()].strip()
    return sections


def normalize_reading_format(text: str) -> str:
    """모델이 넣은 제목 크기와 구분선을 공통 화면에 맞춥니다."""
    text = re.sub(r"(?m)^[ \t]*#{1,6}[ \t]+", "", text)
    return re.sub(r"(?m)^[ \t]*(?:-{3,}|\*{3,}|_{3,})[ \t]*$", "", text).strip()


def render_reading(result: dict, selected_cards: list[dict]) -> None:
    """카드별 해석과 종합 조언을 구분해 표시합니다."""
    reading = result.get("reading", "")
    spread = result.get("card_spread", [])
    sections = split_reading(reading, spread[2]["name_ko"] if len(spread) == 3 else None)
    if sections and len(spread) == 3:
        if sections["도입"]:
            st.markdown(normalize_reading_format(sections["도입"]))
        for position, card in zip(("과거", "현재", "미래"), spread, strict=True):
            st.subheader(position)
            st.markdown(f"**{card['name_ko']} (정방향)**")
            content = sections[position]
            without_repeated_title = re.sub(
                rf"^\*\*{re.escape(card['name_ko'])}\*\*[ \t]*", "", content, count=1
            )
            st.markdown(normalize_reading_format(without_repeated_title if without_repeated_title.strip() else content))
        if sections.get("종합조언"):
            st.divider()
            st.subheader("종합 조언")
            st.markdown(normalize_reading_format(sections["종합조언"]))
    else:
        for position, card in zip(("과거", "현재", "미래"), selected_cards, strict=True):
            st.markdown(f"**{position}: {card['name']} ({card['orientation']})**")
        st.markdown(normalize_reading_format(reading))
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
    if result.get("reading"):
        render_reading(result, selected_cards)
    else:
        st.markdown(result["answer"])
    with st.expander("처리 정보"):
        if result.get("reading"):
            st.markdown("**[도구] 카드 배치**  \n" + "  \n".join(
                f"{card['position']}: {card['name_ko']} (정방향)"
                for card in result.get("card_spread", [])
            ))
            st.markdown("**근거**  \n" + "  \n".join(
                f"{doc['name_ko']}: "
                + ", ".join(f"[문단 {paragraph['number']}]" for paragraph in doc["paragraphs"])
                + f" · {doc['source_url']}"
                for doc in result.get("documents", [])
            ))
        st.write("지난 노드: " + (" → ".join(result["visited"]) or "없음"))
        st.write("호출한 도구: " + (", ".join(result["used_tools"]) or "없음"))
    left, middle, right = st.columns(3)
    with left:
        if st.button("다시 뽑기", type="primary", use_container_width=True):
            clear_consultation()
            st.session_state.selected_cards = []
            st.session_state.deck = shuffle_deck()
            navigate("cards")
    with middle:
        if st.button("처음으로", use_container_width=True):
            clear_consultation()
            reset()
            navigate("home")
    with right:
        if st.button("피드백 남기기", use_container_width=True):
            show_feedback()
