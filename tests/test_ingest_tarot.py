"""타로 문서 적재 준비와 재실행 동작을 검사합니다."""

import json
import unittest
from unittest.mock import AsyncMock, MagicMock, patch

from tarot_backend import ingest_tarot


class IngestTarotTests(unittest.TestCase):
    """문서 검증과 안정적인 문서 ID를 확인합니다."""

    def test_documents_preserve_ids_sources_and_paragraphs(self) -> None:
        """22개 문서의 카드별 ID와 근거 정보가 유지되는지 검사합니다."""
        first = ingest_tarot.load_documents(
            ingest_tarot.CARD_DATA_PATH, ingest_tarot.DOCUMENTS_PATH
        )
        second = ingest_tarot.load_documents(
            ingest_tarot.CARD_DATA_PATH, ingest_tarot.DOCUMENTS_PATH
        )
        self.assertEqual(len(first), 22)
        self.assertEqual([doc.id for doc in first], [doc.id for doc in second])
        self.assertEqual(len({doc.id for doc in first}), 22)
        star = next(doc for doc in first if doc.metadata["card_id"] == "the-star")
        self.assertEqual(star.metadata["paragraph_numbers"], [1, 2])
        self.assertEqual(star.metadata["orientation"], "upright")
        self.assertEqual(star.metadata["source_url"], "https://tarostarot.com/tarot-cards/the-star")
        self.assertIn("[문단 1]", star.page_content)
        self.assertIn("[문단 2]", star.page_content)

    def test_rejects_duplicate_card_ids(self) -> None:
        """카드 ID가 중복되면 외부 서비스 연결 전에 중단합니다."""
        data = json.loads(ingest_tarot.CARD_DATA_PATH.read_text(encoding="utf-8"))
        data["cards"][1]["card_id"] = data["cards"][0]["card_id"]
        with patch("pathlib.Path.read_text", return_value=json.dumps(data)):
            with self.assertRaisesRegex(ValueError, "중복"):
                ingest_tarot.load_documents(
                    ingest_tarot.CARD_DATA_PATH, ingest_tarot.DOCUMENTS_PATH
                )

    def test_rejects_altered_paragraph(self) -> None:
        """문서의 근거가 카드 원본과 다르면 적재하지 않습니다."""
        original_read = ingest_tarot.Path.read_text

        def read_altered(path: ingest_tarot.Path, *args: object, **kwargs: object) -> str:
            """별 카드의 의미만 바뀐 문서를 돌려줍니다."""
            text = original_read(path, *args, **kwargs)
            if path.name == "the_star.md":
                return text.replace("희망과 영감", "변경된 내용")
            return text

        with patch("pathlib.Path.read_text", read_altered):
            with self.assertRaisesRegex(ValueError, "문단"):
                ingest_tarot.load_documents(
                    ingest_tarot.CARD_DATA_PATH, ingest_tarot.DOCUMENTS_PATH
                )

    def test_repeated_ingest_passes_identical_document_ids(self) -> None:
        """재실행할 때 동일한 문서 ID를 저장소에 전달합니다."""
        documents = ingest_tarot.load_documents(
            ingest_tarot.CARD_DATA_PATH, ingest_tarot.DOCUMENTS_PATH
        )
        embeddings = MagicMock()
        embeddings.embed_documents.return_value = [[0.1, 0.2]]
        engine = MagicMock()
        engine.close = AsyncMock()
        store = MagicMock()
        store.add_documents.side_effect = lambda documents: [doc.id for doc in documents]
        with (
            patch.object(ingest_tarot, "UpstageEmbeddings", return_value=embeddings),
            patch.object(ingest_tarot.PGEngine, "from_connection_string", return_value=engine),
            patch.object(ingest_tarot.PGVectorStore, "create_sync", return_value=store),
        ):
            self.assertEqual(ingest_tarot.ingest(documents, "postgresql://example"), 22)
            self.assertEqual(ingest_tarot.ingest(documents, "postgresql://example"), 22)
        first, second = store.add_documents.call_args_list
        self.assertEqual(
            [doc.id for doc in first.kwargs["documents"]],
            [doc.id for doc in second.kwargs["documents"]],
        )
        self.assertEqual(engine.close.await_count, 2)


if __name__ == "__main__":
    unittest.main()
