"""현재 앱이 사용하는 정방향 카드 자료를 로컬에서 검증합니다."""

import json

from tarot_backend import search_tarot


def validate_local_documents() -> int:
    """카드 22장과 근거 문단이 현재 조회 기준과 일치하는지 확인합니다."""
    data = json.loads(search_tarot.CARD_DATA_PATH.read_text(encoding="utf-8"))
    cards = data["cards"]
    if not isinstance(cards, list) or len(cards) != 22:
        raise ValueError("카드 자료가 22장이 아닙니다.")
    card_ids = [card["card_id"] for card in cards]
    numbers = [card["number"] for card in cards]
    if len(set(card_ids)) != 22 or set(numbers) != set(range(22)):
        raise ValueError("카드 ID가 중복되었거나 카드 번호가 올바르지 않습니다.")
    if any(card.get("orientation") != "upright" for card in cards):
        raise ValueError("모든 카드 자료는 정방향이어야 합니다.")
    for card in cards:
        if not search_tarot.get_paragraphs(card):
            raise ValueError(f"카드의 근거 문단을 확인하지 못했습니다: {card['card_id']}")
    return len(cards)


def main() -> None:
    """로컬 카드 자료와 근거 문단의 일치 여부를 출력합니다."""
    count = validate_local_documents()
    print(f"정방향 카드 {count}장의 로컬 근거를 확인했습니다.")


if __name__ == "__main__":
    main()
