"""카드별 검색 범위와 근거 반환을 검사합니다."""

import unittest
from unittest.mock import MagicMock

from langchain_core.documents import Document
from langchain_postgres.v2.async_vectorstore import AsyncPGVectorStore

import ingest_tarot
import search_tarot

CARD_IDS = ["the-star", "the-moon", "the-sun"]


class SearchTarotTests(unittest.TestCase):
    """카드 ID와 검색 결과의 일치 여부를 확인합니다."""

    def setUp(self) -> None:
        """검증된 카드 문서와 모의 검색 저장소를 준비합니다."""
        self.documents = {
            doc.metadata["card_id"]: doc
            for doc in ingest_tarot.load_documents(
                ingest_tarot.CARD_DATA_PATH, ingest_tarot.DOCUMENTS_PATH
            )
        }
        self.store = MagicMock()
        self.store.similarity_search.side_effect = (
            lambda question, k, filter: [self.documents[filter["card_id"]]]
        )

    def test_returns_three_cards_in_order_with_sources_and_paragraphs(self) -> None:
        """선택된 세 카드만 순서대로 검색하고 근거를 반환합니다."""
        results = search_tarot.search_cards(self.store, "어떤 점을 생각해 볼까요?", CARD_IDS)
        self.assertEqual([result["card_id"] for result in results], CARD_IDS)
        self.assertTrue(all(result["status"] == "found" for result in results))
        self.assertEqual(results[0]["source_url"], self.documents["the-star"].metadata["source_url"])
        self.assertEqual([paragraph["number"] for paragraph in results[0]["paragraphs"]], [1, 2])
        for call, card_id in zip(self.store.similarity_search.call_args_list, CARD_IDS):
            self.assertEqual(call.kwargs["filter"], {"card_id": card_id, "orientation": "upright"})
            self.assertEqual(call.kwargs["k"], 1)

    def test_missing_document_returns_no_evidence(self) -> None:
        """문서를 찾지 못한 카드에는 임의의 근거를 넣지 않습니다."""
        self.store.similarity_search.side_effect = (
            lambda question, k, filter: []
            if filter["card_id"] == "the-moon"
            else [self.documents[filter["card_id"]]]
        )
        result = search_tarot.search_cards(self.store, "질문", CARD_IDS)[1]
        self.assertEqual(result["status"], "not_found")
        self.assertEqual(result["paragraphs"], [])
        self.assertIsNone(result["source_url"])

    def test_mismatched_or_changed_document_is_not_evidence(self) -> None:
        """다른 카드나 내용이 변경된 문서를 근거로 반환하지 않습니다."""
        star = self.documents["the-star"]
        wrong_card = self.documents["the-moon"]
        altered = Document(page_content="[문단 1] 확인되지 않은 내용", metadata=star.metadata)
        for invalid in (wrong_card, altered):
            with self.subTest(document=invalid):
                self.store.similarity_search.return_value = [invalid]
                self.store.similarity_search.side_effect = None
                result = search_tarot.search_cards(self.store, "질문", CARD_IDS)[0]
                self.assertEqual(result["status"], "not_found")
                self.assertEqual(result["paragraphs"], [])

    def test_invalid_input_fails_before_search(self) -> None:
        """빈 질문, 중복 카드, 존재하지 않는 카드를 거부합니다."""
        for question, card_ids in (
            (" ", CARD_IDS),
            ("질문", ["the-star", "the-star", "the-sun"]),
            ("질문", ["the-star", "the-moon", "unknown"]),
            ("질문", ["the-star"]),
        ):
            with self.subTest(question=question, card_ids=card_ids):
                with self.assertRaises(ValueError):
                    search_tarot.search_cards(self.store, question, card_ids)
        self.store.similarity_search.assert_not_called()

    def test_store_errors_are_not_disguised_as_missing_evidence(self) -> None:
        """저장소 오류는 자료가 없다는 결과와 구분합니다."""
        self.store.similarity_search.side_effect = RuntimeError("연결 실패")
        with self.assertRaisesRegex(RuntimeError, "연결 실패"):
            search_tarot.search_cards(self.store, "질문", CARD_IDS)

    def test_library_builds_json_metadata_filters(self) -> None:
        """실제 라이브러리가 카드 ID와 방향을 JSON 조건으로 변환합니다."""
        store = object.__new__(AsyncPGVectorStore)
        store.metadata_json_column = "langchain_metadata"
        store.metadata_columns = []
        store.id_column = "langchain_id"
        store.content_column = "content"
        store.embedding_column = "embedding"
        sql, params = store._create_filter_clause(
            {"card_id": "the-star", "orientation": "upright"}
        )
        self.assertIn("langchain_metadata->>'card_id'", sql)
        self.assertIn("langchain_metadata->>'orientation'", sql)
        self.assertEqual(set(params.values()), {"the-star", "upright"})


if __name__ == "__main__":
    unittest.main()
