# 설계 한 장

칸마다 괄호 안 안내를 지우고 우리 팀의 내용으로 채웁니다. 1번 기획부터 차례로 채우고, 6번 시스템 구조도와 7번 그래프 설계를 마친 뒤 8번 역할을 나눕니다.

## 1. 기획
- 대상 사용자: (누가 쓰는가)
- 해결할 문제: (그 사람이 지금 무엇 때문에 힘든가)
- 핵심 기능 1: (무엇을 넣으면 무엇을 보여 주는가, 한 문장)
- 핵심 기능 2: (무엇을 넣으면 무엇을 보여 주는가, 한 문장)

## 2. 문서
- 이름:
- 출처 주소:
- 수집 방법: (누리집에서 내려받기, 공공데이터 API, 웹 크롤링 등 팀이 정한 방법)
- 수집일:

## 3. 질문 유형

(질문을 유형으로 나눈다면 팀이 정한 만큼 줄을 채웁니다. 나누지 않으면 비워 둡니다)

| 유형 이름 | 어떤 질문 | 답하는 방법(문서 검색, 팀 도구) | 예시 질문 |
|---|---|---|---|
| | | | |
| | | | |

## 4. 도구(1개 이상)

(도구마다 아래 칸을 채웁니다)

- 이름:
- 받는 값: (이름, 종류, 받을 수 있는 범위)
- 돌려주는 글:
- 결과를 대조하는 방법: (직접 계산하거나 원문과 견주는 방법)

## 5. 문서 밖 질문 안내
- 문서에 없는 질문의 예 둘:
- 문서 밖 질문으로 판단하는 방법:
- 사용자에게 보여 줄 안내(찾지 못했다는 말과 확인할 곳):

## 6. 전체 시스템 구조도
- 그림: [전체 시스템 구조도](docs/system_architecture.png)

## 7. 에이전트 그래프 설계
- 노드(이름: 하는 일):
  - `classify_question`: ChatUpstage로 질문을 분류한다. 자신의 선택을 돌아보는 질문은 상담으로, 외부 확인이 필요한 질문은 문서 밖 안내로 보낸다.
  - `arrange_cards`: 팀 도구 `build_spread`를 호출해 서로 다른 카드 세 장을 확인하고, 선택 순서와 방향을 유지해 과거·현재·미래에 배치한다. 카드 선택이 잘못되면 재선택을 안내한다. **핵심 기능 1**
  - `search_card_meaning`: `search_documents`를 호출해 카드 ID와 방향에 맞는 해설과 문단 번호를 찾는다. **핵심 기능 2**
  - `generate_reading`: 세 카드의 근거와 질문을 바탕으로 ChatUpstage가 선택한 페르소나에 맞춰 개별 해석과 종합 조언을 작성한다. **핵심 기능 2**
  - `handle_out_of_scope`: 문서 밖 질문이거나 한 장이라도 일치하는 근거가 없을 때 문서에서 확인할 수 없음을 알리고 적절한 확인처를 안내한다. **문서 밖 질문 안내**
  - `write_response`: 해석·문서 밖 안내·카드 재선택 안내 중 해당 결과를 최종 답변으로 정리한다. 카드 해설은 `[문단 N]`, 배치 결과는 `[도구]`로 표시한다.
- 엣지(조건 분기는 무엇으로 나누는지도):
  - `START → classify_question`: 화면에서 선택한 페르소나, 고민 주제, 질문과 카드 세 장을 전달한다.
  - `classify_question → arrange_cards`: 타로 해설을 바탕으로 자신의 상황과 선택을 돌아보는 질문이다.
  - `classify_question → handle_out_of_scope`: 합격 여부나 주가처럼 문서 밖의 외부 확인이 필요한 질문이다.
  - `arrange_cards → search_card_meaning`: 서로 다른 카드 세 장의 배치가 유효하다.
  - `arrange_cards → write_response`: 카드 수가 세 장이 아니거나 중복이면 재선택을 안내하고 종료한다.
  - `search_card_meaning → generate_reading`: 세 카드 모두 선택한 방향의 해설 근거가 있다.
  - `search_card_meaning → handle_out_of_scope`: 한 카드라도 선택한 방향의 해설 근거가 없다.
  - `generate_reading → write_response`, `handle_out_of_scope → write_response`, `write_response → END`.
- 상태값: `persona: str`, `category: str`, `question: str`, `question_type: str`, `selected_cards: list`, `card_spread: list`, `documents: list`, `tool_results: list`, `reading: str`, `answer: str`, `visited: list`, `used_tools: list`. `persona`는 사용자가 고른 말투를 해석에 전달한다.
- 이 구조를 고른 까닭(한 줄): 유효한 카드 배치와 카드별 근거를 확인한 뒤 해석하고, 범위 밖 질문이나 자료 부족을 별도로 안내하기 위해서다.
- 그래프 구조도 그림: [에이전트 그래프 구조도](docs/agent_graph.png)

## 8. 역할

| GitHub 사용자 이름 | 맡은 기능 | 브랜치 이름 | 만드는 파일 |
|---|---|---|---|
| | | | |
| | | | |
| | | | |
