#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
GitLab 열린 이슈를 조회해, 작업 착수용 task 목록으로 정리해 출력한다.
워크플로우 1(코드 리뷰 → 이슈 발행)의 마지막 고리: 발행된 이슈를 다시 개발
사이클로 되먹인다.

토큰은 환경변수 GITLAB_TOKEN 에서만 읽는다(인자로 받지 않음).
메타(.review-meta.json)의 gitlab 정보를 review-publish-issues 와 동일하게 재사용한다.

우선순위 정렬 규칙:
  scoped label 'severity::<x>' 를 등급으로 환산(critical>high>medium>low),
  없으면 최하위. 같은 등급이면 이슈 iid 오름차순(먼저 만들어진 것 먼저).

인코딩 함정(PowerShell 5.1의 응답 latin-1 디코딩 등)을 피하려 Python + requests + UTF-8.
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

# review-publish-issues 가 붙이는 scoped label 과 동일 체계.
SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3}
SEVERITY_LABEL_RE = re.compile(r"^severity::(?P<sev>\w+)$")


def load_meta(project_path: Path) -> dict:
    """review-publish-issues 와 동일한 메타 로딩·검증."""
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
    """review-publish-issues 와 동일한 base URL 규칙 (사내망 http, 그 외 https)."""
    host = meta["gitlab"]["host"]
    scheme = "http" if re.match(r"^(localhost|127\.|192\.168\.|10\.|172\.(1[6-9]|2[0-9]|3[01])\.)", host) else "https"
    enc = urllib.parse.quote(meta["gitlab"]["projectPath"], safe="")
    return f"{scheme}://{host}/api/v4/projects/{enc}"


def severity_rank(labels: list[str]) -> int:
    """가장 심각한 severity 라벨의 등급을 반환. 없으면 최하위+1."""
    ranks = [
        SEVERITY_ORDER[m.group("sev")]
        for lb in labels
        if (m := SEVERITY_LABEL_RE.match(lb)) and m.group("sev") in SEVERITY_ORDER
    ]
    return min(ranks) if ranks else len(SEVERITY_ORDER)


def fetch_open_issues(base: str, token: str, labels: str | None) -> list[dict]:
    """열린 이슈 전체를 페이지네이션으로 수집."""
    session = requests.Session()
    session.headers["PRIVATE-TOKEN"] = token
    params = {"state": "opened", "per_page": 100, "page": 1}
    if labels:
        params["labels"] = labels

    issues: list[dict] = []
    while True:
        resp = session.get(f"{base}/issues", params=params, timeout=30)
        resp.raise_for_status()
        batch = resp.json()
        if not batch:
            break
        issues.extend(batch)
        if len(batch) < params["per_page"]:
            break
        params["page"] += 1
    return issues


def to_task(issue: dict) -> dict:
    labels = issue.get("labels", [])
    return {
        "iid": issue["iid"],
        "title": issue["title"],
        "labels": labels,
        "rank": severity_rank(labels),
        "web_url": issue["web_url"],
    }


def print_tasks(tasks: list[dict]) -> None:
    print(f"열린 이슈 {len(tasks)}건 → 우선순위 정렬 task 목록")
    print("-" * 60)
    sev_names = {v: k for k, v in SEVERITY_ORDER.items()}
    for i, t in enumerate(tasks, 1):
        sev = sev_names.get(t["rank"], "unranked")
        print(f"{i:>2}. [{sev:<8}] #{t['iid']}  {t['title']}")
        if t["labels"]:
            print(f"      labels: {', '.join(t['labels'])}")
        print(f"      {t['web_url']}")
    print("-" * 60)
    print("→ 위 순서대로 작업을 착수하세요. 계획 승인 후 1번 task부터 시작합니다.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-path", required=True)
    ap.add_argument("--labels", help="쉼표구분 라벨 필터 (예: 'severity::critical,area::security')")
    ap.add_argument("--json", action="store_true", help="정렬된 task 목록을 JSON으로 출력")
    args = ap.parse_args()

    project_path = Path(args.project_path).resolve()
    meta = load_meta(project_path)
    base = api_base(meta)

    token = os.environ.get("GITLAB_TOKEN", "")
    if not token.strip():
        sys.exit('GITLAB_TOKEN 미설정. 세션에서  ! $env:GITLAB_TOKEN="<token>"  로 주입 후 재시도.')

    issues = fetch_open_issues(base, token, args.labels)
    tasks = sorted((to_task(it) for it in issues), key=lambda t: (t["rank"], t["iid"]))

    if not tasks:
        print("열린 이슈가 없습니다. (필터 조건 확인)")
        return

    if args.json:
        print(json.dumps(tasks, ensure_ascii=False, indent=2))
        return

    print(f"API: {base}")
    print_tasks(tasks)


if __name__ == "__main__":
    main()
