# 윤문 결과의 숫자·개조식 항목 수·근거 길이를 원문과 대조해 number_check.json에 쓴다
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")

NUM = re.compile(r"\d[\d,.]*%?")
BULLET = re.compile(r"^\s*([-·•※▪○■]|[①-⑳]|[❶-❿]|\d+\.|[가-하]\.)", re.M)
MAX_REASON = 150


def read_jsonl(path):
    if not path.exists():
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def check(src, out):
    res = out.get("윤문 결과", "")
    if out.get("처리 상태") == "대상 아님":
        return {"숫자": "대상 아님", "항목": "-", "근거길이": len(out.get("근거", "")), "문제": []}
    a, b = sorted(NUM.findall(src)), sorted(NUM.findall(res))
    na, nb = len(BULLET.findall(src)), len(BULLET.findall(res))
    problems = []
    if a != b:
        problems.append(f"숫자 불일치 원문{a} 결과{b}")
    if na != nb:
        problems.append(f"항목 수 {na}→{nb}")
    if len(out.get("근거", "")) > MAX_REASON:
        problems.append(f"근거 {len(out['근거'])}자")
    return {"숫자": "일치" if a == b else "불일치", "항목": f"{na}->{nb}",
            "근거길이": len(out.get("근거", "")), "문제": problems}


def main():
    if len(sys.argv) != 2:
        print("사용법: check_numbers.py <작업폴더>")
        sys.exit(1)
    work = Path(sys.argv[1])
    src = {r["id"]: r["원문"] for r in read_jsonl(work / "rows.jsonl")}
    result, bad = {}, 0
    for kind in ("batch", "retry"):
        for f in sorted((work / "batches").glob(f"{kind}_[0-9][0-9].jsonl")):
            for out in read_jsonl(f):
                if out["id"] not in src:
                    print(f"{f.name}: 원고에 없는 id {out['id']}")
                    bad += 1
                    continue
                c = check(src[out["id"]], out)
                result.setdefault(kind, {})[out["id"]] = c
                bad += bool(c["문제"])
    with open(work / "number_check.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    checked = sum(len(v) for v in result.values())
    print(f"대조 {checked}행 · 문제 있는 행 {bad}개")
    for kind, rows in result.items():
        for rid, c in rows.items():
            if c["문제"]:
                print(f"  [{kind}] {rid}: {'; '.join(c['문제'])}")


if __name__ == "__main__":
    main()
