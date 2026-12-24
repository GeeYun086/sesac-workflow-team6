# 설계 한 장

칸마다 괄호 안 안내를 지우고 우리 팀의 내용으로 채웁니다. 1번 기획부터 차례로 채우고, 6번 시스템 구조도와 7번 그래프 설계를 마친 뒤 8번 역할을 나눕니다.

## 1. 기획
- 대상 사용자: 연애, 진로, 금전, 인간관계 등 일상의 고민을 정리하고 싶은 타로 입문자
- 해결할 문제: 연애, 진로, 금전, 인간관계 등 일상의 고민을 혼자 정리하고 앞으로 어떤 선택을 할지 방향을 잡기 어렵다.
- 핵심 기능 1: 고민 주제와 질문을 입력하고 메이저 아르카나 22장 중 세 장을 고르면 선택 순서에 따라 과거·현재·미래의 카드와 방향을 보여 준다.
- 핵심 기능 2: AI가 카드별 해설을 찾아 과거의 경험, 현재 살펴볼 점, 앞으로 가능한 선택을 설명하고 오늘 해 볼 행동 한 가지를 제안한다.
- 부가 기능: 결과 화면에서 사용자가 만족도와 개선 의견을 제출하면 Supabase에 저장한다.

## 2. 문서
- 이름: A. E. Waite, The Pictorial Key to the Tarot, 제3부 §3 「The Greater Arcana and Their Divinatory Meanings」
- 출처 주소: https://www.theemeraldtablet.com/books/waite-pictorial-key-tarot-1910/part-3-section-3/
- 수집 방법: 원문에서 22장의 정방향 의미를 대조해 한국어로 요약한다. 카드별 한 문단씩 총 22개 문단을 `data/docs/major_arcana.md`에 저장한다. 조회할 때 카드 ID, 정방향 여부, 문단 번호로 근거를 확인한다.
- 수집일: 12월 23일

## 3. 질문 유형

| 유형 이름 | 어떤 질문 | 답하는 방법(문서 검색, 팀 도구) | 예시 질문 |
|---|---|---|---|
| 상담 가능 (`in_scope`) | 자신의 상황과 선택을 돌아보거나 연애·관계·진로 등 일상의 미래를 묻는 질문 | `build_spread`로 배치하고 세 카드의 정방향 근거를 확인한 뒤 가능성을 해석한다. 결과를 확정하지 않으며 타로를 맹신하지 말라는 안내를 붙인다. | 내년에 연애할 수 있을까요? |
| 문서 밖 (`out_of_scope`) | 공식 확인이 필요한 구체적 사실이나 전문가의 판단을 요구하는 질문 | 카드 풀이를 생략하고 문서에서 확인할 수 없다는 안내와 질문에 맞는 확인처를 제공한다. | 다음 주 로또 당첨 번호는 무엇인가요? |

질문 분류는 `classify_question`에서 ChatUpstage가 수행한다. 상담 가능한 질문이어도 세 카드 중 하나라도 근거 문단이 없으면 문서 밖 안내로 이동한다.

## 4. 도구(1개 이상)

### 카드 배치 도구

- 이름: `build_spread` (`tarot_backend/tarot_tools.py`)
- 받는 값: `selected_cards` 목록. 메이저 아르카나 22장 중 서로 다른 카드 ID 세 개와 각 카드의 `upright` 방향을 선택 순서대로 받는다.
- 돌려주는 값: 각 카드의 위치(과거·현재·미래), ID, 한국어 이름, 방향. 개수·중복·ID·방향이 올바르지 않으면 재선택을 안내한다.
- 결과를 대조하는 방법: 선택 순서와 카드 ID를 JSON 자료와 비교하고 첫째·둘째·셋째가 각각 과거·현재·미래로 배치됐는지 확인한다. 결과에는 `[도구]`를 표시한다.

### 카드 해설 조회 함수

- 이름: `get_card_context` (`tarot_backend/search_tarot.py`). 그래프의 `search_card_meaning` 노드가 호출하는 로컬 조회 함수다.
- 받는 값: 질문 문자열, 서로 다른 카드 ID 세 개, 선택적인 방향 목록. 현재 상담 흐름은 정방향만 전달한다.
- 돌려주는 값: 선택 순서별 카드 이름, 조회 상태, 방향, 출처 주소, 문서 경로, 확인된 문단 번호와 내용.
- 결과를 대조하는 방법: `data/major_arcana_waite_upright.json`과 `data/docs/major_arcana.md`에서 카드 ID·이름·문단 번호·본문·출처가 일치하는지 확인한다. 답변의 출처에는 `[문단 N]`을 표시한다.

## 5. 문서 밖 질문 안내
- 문서에 없는 질문의 예 둘: 「다음 주 로또 당첨 번호는 무엇인가요?」, 「제 건강 상태에 맞는 약은 무엇인가요?」
- 문서 밖 질문으로 판단하는 방법: 공식 자료로 확인해야 하는 구체적인 사실이나 전문적인 판단을 요구하거나, 선택한 카드와 방향에 해당하는 해설을 문서에서 찾지 못하면 문서 밖 질문으로 판단한다. 일상적인 미래 질문은 확정적인 예측 대신 카드가 시사하는 가능성으로 해석한다.
- 사용자에게 보여 줄 안내(찾지 못했다는 말과 확인할 곳): 「문서에서 질문에 답할 근거를 찾지 못했어요. 당첨 정보는 공식 복권 사이트에서, 건강 관련 사항은 의료 전문가에게 확인해 주세요. 카드 해설은 출처 원문에서 확인할 수 있어요.」

## 6. 전체 시스템 구조도

아래 구조도는 현재 메인 구현의 연결 상태를 나타낸다. 앱은 [Streamlit Community Cloud](https://sesac-workflow-team6-3nchaj8ef4vebmq27yqjtv.streamlit.app/)에 배포되어 있다. 열린 PR의 변경 사항은 메인에 머지되어 배포되기 전까지 배포 앱과 다를 수 있다.

![피드백 저장을 포함한 전체 시스템 구조도](docs/system_architecture_feedback.png)

[구조도 원본 보기](docs/system_architecture.svg)

<details>
<summary>화면 연결과 환경 변수 상세 보기</summary>

```mermaid
flowchart LR
    U[사용자] --> UI[Streamlit 화면]
    UI -->|페르소나, 질문, 카드 3장| B[화면 연결<br/>tarot_ui_bridge]
    B --> G[상담 그래프<br/>LangGraph StateGraph]
    G -->|배치 요청| T[팀 도구<br/>build_spread]
    G -->|카드 ID 조회| S[카드 해설 조회<br/>get_card_context]
    S --> D[로컬 자료<br/>정방향 22장 JSON과 문단 문서]
    G -->|질문 분류와 해석| M[ChatUpstage]
    P[분류·해석·말투 프롬프트<br/>prompts/*.md] --> M
    G -->|답변, 근거, 실행 경로| UI
    UI -->|결과 화면의 피드백 제출| F[피드백 저장<br/>save_feedback]
    F -->|만족도 · 개선 항목 · 의견<br/>상담가 · 고민 주제| DB[(Supabase<br/>tarot_feedback)]
    UI --> U
    C[Streamlit Community Cloud<br/>배포 대상] -.-> UI
    E[환경 변수<br/>로컬 .env 또는 Streamlit Secrets] -.-> M
    E -.->|SUPABASE_URL<br/>SUPABASE_PUBLISHABLE_KEY| F
```

</details>

- 카드 해설은 벡터 DB나 임베딩 없이 카드 ID로 로컬 자료에서 조회한다. 카드 자료는 웨이트 원문의 정방향 해설을 요약한 22개 문단이다.
- 피드백은 상담 그래프의 노드가 아니다. 결과 화면의 제출 버튼이 `tarot_backend/feedback_store.py`의 `save_feedback`을 호출해 Supabase `tarot_feedback` 테이블에 저장한다.
- 만족도 1~5점은 필수이고 개선 항목은 복수 선택, 추가 의견은 300자 이내 선택 입력이다. 선택한 상담가와 고민 주제도 저장하며, 질문과 상담 답변 전문은 저장하지 않는다. 제출 시각은 DB가 기록한다.
- 피드백 테이블의 RLS와 권한 설정은 `feedback_schema.sql`에 정리되어 있다. 비로그인 사용자는 피드백을 추가할 수 있지만 테이블 내용을 조회·수정·삭제할 수 없다. 제출 실패 시 화면에서 재시도를 안내한다.
- 현재 모델에는 `prompts/classify_question.md`, `prompts/generate_reading.md`와 선택한 말투 파일을 전달한다. 기본 모델은 `solar-pro4`이며 환경 변수로 변경할 수 있다. `prompts/tarot_master_prompt_v3.md`는 별도 설계 문서로 현재 실행 경로에서 읽지 않는다.
- 화면과 내부 페르소나 선택값, `AGENTS.md` 표는 노홍철로 일치한다. 이름 일치 변경은 PR #33, 말투 지침 보완은 PR #32로 메인에 반영됐으며 음성 기능은 아직 구현되지 않았다.
- [시연 기록](check_log.md)에는 최초 실행과 말투 지침 보완 후 실행을 각각 기록한다. 두 실행은 카드 ID를 고정한 그래프 검증이며 6건 전체의 UI 시연은 아니다. 생성 결과의 말투·분량은 매번 달라질 수 있다.

## 7. 에이전트 그래프 설계

![에이전트 그래프 구조도](docs/agent_graph.png)

그림의 ‘연동은 별도 구현’이라는 안내는 설계 당시 기준이며, 현재는 화면과 그래프가 연결되어 있다.

| 노드 | 하는 일 |
|---|---|
| `classify_question` | ChatUpstage로 질문을 `in_scope` 또는 `out_of_scope`로 분류한다. |
| `arrange_cards` | 핵심 기능 1. `build_spread`로 카드 수·중복·ID·정방향을 확인하고 과거·현재·미래에 배치한다. |
| `search_card_meaning` | 핵심 기능 2. `get_card_context`로 선택한 카드의 정방향 근거와 출처를 조회한다. |
| `generate_reading` | 핵심 기능 2. 세 카드의 근거가 모두 있으면 ChatUpstage가 질문과 선택한 말투에 맞춰 해석한다. |
| `handle_out_of_scope` | 문서 밖 질문 또는 카드 근거 누락을 안내하고 확인처를 제시한다. |
| `write_response` | 해석에는 카드 배치 `[도구]`와 출처 `[문단 N]`을 붙이고, 안내 경로에서는 안내문을 답변으로 쓴다. |

<details>
<summary>노드별 분기와 도구 호출을 Mermaid로 보기</summary>

```mermaid
flowchart LR
    START([START]) --> C[classify_question<br/>질문 분류]
    C -->|상담 가능| A[arrange_cards<br/>카드 배치]
    C -->|문서 밖 질문| O[handle_out_of_scope<br/>확인처 안내]
    A -->|선택 유효| S[search_card_meaning<br/>카드 해설 조회]
    A -->|선택 오류| W[write_response<br/>최종 답변]
    S -->|세 카드 모두 근거 있음| R[generate_reading<br/>맞춤형 해석]
    S -->|근거 누락| O
    R --> W
    O --> W
    W --> END([END])
    A -. 호출 .-> T[build_spread<br/>팀 도구]
    S -. 호출 .-> D[get_card_context<br/>카드 해설 조회]
```

</details>

- 공통 상태 `TarotState`: `persona`, `category`, `question`, `question_type`, `selected_cards`, `card_spread`, `documents`, `tool_results`, `reading`, `answer`, `visited`, `used_tools`.
- 피드백 저장은 최종 답변 이후 화면에서 처리하므로 위 그래프의 노드와 상태에 포함하지 않는다.
- 모델·자료 파일 오류는 문서 밖 질문으로 바꾸지 않고 화면에서 연결 오류와 재시도를 안내한다.
- 구조를 고른 까닭: 카드 배치와 근거 확인을 먼저 수행하고, 자료가 모두 확인된 경우에만 맞춤형 해석을 제공하기 위해서다.

## 8. 역할

| 이름 | 맡은 기능 | 브랜치 이름 | 만드는 파일 |
|---|---|---|---|
| 박태원 (`TaeTaeWon2`) | 타로 상담 마스터 프롬프트, 질문 분류·상담 및 페르소나 말투 지침, 평가 질문 50개와 시연 점검 기준 작성 | `docs/tarot-master-prompt`, `docs/tarot-evaluation`, `docs/tarot-persona-styles`<br>`docs/tarot-persona-prompts` (PR #18, 머지 없이 종료) | `prompts/tarot_master_prompt_v3.md`<br>`prompts/classify_question.md`, `prompts/generate_reading.md`, `prompts/persona_general.md`, `prompts/persona_direct.md`, `prompts/persona_warm.md`<br>`docs/tarot_eval_50_v3.md`, `check_log.md` |
| 정지윤 (`GeeYun086`) | 카드 자료와 해설 조회, 배치 도구, 상담 그래프·모델·화면 연결, 구조도·팀 규칙, 코드 리뷰 수정과 시연 검증, 스트림릿 화면과 기능 검증 및 프롬프트 보완 | `docs/team-guidelines`, `feat/tarot-card-data`, `feat/tarot-rag-documents`, `feat/local-card-lookup`<br>`docs/system-architecture`, `docs/agent-graph`, `fix/diagram-labels`, `feat/tarot-graph-state`, `feat/tarot-agent-workflow`<br>`feat/ui-card-context`, `feat/tarot-graph-ui`, `feat/backend-organization`, `fix/review-findings`<br>`feat/persona-reading`, `feat/persona-selection-indicator`, `fix/direct-persona-response`<br>`docs/demo-validation` (PR #30), `fix/persona-response-quality` (PR #32), `fix/persona-name-alignment` (PR #33), `docs/align-project-status` (PR #34) | `data/major_arcana_ko.json`, `data/major_arcana_waite_upright.json`, `data/docs/`, `data/tarot_ingest_guide.md`<br>`tarot_backend/`, `tarot_ui/screens/result.py`<br>`prompts/classify_question.md`, `prompts/generate_reading.md`, `prompts/persona_*.md`<br>`docs/system_architecture.*`, `docs/agent_graph.*`, `docs/graph_state.md`, `design.md`, `AGENTS.md`, `README.md`, `tests/`<br>`check_log.md` (PR #30·#34) |
| 전소현 (`sohyun-hue`) | Streamlit 화면과 카드 선택·페르소나 UI, 카드 선택 오류·표시 효과 수정, 서비스 기획과 발표 자료 | `feature/tarot-ui`, `feature/tarot-ui-update`, `feature/tarot-ui-update2`<br>`fix/card-selection-click`, `fix/persona-hover-match`, `fix/card-bottom-glow`, `fix/persona-name-photo`<br>`docs/presentation` (PR #31, 진행 중) | `app.py`, `tarot_ui/screens/`, `tarot_ui/deck.py`, `tarot_ui/state.py`<br>`tarot_ui/assets/`, `tarot_ui/components/card_fan/index.html`<br>`design.md`, `AGENTS.md`<br>`presentation/index.html` (PR #31, 진행 중) |

브랜치와 파일은 2026-12-23 GitHub PR 및 커밋에서 확인한 주요 작업 기준이다. 진행 중으로 표시한 PR은 확인 시점에 main에 머지되지 않았다. 같은 파일을 여러 팀원이 함께 만들거나 수정한 경우 각 행에 표시했다. PR #30의 시연 기록은 PR #34에도 포함되어 있다.
