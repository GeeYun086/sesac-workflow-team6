"""화면 입력을 정방향 타로 상담 그래프에 연결합니다."""

from pathlib import Path

from tarot_backend.tarot_graph import create_tarot_graph
from tarot_backend.tarot_models import ROOT, create_model_providers, create_upstage_model
from tarot_backend.tarot_state import TarotState, create_initial_state
from tarot_backend.ui_card_context import get_ui_card_ids

PERSONA_DESIGN_PATH = ROOT / "AGENTS.md"
PERSONA_PROMPTS = {
    "공감형 진행자": Path("prompts/persona_warm.md"),
    "현실주의 팩폭러": Path("prompts/persona_direct.md"),
}
GENERAL_PERSONA = "일반 모드"


def get_persona_prompts() -> dict[str, Path]:
    """팀의 페르소나 설계에서 선택 이름과 프롬프트 파일을 연결합니다."""
    persona_prompts = {GENERAL_PERSONA: Path("prompts/persona_general.md")}
    for line in PERSONA_DESIGN_PATH.read_text(encoding="utf-8").splitlines():
        if not line.startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) < 2 or cells[1] not in PERSONA_PROMPTS:
            continue
        if not cells[0] or cells[0] in persona_prompts:
            raise ValueError("페르소나 선택 설정이 중복되었거나 비어 있습니다.")
        persona_prompts[cells[0]] = PERSONA_PROMPTS[cells[1]]
    return persona_prompts


def run_ui_consultation(
    persona: str, category: str, question: str, selected_cards: list[dict[str, object]]
) -> TarotState:
    """화면의 선택 카드와 페르소나로 상담 그래프를 실행합니다."""
    card_ids = get_ui_card_ids(selected_cards)
    initial_state = create_initial_state(persona, category, question, card_ids)
    persona_prompts = get_persona_prompts()
    if persona not in persona_prompts:
        raise ValueError("선택한 페르소나 설정을 찾지 못했습니다.")
    model = create_upstage_model()
    classifier, reading = create_model_providers(
        model,
        Path("prompts/classify_question.md"),
        Path("prompts/generate_reading.md"),
        persona_prompts,
    )
    graph = create_tarot_graph(classifier, reading)
    return graph.invoke(initial_state)
