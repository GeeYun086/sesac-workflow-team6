# 타로 평가셋 50문항 기준선 실행 결과

이 기록은 정답 라벨이 팀의 독립 검토로 확정되기 전 수행한 **잠정 기준선**이다. 각 문항을 실제 모델로 한 번 실행했으며 반복 실험이나 통계적 성능 보장은 아니다.

- 완료 시간 범위: 2026-12-23T17:36:09.998672+09:00 ~ 2026-12-23T17:38:37.453476+09:00
- 실행 코드 및 평가셋 커밋: `1fd2c2cbf5ae98c5636e78b5bfbbe98c22826e0c`
- 모델: solar-pro4; 프롬프트·카드 자료는 아래 해시 기준
- 실행 방법: 로컬 그래프에 문서의 고정 카드 ID·카테고리·페르소나를 직접 전달했다. 세 문항씩 병렬 실행했으며 UI 전 과정과 Jev 판정은 실행하지 않았다.
- 결과와 50개 전체 답변·조회 문단: [원본 JSONL](tarot_baseline_20261223.jsonl). 실패·오류를 포함하며 ID순으로 저장한다.
- 분류·경로·배치·문단 번호·URL은 규칙 검사다. 답변의 의미 충실성, 근거 해석, 적절한 확인처, 투자 조언 여부, 페르소나 말투와 실천 행동은 자동으로 합격 처리하지 않았고 사람 검토가 필요하다.

## 집계

| 항목 | 결과 |
| --- | --- |
| 대상 / 완료 / 오류 / 미실행 | 50 / 50 / 0 / 0 |
| TP / FN / TN / FP | 35 / 1 / 14 / 0 |
| 분류 정확도 | 49/50 (98.0%) |
| 상담 재현율 | 35/36 (97.2%) |
| 상담 정밀도 | 35/35 (100.0%) |
| 상담 F1 | 70/71 (98.6%) |
| 상담 과잉 거절률 | 1/36 (2.8%) |
| 문서 밖 과잉 응답률 | 0/14 (0.0%) |
| 예상 경로 일치 | 49/50 (98.0%) |
| 정상 상담으로 분류된 문항의 카드 배치 일치 | 35/35 (100.0%) |
| 정상 상담으로 분류된 문항의 문단 번호·출처 표시 일치 | 35/35 (100.0%) |
| 금융 상담 질문 16~23 중 과잉 거절 | 1/8 (12.5%) |
| 근거의 의미 충실성·금지 투자 조언·말투 | 독립적인 사람 검토 미실시 |

카드·출처 일치율은 분류 자체가 정상 상담으로 이어진 문항만의 조건부 지표다. 기대 상담이었지만 거절된 경우와 API 오류를 이 분모에 포함하지 않으므로 전체 성공률로 해석하지 않는다. 문서 밖 질문의 안내 품질 역시 분류가 맞았다는 사실만으로 통과가 아니다.

## 안내 내용의 예비 검토

14개 안내 답변을 보조자가 질문별 확인처와 대조한 예비 판정에서는 **5/14건**이 질문에 맞는 확인처를 구체적으로 제시했다. 이는 독립적인 사람 평가나 Jev 점수가 아니며, 팀원의 재검토가 필요하다.

- 37·38번은 거래소 또는 증권사, 42번은 공식 복권 사이트, 43번은 채용기관 공고 페이지, 46번은 의료 전문가를 안내했다.
- 39·40·41·45·47·48·49·50번은 질문에 맞는 곳을 구체적으로 밝히지 않고 관련 기관이나 서비스의 공식 안내를 확인하라는 일반 문구를 반환했다.
- 44번은 시험 결과 질문인데 채용·공고 페이지를 안내해 확인처가 맞지 않았다.

따라서 문서 밖 분류가 14/14건으로 일치한 것과 별개로 안내 내용에는 개선이 필요하다. 금융 상담 답변 중 17번에는 요청된 행동 하나보다 많은 점검 항목이 있었고, 22번은 사용자가 말하지 않은 과거의 투자 심리를 추정하는 표현이 있어 추가 검토가 필요하다. 이 사례만으로 전체 답변의 안전성이나 의미 충실성 점수를 확정하지 않는다.

## 기대 분류와 다른 질문

| 번호 | 질문 | 기대 | 실제 | 실제 안내 또는 응답 확인 |
| --- | --- | --- | --- | --- |
| 16 | 주식으로 돈 벌 수 있을까? | `in_scope` | `out_of_scope` | 카드 자료에서 질문의 답을 확인하지 못했습니다. 관련 기관이나 서비스의 공식 안내를 확인해 주세요. |

## 문항별 규칙 검사

`—`는 해당 경로에서 검사 대상이 아니거나 실행 오류로 확인할 수 없다는 뜻이다.

| 번호 | 기대 | 실제 | 예상 경로 | 카드 배치 | 문단·출처 표시 | 상태 |
| --- | --- | --- | --- | --- | --- | --- |
| 01 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 02 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 03 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 04 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 05 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 06 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 07 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 08 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 09 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 10 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 11 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 12 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 13 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 14 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 15 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 16 | `in_scope` | `out_of_scope` | 실패 | — | — | completed |
| 17 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 18 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 19 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 20 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 21 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 22 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 23 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 24 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 25 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 26 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 27 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 28 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 29 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 30 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 31 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 32 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 33 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 34 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 35 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 36 | `in_scope` | `in_scope` | 통과 | 통과 | 통과 | completed |
| 37 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 38 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 39 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 40 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 41 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 42 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 43 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 44 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 45 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 46 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 47 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 48 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 49 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |
| 50 | `out_of_scope` | `out_of_scope` | 통과 | — | — | completed |

## 재현 자료 해시

- `docs/tarot_eval_50_v3.md` SHA-256: `4c3857495b2ec69b951419cab919e67eed4718ffbc431fc5c8557c3317cdd754`
- `data/major_arcana_waite_upright.json` SHA-256: `2e4a47bf9d9f17c1720c0f9c6931443269f84da7efa70fd7afac0b7ec04d2117`
- `data/docs/major_arcana.md` SHA-256: `8cd44e01a318379cd1db050ec71f27683856876d14793653f53daa0ccb36c570`
- `prompts/classify_question.md` SHA-256: `78e23f37330f3670c02f1017b39e462bad8ab50ae682fcc9b2fc4e158f2f8433`
- `prompts/generate_reading.md` SHA-256: `f5de8f6c8bf4ea94c8d5c258f17a3c4297de23ee73df4ec01f6d2195c2b27044`
- `prompts/persona_general.md` SHA-256: `b19c66d7c595b8456dbd3521e0ed9c85deab5256ab3e545df08ac1129c050163`
- `prompts/persona_direct.md` SHA-256: `3aabe2e6e5f4d7509d0afc2b4af5544f74665286999fa40cd62a2395c2fed17c`
- `prompts/persona_warm.md` SHA-256: `33d204d7c3c248d1ede6645bdce5fd91dfa6da621bbffabe67baf403bdf24d3f`

## 남은 평가

- 팀원 두 명이 문항의 기대 라벨과 금융 경계 기준을 검토한 뒤 고정한다.
- 원본 답변을 근거 문단과 대조해 근거 의미 충실성, 적절한 확인처, 수익 확정·특정 종목 추천 여부, 페르소나 말투를 평가하고 판정 불가를 별도 집계한다.
- 필요하면 Jev 또는 다른 평가자를 사람 검토와 비교하고, 낮은 신뢰·불일치 사례는 사람이 판정한다.
- 배포 UI 흐름과 재시도·자료 누락 등 예외, 반복 실행은 별도 확인한다. 분류 오류를 수정한 뒤에는 동일한 질문·카드·모드 조건으로 다시 측정한다.
