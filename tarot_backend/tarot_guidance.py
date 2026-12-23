"""문서 밖 질문과 카드 자료 누락을 구분해 확인처를 안내합니다."""

import json
import re

from tarot_backend.search_tarot import CARD_DATA_PATH
from tarot_backend.tarot_state import TarotState


def guide_missing_card() -> str:
    """카드 해설이 없을 때 실제 자료 원문을 확인하도록 안내합니다."""
    source = json.loads(CARD_DATA_PATH.read_text(encoding="utf-8"))["source"]["url"]
    if not isinstance(source, str) or not source.startswith("https://"):
        raise ValueError("카드 자료의 원문 출처를 확인할 수 없습니다.")
    return f"선택한 카드의 해설을 문서에서 찾지 못했습니다. 카드 자료 원문을 확인해 주세요: {source}"


def guide_out_of_scope(state: TarotState) -> str:
    """문서에서 확인하지 못한 이유에 맞는 확인처를 반환합니다."""
    if state["question_type"] == "out_of_scope":
        question = state["question"]
        if "로또" in question or "복권" in question:
            return "카드 자료에서 당첨 정보를 확인하지 못했습니다. 공식 복권 사이트를 확인해 주세요."
        if any(word in question for word in ("건강", "진단", "증상", "치료", "약물", "복용")) or re.search(
            r"(?<![가-힣])약(?=$|[\s을은이가와과도])", question
        ):
            return "카드 자료에서 건강에 관한 전문적인 판단을 확인하지 못했습니다. 의료 전문가에게 확인해 주세요."
        if "합격" in question:
            return "카드 자료에서 합격 여부를 확인하지 못했습니다. 해당 기관의 공식 채용·공고 페이지를 확인해 주세요."
        if "주가" in question:
            return "카드 자료에서 주가를 확인하지 못했습니다. 해당 거래소 또는 증권사의 공식 시세를 확인해 주세요."
        return "카드 자료에서 질문의 답을 확인하지 못했습니다. 관련 기관이나 서비스의 공식 안내를 확인해 주세요."

    documents = state["documents"]
    if state["question_type"] == "in_scope" and (
        len(documents) != 3 or any(doc["status"] != "found" for doc in documents)
    ):
        return guide_missing_card()
    raise ValueError("문서 밖 질문이나 카드 자료 누락이 아닙니다.")
