"""선택한 타로 카드를 로컬 자료에서 조회합니다."""

import json
import re
from pathlib import Path
from typing import TypedDict

ROOT = Path(__file__).resolve().parent
CARD_DATA_PATH = ROOT / "data" / "major_arcana_ko.json"
DOCUMENTS_PATH = ROOT / "data" / "docs" / "major_arcana"
ORIENTATIONS = {"upright": "upright", "reversed": "reversed", "정방향": "upright", "역방향": "reversed"}


class Paragraph(TypedDict):
    """문서에서 확인한 문단 번호와 내용을 담습니다."""

    number: int
    text: str


class CardContext(TypedDict):
    """카드 한 장의 조회 상태와 근거를 담습니다."""

    card_id: str
    status: str
    name_ko: str
    orientation: str
    image_url: str | None
    source_url: str | None
    document_path: str | None
    paragraphs: list[Paragraph]


def validate_inputs(question: str, card_ids: list[str]) -> dict[str, dict]:
    """질문과 서로 다른 카드 세 장을 검증하고 카드 정보를 반환합니다."""
    if not isinstance(question, str) or not question.strip():
        raise ValueError("사용자 질문을 입력해 주세요.")
    if not isinstance(card_ids, list) or len(card_ids) != 3:
        raise ValueError("카드 ID를 세 개 입력해 주세요.")
    if any(not isinstance(card_id, str) or not card_id for card_id in card_ids):
        raise ValueError("카드 ID는 비어 있지 않은 문자열이어야 합니다.")
    if len(set(card_ids)) != 3:
        raise ValueError("서로 다른 카드 세 장을 선택해 주세요.")
    data = json.loads(CARD_DATA_PATH.read_text(encoding="utf-8"))
    cards = data["cards"]
    card_lookup = {card["card_id"]: card for card in cards}
    if len(cards) != 22 or len(card_lookup) != 22 or any(
        card_id not in card_lookup for card_id in card_ids
    ):
        raise ValueError("메이저 아르카나의 유효한 카드 ID를 입력해 주세요.")
    return card_lookup


def normalize_orientations(orientations: list[str] | None) -> list[str]:
    """카드 방향을 검증하고 조회에 사용할 이름으로 통일합니다."""
    if orientations is None:
        return ["upright"] * 3
    if not isinstance(orientations, list) or len(orientations) != 3:
        raise ValueError("카드 방향을 세 개 입력해 주세요.")
    if any(not isinstance(direction, str) or direction not in ORIENTATIONS for direction in orientations):
        raise ValueError("카드 방향은 정방향 또는 역방향이어야 합니다.")
    return [ORIENTATIONS[direction] for direction in orientations]


def get_paragraphs(card: dict) -> list[Paragraph]:
    """카드 JSON과 근거 문서가 일치할 때 문단을 반환합니다."""
    card_id = card["card_id"]
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", card_id):
        return []
    meaning = card.get("meaning_ko")
    keywords = card.get("keywords_ko")
    if (
        card.get("orientation") != "upright"
        or not isinstance(meaning, str)
        or not meaning.strip()
        or not isinstance(keywords, list)
        or not keywords
        or any(not isinstance(keyword, str) or not keyword.strip() for keyword in keywords)
        or not isinstance(card.get("source_url"), str)
        or not card["source_url"].strip()
    ):
        return []
    path = DOCUMENTS_PATH / f"{card_id.replace('-', '_')}.md"
    try:
        text = path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return []
    if not text.startswith("---\n") or "\n---\n" not in text[4:]:
        return []
    header, body = text[4:].split("\n---\n", 1)
    try:
        metadata = {}
        for line in header.splitlines():
            key, value = line.split(":", 1)
            if key in metadata:
                return []
            metadata[key] = json.loads(value.strip())
    except (ValueError, json.JSONDecodeError):
        return []
    expected = [("1", meaning), ("2", ", ".join(keywords))]
    paragraphs = re.findall(r"## \[문단 (\d+)\][^\n]*\n\n([^\n]+)", body)
    if (
        metadata.get("card_id") != card_id
        or metadata.get("orientation") != "upright"
        or metadata.get("source_url") != card["source_url"]
        or paragraphs != expected
    ):
        return []
    return [{"number": int(number), "text": text} for number, text in paragraphs]


def get_card_context(
    question: str, card_ids: list[str], orientations: list[str] | None = None
) -> list[CardContext]:
    """선택한 카드의 로컬 해설과 확인된 근거를 입력 순서대로 반환합니다."""
    cards = validate_inputs(question, card_ids)
    directions = normalize_orientations(orientations)
    results = []
    for card_id, direction in zip(card_ids, directions, strict=True):
        card = cards[card_id]
        paragraphs = get_paragraphs(card) if direction == "upright" else []
        found = bool(paragraphs)
        results.append(
            {
                "card_id": card_id,
                "status": "found" if found else "not_found",
                "name_ko": card["name_ko"],
                "orientation": direction,
                "image_url": card.get("image_url"),
                "source_url": card["source_url"] if found else None,
                "document_path": (
                    f"data/docs/major_arcana/{card_id.replace('-', '_')}.md" if found else None
                ),
                "paragraphs": paragraphs,
            }
        )
    return results
