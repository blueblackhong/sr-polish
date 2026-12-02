# 검수를 거친 최종안을 골라 원고 사본의 자동 열(윤문 결과·근거·처리 상태·형태)에 채운다
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

from openpyxl import load_workbook

SHEET = "원고"
AUTO = ["윤문 결과", "근거", "처리 상태", "형태"]
HUMAN = "[사람 결정 필요]"


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def by_id(paths):
    d = {}
    for p in paths:
        for r in read_jsonl(p):
            d[r["id"]] = r
    return d


def sha256(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def out_path(src):
    base = src.with_name(f"{src.stem}_윤문결과.xlsx")
    n = 2
    while base.exists():
        base = src.with_name(f"{src.stem}_윤문결과_{n}.xlsx")
        n += 1
    return base


def main():
    if len(sys.argv) != 3:
        print("사용법: write_output.py <원고.xlsx> <작업폴더>")
        sys.exit(1)
    src, work = Path(sys.argv[1]), Path(sys.argv[2])
    b = work / "batches"
    rows = read_jsonl(work / "rows.jsonl")
    skip = by_id([work / "pre_skip.jsonl"])
    polish = by_id(sorted(b.glob("batch_[0-9][0-9].jsonl")))
    review = by_id(sorted(b.glob("review_[0-9][0-9].jsonl")))
    retry = by_id(sorted(b.glob("retry_[0-9][0-9].jsonl")))
    review2 = by_id(sorted(b.glob("review_retry_[0-9][0-9].jsonl")))
    nums = json.loads((work / "number_check.json").read_text(encoding="utf-8")) \
        if (work / "number_check.json").exists() else {}

    final, missing = {}, []
    for r in rows:
        rid, src_text = r["id"], r["원문"]
        if rid in skip:
            s = skip[rid]
            final[rid] = {**s, "근거": f"{s['근거']} · 검수 통과 · 숫자 대상 아님"}
            continue
        picked = None
        for p, v, kind in ((polish, review, "batch"), (retry, review2, "retry")):
            if rid in p and rid in v:
                num_ok = not nums.get(kind, {}).get(rid, {}).get("문제")
                if v[rid]["판정"] in ("통과", "보류") and num_ok:
                    picked = (p[rid], v[rid]["판정"], "일치" if p[rid]["처리 상태"] != "대상 아님" else "대상 아님")
                    break
        if picked:
            o, verdict, num = picked
            final[rid] = {**o, "근거": f"{o['근거']} · 검수 {verdict} · 숫자 {num}"}
        elif rid in polish:
            last = review2.get(rid) or review.get(rid) or {}
            reason = last.get("이유", "") or "검수 결과 없음"
            prob = (nums.get("retry", {}).get(rid) or nums.get("batch", {}).get(rid) or {}).get("문제", [])
            why = "; ".join(prob) or reason
            final[rid] = {"형태": polish[rid].get("형태", ""), "처리 상태": HUMAN, "윤문 결과": src_text,
                          "근거": f"검수 2회 불통과: {why[:110]}"}
        else:
            missing.append(rid)

    if missing:
        print(f"윤문 결과가 없는 행 {len(missing)}개: {missing[:10]}. 남은 묶음을 먼저 처리하세요.")
        sys.exit(1)

    before = (work / "input_hash.txt").read_text(encoding="utf-8").strip()
    if sha256(src) != before:
        print("원고 파일이 처리 도중 바뀌었습니다. 결과를 쓰지 않습니다.")
        sys.exit(1)

    wb = load_workbook(src)
    ws = wb[SHEET]
    header = [c.value for c in ws[1]]
    col = {h: header.index(h) + 1 for h in AUTO if h in header}
    lacks = [h for h in AUTO if h not in col]
    if lacks:
        print(f"자동 열 머리글이 없습니다: {lacks}")
        sys.exit(1)
    for r in rows:
        f = final[r["id"]]
        for h in AUTO:
            ws.cell(r["행"], col[h], f.get(h, ""))
    dst = out_path(src)
    wb.save(dst)

    if sha256(src) != before:
        print("경고: 원고 해시가 달라졌습니다.")
        sys.exit(1)
    cnt = Counter(f["처리 상태"] for f in final.values())
    print(f"결과 파일: {dst}")
    print("처리 상태별: " + " · ".join(f"{k} {v}" for k, v in cnt.most_common()))
    print("원고 원본: 변경 없음(해시 일치)")


if __name__ == "__main__":
    main()
