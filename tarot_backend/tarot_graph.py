"""카드 배치와 근거 조회를 정방향 상담 그래프로 연결합니다."""

from collections.abc import Callable
from typing import Any, Literal

from langgraph.graph import END, START, StateGraph

from tarot_backend.search_tarot import CardContext, get_card_context
from tarot_backend.tarot_guidance import guide_out_of_scope
from tarot_backend.tarot_state import ReadingSections, TarotState
from tarot_backend.tarot_tools import CardSelectionError, build_spread

Classifier = Callable[[TarotState], Literal["in_scope", "out_of_scope"]]
TextProvider = Callable[[TarotState], str]
ReadingProvider = Callable[[TarotState], ReadingSections]


def validate_documents(card_ids: list[str], documents: list[CardContext]) -> None:
    """조회 결과의 카드 순서와 근거 형식이 배치 결과와 맞는지 확인합니다."""
    if not isinstance(documents, list) or len(documents) != len(card_ids):
        raise RuntimeError("카드 해설 조회 결과의 수량이 올바르지 않습니다.")
    for card_id, document in zip(card_ids, documents, strict=True):
        if (
            not isinstance(document, dict)
            or document.get("card_id") != card_id
            or document.get("orientation") != "upright"
            or document.get("status") not in ("found", "not_found")
        ):
            raise RuntimeError("카드 해설 조회 결과가 선택한 카드와 일치하지 않습니다.")
        if document["status"] == "found":
            paragraphs = document.get("paragraphs")
            if (
                not isinstance(document.get("name_ko"), str)
                or not document["name_ko"].strip()
                or not isinstance(document.get("source_url"), str)
                or not document["source_url"].strip()
                or not isinstance(document.get("document_path"), str)
                or not document["document_path"].strip()
                or not isinstance(paragraphs, list)
                or not paragraphs
                or any(
                    not isinstance(paragraph, dict)
                    or type(paragraph.get("number")) is not int
                    or paragraph["number"] < 1
                    or not isinstance(paragraph.get("text"), str)
                    or not paragraph["text"].strip()
                    for paragraph in paragraphs
                )
            ):
                raise RuntimeError("카드 해설의 출처 또는 근거 문단이 올바르지 않습니다.")


def create_tarot_graph(
    classifier: Classifier,
    reading_provider: ReadingProvider,
    guidance_provider: TextProvider = guide_out_of_scope,
) -> Any:
    """분류·해석·안내 제공자를 받아 상담 그래프를 생성합니다."""

    def classify_question(state: TarotState) -> dict[str, object]:
        """질문 유형을 분류하고 실행 경로에 노드를 기록합니다."""
        clean_state: TarotState = {
            **state,
            "question_type": "",
            "card_spread": [],
            "documents": [],
            "tool_results": [],
            "reading": None,
            "answer": "",
            "visited": [],
            "used_tools": [],
        }
        question_type = classifier(clean_state)
        if not isinstance(question_type, str) or question_type not in {"in_scope", "out_of_scope"}:
            raise ValueError("질문 분류 결과가 올바르지 않습니다.")
        return {
            "question_type": question_type,
            "card_spread": [],
            "documents": [],
            "tool_results": [],
            "reading": None,
            "answer": "",
            "visited": ["classify_question"],
            "used_tools": [],
        }

    def route_question(state: TarotState) -> Literal["arrange_cards", "handle_out_of_scope"]:
        """질문의 분류 결과에 따라 카드 배치 또는 안내로 보냅니다."""
        return "arrange_cards" if state["question_type"] == "in_scope" else "handle_out_of_scope"

    def arrange_cards(state: TarotState) -> dict[str, object]:
        """카드 배치 도구를 호출하고 선택 오류는 재선택으로 안내합니다."""
        visited = state["visited"] + ["arrange_cards"]
        used_tools = state["used_tools"] + ["build_spread"]
        try:
            spread = build_spread(state["selected_cards"])
        except CardSelectionError as error:
            return {
                "card_spread": [],
                "answer": "[도구] 선택한 카드를 확인하고 서로 다른 카드 세 장을 다시 선택해 주세요.",
                "tool_results": state["tool_results"] + [{"tool": "build_spread", "error": str(error)}],
                "visited": visited,
                "used_tools": used_tools,
            }
        return {
            "card_spread": spread,
            "tool_results": state["tool_results"] + [{"tool": "build_spread", "result": spread}],
            "visited": visited,
            "used_tools": used_tools,
        }

    def route_spread(state: TarotState) -> Literal["search_card_meaning", "write_response"]:
        """유효한 카드 배치 여부에 따라 조회 또는 재선택 안내로 보냅니다."""
        return "search_card_meaning" if state["card_spread"] else "write_response"

    def search_card_meaning(state: TarotState) -> dict[str, object]:
        """배치된 카드의 정방향 해설과 출처를 로컬 자료에서 조회합니다."""
        card_ids = [card["card_id"] for card in state["card_spread"]]
        documents = get_card_context(state["question"], card_ids)
        validate_documents(card_ids, documents)
        return {
            "documents": documents,
            "tool_results": state["tool_results"] + [{"tool": "get_card_context", "result": documents}],
            "visited": state["visited"] + ["search_card_meaning"],
            "used_tools": state["used_tools"] + ["get_card_context"],
        }

    def route_documents(state: TarotState) -> Literal["generate_reading", "handle_out_of_scope"]:
        """세 카드의 근거가 모두 있는 경우에만 해석으로 보냅니다."""
        if len(state["documents"]) == 3 and all(doc["status"] == "found" for doc in state["documents"]):
            return "generate_reading"
        return "handle_out_of_scope"

    def generate_reading(state: TarotState) -> dict[str, object]:
        """제공된 해석 기능으로 카드 근거에 기반한 해석을 작성합니다."""
        reading = reading_provider(state)
        if not isinstance(reading, dict) or set(reading) != {"past", "present", "future", "advice"} or any(
            not isinstance(value, str) or not value.strip() for value in reading.values()
        ):
            raise ValueError("카드 해석 결과의 형식이 올바르지 않습니다.")
        return {"reading": reading, "visited": state["visited"] + ["generate_reading"]}

    def handle_out_of_scope(state: TarotState) -> dict[str, object]:
        """팀에서 정한 안내 기능으로 문서 밖 질문이나 자료 누락을 안내합니다."""
        answer = guidance_provider(state)
        if not isinstance(answer, str) or not answer.strip():
            raise ValueError("문서 밖 질문 안내가 비어 있습니다.")
        return {"answer": answer, "visited": state["visited"] + ["handle_out_of_scope"]}

    def write_response(state: TarotState) -> dict[str, object]:
        """해석 또는 안내를 최종 답변으로 만들고 근거와 도구 표시를 붙입니다."""
        answer = state["answer"]
        if state["reading"]:
            reading = state["reading"]
            reading_text = "\n\n".join(
                f"{label}: {reading[key]}"
                for label, key in (("과거", "past"), ("현재", "present"), ("미래", "future"), ("종합 조언", "advice"))
            )
            spread = "  \n".join(
                f"{card['position']}: {card['name_ko']} (정방향)" for card in state["card_spread"]
            )
            citations = "  \n".join(
                f"{doc['name_ko']}: "
                + ", ".join(f"[문단 {paragraph['number']}]" for paragraph in doc["paragraphs"])
                + f" · {doc['source_url']}"
                for doc in state["documents"]
            )
            answer = (
                f"[도구] 카드 배치  \n{spread}\n\n{reading_text}\n\n근거  \n{citations}"
                "\n\n타로 해석은 재미와 자기 성찰을 위한 참고이며, 미래를 확정하지 않습니다. 맹신하지 말고 스스로 판단해 주세요."
            )
        return {"answer": answer, "visited": state["visited"] + ["write_response"]}

    graph = StateGraph(TarotState)
    graph.add_node("classify_question", classify_question)
    graph.add_node("arrange_cards", arrange_cards)
    graph.add_node("search_card_meaning", search_card_meaning)
    graph.add_node("generate_reading", generate_reading)
    graph.add_node("handle_out_of_scope", handle_out_of_scope)
    graph.add_node("write_response", write_response)
    graph.add_edge(START, "classify_question")
    graph.add_conditional_edges("classify_question", route_question)
    graph.add_conditional_edges("arrange_cards", route_spread)
    graph.add_conditional_edges("search_card_meaning", route_documents)
    graph.add_edge("generate_reading", "write_response")
    graph.add_edge("handle_out_of_scope", "write_response")
    graph.add_edge("write_response", END)
    return graph.compile()
