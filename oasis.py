"""Agent Oasis: local store, inbox and viewer. Python standard library only."""
import json
import re
import sqlite3
import sys
from contextlib import closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TABLES = ("projects", "journal", "meetings", "contacts", "knowledge", "files")
PORT = 8787
USAGE = """Usage: python oasis.py <command>
  init                                    create the folders and database
  inbox                                   list files waiting in team-inbox
  add <table> field="value" ...           save a record
  list <table>                            print records as JSON
  file <name> category=... summary="..."  move an inbox file into the library
  check                                   compare the roster with the agent files
  view                                    write oasis.html
  serve                                   show the viewer at http://127.0.0.1:8787"""


def connect(root):
    db = sqlite3.connect(root / "oasis.db")
    db.row_factory = sqlite3.Row
    db.executescript((ROOT / "schema.sql").read_text(encoding="utf-8"))
    return db


def init(root):
    for name in ("team-inbox", "owners-inbox", "library"):
        (root / name).mkdir(exist_ok=True)
    connect(root).close()


def add(root, table, values):
    if table not in TABLES:
        raise ValueError(f"Unknown table '{table}'. Use one of: {', '.join(TABLES)}")
    with closing(connect(root)) as db, db:
        allowed = {r["name"] for r in db.execute(f"PRAGMA table_info({table})")} - {"id", "created"}
        unknown = set(values) - allowed
        if unknown or not values:
            raise ValueError(f"Fields for {table}: {', '.join(sorted(allowed))}")
        marks = ", ".join("?" * len(values))
        sql = f"INSERT INTO {table} ({', '.join(values)}) VALUES ({marks})"
        return db.execute(sql, list(values.values())).lastrowid


def rows(root, table):
    if table not in TABLES:
        raise ValueError(f"Unknown table '{table}'. Use one of: {', '.join(TABLES)}")
    with closing(connect(root)) as db:
        return [dict(r) for r in db.execute(f"SELECT * FROM {table} ORDER BY id DESC")]


def inbox(root):
    folder = root / "team-inbox"
    if not folder.is_dir():
        return []
    return sorted(p.relative_to(folder).as_posix() for p in folder.rglob("*")
                  if p.is_file() and not p.name.startswith("."))


def file_document(root, name, category, summary=""):
    if name not in inbox(root):
        raise ValueError(f"'{name}' is not in team-inbox")
    slug = re.sub(r"[^a-z0-9]+", "-", category.lower()).strip("-")
    if not slug:
        raise ValueError("Give a category, for example category=invoices")
    source = root / "team-inbox" / name
    folder = root / "library" / slug
    folder.mkdir(parents=True, exist_ok=True)
    target, n = folder / source.name, 2
    while target.exists():
        target, n = folder / f"{source.stem}-{n}{source.suffix}", n + 1
    path = target.relative_to(root).as_posix()
    source.rename(target)
    try:
        add(root, "files", {"name": target.name, "category": slug, "summary": summary, "path": path})
    except Exception:
        target.rename(source)
        raise
    return path


def check(root):
    """Return problems between team/roster.md and .claude/agents."""
    text = (root / "team" / "roster.md").read_text(encoding="utf-8")
    listed = {m.lower() for m in re.findall(r"^\|\s*([A-Za-z][\w-]*)\s*\|", text, re.M)} - {"name", "atlas"}
    problems, found = [], set()
    for path in sorted((root / ".claude" / "agents").glob("*.md")):
        found.add(path.stem)
        head = re.match(r"---\n(.*?)\n---\n", path.read_text(encoding="utf-8"), re.S)
        fields = dict(re.findall(r"^(\w+):\s*(.+)$", head.group(1), re.M)) if head else {}
        problems += [f"{path.name}: missing {f}" for f in ("name", "description", "tools") if f not in fields]
        if fields.get("name", path.stem) != path.stem:
            problems.append(f"{path.name}: name does not match the file")
    problems += [f"{n}: in the roster but has no agent file" for n in sorted(listed - found)]
    problems += [f"{n}: has an agent file but is not in the roster" for n in sorted(found - listed)]
    return problems


def render(root):
    data = {"inbox": inbox(root), "tables": {t: rows(root, t) for t in TABLES}}
    safe = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return (ROOT / "viewer.html").read_text(encoding="utf-8").replace("__DATA__", safe)


def make_server(root, port=PORT):
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            host = self.headers.get("Host", "").split(":")[0]
            ok = host in ("127.0.0.1", "localhost") and self.path == "/"
            body = render(root).encode() if ok else b"Not found"
            self.send_response(200 if ok else 404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    return HTTPServer(("127.0.0.1", port), Handler)


def main(args, root=ROOT):
    command, rest = (args[0], args[1:]) if args else ("help", [])
    names = [a for a in rest[:1]]
    values = dict(a.split("=", 1) for a in rest[1:] if "=" in a)
    if command in ("add", "list", "file") and not names:
        raise ValueError(USAGE)
    if command == "init":
        init(root)
        print("Ready. Drop files in team-inbox, then start Claude Code in this folder.")
    elif command == "inbox":
        print("\n".join(inbox(root)) or "Nothing new in team-inbox.")
    elif command == "add":
        print(f"Saved to {names[0]} as #{add(root, names[0], values)}")
    elif command == "list":
        print(json.dumps(rows(root, names[0]), indent=2, ensure_ascii=False))
    elif command == "file":
        print("Filed as", file_document(root, names[0], values.get("category", ""), values.get("summary", "")))
    elif command == "check":
        problems = check(root)
        print("\n".join(problems) or "Roster and agent files match.")
        return 1 if problems else 0
    elif command == "view":
        (root / "oasis.html").write_text(render(root), encoding="utf-8")
        print("Wrote oasis.html. Open it in any browser.")
    elif command == "serve":
        print(f"Agent Oasis is at http://127.0.0.1:{PORT} (Ctrl+C to stop)")
        try:
            make_server(root).serve_forever()
        except KeyboardInterrupt:
            pass
    else:
        print(USAGE)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, sqlite3.IntegrityError) as error:
        sys.exit(str(error))
