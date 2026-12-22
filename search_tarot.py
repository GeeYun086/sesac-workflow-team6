"""선택된 타로 카드에서 질문에 대응할 근거를 검색합니다."""

import asyncio
import json
import os
import re
from typing import TypedDict

from dotenv import load_dotenv
from langchain_postgres import PGEngine, PGVectorStore
from langchain_upstage import UpstageEmbeddings

from ingest_tarot import CARD_DATA_PATH, EMBEDDING_MODEL, ROOT, TABLE_NAME, connection_url


class Paragraph(TypedDict):
    """문서에서 확인한 문단 번호와 내용을 담습니다."""

    number: int
    text: str


class CardContext(TypedDict):
    """카드 한 장의 검색 상태와 근거를 담습니다."""

    card_id: str
    status: str
    name_ko: str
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
    cards = {card["card_id"]: card for card in data["cards"]}
    if len(cards) != 22 or any(card_id not in cards for card_id in card_ids):
        raise ValueError("메이저 아르카나의 유효한 카드 ID를 입력해 주세요.")
    return cards


def search_cards(
    store: PGVectorStore, question: str, card_ids: list[str]
) -> list[CardContext]:
    """카드 ID별로 정방향 문서를 검색해 확인된 근거만 반환합니다."""
    cards = validate_inputs(question, card_ids)
    results = []
    for card_id in card_ids:
        card = cards[card_id]
        result: CardContext = {
            "card_id": card_id,
            "status": "not_found",
            "name_ko": card["name_ko"],
            "source_url": None,
            "document_path": None,
            "paragraphs": [],
        }
        matches = store.similarity_search(
            question.strip(), k=1, filter={"card_id": card_id, "orientation": "upright"}
        )
        if matches:
            document = matches[0]
            metadata = document.metadata
            path = f"data/docs/major_arcana/{card_id.replace('-', '_')}.md"
            paragraphs = re.findall(r"^\[문단 (\d+)\] (.+)$", document.page_content, re.MULTILINE)
            expected = [("1", card["meaning_ko"]), ("2", ", ".join(card["keywords_ko"]))]
            if (
                metadata.get("card_id") == card_id
                and metadata.get("orientation") == "upright"
                and metadata.get("source_url") == card["source_url"]
                and metadata.get("document_path") == path
                and paragraphs == expected
            ):
                result.update(
                    status="found",
                    source_url=card["source_url"],
                    document_path=path,
                    paragraphs=[
                        {"number": int(number), "text": text} for number, text in paragraphs
                    ],
                )
        results.append(result)
    return results


def get_card_context(question: str, card_ids: list[str]) -> list[CardContext]:
    """환경 변수로 저장소에 연결해 카드 세 장의 검색 결과를 반환합니다."""
    validate_inputs(question, card_ids)
    env_path = ROOT / ".env"
    if env_path.is_file():
        load_dotenv(env_path)
    database_url = os.environ.get("DATABASE_URL")
    if not database_url or not os.environ.get("UPSTAGE_API_KEY"):
        raise ValueError("DATABASE_URL과 UPSTAGE_API_KEY 환경 변수가 필요합니다.")
    embeddings = UpstageEmbeddings(model=EMBEDDING_MODEL)
    engine = PGEngine.from_connection_string(url=connection_url(database_url))
    try:
        store = PGVectorStore.create_sync(
            engine=engine, table_name=TABLE_NAME, embedding_service=embeddings
        )
        return search_cards(store, question, card_ids)
    finally:
        asyncio.run(engine.close())
