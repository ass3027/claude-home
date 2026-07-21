#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
검토된 이슈 초안(.md)을 파싱해 GitLab 이슈로 발행한다.
토큰은 환경변수 GITLAB_TOKEN 에서만 읽는다(인자로 받지 않음).

초안 블록 형식:
  ## [<severity>][<area>] <제목>
  - labels: severity::x, area::y
  - priority: n
  - evidence: a:1, b:2
  <본문...>

PowerShell 5.1의 인코딩 함정(인라인 리터럴 CP949, -Body 재인코딩, 응답 latin-1
디코딩)을 피하기 위해 Python으로 구현. requests + UTF-8 기본.
"""
import argparse
import json
import os
import re
import sys
import urllib.parse
from pathlib import Path

import requests

# Windows 콘솔이 cp1252/cp949 라도 한글 출력이 깨지지 않도록 stdout/stderr 를 UTF-8 로.
for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except Exception:
        pass

HEADER_RE = re.compile(r'^\#\#\s+\[(?P<sev>[^\]]+)\]\[(?P<area>[^\]]+)\]\s+(?P<title>.+?)\s*$')
LABELS_RE = re.compile(r'^\-\s*labels:\s*(?P<v>.+)$')
PRIORITY_RE = re.compile(r'^\-\s*priority:\s*.+$')


def load_meta(project_path: Path) -> dict:
    meta_path = project_path / ".claude" / ".review-meta.json"
    if not meta_path.exists():
        sys.exit(f"메타 캐시 없음: {meta_path}  (먼저 /review-analyze-metadata 실행)")
    meta = json.loads(meta_path.read_text(encoding="utf-8-sig"))
    if meta.get("tracker") != "gitlab":
        sys.exit(f"tracker가 'gitlab'이 아님: '{meta.get('tracker')}'. 이 스크립트는 GitLab 전용.")
    gl = meta.get("gitlab") or {}
    if not gl.get("host") or not gl.get("projectPath"):
        sys.exit("메타에 gitlab.host / gitlab.projectPath 없음.")
    return meta


def api_base(meta: dict) -> str:
    host = meta["gitlab"]["host"]
    # 사내망 IP/localhost 는 http, 그 외 https
    scheme = "http" if re.match(r"^(localhost|127\.|192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.)", host) else "https"
    enc = urllib.parse.quote(meta["gitlab"]["projectPath"], safe="")
    return f"{scheme}://{host}/api/v4/projects/{enc}"


def parse_drafts(drafts_file: Path) -> list[dict]:
    issues, cur, body = [], None, []

    def flush():
        if cur is not None:
            cur["description"] = "\n".join(body).strip()
            issues.append(cur)

    for line in drafts_file.read_text(encoding="utf-8-sig").splitlines():
        m = HEADER_RE.match(line)
        if m:
            flush()
            cur = {
                "title": f"[{m.group('sev')}][{m.group('area')}] {m.group('title')}".strip(),
                "labels": [],
                "description": "",
            }
            body = []
            continue
        if cur is None:
            continue  # 첫 헤더 이전(머리말) 무시
        lm = LABELS_RE.match(line)
        if lm:
            cur["labels"] = [s.strip() for s in lm.group("v").split(",") if s.strip()]
            continue
        if PRIORITY_RE.match(line):
            continue
        body.append(line)
    flush()
    return issues


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-path", required=True)
    ap.add_argument("--drafts-file", required=True)
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    project_path = Path(args.project_path).resolve()
    drafts_file = Path(args.drafts_file)
    if not drafts_file.exists():
        sys.exit(f"초안 파일 없음: {drafts_file}")

    meta = load_meta(project_path)
    base = api_base(meta)

    token = os.environ.get("GITLAB_TOKEN", "")
    if not args.dry_run and not token.strip():
        sys.exit('GITLAB_TOKEN 미설정. 세션에서  ! $env:GITLAB_TOKEN="<token>"  로 주입 후 재시도.')

    issues = parse_drafts(drafts_file)
    if not issues:
        sys.exit("초안에서 발행할 항목을 찾지 못함. 헤더 형식 '## [sev][area] 제목' 확인.")

    print(f"API: {base}")
    print(f"발행 대상 {len(issues)}건")
    print("-" * 60)

    if args.dry_run:
        for it in issues:
            body_preview = it["description"].replace("\n", " ")[:80]
            print(f"[DRY-RUN] title : {it['title']}")
            print(f"          labels: {','.join(it['labels'])}")
            print(f"          body  : {body_preview}...")
            print()
        return

    results = []
    session = requests.Session()
    session.headers["PRIVATE-TOKEN"] = token
    for it in issues:
        payload = {"title": it["title"], "description": it["description"]}
        if it["labels"]:
            payload["labels"] = ",".join(it["labels"])
        try:
            # json= 으로 보내면 requests 가 UTF-8 인코딩 + Content-Type 자동 처리
            resp = session.post(f"{base}/issues", json=payload, timeout=30)
            resp.raise_for_status()
            data = resp.json()
            print(f"[OK] #{data['iid']}  {it['title']}")
            print(f"     {data['web_url']}")
            results.append((data["iid"], it["title"]))
        except Exception as e:
            print(f"[FAIL] {it['title']}")
            print(f"       {e}")
            results.append((None, it["title"]))

    print("-" * 60)
    print("발행 결과 매핑 (초안 파일에 반영하세요):")
    for iid, title in results:
        print(f"  #{iid if iid is not None else '-':<5} {title}")


if __name__ == "__main__":
    main()
