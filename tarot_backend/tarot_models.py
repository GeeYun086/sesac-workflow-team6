"""팀 프롬프트와 ChatUpstage를 상담 그래프에 연결합니다."""

import json
import os
from collections.abc import Callable
from pathlib import Path
from typing import Literal

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_upstage import ChatUpstage
from pydantic import BaseModel, field_validator

from tarot_backend.tarot_state import ReadingSections, TarotState

ROOT = Path(__file__).resolve().parents[1]
PROMPTS_PATH = ROOT / "prompts"


class QuestionClassification(BaseModel):
    """상담 가능 여부에 대한 모델 분류 결과를 담습니다."""

    question_type: Literal["in_scope", "out_of_scope"]


class TarotReading(BaseModel):
    """카드별 해석과 종합 조언의 모델 응답을 검증합니다."""

    past: str
    present: str
    future: str
    advice: str

    @field_validator("past", "present", "future", "advice")
    @classmethod
    def validate_section(cls, value: str) -> str:
        """각 해석 항목이 빈 문자열이 아닌지 확인합니다."""
        value = value.strip()
        if not value:
            raise ValueError("카드 해석 항목이 비어 있습니다.")
        return value


def read_prompt(path: Path) -> str:
    """프롬프트 폴더 안의 마크다운 파일을 읽어 반환합니다."""
    resolved = (ROOT / path).resolve()
    if not resolved.is_relative_to(PROMPTS_PATH.resolve()) or resolved.suffix.lower() != ".md":
        raise ValueError("프롬프트는 prompts 폴더의 마크다운 파일이어야 합니다.")
    content = resolved.read_text(encoding="utf-8")
    if not content.strip():
        raise ValueError("프롬프트 파일이 비어 있습니다.")
    return content


def create_upstage_model(model_name: str | None = None) -> ChatUpstage:
    """환경 변수를 준비한 뒤 지정한 Upstage 모델을 생성합니다."""
    env_path = ROOT / ".env"
    if env_path.is_file():
        load_dotenv(env_path)
    selected_model = model_name if model_name is not None else os.environ.get("UPSTAGE_CHAT_MODEL", "solar-pro4")
    if not isinstance(selected_model, str) or not selected_model.strip():
        raise ValueError("모델 이름을 입력해 주세요.")
    return ChatUpstage(model=selected_model)


def create_model_providers(
    model: ChatUpstage,
    classification_prompt: Path,
    reading_prompt: Path,
    persona_prompts: dict[str, Path],
) -> tuple[Callable[[TarotState], Literal["in_scope", "out_of_scope"]], Callable[[TarotState], ReadingSections]]:
    """팀 프롬프트를 사용하는 질문 분류와 카드 해석 기능을 만듭니다."""
    classifier = model.with_structured_output(QuestionClassification)
    structured_reader = model.with_structured_output(TarotReading)

    def classify(state: TarotState) -> Literal["in_scope", "out_of_scope"]:
        """고민 주제와 질문을 모델에 전달해 분류 결과를 반환합니다."""
        data = {"category": state["category"], "question": state["question"]}
        result = classifier.invoke(
            [
                SystemMessage(content=read_prompt(classification_prompt)),
                HumanMessage(content=json.dumps(data, ensure_ascii=False)),
            ]
        )
        if not isinstance(result, QuestionClassification):
            raise ValueError("질문 분류 결과의 형식이 올바르지 않습니다.")
        return result.question_type

    def generate(state: TarotState) -> ReadingSections:
        """카드 배치와 근거를 선택한 페르소나의 해석 기능에 전달합니다."""
        persona = state["persona"]
        if persona not in persona_prompts:
            raise ValueError("선택한 페르소나의 프롬프트가 없습니다.")
        data = {
            "category": state["category"],
            "question": state["question"],
            "card_spread": state["card_spread"],
            "documents": state["documents"],
        }
        response = structured_reader.invoke(
            [
                SystemMessage(content=read_prompt(persona_prompts[persona]) + "\n\n" + read_prompt(reading_prompt)),
                HumanMessage(content=json.dumps(data, ensure_ascii=False)),
            ]
        )
        if not isinstance(response, TarotReading):
            raise ValueError("모델의 카드 해석 형식이 올바르지 않습니다.")
        return {
            "past": response.past,
            "present": response.present,
            "future": response.future,
            "advice": response.advice,
        }

    return classify, generate
