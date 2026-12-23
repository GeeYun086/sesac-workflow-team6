"""선택한 타로 카드의 유효성을 확인하고 배열하는 팀 도구입니다."""

import json

from tarot_backend.search_tarot import CARD_DATA_PATH
from tarot_backend.tarot_state import SelectedCard

POSITIONS = ("과거", "현재", "미래")


class CardSelectionError(ValueError):
    """사용자가 선택한 카드의 수량이나 내용이 올바르지 않음을 나타냅니다."""


def build_spread(selected_cards: list[SelectedCard]) -> list[dict[str, str]]:
    """정방향 카드 세 장을 선택 순서대로 과거·현재·미래에 배치합니다."""
    if not isinstance(selected_cards, list) or len(selected_cards) != 3:
        raise CardSelectionError("서로 다른 카드 세 장을 선택해 주세요.")
    card_ids = []
    for card in selected_cards:
        if not isinstance(card, dict):
            raise CardSelectionError("선택한 카드의 형식이 올바르지 않습니다.")
        card_id = card.get("card_id")
        if not isinstance(card_id, str) or not card_id.strip():
            raise CardSelectionError("카드 ID를 확인해 주세요.")
        if card.get("orientation") != "upright":
            raise CardSelectionError("정방향 카드만 선택할 수 있습니다.")
        card_ids.append(card_id)
    if len(set(card_ids)) != 3:
        raise CardSelectionError("중복되지 않은 카드 세 장을 선택해 주세요.")

    data = json.loads(CARD_DATA_PATH.read_text(encoding="utf-8"))
    cards = data["cards"]
    card_lookup = {card["card_id"]: card for card in cards}
    if len(cards) != 22 or len(card_lookup) != 22:
        raise RuntimeError("카드 데이터가 22장이 아니거나 ID가 중복되었습니다.")
    if any(card_id not in card_lookup for card_id in card_ids):
        raise CardSelectionError("메이저 아르카나의 유효한 카드 ID를 선택해 주세요.")

    return [
        {
            "position": position,
            "card_id": card_id,
            "name_ko": card_lookup[card_id]["name_ko"],
            "orientation": "upright",
        }
        for position, card_id in zip(POSITIONS, card_ids, strict=True)
    ]
