# 원고 xlsx를 읽어 행 목록과 20행 묶음을 만들고, 이미 끝난 묶음은 건너뛴다(이어 돌리기)
import hashlib
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from openpyxl import load_workbook

SHEET = "원고"
NEED = ["ID", "장", "절", "소제목", "원문"]
BATCH = 20
SKIP_RE = re.compile(r"^[\s\d.,%()\[\]+\-–~/:·*]*$")  # 숫자·기호만 있는 셀


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def write_jsonl(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def main():
    if len(sys.argv) != 3:
        print("사용법: read_input.py <원고.xlsx> <작업폴더>")
        sys.exit(1)
    src, work = Path(sys.argv[1]), Path(sys.argv[2])
    if not src.is_file():
        print(f"원고 파일이 없습니다: {src}")
        sys.exit(1)

    wb = load_workbook(src, read_only=True, data_only=True)
    if SHEET not in wb.sheetnames:
        print(f"'{SHEET}' 시트가 없습니다. 시트 목록: {wb.sheetnames}")
        sys.exit(1)
    ws = wb[SHEET]
    header = [c.value for c in next(ws.iter_rows(min_row=1, max_row=1))]
    missing = [h for h in NEED if h not in header]
    if missing:
        print(f"머리글이 빠졌습니다: {missing}. 양식은 '/sr-polish 양식'으로 받을 수 있습니다.")
        sys.exit(1)
    col = {h: header.index(h) for h in NEED}

    work.mkdir(parents=True, exist_ok=True)
    (work / "batches").mkdir(exist_ok=True)
    (work / "input_hash.txt").write_text(sha256(src), encoding="utf-8")

    rows, skips, targets = [], [], []
    for r_idx, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
        vals = {h: ("" if row[col[h]] is None else str(row[col[h]])) for h in NEED}
        if not any(vals.values()):
            continue
        rid = vals["ID"] or f"ROW-{r_idx}"
        item = {"id": rid, "행": r_idx, "장": vals["장"], "절": vals["절"],
                "소제목": vals["소제목"], "원문": vals["원문"]}
        rows.append(item)
        if SKIP_RE.match(vals["원문"]):
            skips.append({"id": rid, "형태": "대상 아님", "처리 상태": "대상 아님",
                          "윤문 결과": "", "근거": "§2 대상 아님(빈칸·숫자·기호만)"})
        else:
            targets.append(item)
    wb.close()

    ids = [r["id"] for r in rows]
    dup = sorted({i for i in ids if ids.count(i) > 1})
    if dup:
        print(f"ID가 겹칩니다: {dup}. 원고의 ID를 고친 뒤 다시 실행하세요.")
        sys.exit(1)

    write_jsonl(work / "rows.jsonl", rows)
    write_jsonl(work / "pre_skip.jsonl", skips)

    remaining = []
    for n, start in enumerate(range(0, len(targets), BATCH), start=1):
        name = f"batch_{n:02d}"
        write_jsonl(work / "batches" / f"{name}_input.jsonl", targets[start:start + BATCH])
        if not (work / "batches" / f"{name}.jsonl").exists():
            remaining.append(n)

    total = (len(targets) + BATCH - 1) // BATCH
    print(f"전체 {len(rows)}행 · 대상 아님(사전) {len(skips)}행 · 윤문 대상 {len(targets)}행")
    print(f"묶음 {total}개 · 남은 묶음 {len(remaining)}개: {remaining}")


if __name__ == "__main__":
    main()
