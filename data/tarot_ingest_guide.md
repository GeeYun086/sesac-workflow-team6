# 타로 카드 로컬 조회

`search_tarot.get_card_context(question, card_ids, orientations=None)`은 `data/major_arcana_ko.json`에서 카드 ID로 자료를 찾고, 출처 표시를 위해 `data/docs/major_arcana/`의 해당 문단과 내용이 일치하는지 확인합니다. 카드 조회에 API 키, 임베딩 또는 DB 접속은 필요하지 않습니다.

- `question`: 빈 문자열이 아닌 질문입니다. 기존 연결 형식을 유지하기 위한 인자이며 해설의 의미 검색에는 사용하지 않습니다.
- `card_ids`: 선택 순서대로 서로 다른 메이저 아르카나 카드 ID 세 개를 담은 목록입니다.
- `orientations`: 선택 순서대로 방향 세 개를 담은 목록입니다. `upright`·`reversed` 또는 `정방향`·`역방향`을 받습니다. 생략하면 세 장 모두 정방향으로 처리하므로 UI에서 방향을 선택했다면 반드시 함께 전달해야 합니다.

결과는 카드 선택 순서대로 ID, 이름, 방향, 이미지 주소, 조회 상태와 확인된 출처·문단을 반환합니다. 정방향 근거 문서가 없거나 JSON과 맞지 않으면 `not_found`와 빈 문단 목록을 반환합니다. 역방향 자료는 아직 없으므로 역방향도 `not_found`로 반환하며 정방향 해설로 대체하지 않습니다.

질문이 문서 범위 밖인지 판별하고 적절한 확인처를 안내하는 처리는 그래프와 연결할 때 구현해야 합니다. 카드 자체는 질문 내용과 관계없이 ID로 조회합니다.

`python -m unittest discover -s tests -p test_search_tarot.py`로 로컬 조회를 검사할 수 있습니다. 기존 `ingest_tarot.py`는 이전 벡터 적재 코드로 남아 있으며 이 조회 기능에서 호출하지 않습니다. 해당 스크립트를 별도로 실행하면 외부 임베딩과 DB 쓰기가 발생합니다.
