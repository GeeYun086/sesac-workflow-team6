# 미니 프로젝트 2 팀 저장소

팀이 직접 모은 문서를 바탕으로 질문에 답하는 앱을 만들고 Streamlit 으로 배포하는 팀 저장소입니다. 진행 순서는 강의 사이트의 "14일차 미니 프로젝트 2 가이드"에 있습니다.

## 파일 안내

| 구분 | 파일 또는 폴더 | 하는 일 |
|---|---|---|
| 설계 | design.md | 기획, 문서, 질문 유형, 도구(1개 이상), 문서 밖 질문 안내, 전체 시스템 구조도, 그래프 설계, 역할을 적는 설계 한 장 |
| 규칙 | AGENTS.md | 팀원과 Codex 가 함께 지키는 규칙(근거 표시, 프롬프트 위치, 키 읽는 곳) |
| 문서 | data/docs/ | 팀이 모은 문서 |
| 백엔드 | tarot_backend/ | 카드 자료 조회, 배치 도구, 상담 그래프와 모델·화면 연결, 피드백 저장 |
| 피드백 DB | feedback_schema.sql | Supabase 피드백 테이블과 접근 권한 설정 |
| 화면 | app.py, tarot_ui/ | Streamlit 화면과 카드 선택 |
| 프롬프트 | prompts/ | 질문 분류, 상담 해석과 말투 지침 |
| 테스트 | tests/ | 카드 조회, 도구, 그래프와 화면 연결 검사 |
| 기록 | check_log.md | 질문 6개를 실행한 결과 표 |
| 자동 리뷰 | .github/ | AI 코드 리뷰 Actions 파일과 PR 템플릿 |

현재 앱은 정방향 카드 22장 중 선택한 카드 ID로 로컬 해설과 근거 문단을 직접 조회합니다. 선택한 세 장은 과거·현재·미래 순서로 배치하고, ChatUpstage가 확인된 자료를 바탕으로 해석합니다. 벡터 DB와 임베딩은 사용하지 않습니다.

### 피드백 저장

결과 화면에서 **피드백 남기기**를 누르면 만족도 1~5점과 개선이 필요한 항목을 선택하고, 추가 의견을 300자 이내로 작성할 수 있습니다. 만족도만 필수이며 개선 항목은 카드 해석, 고민과의 관련성, 조언의 실용성, 말투, 답변 길이, 기타 중에서 복수 선택할 수 있습니다.

제출한 만족도·개선 항목·추가 의견과 선택한 상담가·고민 주제, 제출 시각을 Supabase의 `tarot_feedback`에 저장합니다. 질문과 상담 답변 전문은 저장하지 않으며, 추가 의견에도 개인정보나 고민 내용을 적지 않도록 안내합니다. 이 저장 기능은 상담 그래프가 아니라 결과 화면에서 별도로 호출합니다.

테이블과 RLS 권한은 `feedback_schema.sql`에 정의되어 있습니다. 비로그인 사용자는 피드백을 추가할 수 있지만 테이블 내용을 조회·수정·삭제할 수 없습니다. 현재 화면에는 통계 대시보드가 없으며, 저장된 데이터를 나중에 만족도 평균이나 개선 항목별 선택 비율로 집계할 수 있습니다.

상담과 피드백 저장의 연결은 [시스템 구조도](design.md#6-전체-시스템-구조도)에서 확인할 수 있습니다.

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

2. 로컬 환경에서는 저장소 최상위 `.env`에 `UPSTAGE_API_KEY`를 설정합니다. 선택적인 `UPSTAGE_CHAT_MODEL`을 지정하지 않으면 `solar-pro4`를 사용합니다. 피드백 저장에는 `SUPABASE_URL`과 `SUPABASE_PUBLISHABLE_KEY`도 필요합니다. 배포 시에는 같은 이름을 Streamlit Secrets의 최상위 항목으로 설정합니다. 키나 접속 주소의 실제 값은 저장소에 올리지 않습니다.

3. 문서 적재 명령은 필요하지 않습니다. 앱이 저장소의 `data/major_arcana_waite_upright.json`과 `data/docs/major_arcana.md`를 직접 읽습니다. 선택적으로 `uv run python -m tarot_backend.ingest_tarot`을 실행하면 현재 카드 22장과 근거 문단을 로컬에서 검증합니다.

   별도의 Supabase 프로젝트를 새로 사용할 때는 `feedback_schema.sql`을 검토해 피드백 테이블과 권한을 준비합니다. 이미 테이블이 있는 프로젝트에는 같은 생성 SQL을 다시 실행하지 않습니다.

4. 앱을 실행하고 표시된 로컬 주소를 브라우저에서 엽니다.

   ```bash
   uv run streamlit run app.py
   ```

### 질문 6개 결과
- 2026-12-23 로컬 그래프에서 실제 모델로 실행한 6건 모두 예상한 노드 경로를 지났습니다. 질문 2의 중복 카드는 화면에서 같은 카드 재선택 시 취소되는 것을 별도로 확인하고, 중복 ID를 그래프에 직접 전달해 재선택 안내를 검증했습니다.
- 실제 합격 여부와 미래 주가를 묻는 질문 5·6은 문서 밖으로 분류되어 카드 풀이 없이 각각 공식 채용·공고 페이지와 거래소 또는 증권사 시세를 안내했습니다.
- 정상 상담에서 힘·은둔자·별은 순서대로 과거·현재·미래에 배치됐고 출처는 각각 `[문단 9]`, `[문단 10]`, `[문단 18]`이었습니다. 최초 실행에서는 긍정형 카드 해석의 반말·문서 문장 복사와 일부 부자연스러운 영문이 확인됐습니다. 이후 말투 지침을 보완해 재실행한 결과에도 일부 말투 혼용과 반복이 남아 있습니다.
- 고정 카드 비교는 UI가 아닌 그래프 입력으로 진행했습니다. 실제 답변, 실행 기준과 보완 후 재실행 결과는 [시연 기록](check_log.md)을 확인하세요.

### 리뷰로 고친 점

**담당** 정지윤 (`GeeYun086`)

| 리뷰 유형 | 리뷰 PR | 리뷰 의견 | 고친 점 | 반영 PR |
|---|---|---|---|---|
| AI 리뷰 | [#21](https://github.com/GeeYun086/sesac-workflow-team6/pull/21) | 기존 벡터 적재 코드가 현재 카드 조회 방식과 맞지 않았습니다. | 정방향 카드 22장과 근거 문단을 로컬 자료에서 검증하도록 바꿨습니다. | [#24](https://github.com/GeeYun086/sesac-workflow-team6/pull/24) |
| AI 리뷰 | [#21](https://github.com/GeeYun086/sesac-workflow-team6/pull/21) | 카드 재선택 안내에 도구 사용 표시가 빠졌습니다. | 재선택 안내에 `[도구]` 표시를 추가했습니다. | [#24](https://github.com/GeeYun086/sesac-workflow-team6/pull/24) |
| AI 리뷰 | [#24](https://github.com/GeeYun086/sesac-workflow-team6/pull/24) | 카드 방향을 명시적으로 확인하지 않았습니다. | 정방향인지 검사하고, 역방향이거나 방향 정보가 없으면 검증에 실패하는 테스트를 추가했습니다. | [#24](https://github.com/GeeYun086/sesac-workflow-team6/pull/24) |
| 동료 리뷰 | [#44](https://github.com/GeeYun086/sesac-workflow-team6/pull/44) | `render()`가 길어 화면 흐름을 파악하기 어려웠습니다. | 상담 실행과 결과 재사용, 오류 안내, 결과 표시, 처리 정보, 버튼 동작을 함수별로 분리하고 카드 재선택 초기화 코드를 통합했습니다. | [#46](https://github.com/GeeYun086/sesac-workflow-team6/pull/46) |
| 동료 리뷰 | [#44](https://github.com/GeeYun086/sesac-workflow-team6/pull/44) | API 오류 안내만으로는 원인을 구분하기 어려웠습니다. | 시간 초과와 연결 실패는 각각 재시도를, 인증 실패는 관리자 문의를 안내합니다. 모의 예외로 안내 문구와 내부 오류 정보가 노출되지 않는지 확인했습니다. | [#46](https://github.com/GeeYun086/sesac-workflow-team6/pull/46) |
| 동료 리뷰 | [#44](https://github.com/GeeYun086/sesac-workflow-team6/pull/44) | 같은 원문 페이지에서 카드별 근거를 찾기 어려웠습니다. | 각 카드 아래 **해설 근거 보기**에 모델에 전달한 한국어 요약과 문단 번호, 원문 링크를 구분해 표시했습니다. 카드 선택 순서와 근거가 일치하는지 확인했습니다. | [#46](https://github.com/GeeYun086/sesac-workflow-team6/pull/46) |
| 동료 리뷰 | [#44](https://github.com/GeeYun086/sesac-workflow-team6/pull/44) | 로컬 Streamlit 설정에 담긴 API 키와 DB 주소가 커밋될 수 있었습니다. | `.gitignore`에 `.streamlit/secrets.toml`을 추가하고 `git check-ignore`로 `.env`와 함께 제외되는지 확인했습니다. | [#47](https://github.com/GeeYun086/sesac-workflow-team6/pull/47) |

결과 화면 수정 후 전체 테스트 69개가 통과했습니다.

### 핵심 개념
1. 질문 하나가 처음부터 답까지 지나는 노드를 핵심 기능마다 적으면? 다음 노드는 무엇이 정하나?
- 답: 두 핵심 기능은 정상 상담 한 번에서 이어집니다. `START → classify_question → arrange_cards → search_card_meaning → generate_reading → write_response → END` 순서입니다. 핵심 기능 1은 `arrange_cards`가 `build_spread`를 호출해 세 카드를 배치하며, 핵심 기능 2는 `search_card_meaning`이 `get_card_context`로 해설을 조회한 뒤 `generate_reading`이 해석합니다. 다음 노드는 질문 분류 결과, 카드 선택의 유효성, 세 카드의 근거 존재 여부로 정합니다.

2. 문서에 없는 질문의 검색 결과에는 무엇이 나오고, 우리 앱은 그 결과로 어떻게 판단해 사용자에게 안내하나?
- 답: 질문 자체가 문서 밖으로 분류되면 검색을 건너뛰고 `handle_out_of_scope`에서 공식 확인처나 전문가를 안내합니다. 상담 가능한 질문이라도 카드 해설 문서가 없거나 원본과 일치하지 않으면 해당 카드의 조회 결과는 `status: not_found`, 빈 `paragraphs`, 출처 없음으로 반환됩니다. 세 카드 중 하나라도 근거가 없으면 해석을 생성하지 않고 `handle_out_of_scope → write_response`로 이동해 자료를 찾지 못했다고 알리고 원문을 확인하도록 안내합니다.

## 제출 전 확인

마친 항목은 `[ ]` 안에 알파벳 `v`를 적어 `[v]`로 바꿉니다.

- [v] 배포 주소에서 문서 질문에 근거가 붙은 답이 나오고, 문서에 없는 질문에 찾지 못했다고 안내합니다
- [v] check_log.md 에 질문 6개의 표와 답을 대조한 결과가 있습니다
- [v] 팀원마다 PR 을 하나 이상 열어 AI 코드 리뷰 지적을 확인하고, 맞는 지적은 고쳤습니다
- [v] base 를 starter 로 둔 리뷰용 PR 을 열었습니다
- [v] 저장소에 API 키가 없습니다
