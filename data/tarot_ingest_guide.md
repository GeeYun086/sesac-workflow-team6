# 타로 카드 로컬 조회

`search_tarot.get_card_context(question, card_ids)`는 `data/major_arcana_waite_upright.json`에서 카드 ID로 웨이트 원전의 정방향 해설을 찾고, 출처 표시를 위해 `data/docs/major_arcana.md`의 해당 문단과 내용이 일치하는지 확인합니다. 카드 조회에 API 키, 임베딩 또는 DB 접속은 필요하지 않습니다.

- `question`: 빈 문자열이 아닌 질문입니다. 기존 연결 형식을 유지하기 위한 인자이며 해설의 의미 검색에는 사용하지 않습니다.
- `card_ids`: 선택 순서대로 서로 다른 메이저 아르카나 카드 ID 세 개를 담은 목록입니다.

결과는 카드 선택 순서대로 ID, 이름, 정방향, 이미지 주소, 조회 상태와 확인된 출처·문단을 반환합니다. 근거 문서가 없거나 JSON과 맞지 않으면 `not_found`와 빈 문단 목록을 반환합니다.

질문이 문서 범위 밖인지 판별하고 확인처를 안내하는 처리는 상담 그래프에서 수행합니다. 카드 자체는 질문 내용과 관계없이 ID로 조회합니다.

`uv run python -m tarot_backend.ingest_tarot`으로 현재 로컬 자료 22장과 근거 문단을 검증할 수 있습니다. 이 명령은 외부 임베딩이나 DB 저장을 수행하지 않습니다. `python -m unittest discover -s tests -p test_search_tarot.py`로 로컬 조회 테스트도 실행할 수 있습니다.
