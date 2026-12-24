"""정방향 타로 상담 그래프의 상태와 초기 입력을 정의합니다."""

from typing import Literal, TypedDict

from tarot_backend.search_tarot import CardContext


class SelectedCard(TypedDict):
    """선택 순서대로 보관할 카드 ID와 정방향을 나타냅니다."""

    card_id: str
    orientation: Literal["upright"]


class ReadingSections(TypedDict):
    """고정된 결과 화면에 표시할 네 가지 해석을 담습니다."""

    past: str
    present: str
    future: str
    advice: str


class TarotState(TypedDict):
    """그래프가 읽고 갱신할 상담 입력과 처리 결과를 담습니다."""

    persona: str
    category: str
    question: str
    question_type: str
    selected_cards: list[SelectedCard]
    card_spread: list[dict[str, str]]
    documents: list[CardContext]
    tool_results: list[dict[str, object]]
    reading: ReadingSections | None
    answer: str
    visited: list[str]
    used_tools: list[str]


def create_initial_state(
    persona: str, category: str, question: str, card_ids: list[str]
) -> TarotState:
    """화면 입력을 검증하고 정방향 카드로 그래프 초기 상태를 만듭니다."""
    for name, value in (("페르소나", persona), ("고민 주제", category), ("질문", question)):
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{name}을 입력해 주세요.")
    if not isinstance(card_ids, list) or any(
        not isinstance(card_id, str) or not card_id.strip() for card_id in card_ids
    ):
        raise ValueError("카드 ID 목록에는 비어 있지 않은 문자열만 입력해 주세요.")

    # 카드의 개수와 중복은 배치 노드가 검사해 재선택 경로로 보냅니다.
    selected_cards: list[SelectedCard] = [
        {"card_id": card_id, "orientation": "upright"} for card_id in card_ids
    ]
    return {
        "persona": persona,
        "category": category,
        "question": question,
        "question_type": "",
        "selected_cards": selected_cards,
        "card_spread": [],
        "documents": [],
        "tool_results": [],
        "reading": None,
        "answer": "",
        "visited": [],
        "used_tools": [],
    }
