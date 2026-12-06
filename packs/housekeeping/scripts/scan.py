"""housekeeping 읽기 전용 점검. 볼트는 읽기만 하고 보고서 파일에만 쓴다."""
import os, re, subprocess, sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(os.environ.get("HK_VAULT_ROOT") or Path.home() / "Documents/Obsidian")
REPORT = Path(sys.argv[1])
NOW = datetime.now()
y, m = NOW.year, NOW.month - 3
if m <= 0:
    m += 12; y -= 1
CUT = datetime(y, m, min(NOW.day, 28))
CAP = 8
TINY = 60  # 본문(공백 제외) 글자 수 미만이면 낙서 의심
REPORT_NAME = re.compile(r"^\d{8}-housekeeping(-\d+)?\.md$")  # 보고서 자신은 점검하지 않는다

vaults = sorted(d for d in ROOT.iterdir()
                if not d.name.startswith(".") and (d / ".obsidian").is_dir())


def git(v, *a, timeout=180):
    return subprocess.run(["git", "-C", str(v), "-c", "core.quotepath=off", *a],
                          capture_output=True, text=True, timeout=timeout).stdout


def status_entries(v):
    out = git(v, "status", "--porcelain=v1", "-uall", "-z")
    parts = out.split("\0")
    i, res = 0, []
    while i < len(parts):
        e = parts[i]
        if len(e) > 3:
            res.append((e[:2], e[3:]))
            if e[0] in "RC":
                i += 1
        i += 1
    return res


def md_files(v):
    r = []
    for dp, dn, fn in os.walk(v):
        dn[:] = [d for d in dn if not d.startswith(".")]
        r += [os.path.relpath(os.path.join(dp, f), v) for f in fn
              if f.endswith(".md") and not REPORT_NAME.match(f)]
    return sorted(r)


def git_times(v):
    t = {}
    cur = None
    for ln in git(v, "log", "--name-only", "--format=@%ct", "--diff-filter=ACMR", timeout=300).splitlines():
        if ln.startswith("@"):
            cur = int(ln[1:])
        elif ln and cur is not None and ln not in t:
            t[ln] = cur
    return t


def esc(s):
    return s.replace("|", "\\|")


before = {v.name: len(status_entries(v)) for v in vaults if (v / ".git").exists()}
summary, rows = {}, {"삭제": [], "정리": [], "보완": []}
no_git = []

for v in vaults:
    has_git = (v / ".git").exists()
    files = md_files(v)
    st = status_entries(v) if has_git else []
    new = sorted(p for s, p in st if p.endswith(".md") and (s == "??" or s[0] == "A")
                 and not REPORT_NAME.match(Path(p).name))
    dirty = {p for s, p in st}
    gt = git_times(v) if has_git else {}
    if not has_git:
        no_git.append(v.name)

    info, inbound = {}, Counter()
    for p in files:
        try:
            text = Path(v, p).read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        fm = ""
        body = text
        if text.startswith("---\n") or text.startswith("---\r\n"):
            end = text.find("\n---", 3)
            if end != -1:
                fm, body = text[3:end], text[end + 4:]
        has_fm = bool(fm) or text.startswith("---")
        has_tags = bool(re.search(r"^tags?\s*:", fm, re.M))
        links = {Path(x.strip()).name.lower() for x in re.findall(r"\[\[([^\]|#]+)", text)}
        stem = Path(p).stem.lower()
        links.discard(stem)
        for l in links:
            inbound[l] += 1
        if p in gt and p not in dirty:
            last = datetime.fromtimestamp(gt[p])
        else:
            last = datetime.fromtimestamp(os.path.getmtime(Path(v, p)))
        info[p] = dict(fm=has_fm, tags=has_tags, out=len(links), last=last,
                       body=len(re.sub(r"\s+", "", body)), stem=stem)

    no_fm = sorted(p for p, d in info.items() if not d["fm"])
    no_tag = sorted(p for p, d in info.items() if d["fm"] and not d["tags"])
    orphan = sorted(p for p, d in info.items() if d["out"] == 0 and inbound[d["stem"]] == 0)
    stale = sorted((p for p, d in info.items() if d["last"] < CUT), key=lambda p: info[p]["last"])
    untitled = re.compile(r"^(untitled|제목 ?없음|무제)", re.I)
    tiny = sorted(p for p, d in info.items()
                  if (d["body"] < TINY or untitled.match(d["stem"])) and inbound[d["stem"]] == 0)

    summary[v.name] = dict(md=len(files), git=has_git, new=len(new), no_fm=len(no_fm),
                           no_tag=len(no_tag), orphan=len(orphan), stale=len(stale), tiny=len(tiny))

    def add(kind, paths, reason, basis):
        for p in paths[:CAP]:
            b = basis(p) if callable(basis) else basis
            rows[kind].append(f"| {v.name} | {esc(p)} | {reason} | {b} |")
        if len(paths) > CAP:
            rows[kind].append(f"| {v.name} | … | {reason}: 외 {len(paths) - CAP}건 | 상위 {CAP}건만 표시 |")

    add("삭제", tiny, "낙서 의심",
        lambda p: f"본문 {info[p]['body']}자, 들어오는 링크 0")
    add("정리", new, "커밋되지 않은 신규 문서", "git status: 미추적/추가")
    add("정리", no_fm, "프론트매터 없음", "파일이 ---로 시작하지 않음")
    add("정리", no_tag, "프론트매터에 tags 없음", "frontmatter 내 tags 키 없음")
    add("정리", orphan, "링크 없음(고립)", "들어오는·나가는 링크 모두 0")
    add("보완", stale, "낡음: 3개월 초과 미수정",
        lambda p: f"마지막 수정 {info[p]['last']:%Y-%m-%d} (기준일 {CUT:%Y-%m-%d}) · 내용 확인 필요")

after = {v.name: len(status_entries(v)) for v in vaults if (v / ".git").exists()}

head = f"---\ntype: housekeeping-report\ndate: {NOW:%Y-%m-%d}\ntags: [housekeeping]\n---"
title = f"# Housekeeping {NOW:%Y-%m-%d}"
tbl = ["| 볼트 | 문서 수 | 미커밋 신규 | 프론트매터 없음 | tags 없음 | 고립 | 3개월 초과 | 낙서 의심 |",
       "| --- | --- | --- | --- | --- | --- | --- | --- |"]
for n, s in summary.items():
    nv = s["new"] if s["git"] else "-"
    tbl.append(f"| {n} | {s['md']} | {nv} | {s['no_fm']} | {s['no_tag']} | {s['orphan']} | {s['stale']} | {s['tiny']} |")


def table(kind):
    return ["| 볼트 | 문서 | 사유 | 근거 |", "| --- | --- | --- | --- |"] + (rows[kind] or ["| - | - | 해당 없음 | - |"])


out = [head.rstrip("\n"), "", title, "",
       f"범위: 볼트 {len(vaults)}개 전체, 기준일 {CUT:%Y-%m-%d}(3개월 전), 조회·보고만 실행(문서 수정 없음). "
       f"git 없어 미커밋 점검 제외: {', '.join(no_git) or '없음'}", "",
       *tbl, "",
       "## 1. 정리한 문서", "", "수정 없음. 이번 실행은 조회와 보고만 했다.", "",
       "## 2. 삭제·정리·보완 대상", "",
       f"각 항목은 볼트별 상위 {CAP}건만 표시한다. 전체 건수는 위 요약 표를 따른다.", "",
       "### 삭제", "", *table("삭제"), "",
       "### 정리", "", *table("정리"), "",
       "### 보완", "", *table("보완"), "",
       "## 3. 비고", "",
       "- 사실관계 확인은 이번에 수행하지 않았다. 문서 내용을 읽어야 해서 별도 지시가 필요하다.",
       "- 낡음 판정은 수정 시각(git 커밋 시각, git 없거나 미커밋은 파일 수정 시각)만 쓴다. Obsidian 은 조회 시각을 기록하지 않는다. (확인 필요)",
       "- 알고리즘·학습 기록처럼 쓰고 나면 고치지 않는 문서는 오래됐다고 낡은 지식은 아니므로 판정 전에 내용 확인이 필요하다.",
       f"- 낙서 의심은 본문 {TINY}자 미만(또는 제목이 untitled·무제)이면서 들어오는 링크가 없는 문서다. 삭제는 제안일 뿐 결정은 사용자가 한다.",
       "- 고립은 문서가 다른 문서를 링크하지도, 다른 문서에서 링크되지도 않는 경우다(위키링크 기준).",
       "- 보고서 파일(`<yyyymmdd>-housekeeping[-n].md`)은 점검 대상에서 뺐다.", ""]
REPORT.write_text("\n".join(out), encoding="utf-8")

print("git 상태 변화(전/후 동일해야 함):", "동일" if before == after else f"다름 {before} -> {after}")
tot = Counter()
for s in summary.values():
    for k in ("md", "new", "no_fm", "no_tag", "orphan", "stale", "tiny"):
        tot[k] += s[k]
print("합계:", dict(tot))
