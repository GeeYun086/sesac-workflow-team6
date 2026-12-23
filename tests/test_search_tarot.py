"""로컬 카드 조회와 근거 일치를 검사합니다."""

import json
import os
import unittest
from pathlib import Path
from unittest.mock import patch

from tarot_backend import search_tarot

CARD_IDS = ["the-star", "the-moon", "the-sun"]


class SearchTarotTests(unittest.TestCase):
    """카드별 로컬 조회와 자료 부족 처리를 확인합니다."""

    def test_cards_return_in_order_with_sources_and_paragraphs(self) -> None:
        """카드 세 장의 이름, 이미지, 문단과 출처를 입력 순서대로 반환합니다."""
        with patch.dict(os.environ, {}, clear=True):
            results = search_tarot.get_card_context("어떤 점을 생각해 볼까요?", CARD_IDS)
        self.assertEqual([result["card_id"] for result in results], CARD_IDS)
        self.assertTrue(all(result["status"] == "found" for result in results))
        self.assertEqual([result["name_ko"] for result in results], ["별", "달", "태양"])
        self.assertTrue(results[0]["image_url"])
        self.assertEqual(results[0]["source_url"], "https://theemeraldtablet.com/books/waite-pictorial-key-tarot-1910/part-3-section-3/")
        self.assertEqual([paragraph["number"] for paragraph in results[0]["paragraphs"]], [18])

    def test_every_upright_card_has_verified_evidence(self) -> None:
        """22장 모두 정방향 해설과 근거 문서를 조회할 수 있습니다."""
        cards = json.loads(search_tarot.CARD_DATA_PATH.read_text(encoding="utf-8"))["cards"]
        card_ids = [card["card_id"] for card in cards]
        for index in range(0, 21, 3):
            results = search_tarot.get_card_context("질문", card_ids[index : index + 3])
            self.assertTrue(all(result["status"] == "found" for result in results))
        final_results = search_tarot.get_card_context("질문", card_ids[-3:])
        self.assertTrue(all(result["status"] == "found" for result in final_results))

    def test_reversed_cards_do_not_return_upright_meanings(self) -> None:
        """역방향 자료가 없을 때 정방향 자료를 대신 반환하지 않습니다."""
        results = search_tarot.get_card_context("질문", CARD_IDS, ["정방향", "역방향", "upright"])
        self.assertEqual([result["status"] for result in results], ["found", "not_found", "found"])
        self.assertEqual(results[1]["orientation"], "reversed")
        self.assertEqual(results[1]["paragraphs"], [])
        self.assertIsNone(results[1]["source_url"])

    def test_missing_evidence_document_is_not_found(self) -> None:
        """근거 문서가 없으면 문단과 출처를 임의로 반환하지 않습니다."""
        with patch.object(search_tarot, "DOCUMENTS_PATH", Path("missing_documents_for_test")):
            results = search_tarot.get_card_context("질문", CARD_IDS)
        self.assertTrue(all(result["status"] == "not_found" for result in results))
        self.assertTrue(all(not result["paragraphs"] and result["source_url"] is None for result in results))

    def test_mismatched_document_is_not_evidence(self) -> None:
        """JSON과 근거 문서가 다르면 해당 카드의 근거를 반환하지 않습니다."""
        original_read = Path.read_text

        def read_altered(path: Path, *args: object, **kwargs: object) -> str:
            """별 카드의 문단만 바뀐 내용을 반환합니다."""
            text = original_read(path, *args, **kwargs)
            if path.name == "major_arcana.md":
                return text.replace("상실과 도난", "변경된 내용")
            return text

        with patch.object(Path, "read_text", read_altered):
            result = search_tarot.get_card_context("질문", CARD_IDS)[0]
        self.assertEqual(result["status"], "not_found")
        self.assertEqual(result["paragraphs"], [])

    def test_star_keeps_both_meanings_from_original(self) -> None:
        """별 카드의 상실과 별도 해석인 희망을 원전대로 함께 보존합니다."""
        result = search_tarot.get_card_context("질문", CARD_IDS)[0]
        self.assertIn("상실", result["paragraphs"][0]["text"])
        self.assertIn("희망", result["paragraphs"][0]["text"])

    def test_invalid_inputs_are_rejected(self) -> None:
        """빈 질문, 중복·없는 카드와 잘못된 방향을 거부합니다."""
        for question, card_ids, orientations in (
            (" ", CARD_IDS, None),
            ("질문", ["the-star", "the-star", "the-sun"], None),
            ("질문", ["the-star", "the-moon", "unknown"], None),
            ("질문", ["the-star"], None),
            ("질문", CARD_IDS, ["upright"]),
            ("질문", CARD_IDS, ["upright", "invalid", "upright"]),
        ):
            with self.subTest(question=question, card_ids=card_ids, orientations=orientations):
                with self.assertRaises(ValueError):
                    search_tarot.get_card_context(question, card_ids, orientations)


if __name__ == "__main__":
    unittest.main()
