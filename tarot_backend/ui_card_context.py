"""화면에서 선택한 카드를 로컬 배치와 해설 조회에 연결합니다."""

import json
from typing import TypedDict

from tarot_backend.search_tarot import CARD_DATA_PATH, CardContext, get_card_context
from tarot_backend.tarot_guidance import guide_missing_card
from tarot_backend.tarot_state import SelectedCard
from tarot_backend.tarot_tools import CardSelectionError, build_spread


class UiCardContext(TypedDict):
    """화면에 표시할 카드 배치와 해설, 안내를 담습니다."""

    card_spread: list[dict[str, str]]
    documents: list[CardContext]
    notice: str | None
    used_tools: list[str]


def get_ui_card_ids(selected_cards: list[dict[str, object]]) -> list[str]:
    """화면의 카드 번호를 선택 순서대로 로컬 카드 ID로 변환합니다."""
    if not isinstance(selected_cards, list) or len(selected_cards) != 3:
        raise CardSelectionError("서로 다른 카드 세 장을 선택해 주세요.")

    data = json.loads(CARD_DATA_PATH.read_text(encoding="utf-8"))
    cards = data["cards"]
    cards_by_number = {card["number"]: card for card in cards}
    if len(cards) != 22 or set(cards_by_number) != set(range(22)):
        raise RuntimeError("카드 데이터의 수량이나 번호가 올바르지 않습니다.")

    card_ids = []
    for card in selected_cards:
        if not isinstance(card, dict):
            raise CardSelectionError("선택한 카드의 형식이 올바르지 않습니다.")
        number = card.get("id")
        if type(number) is not int or number not in cards_by_number:
            raise CardSelectionError("선택한 카드 번호가 올바르지 않습니다.")
        source_card = cards_by_number[number]
        if card.get("name") != source_card["name_ko"] or card.get("orientation") != "정방향":
            raise CardSelectionError("선택한 카드의 이름 또는 방향이 일치하지 않습니다.")
        card_ids.append(source_card["card_id"])
    return card_ids


def get_ui_card_context(question: str, selected_cards: list[dict[str, object]]) -> UiCardContext:
    """화면에서 선택한 카드의 정방향 배치와 근거를 조회합니다."""
    if not isinstance(question, str) or not question.strip():
        raise CardSelectionError("질문을 입력해 주세요.")
    card_ids = get_ui_card_ids(selected_cards)
    selected: list[SelectedCard] = [
        {"card_id": card_id, "orientation": "upright"} for card_id in card_ids
    ]

    spread = build_spread(selected)
    documents = get_card_context(question, [card["card_id"] for card in spread])
    notice = guide_missing_card() if any(doc["status"] != "found" for doc in documents) else None
    return {
        "card_spread": spread,
        "documents": documents,
        "notice": notice,
        "used_tools": ["build_spread", "get_card_context"],
    }
