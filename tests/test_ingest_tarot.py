"""현재 앱의 로컬 카드 자료 검증을 검사합니다."""

import json
import unittest
from pathlib import Path
from unittest.mock import patch

from tarot_backend import ingest_tarot, search_tarot


class LocalDocumentValidationTests(unittest.TestCase):
    """현재 조회 자료와 검증 결과가 일치하는지 확인합니다."""

    def test_validates_all_upright_documents(self) -> None:
        """실제 조회 자료에 있는 카드 22장의 근거를 검사합니다."""
        self.assertEqual(ingest_tarot.validate_local_documents(), 22)

    def test_rejects_duplicate_card_ids(self) -> None:
        """카드 ID가 중복되면 검증을 중단합니다."""
        data = json.loads(search_tarot.CARD_DATA_PATH.read_text(encoding="utf-8"))
        data["cards"][1]["card_id"] = data["cards"][0]["card_id"]
        with patch.object(Path, "read_text", return_value=json.dumps(data)):
            with self.assertRaisesRegex(ValueError, "중복"):
                ingest_tarot.validate_local_documents()

    def test_rejects_non_upright_or_missing_orientation(self) -> None:
        """역방향이거나 방향 정보가 없는 카드는 검증에 실패합니다."""
        original = json.loads(search_tarot.CARD_DATA_PATH.read_text(encoding="utf-8"))
        for orientation in ("reversed", None):
            with self.subTest(orientation=orientation):
                data = json.loads(json.dumps(original))
                if orientation is None:
                    data["cards"][0].pop("orientation")
                else:
                    data["cards"][0]["orientation"] = orientation
                with patch.object(Path, "read_text", return_value=json.dumps(data)):
                    with self.assertRaisesRegex(ValueError, "정방향"):
                        ingest_tarot.validate_local_documents()

    def test_rejects_changed_card_paragraph(self) -> None:
        """조회 문서의 한 카드 본문이 변경되면 검증을 중단합니다."""
        original_read = Path.read_text

        def read_altered(path: Path, *args: object, **kwargs: object) -> str:
            """별 카드의 근거만 달라진 문서를 반환합니다."""
            text = original_read(path, *args, **kwargs)
            return text.replace("상실과 도난", "변경된 내용") if path.name == "major_arcana.md" else text

        with patch.object(Path, "read_text", read_altered):
            with self.assertRaisesRegex(ValueError, "근거 문단"):
                ingest_tarot.validate_local_documents()

    def test_rejects_missing_document(self) -> None:
        """조회 문서가 없으면 성공으로 처리하지 않습니다."""
        with patch.object(search_tarot, "DOCUMENTS_PATH", Path("missing_documents_for_test")):
            with self.assertRaisesRegex(ValueError, "근거 문단"):
                ingest_tarot.validate_local_documents()


if __name__ == "__main__":
    unittest.main()
