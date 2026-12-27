import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import oasis


class OasisTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        oasis.init(self.root)

    def drop(self, name, text="x"):
        (self.root / "team-inbox" / name).write_text(text)

    def test_add_and_list(self):
        oasis.add(self.root, "contacts", {"name": "O'Brien", "company": "Acme"})
        self.assertEqual(oasis.rows(self.root, "contacts")[0]["name"], "O'Brien")

    def test_rejects_unknown_table_and_field(self):
        with self.assertRaises(ValueError):
            oasis.add(self.root, "sqlite_master", {"name": "x"})
        with self.assertRaises(ValueError):
            oasis.add(self.root, "contacts", {"name) VALUES (1); --": "x"})

    def test_filing_moves_and_indexes(self):
        self.drop("bill.txt")
        self.assertEqual(oasis.file_document(self.root, "bill.txt", "Invoices 2026"), "library/invoices-2026/bill.txt")
        self.assertEqual(oasis.inbox(self.root), [])
        self.assertEqual(len(oasis.rows(self.root, "files")), 1)

    def test_filing_never_overwrites(self):
        for text in ("first", "second"):
            self.drop("bill.txt", text)
            oasis.file_document(self.root, "bill.txt", "bills")
        self.assertEqual((self.root / "library/bills/bill.txt").read_text(), "first")
        self.assertEqual((self.root / "library/bills/bill-2.txt").read_text(), "second")

    def test_filing_stays_inside_the_inbox(self):
        for name in ("../oasis.db", "missing.txt"):
            with self.assertRaises(ValueError):
                oasis.file_document(self.root, name, "x")

    def test_viewer_escapes_markup(self):
        oasis.add(self.root, "journal", {"title": "</script><script>alert(1)</script>"})
        self.assertNotIn("<script>alert", oasis.render(self.root))

    def test_roster_matches_agents(self):
        self.assertEqual(oasis.check(oasis.ROOT), [])

    def test_server_is_local_and_only_serves_the_viewer(self):
        server = oasis.make_server(self.root, port=0)
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        url = f"http://127.0.0.1:{server.server_port}/"
        self.assertIn(b"Agent Oasis", urllib.request.urlopen(url).read())
        for bad in (urllib.request.Request(url + "oasis.db"),
                    urllib.request.Request(url, headers={"Host": "evil.example"})):
            with self.assertRaises(urllib.error.HTTPError):
                urllib.request.urlopen(bad)


if __name__ == "__main__":
    unittest.main()
