"""표현 사전(assets/dictionary.json) 관리와 검사.

사용
  dict.py scan <파일...>           사전의 금지 표현을 검사한다. 수정은 에이전트가 문맥을 보고 직접 한다
  dict.py add <대상> <대체[,대체2]> <설명> [--regex]   항목을 등재한다. 같은 대상이 있으면 대체 표현과 설명을 갱신한다
  dict.py list                     등재된 항목을 출력한다

검사 범위: 코드 블록, 인라인 코드, 프론트매터는 제외한다.
항목 형식: {"added": "YYYY-MM-DD HH:MM:SS", "target": "...", "replace": ["..."], "note": "...", "regex": false}
  regex 가 false 이면 문자열 그대로 비교하고, true 이면 target 을 정규식으로 해석한다.
"""
import datetime, json, os, re, sys

DICT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "dictionary.json")
CODE = re.compile(r"(`[^`]*`)")


def load():
    with open(DICT, encoding="utf-8") as f:
        entries = json.load(f)["entries"]
    for e in entries:
        e["_re"] = re.compile(e["target"] if e.get("regex") else re.escape(e["target"]))
    return entries


def save(entries):
    data = {"entries": [{k: v for k, v in e.items() if not k.startswith("_")} for e in entries]}
    with open(DICT, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")


def scan(paths):
    entries, hits = load(), 0
    for path in paths:
        lines = open(path, encoding="utf-8").read().split("\n")
        fence = front = False
        for i, line in enumerate(lines):
            s = line.strip()
            if i == 0 and s == "---":
                front = True; continue
            if front:
                front = s != "---"; continue
            if s.startswith(("```", "~~~")):
                fence = not fence; continue
            if fence:
                continue
            parts = CODE.split(line)  # 홀수 인덱스 = 인라인 코드
            for j in range(0, len(parts), 2):
                for e in entries:
                    for m in e["_re"].finditer(parts[j]):
                        hits += 1
                        print(f"{path}:{i + 1}: '{m.group(0)}' → {' / '.join(e['replace'])} ({e['note']})")
    print(f"검출 {hits}건" if hits else "검출 없음")
    return 1 if hits else 0


def add(target, replace, note, regex):
    if regex:
        re.compile(target)  # 잘못된 정규식이면 여기서 중단
    entries = load()
    rep = [r.strip() for r in replace.split(",") if r.strip()]
    for e in entries:
        if e["target"] == target:
            e.update(replace=rep, note=note, regex=regex)
            save(entries); print(f"갱신: {target} → {' / '.join(rep)}"); return 0
    entries.append({"added": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "target": target,
                    "replace": rep, "note": note, "regex": regex})
    save(entries); print(f"등재: {target} → {' / '.join(rep)}"); return 0


def main(a):
    if a[:1] == ["scan"] and len(a) > 1:
        return scan(a[1:])
    if a[:1] == ["add"]:
        pos = [x for x in a[1:] if x != "--regex"]  # --regex 는 위치와 무관하게 허용
        if len(pos) == 3:
            return add(*pos, "--regex" in a)
    if a[:1] == ["list"]:
        for e in load():
            print(f"{e['added']}  {e['target']} → {' / '.join(e['replace'])}  ({e['note']})")
        return 0
    print(__doc__.strip()); return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
