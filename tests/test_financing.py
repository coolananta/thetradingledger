import json
import tempfile
import unittest
from pathlib import Path
from urllib.error import HTTPError
from engine.financing import extract, parse_primary, assemble, source_ok, VERSION

CIK = 123
ACC = "0000000123-26-000001"
BASE = "https://www.sec.gov/Archives/edgar/data/123/000000012326000001/"
ROW = {"form": "424B5", "filed": "2026-11-01", "accession": ACC,
       "file_number": "333-12345", "url": BASE+ACC+"-index.html", "document": BASE+"filing.htm"}
TEXT = ("The company entered into a registered direct offering for shares of common stock. "
        "The public offering price of $1.25 per share was disclosed. "
        "The warrants have an exercise price of $2.50 per share. "
        "The company sold 1,000 shares of its common stock under the registered direct offering. "
        "The company also entered into an at-the-market offering agreement with an aggregate offering price of up to $5 million. "
        "This dated disclosure is not an assertion about present selling activity. " * 2)

def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")

class FixtureClient:
    def __init__(self, fail=False):
        self.calls = 0
        self.fail = fail
    def get(self, url, ttl):
        self.calls += 1
        if self.fail:
            raise HTTPError(url, 403, "Forbidden", {}, None)
        return ("<html><body>"+TEXT+"</body></html>").encode()

class FinancingTests(unittest.TestCase):
    def test_explicit_terms_amounts_and_dedupe(self):
        terms, topics, amounts = extract([TEXT, TEXT])
        self.assertEqual({(x["kind"], x["price"]) for x in terms},
                         {("public offering price","1.25"),("exercise price","2.50")})
        self.assertEqual(len(terms), 2)
        self.assertIn("ATM", {x["topic"] for x in topics})
        self.assertIn("Stated offering/program ceiling", {x["kind"] for x in amounts})
        self.assertIn("Reported sale wording", {x["kind"] for x in amounts})
        for item in terms+amounts:
            self.assertIn(item["match"], item["excerpt"])
            self.assertNotIn("status", item)
    def test_reject_misleading_price_context(self):
        for text in (
            "Outstanding options under equity incentive plans have a weighted average exercise price of $2 per share; warrants are described elsewhere.",
            "The warrants have an assumed exercise price of $4 per share.",
            "The public offering price of $3 per share is illustrative.",
            "The real estate purchase price of $4 per share.",
            "The warrant has an exercise price of $2 per unit.",
        ):
            self.assertFalse(extract([text])[0], text)
    def test_source_identity(self):
        self.assertTrue(source_ok(ROW["document"], CIK, ACC))
        self.assertFalse(source_ok(ROW["document"], 124, ACC))
        self.assertFalse(source_ok(BASE+"../other.htm", CIK, ACC))
        self.assertFalse(source_ok(ROW["document"].replace("www.sec.gov","www.sec.gov.example.com"), CIK, ACC))
        self.assertFalse(source_ok(ROW["document"], CIK, "0000000123-26-000002"))
    def test_denial_or_tiny_text(self):
        for raw in (b"<h1>Request Rate Threshold Exceeded</h1>"+b"x"*400, b"short"):
            with self.assertRaises(ValueError):
                parse_primary(raw)
    def test_incremental_offline_online_and_failure(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            snapshot = {"ticker":"TEST","cik":CIK,"company":"Test — company","checked_at":"2026-11-02T00:00:00Z","filings":[ROW]}
            write(root/"data/sec/test.json", snapshot)
            p = root/"data/financing/test.json"
            # Foreign CIK excerpt must not be attributed to this issuer.
            write(root/"static/intelligence/test.json", {"cik":999,"documents":[{**ROW,"financing":[{"excerpt":TEXT}]}]})
            self.assertEqual(assemble(root)["metadata"],1)
            self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["term_count"],0)
            write(root/"static/intelligence/test.json", {"cik":CIK,"documents":[{**ROW,"financing":[{"excerpt":TEXT}]}]})
            self.assertEqual(assemble(root)["excerpt"],1)
            old = p.read_bytes()
            fail = FixtureClient(True)
            self.assertEqual(assemble(root,fail,1)["failures"],1)
            self.assertEqual(p.read_bytes(),old)
            client = FixtureClient()
            self.assertEqual(assemble(root,client,1)["primary"],1)
            prior = p.read_bytes()
            self.assertEqual(assemble(root,client,1)["attempts"],0)
            self.assertEqual(p.read_bytes(),prior)
            self.assertEqual(client.calls,1)
            snapshot["filings"] = []
            write(root/"data/sec/test.json",snapshot)
            self.assertEqual(assemble(root)["primary"],1)
            self.assertEqual(p.read_bytes(),prior)
            # Ticker reuse: old source terms must NOT follow a different issuer.
            snapshot["cik"] = 999
            write(root/"data/sec/test.json",snapshot)
            d = assemble(root)
            self.assertEqual(d["primary"],0)
            self.assertEqual(json.loads(p.read_text(encoding="utf-8"))["records"],[])

if __name__ == "__main__":
    unittest.main()
