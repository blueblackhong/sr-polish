---
name: sr-polish
description: OCI홀딩스 SR(지속가능경영보고서) 원고 xlsx를 사내 스타일 가이드에 맞춰 윤문한다. 원문 옆 열에 윤문 결과·근거·처리 상태·형태를 채운 결과 파일을 만든다. "SR 원고 윤문해 줘", "문체 다듬어 줘", "스타일 가이드대로 고쳐 줘", 입력 양식이나 자가 시험을 요청할 때 쓴다. v2026.12.02
argument-hint: "[원고.xlsx | 양식 | 시험]"
allowed-tools: Bash(python "${CLAUDE_SKILL_DIR}/scripts/check_env.py" *), Bash(python "${CLAUDE_SKILL_DIR}/scripts/read_input.py" *), Bash(python "${CLAUDE_SKILL_DIR}/scripts/check_numbers.py" *), Bash(python "${CLAUDE_SKILL_DIR}/scripts/write_output.py" *)
---

# sr-polish — SR 원고 윤문

이 Skill 폴더: `${CLAUDE_SKILL_DIR}` (아래 경로는 모두 이 폴더 기준)
받은 인자: `$ARGUMENTS`

## 1. 상황 판단

첫 인자 `$0`로 모드를 고른다.

| 인자 | 모드 |
|---|---|
| `.xlsx`로 끝남 | **윤문**. 경로에 공백이 있으면 `$ARGUMENTS` 전체를 경로로 본다. 경로는 지금 작업 폴더 기준이다 |
| `양식` | **양식 복사**. `template/SR원고_입력양식.xlsx`를 작업 폴더에 복사한다. 같은 이름이 있으면 `SR원고_입력양식_2.xlsx`처럼 번호를 붙인다. 덮어쓰지 않는다 |
| `시험` | **자가 시험**. `tests/input.xlsx`를 작업 폴더의 `sr-polish_시험/` 폴더에 복사하고 그 파일로 윤문 모드를 돌린 뒤, `tests/expected.md`와 비교해 다른 점만 보고한다 |
| 없음·그 밖 | 세 명령(`/sr-polish 원고.xlsx`, `/sr-polish 양식`, `/sr-polish 시험`)을 안내하고 멈춘다 |

"윤문해 줘"처럼 말로 불렸는데 원고 경로가 없으면 경로를 묻는다.

## 2. 자료 참조

- `references/style_guide.md`: 윤문 기준(내장본). 버전은 2번째 줄 주석에 있다.
- `references/before_after_examples.md`: 고치기 전·후 예시
- `prompts/polish.md`: 윤문 서브에이전트 지시문. `prompts/review.md`: 검수 서브에이전트 지시문
- `scripts/`: 환경 점검, 입력 읽기, 숫자 대조, 결과 쓰기
- 원고 양식 열: 입력 `ID · 장 · 절 · 소제목 · 원문`, 자동 `윤문 결과 · 근거 · 처리 상태 · 형태`, 사람 `사람 확인 · 사람 메모`

지킬 원칙(팀원 PC에는 따로 규칙 파일이 없으므로 여기 적는다)
- 원고 원본 xlsx는 고치지 않는다. 결과는 새 파일에만 쓴다.
- 수치·단위·연도·고유명사는 원문 그대로 둔다. 원문에 없는 사실을 더하지 않는다.
- 표시어는 `근거 미확인` · `[현업 확인 필요]` · `[사람 결정 필요]` 세 개만 쓴다.

## 3. 처리 방식 (윤문 모드)

변수: `SRC`=원고 경로, `WORK`=원고와 같은 폴더의 `<원고이름>_윤문작업/`, `D`=`${CLAUDE_SKILL_DIR}`

1. **환경 점검**: `python "D/scripts/check_env.py"`
   - 종료 코드 2(openpyxl 없음): 사용자에게 `python -m pip install openpyxl==3.1.5` 실행을 묻고, 승인하면 실행한 뒤 다시 점검한다. 거절하면 명령만 안내하고 멈춘다.
   - 종료 코드 3 또는 python 없음: Python 3 설치를 안내하고 멈춘다.
2. **입력 읽기**: `python "D/scripts/read_input.py" "SRC" "WORK"`. 종료 코드 1이면 출력된 이유를 그대로 전하고 멈춘다. 출력의 남은 묶음 번호를 기억한다.
3. **윤문**: 남은 묶음마다 서브에이전트(general-purpose)를 하나씩 띄우고 **동시에** 돌린다. 이 대화 내용은 넘기지 않는다. 각 서브에이전트에게 다음만 준다.
   > 지시문 `D/prompts/polish.md`를 끝까지 읽고 그대로 따른다. 지시문의 "이 Skill 폴더"는 `D`다(`D/references/style_guide.md`, `D/references/before_after_examples.md`). 입력 `WORK/batches/batch_NN_input.jsonl`의 모든 행을 처리해 `WORK/batches/batch_NN.jsonl`에 쓴다. 이 파일 외에는 만들거나 고치지 않는다. 보고는 행 수와 처리 상태별 건수만 한 줄로.
4. **숫자 대조**: `python "D/scripts/check_numbers.py" "WORK"`
5. **검수**: 묶음마다 검수 서브에이전트를 동시에 띄운다. 지시문은 `D/prompts/review.md`다. 입력은 `batch_NN_input.jsonl`(원문)과 `batch_NN.jsonl`(윤문 결과), `WORK/number_check.json`이고, 출력은 `WORK/batches/review_NN.jsonl`이다.
6. **재윤문(1회만)**: 불통과 행이 있는 묶음만 처리한다.
   - 불통과 행과 검수 이유를 넘겨 다시 윤문하고 `retry_NN.jsonl`에 쓴다.
   - `check_numbers.py`를 다시 돌린 뒤 재검수해 `review_retry_NN.jsonl`에 쓴다.
   - 그래도 불통과면 더 돌리지 않는다. `write_output.py`가 원문을 두고 `[사람 결정 필요]`로 적는다.
7. **결과 쓰기**: `python "D/scripts/write_output.py" "SRC" "WORK"`
8. **보고**: 결과 파일 경로, 처리 상태별 건수, 가이드 버전(`references/style_guide.md` 2번째 줄), `[사람 결정 필요]` 행 ID 목록을 짧게 보고한다. 엑셀에서 '처리 상태' 열을 필터하면 확인할 행만 볼 수 있다고 덧붙인다.

중간에 끊겼다가 같은 명령을 다시 실행하면 2단계가 끝난 묶음을 건너뛴다. `review_NN.jsonl`이 이미 있는 묶음은 5단계도 건너뛴다.

## 4. 예외 처리

- 원고 파일이 없거나, '원고' 시트나 머리글이 없거나, ID가 겹치면 2단계에서 이유를 알리고 멈춘다. 양식은 `/sr-polish 양식`으로 받게 안내한다.
- 서브에이전트가 출력 파일을 쓰지 못했거나 행 수가 입력과 다르면, 그 묶음만 한 번 다시 돌린다. 그래도 안 되면 묶음 번호를 보고하고 멈춘다. 이미 끝난 묶음은 지우지 않는다.
- `write_output.py`가 '윤문 결과가 없는 행'을 알리면 빠진 묶음을 처리한 뒤 다시 실행한다.
- 원고 해시가 처리 중에 달라졌으면 결과를 쓰지 않는다. 사용자가 원고를 열어 저장했는지 확인하라고 안내한다.
- 사용량 한도 경고가 뜨면 서브에이전트를 한 번에 하나씩 돌린다.
- 가이드를 고쳤다는 말을 들으면 `references/style_guide.md`를 바꾼 뒤 `/sr-polish 시험`으로 점검하라고 안내한다.
