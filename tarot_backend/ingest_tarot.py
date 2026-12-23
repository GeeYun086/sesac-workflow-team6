"""정방향 타로 문서를 검증하고 벡터 저장소에 적재합니다."""

import asyncio
import json
import os
import re
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.documents import Document
from langchain_postgres import PGEngine, PGVectorStore
from langchain_upstage import UpstageEmbeddings
from sqlalchemy.exc import ProgrammingError

ROOT = Path(__file__).resolve().parents[1]
CARD_DATA_PATH = ROOT / "data" / "major_arcana_ko.json"
DOCUMENTS_PATH = ROOT / "data" / "docs" / "major_arcana"
TABLE_NAME = "tarot_major_arcana_upright"
EMBEDDING_MODEL = "solar-embedding-1-large"
DOCUMENT_NAMESPACE = uuid.UUID("e57c02a1-3530-4f56-b757-6a04a53ea01a")


def load_documents(data_path: Path, documents_path: Path) -> list[Document]:
    """카드 원본과 검색 문서를 대조하여 적재할 문서를 만듭니다."""
    data = json.loads(data_path.read_text(encoding="utf-8"))
    cards = data["cards"]
    card_ids = [card["card_id"] for card in cards]
    if len(cards) != 22 or len(set(card_ids)) != 22:
        raise ValueError("카드가 22장이 아니거나 카드 ID가 중복되었습니다.")
    expected_paths = {
        documents_path / f"{card_id.replace('-', '_')}.md" for card_id in card_ids
    }
    if set(documents_path.glob("*.md")) != expected_paths:
        raise ValueError("카드와 검색 문서의 개수 또는 파일명이 일치하지 않습니다.")

    documents = []
    for card in cards:
        path = documents_path / f"{card['card_id'].replace('-', '_')}.md"
        text = path.read_text(encoding="utf-8")
        if not text.startswith("---\n") or "\n---\n" not in text[4:]:
            raise ValueError(f"문서 메타데이터 형식이 올바르지 않습니다: {path.name}")
        header, body = text[4:].split("\n---\n", 1)
        metadata = {}
        for line in header.splitlines():
            key, value = line.split(":", 1)
            if key in metadata:
                raise ValueError(f"메타데이터가 중복되었습니다: {path.name}")
            metadata[key] = json.loads(value.strip())
        expected = {
            "card_id": card["card_id"],
            "card_number": card["number"],
            "name_ko": card["name_ko"],
            "name_en": card["name_en"],
            "orientation": "upright",
            "source_url": card["source_url"],
            "data_source_url": data["source"]["url"],
            "license": data["source"]["license"],
            "license_url": data["source"]["license_url"],
            "source_version": data["source"]["version"],
        }
        if card["orientation"] != "upright" or any(
            metadata.get(key) != value or value in (None, "")
            for key, value in expected.items()
        ):
            raise ValueError(f"카드와 문서 메타데이터가 일치하지 않습니다: {path.name}")
        paragraphs = re.findall(r"## \[문단 (\d+)\][^\n]*\n\n([^\n]+)", body)
        if paragraphs != [
            ("1", card["meaning_ko"]),
            ("2", ", ".join(card["keywords_ko"])),
        ] or not card["meaning_ko"].strip() or not card["keywords_ko"]:
            raise ValueError(f"문서의 의미 또는 문단 번호가 올바르지 않습니다: {path.name}")
        metadata["document_path"] = f"data/docs/major_arcana/{path.name}"
        metadata["paragraph_numbers"] = [1, 2]
        content = "\n\n".join(f"[문단 {number}] {text}" for number, text in paragraphs)
        documents.append(
            Document(
                id=str(uuid.uuid5(DOCUMENT_NAMESPACE, card["card_id"])),
                page_content=content,
                metadata=metadata,
            )
        )
    return documents


def connection_url(value: str) -> str:
    """PostgreSQL 주소를 비동기 연결에 사용할 드라이버 형식으로 바꿉니다."""
    if value.startswith("postgres://"):
        return "postgresql+psycopg://" + value[len("postgres://") :]
    if value.startswith("postgresql://"):
        return "postgresql+psycopg://" + value[len("postgresql://") :]
    if value.startswith("postgresql+psycopg://"):
        return value
    raise ValueError("DATABASE_URL은 PostgreSQL 접속 주소여야 합니다.")


def ingest(documents: list[Document], database_url: str) -> int:
    """고정 ID를 사용해 문서를 테이블에 추가하거나 기존 항목을 갱신합니다."""
    embeddings = UpstageEmbeddings(model=EMBEDDING_MODEL)
    vector_size = len(embeddings.embed_documents([documents[0].page_content])[0])
    if vector_size == 0:
        raise ValueError("임베딩 결과가 비어 있습니다.")
    engine = PGEngine.from_connection_string(url=connection_url(database_url))
    try:
        try:
            engine.init_vectorstore_table(table_name=TABLE_NAME, vector_size=vector_size)
        except ProgrammingError as error:
            if getattr(error.orig, "sqlstate", None) != "42P07":
                raise
        store = PGVectorStore.create_sync(
            engine=engine, table_name=TABLE_NAME, embedding_service=embeddings
        )
        ids = store.add_documents(documents=documents)
        if len(ids) != len(documents):
            raise RuntimeError("모든 카드 문서를 적재하지 못했습니다.")
        return len(ids)
    finally:
        asyncio.run(engine.close())


def main() -> None:
    """문서를 검사하고 환경 변수에 지정된 저장소에 적재합니다."""
    documents = load_documents(CARD_DATA_PATH, DOCUMENTS_PATH)
    env_path = ROOT / ".env"
    if env_path.is_file():
        load_dotenv(env_path)
    database_url = os.environ.get("DATABASE_URL")
    if not database_url or not os.environ.get("UPSTAGE_API_KEY"):
        raise ValueError("DATABASE_URL과 UPSTAGE_API_KEY 환경 변수가 필요합니다.")
    count = ingest(documents, database_url)
    print(f"타로 카드 문서 {count}개를 적재했습니다.")


if __name__ == "__main__":
    main()
