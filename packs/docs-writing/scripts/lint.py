"""docs-writing 공통 규칙 중 기계적으로 확인할 수 있는 항목을 점검한다. 결과는 경고이며 판단은 사람이 한다.

사용: lint.py [--type TYPE] <파일...>
  타입을 생략한 경우에는 프론트매터의 type 값을 사용한다.
  MEETING, MR, COMMIT 은 시제 규칙의 예외이므로 이력 표현을 점검하지 않는다.

점검 항목
  제목  문장형, 질문형, '이름 - 설명' 형태, 25자 초과 (제목, 소제목, 표 헤더)
  이력  변경 이력 표현 (기존에는, 변경되었다 등)
  표기  가운뎃점(·), 이모지
  로컬  '참고 문서' 절 밖의 로컬 경로 (/Users/, ~/, file://)
  미확정  '확인 필요 항목' 절 밖의 미확정 표현 (확인 필요, 추후 결정, TBD 등)
  말미  비고, 기타, 부록 등 금지 항목 / 말미 항목 뒤의 본문 절 / 말미 항목 순서
  문장  한 줄에 두 문장 이상 (표와 코드 블록 제외)
"""
import re, sys

HISTORY_EXEMPT = {"MEETING", "MR", "COMMIT"}
HISTORY = re.compile(
    r"기존에는|이전에는|예전에는|원래는|기존\s?\S+(을|를)\s?\S*(변경|교체|제거)|"
    r"(변경|수정|추가|삭제|제거|교체)(되었|됐|했었|하였)|바뀌었|더 이상 .{0,10}않|"
    r"이번에\s?(추가|변경|수정)|에서\s?\S+(으로|로)\s?(변경|교체)(했|되었|됐)|v\d+(\.\d+)*\s?에서는"
)
TITLE_SENTENCE = re.compile(r"(\?|다\.?|[해어아세까네죠지나]요\.?|니까\.?)$")  # '개요', '필요' 등 명사는 제외
TITLE_DASH = re.compile(r"\s[-–—]\s\S")
MAX_TITLE = 25
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿⭐⭕✅❌❗]")
LOCAL = re.compile(r"file://\S+|/Users/[^\s`)\]…]+|(?<![\w.])~/[^\s`)\]…]+|/home/[^\s`)\]…]+")
PENDING = re.compile(r"확인\s?필요|확인이 필요|추후\s?(결정|확인|논의|검토)|결정\s?예정|\bTBD\b|\bTODO\b")
TAIL = {"확인 필요 항목": 1, "참고 문서": 2}  # 허용된 말미 항목과 순서
PENDING_OK = {"확인 필요 항목", "잔여 이슈", "후속 이슈"}  # 미확정 표현을 담는 절
MULTI_SENTENCE = re.compile(r"[가-힣)\]*][.!?]\s+(?=[가-힣A-Za-z`(\"\[*])")  # 문장 종결 뒤에 다른 문장이 이어지는 경우
BANNED_TITLE = re.compile(r"^(비고|참고\s?사항|기타|메모|부록|노트|notes?|remarks?)$", re.I)
QUOTED = re.compile(r"`[^`]*`|\"[^\"]*\"|“[^”]*”")


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def front_type(lines):
    if lines[:1] != ["---"]:
        return None
    for l in lines[1:]:
        if l.strip() == "---":
            return None
        if m := re.match(r"type:\s*(\S+)", l):
            return m.group(1).upper()


def lint(path, typ):
    warns = []
    lines = open(path, encoding="utf-8").read().splitlines()
    typ = typ or front_type(lines)
    check_history = typ not in HISTORY_EXEMPT
    fence = front = False
    section = ""  # 현재 '##' 절 이름
    tail_seen = 0  # 마지막으로 나온 말미 항목의 순서
    for i, line in enumerate(lines, 1):
        s = line.strip()
        if i == 1 and s == "---":
            front = True; continue
        if front:
            front = s != "---"; continue
        if s.startswith(("```", "~~~")):
            fence = not fence; continue
        if fence:
            continue
        titles = []
        if h := re.match(r"(#{1,6})\s+(.*)", s):
            level, name = len(h.group(1)), re.sub(r"`", "", h.group(2)).strip()
            titles = [h.group(2).strip()]
            if level >= 2 and BANNED_TITLE.match(name):
                warns.append((i, "말미", f"별도 항목 금지: {name} → 본문이나 '확인 필요 항목', '참고 문서'에 포함"))
            if level <= 2:
                section = name
                if name in TAIL:
                    if TAIL[name] < tail_seen:
                        warns.append((i, "말미", "순서: '확인 필요 항목' 다음에 '참고 문서'"))
                    tail_seen = max(tail_seen, TAIL[name])
                elif tail_seen and level == 2:
                    warns.append((i, "말미", f"말미 항목 뒤에 본문 절: {name}"))
        in_ref = section == "참고 문서"
        if not titles and s.startswith("|") and i < len(lines) and re.match(r"^\|?\s*:?-{3,}", lines[i].strip()):
            titles = cells(s)  # 표 헤더 행
        for t in titles:
            plain = re.sub(r"`[^`]*`", "x", t)
            if TITLE_DASH.search(plain):
                warns.append((i, "제목", f"부연 설명이 붙은 제목: {t}"))
            elif TITLE_SENTENCE.search(plain):
                warns.append((i, "제목", f"문장형 또는 질문형 제목: {t}"))
            elif len(plain) > MAX_TITLE:
                warns.append((i, "제목", f"긴 제목({len(plain)}자): {t}"))
        unquoted = QUOTED.sub("", s)
        if check_history and not titles and (m := HISTORY.search(unquoted)):
            warns.append((i, "이력", f"'{m.group(0)}': {s[:80]}"))
        if not titles and section not in PENDING_OK and (m := PENDING.search(unquoted)):
            warns.append((i, "미확정", f"'{m.group(0)}' → '확인 필요 항목' 표로 이동: {s[:60]}"))
        if not titles and not s.startswith("|") and MULTI_SENTENCE.search(unquoted):
            warns.append((i, "문장", f"한 줄에 두 문장 이상 → 문장마다 개행: {s[:60]}"))
        if "·" in unquoted:
            warns.append((i, "표기", f"가운뎃점: {s[:80]}"))
        if EMOJI.search(s):
            warns.append((i, "표기", f"이모지: {s[:80]}"))
        m = next((m for m in LOCAL.finditer(s) if s[m.end():m.end() + 1] != "…"), None)  # 예시 표기(…)는 제외
        if not in_ref and m:
            warns.append((i, "로컬", f"본문의 로컬 경로 '{m.group(0)}' → '참고 문서' 절로 이동"))
    return warns


def main(argv):
    typ = None
    if argv[:1] == ["--type"]:
        typ, argv = argv[1].upper(), argv[2:]
    if not argv:
        print(__doc__.strip()); return 2
    total = 0
    for p in argv:
        for ln, kind, msg in lint(p, typ):
            print(f"{p}:{ln}: [{kind}] {msg}"); total += 1
    print(f"경고 {total}건" if total else "경고 없음")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
