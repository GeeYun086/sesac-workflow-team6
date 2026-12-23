# 타로 상담 그래프 초기 상태

`tarot_state.create_initial_state(persona, category, question, card_ids)`는 화면에서 받은 페르소나, 고민 주제, 질문, 선택 순서대로 정리한 카드 ID 목록을 그래프 초기 상태로 만듭니다. 카드 ID는 `the-star`처럼 로컬 카드 데이터의 `card_id`를 사용합니다.

카드는 모두 정방향이므로 각 카드에 `orientation: "upright"`를 기록합니다. 화면에서 카드 이름만 받는다면 팀원이 만든 화면과 연결할 때 카드 ID를 전달하도록 맞춰야 합니다. 역방향을 입력하거나 정방향으로 자동 변환하는 기능은 없습니다.

상태에는 입력 외에도 분류 결과, 카드 배치, 조회한 문서, 도구 결과, 해석, 답변, 방문 노드와 사용 도구 목록이 있습니다. 처음에는 처리 결과를 빈 문자열이나 빈 목록으로 둡니다.

페르소나·고민 주제·질문이 비었거나 카드 ID 목록 형식이 잘못되면 입력 오류를 반환합니다. 카드 수, 중복과 유효한 카드 ID인지는 `tarot_tools.build_spread(selected_cards)`가 검증합니다. 도구는 카드 선택 순서대로 과거·현재·미래 위치, 카드 ID, 한국어 이름과 정방향을 반환합니다. 선택 오류는 `ValueError`로 돌려주며, 카드 데이터 파일 오류는 선택 오류로 바꾸지 않습니다.

## 그래프와 모델 연결

`tarot_graph.create_tarot_graph(classifier, reading_provider, guidance_provider)`는 질문 분류와 카드 해석 기능을 받아 그래프를 만듭니다. `classifier`는 상태를 받아 `in_scope` 또는 `out_of_scope`를 반환하고, 해석 기능은 상태를 받아 문자열을 반환합니다. 안내 기능을 생략하면 `design.md` 5번에 정리한 기본 안내를 사용합니다. 별도 안내 기능을 전달할 경우 `question_type`과 `documents`로 외부 확인 질문과 카드 자료 누락을 구분할 수 있습니다.

`tarot_models.create_upstage_model(model_name)`으로 모델을 만들고, `create_model_providers(model, classification_prompt, reading_prompt, persona_prompts)`에 팀원이 만든 마크다운 파일 경로를 전달하면 분류와 해석 기능을 얻습니다. 세 종류의 프롬프트는 `prompts` 폴더 안의 `.md` 파일이어야 하며, `persona_prompts`는 선택 가능한 페르소나 이름을 해당 파일 경로에 연결하는 사전입니다. 파일과 모델 이름은 팀원이 정한 값을 사용합니다.

현재 저장소에는 팀 프롬프트가 없어 실제 프롬프트·모델·화면 연결은 완료되지 않았습니다. 기존 화면이 카드 이름을 제공하면 카드 ID를 전달하도록 UI 담당자와 연결해야 합니다.

그래프는 정상 해석에서 카드 배치에 `[도구]`를 붙이고 각 카드의 근거 문단과 출처를 답변에 덧붙입니다. 조회 결과의 카드 ID와 순서, 정방향 여부, 출처와 문단을 확인한 뒤에만 해석으로 진행합니다. 자료가 없다는 정상적인 조회 결과는 문서 밖 안내로 보내고, 조회 결과의 형식 오류나 모델 호출·자료 파일 오류는 호출자에게 전달합니다. 그래프 결과의 `visited`와 `used_tools`를 화면에 표시할 수 있습니다.
