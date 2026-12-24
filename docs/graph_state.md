# 타로 상담 그래프 초기 상태

`tarot_backend.tarot_state.create_initial_state(persona, category, question, card_ids)`는 화면에서 받은 페르소나, 고민 주제, 질문, 선택 순서대로 정리한 카드 ID 목록을 그래프 초기 상태로 만듭니다. 카드 ID는 `the-star`처럼 로컬 카드 데이터의 `card_id`를 사용합니다.

카드는 모두 정방향이므로 각 카드에 `orientation: "upright"`를 기록합니다. 화면의 섞인 위치가 아닌 카드 고유 ID를 사용해 선택 순서를 유지합니다. 역방향을 정방향으로 자동 변환하지 않습니다.

상태에는 입력 외에도 분류 결과, 카드 배치, 조회한 문서, 도구 결과, 해석, 답변, 방문 노드와 사용 도구 목록이 있습니다. 처음에는 처리 결과를 빈 문자열이나 빈 목록으로 둡니다.

페르소나·고민 주제·질문이 비었거나 카드 ID 목록 형식이 잘못되면 입력 오류를 반환합니다. 카드 수, 중복과 유효한 카드 ID인지는 `tarot_tools.build_spread(selected_cards)`가 검증합니다. 도구는 카드 선택 순서대로 과거·현재·미래 위치, 카드 ID, 한국어 이름과 정방향을 반환합니다. 선택 오류는 `ValueError`로 돌려주며, 카드 데이터 파일 오류는 선택 오류로 바꾸지 않습니다.

## 그래프와 모델 연결

`tarot_graph.create_tarot_graph(classifier, reading_provider, guidance_provider)`는 질문 분류와 카드 해석 기능을 받아 그래프를 만듭니다. `classifier`는 상태를 받아 `in_scope` 또는 `out_of_scope`를 반환하고, 해석 기능은 상태를 받아 문자열을 반환합니다. 안내 기능을 생략하면 `design.md` 5번에 정리한 기본 안내를 사용합니다. 별도 안내 기능을 전달할 경우 `question_type`과 `documents`로 외부 확인 질문과 카드 자료 누락을 구분할 수 있습니다.

`tarot_models.create_upstage_model(model_name)`으로 모델을 만들고, `create_model_providers(model, classification_prompt, reading_prompt, persona_prompts)`에 마크다운 파일 경로를 전달하면 분류와 해석 기능을 얻습니다. 프롬프트는 `prompts` 폴더에 있으며 `tarot_ui_bridge`가 `AGENTS.md`의 상담 유형을 선택 이름 및 말투 파일에 연결합니다. 모델은 기본적으로 `solar-pro4`를 사용하고 필요하면 `UPSTAGE_CHAT_MODEL` 환경 변수로 지정할 수 있습니다.

결과 화면은 질문과 선택한 세 카드로 그래프를 실행하고, 같은 상담의 화면 재실행에는 세션에 저장된 결과를 사용합니다. 다시 뽑거나 처음으로 이동하면 이전 결과를 지웁니다. 카드 자료는 웨이트 원문의 정방향 해설을 요약한 `data/docs/major_arcana.md`의 22개 문단을 사용하며 카드 ID로 직접 조회합니다.

그래프는 정상 해석에서 카드 배치에 `[도구]`를 붙이고 각 카드의 근거 문단과 출처를 답변에 덧붙입니다. 조회 결과의 카드 ID와 순서, 정방향 여부, 출처와 문단을 확인한 뒤에만 해석으로 진행합니다. 자료가 없다는 정상적인 조회 결과는 문서 밖 안내로 보내고, 조회 결과의 형식 오류나 모델 호출·자료 파일 오류는 호출자에게 전달합니다. 그래프 결과의 `visited`와 `used_tools`를 화면에 표시할 수 있습니다.
