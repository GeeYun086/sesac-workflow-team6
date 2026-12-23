# 미니 프로젝트 2 팀 저장소

팀이 직접 모은 문서를 바탕으로 질문에 답하는 앱을 만들고 Streamlit 으로 배포하는 팀 저장소입니다. 진행 순서는 강의 사이트의 "14일차 미니 프로젝트 2 가이드"에 있습니다.

## 파일 안내

| 구분 | 파일 또는 폴더 | 하는 일 |
|---|---|---|
| 설계 | design.md | 기획, 문서, 질문 유형, 도구(1개 이상), 문서 밖 질문 안내, 전체 시스템 구조도, 그래프 설계, 역할을 적는 설계 한 장 |
| 규칙 | AGENTS.md | 팀원과 Codex 가 함께 지키는 규칙(근거 표시, 프롬프트 위치, 키 읽는 곳) |
| 문서 | data/docs/ | 팀이 모은 문서 |
| 백엔드 | tarot_backend/ | 카드 자료 조회, 배치 도구, 상담 그래프와 모델·화면 연결 |
| 화면 | app.py, tarot_ui/ | Streamlit 화면과 카드 선택 |
| 프롬프트 | prompts/ | 질문 분류, 상담 해석과 말투 지침 |
| 테스트 | tests/ | 카드 조회, 도구, 그래프와 화면 연결 검사 |
| 기록 | check_log.md | 질문 6개를 실행한 결과 표 |
| 자동 리뷰 | .github/ | AI 코드 리뷰 Actions 파일과 PR 템플릿 |

현재 앱은 정방향 카드 22장 중 선택한 카드 ID로 로컬 문서를 직접 조회합니다. 벡터 DB와 임베딩은 사용하지 않습니다.

## 제출할 내용

### 팀원과 맡은 부분
- `TaeTaeWon2`: 상담 마스터·페르소나 프롬프트와 평가셋 작성
- `GeeYun086`: 팀장, 레포지토리 및 협업 규칙 생성, RAG 구축 및 카드 자료·조회, 도구 구현, Langraph 설계 및 구현, 화면 UI 연결
- `sohyun-hue`: Streamlit 화면, 카드 선택과 페르소나 UI

### 배포 주소
- [점(占)심(心)시간](https://sesac-workflow-team6-3nchaj8ef4vebmq27yqjtv.streamlit.app/)

### 실행 방법
1. 저장소를 내려받고 폴더로 이동한 뒤 의존성을 설치합니다. Python 3.12와 `uv`가 필요합니다.

   ```bash
   git clone https://github.com/GeeYun086/sesac-workflow-team6.git
   cd sesac-workflow-team6
   uv sync
   ```

2. 저장소 최상위 `.env`에 발급받은 키를 `UPSTAGE_API_KEY` 이름으로 설정합니다. 선택적으로 `UPSTAGE_CHAT_MODEL`을 지정할 수 있으며, 지정하지 않으면 `solar-pro4`를 사용합니다. 배포 시에는 같은 이름을 Streamlit Secrets의 최상위 항목으로 설정합니다.

3. 문서 적재 명령은 필요하지 않습니다. 앱이 저장소의 `data/major_arcana_waite_upright.json`과 `data/docs/major_arcana.md`를 직접 읽습니다. 선택적으로 `uv run python -m tarot_backend.ingest_tarot`을 실행하면 현재 카드 22장과 근거 문단을 로컬에서 검증합니다.

4. 앱을 실행하고 표시된 로컬 주소를 브라우저에서 엽니다.

   ```bash
   uv run streamlit run app.py
   ```

### 질문 6개 결과
(check_log.md 의 표에서 지나야 할 노드대로 간 질문 수, 문서에 없는 질문 2개의 결과, 답을 원문이나 직접 계산한 값과 대조했을 때 틀린 사례를 적습니다. 틀린 사례가 없으면 없다고 적습니다)

### 리뷰로 고친 점
- 정지윤 (`GeeYun086`): PR #21 리뷰에서 지적된 구형 벡터 적재 코드를 현재 정방향 카드 22장과 근거 문단을 확인하는 로컬 검증으로 바꾸고, 카드 재선택 안내에 `[도구]` 표시를 추가했습니다.
- 정지윤 (`GeeYun086`): PR #24 리뷰를 확인해 카드 자료의 정방향 여부를 검증 함수에서 명시적으로 검사하고, 역방향 또는 방향 정보가 없는 카드의 검증 실패 테스트를 추가했습니다.


### 핵심 개념
1. 질문 하나가 처음부터 답까지 지나는 노드를 핵심 기능마다 적으면? 다음 노드는 무엇이 정하나?
- 답: 두 핵심 기능은 정상 상담 한 번에서 이어집니다. `START → classify_question → arrange_cards → search_card_meaning → generate_reading → write_response → END` 순서입니다. 핵심 기능 1은 `arrange_cards`가 `build_spread`를 호출해 세 카드를 배치하며, 핵심 기능 2는 `search_card_meaning`이 `get_card_context`로 해설을 조회한 뒤 `generate_reading`이 해석합니다. 다음 노드는 질문 분류 결과, 카드 선택의 유효성, 세 카드의 근거 존재 여부로 정합니다.

2. 문서에 없는 질문의 검색 결과에는 무엇이 나오고, 우리 앱은 그 결과로 어떻게 판단해 사용자에게 안내하나?
- 답: 질문 자체가 문서 밖으로 분류되면 검색을 건너뛰고 `handle_out_of_scope`에서 공식 확인처나 전문가를 안내합니다. 상담 가능한 질문이라도 카드 해설 문서가 없거나 원본과 일치하지 않으면 해당 카드의 조회 결과는 `status: not_found`, 빈 `paragraphs`, 출처 없음으로 반환됩니다. 세 카드 중 하나라도 근거가 없으면 해석을 생성하지 않고 `handle_out_of_scope → write_response`로 이동해 자료를 찾지 못했다고 알리고 원문을 확인하도록 안내합니다.

## 제출 전 확인

마친 항목은 `[ ]` 안에 알파벳 `v`를 적어 `[v]`로 바꿉니다.

- [ ] 배포 주소에서 문서 질문에 근거가 붙은 답이 나오고, 문서에 없는 질문에 찾지 못했다고 안내합니다
- [ ] check_log.md 에 질문 6개의 표와 답을 대조한 결과가 있습니다
- [ ] 팀원마다 PR 을 하나 이상 열어 AI 코드 리뷰 지적을 확인하고, 맞는 지적은 고쳤습니다
- [ ] base 를 starter 로 둔 리뷰용 PR 을 열었습니다
- [ ] 저장소에 API 키가 없습니다
