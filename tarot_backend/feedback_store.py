"""Supabase에 타로 상담 피드백을 저장합니다."""

import os
from pathlib import Path

from dotenv import load_dotenv
from postgrest.types import ReturnMethod
from supabase import create_client

ROOT = Path(__file__).resolve().parents[1]
IMPROVEMENT_OPTIONS = frozenset(
    {"카드 해석", "고민과의 관련성", "조언의 실용성", "말투", "답변 길이", "기타"}
)


def save_feedback(
    rating: int, improvements: list[str], comment: str, persona: str, category: str
) -> None:
    """만족도와 선택 의견을 검증하고 피드백 한 건을 저장합니다."""
    if type(rating) is not int or not 1 <= rating <= 5:
        raise ValueError("만족도는 1점부터 5점까지 선택해 주세요.")
    if len(improvements) != len(set(improvements)) or not set(improvements) <= IMPROVEMENT_OPTIONS:
        raise ValueError("개선 항목을 확인해 주세요.")
    comment = comment.strip()
    if len(comment) > 300 or not persona or not category or len(persona) > 50 or len(category) > 50:
        raise ValueError("피드백 입력 내용을 확인해 주세요.")

    env_path = ROOT / ".env"
    if env_path.is_file():
        load_dotenv(env_path)
    url = os.environ.get("SUPABASE_URL")
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY")
    if not url or not key:
        raise RuntimeError("피드백 저장 설정이 준비되지 않았습니다.")
    client = create_client(url, key)
    client.table("tarot_feedback").insert(
        {
            "rating": rating,
            "improvements": improvements,
            "comment": comment or None,
            "persona": persona,
            "category": category,
        },
        returning=ReturnMethod.minimal,
    ).execute()
