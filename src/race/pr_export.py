"""Save a GitHub project's finished pull requests as .md files: python -m race.pr_export <owner/repo> <folder> [older_than not_before]."""
import base64
import json
import re
import subprocess
import sys
import time
from pathlib import Path

QUERY = """query($owner:String!,$name:String!,$after:String){repository(owner:$owner,name:$name){
pullRequests(first:50,after:$after,states:[MERGED,CLOSED],orderBy:{field:CREATED_AT,direction:DESC}){
pageInfo{hasNextPage endCursor} nodes{number title body state createdAt closedAt labels(first:8){nodes{name}}
comments(last:6){nodes{body createdAt author{__typename}}}}}}}"""


def to_markdown(pr: dict) -> str:
    body = re.sub(r"<!--.*?-->", "", pr["body"] or "", flags=re.S)
    talk = [c for c in pr["comments"]["nodes"] if (c["author"] or {}).get("__typename") == "User"]
    parts = [f"# {pr['title']}", f"PR #{pr['number']}, {pr['state'].lower()} {pr['closedAt'][:10]}, "
             f"labels: {', '.join(n['name'] for n in pr['labels']['nodes']) or 'none'}", body.strip()]
    parts += [f"## Comment, {c['createdAt'][:10]}\n{c['body'].strip()}" for c in talk]
    return re.sub(r"\n{3,}", "\n\n", "\n\n".join(parts)).strip() + "\n"


def cursor_at(moment: str) -> str:
    """The page that starts with pull requests older than `moment` (2026-01-31T00:00:00Z)."""
    return base64.b64encode(b"cursor:v2:\x92\xb4" + moment.encode() + b"\xce\x00\x00\x00\x01").decode()


def fetch(owner: str, name: str, after: str | None) -> dict:
    command = ["gh", "api", "graphql", "-f", f"query={QUERY}", "-f", f"owner={owner}", "-f", f"name={name}"]
    if after:
        command += ["-f", f"after={after}"]
    for attempt in range(8):
        out = subprocess.run(command, capture_output=True, text=True, encoding="utf-8")
        if out.returncode == 0:
            return json.loads(out.stdout)["data"]["repository"]["pullRequests"]
        time.sleep(min(300, 5 * 2 ** attempt))
    raise RuntimeError(out.stderr[-500:])


def main() -> None:
    owner, name = sys.argv[1].split("/")
    folder = Path(sys.argv[2])
    folder.mkdir(parents=True, exist_ok=True)
    cursor_file = folder / "cursor.txt"
    older_than, not_before = sys.argv[3:5] if len(sys.argv) > 3 else (None, "")
    after = cursor_file.read_text() if cursor_file.exists() else older_than and cursor_at(older_than)
    while True:
        page = fetch(owner, name, after)
        with (folder / "prs.jsonl").open("a", encoding="utf-8", newline="\n") as log:
            for pr in page["nodes"]:
                if pr["createdAt"] < not_before:
                    print("done")
                    return
                log.write(json.dumps({"number": pr["number"], "created": pr["createdAt"], "closed": pr["closedAt"],
                                      "state": pr["state"], "text": to_markdown(pr)}, ensure_ascii=False) + "\n")
        after = page["pageInfo"]["endCursor"]
        cursor_file.write_text(after or "")
        if not page["pageInfo"]["hasNextPage"]:
            print("done")
            return


if __name__ == "__main__":
    main()
