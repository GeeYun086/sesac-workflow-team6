"""팀 프롬프트와 ChatUpstage를 상담 그래프에 연결합니다."""

import json
import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Literal
from unicodedata import category, name

from dotenv import load_dotenv
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_upstage import ChatUpstage
from pydantic import BaseModel, Field, field_validator

from tarot_backend.tarot_state import ReadingSections, TarotState

ROOT = Path(__file__).resolve().parents[1]
PROMPTS_PATH = ROOT / "prompts"
READING_RETRY_PROMPT = Path("prompts/retry_reading_language.md")
ADVICE_RETRY_PROMPT = Path("prompts/retry_reading_advice.md")
DIRECT_TRADE_FOCUS_PROMPT = Path("prompts/direct_trade_focus.md")
DIRECT_TRADE_ADVICE_TEMPLATE = Path("prompts/direct_trade_advice_template.md")
HOME_TRADE_QUESTION = re.compile(r"(?:집|주택|아파트|부동산).*(?:매매|매수|매도)")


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

    def has_unexpected_characters(self) -> bool:
        """출처나 화면 표시와 별개로 생성된 상담 본문의 문자를 검사합니다."""
        for section in (self.past, self.present, self.future, self.advice):
            # 긍정형에 명시된 해시태그의 한자 표기는 허용한다.
            for char in section.replace("#實行力실행력", ""):
                if char in "\ufffd\u25cc":
                    return True
                if category(char).startswith("L") and not name(char, "").startswith(("HANGUL ", "LATIN ")):
                    return True
        return False


class AdviceRevision(BaseModel):
    """카드 해석을 분리한 종합 조언 응답을 담습니다."""

    opening: str = Field(min_length=1, description="질문을 받아치는 짧은 첫마디")
    action: str = Field(min_length=1, description="세 장을 함께 해석해 고른 구체적인 행동 하나")
    closing: str = Field(min_length=1, description="새로운 행동을 더하지 않는 짧은 마무리")


class DirectTradeFocus(BaseModel):
    """세 장을 함께 해석해 메모할 거래 조건 하나를 담습니다."""

    focus: str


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
        system_prompt = read_prompt(persona_prompts[persona]) + "\n\n" + read_prompt(reading_prompt)
        request = HumanMessage(content=json.dumps(data, ensure_ascii=False))
        card_names = [re.escape(card["name_ko"]) for card in state["card_spread"] if card.get("name_ko")]
        names = "|".join(card_names)
        card_recap = (
            re.compile(rf"(?:과거|현재|미래)(?:의|에\s*놓인)?\s+(?:{names})|"
                       rf"(?<!\w)(?:{names})(?:이랑|랑|와|과|,)\s*(?:{names})|"
                       rf"(?<!\w)(?:{names})(?:은|는|이|가)\s")
            if names else None
        )
        prompt = system_prompt
        for _ in range(2):
            response = structured_reader.invoke([SystemMessage(content=prompt), request])
            if not isinstance(response, TarotReading):
                raise ValueError("모델의 카드 해석 형식이 올바르지 않습니다.")
            if not response.has_unexpected_characters():
                break
            prompt = system_prompt + "\n\n" + read_prompt(READING_RETRY_PROMPT)
        else:
            raise ValueError("카드 해석에 깨진 문자 또는 허용되지 않은 문자가 있습니다.")

        advice_request = HumanMessage(content=json.dumps({
            "question": state["question"],
            "past": response.past,
            "present": response.present,
            "future": response.future,
            "style": persona_prompts[persona].stem,
        }, ensure_ascii=False))
        if (
            persona_prompts[persona].name == "persona_direct.md"
            and HOME_TRADE_QUESTION.search(state["question"])
        ):
            focus_reader = model.with_structured_output(DirectTradeFocus)
            focus_message = SystemMessage(content=read_prompt(DIRECT_TRADE_FOCUS_PROMPT))
            for _ in range(2):
                choice = focus_reader.invoke([focus_message, advice_request])
                if isinstance(choice, DirectTradeFocus):
                    focus = choice.focus.strip()
                    if re.fullmatch(r"[가-힣 ]{4,42}", focus) and not re.search(r"문의|연락|전화|상담|그리고", focus):
                        advice = read_prompt(DIRECT_TRADE_ADVICE_TEMPLATE).format(focus=focus).strip()
                        return {"past": response.past, "present": response.present, "future": response.future, "advice": advice}
            raise ValueError("이번 해석에서 메모할 조건 하나를 확인할 수 없습니다.")

        advice_reader = model.with_structured_output(AdviceRevision)
        advice_prompt = read_prompt(ADVICE_RETRY_PROMPT)
        for _ in range(2):
            revised = advice_reader.invoke([SystemMessage(content=advice_prompt), advice_request])
            if not isinstance(revised, AdviceRevision):
                raise ValueError("종합 조언의 응답 형식이 올바르지 않습니다.")
            parts = [revised.opening.strip(), revised.action.strip(), revised.closing.strip()]
            advice = "\n\n".join(parts)
            if (
                all(parts)
                and "카드" not in advice
                and not (card_recap and card_recap.search(advice))
                and not response.model_copy(update={"advice": advice}).has_unexpected_characters()
            ):
                return {"past": response.past, "present": response.present, "future": response.future, "advice": advice}
        raise ValueError("종합 조언의 문장을 확인할 수 없습니다.")

    return classify, generate
