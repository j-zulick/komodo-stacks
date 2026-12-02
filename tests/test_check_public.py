"""Each rule in scripts/check_public.py catches what it should and leaves ordinary files alone.

The private-looking samples are assembled at run time so this file itself passes the check."""
import hashlib
import importlib.util
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_public", ROOT / "scripts" / "check_public.py")
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


def rules(text, terms=frozenset()):
    return sorted({f.split(": ", 1)[1].split()[0] for f in cp.scan_text(text, "sample", set(terms))})


class CheckPublic(unittest.TestCase):
    def test_clean_compose_passes(self):
        text = (
            'ports: ["127.0.0.1:8794:8794", "172.17.0.1:8794:8794"]\n'
            "PASSWORD: ${REDIS_PASSWORD:?set it}\n"
            "REDIS_PASSWORD=[[REDIS_STACK_PASSWORD]]\n"
            "REDIS_URL=redis://:[[FIRECRAWL_REDIS_PASSWORD]]@redis:6379\n"
            "GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}\n"
            "CRAWL_TOKEN_FILE: /run/secrets/crawl.token\n"
            "image: searxng/searxng:2026.11.23-a7163d091\n"
            "volumes: [n8n_data:/home/node/.n8n]\n"
            "- N8N_ENFORCE_SETTINGS_FILE_PERMISSIONS=true\n"
        )
        self.assertEqual(rules(text), [])

    def test_private_ip(self):
        self.assertEqual(rules("address: " + ".".join(["10", "116", "0", "9"])), ["ip"])

    def test_home_path(self):
        self.assertEqual(rules("- /" + "home/someone/secrets:/run/secrets"), ["home-path"])

    def test_email(self):
        self.assertEqual(rules("SSL_EMAIL=" + "someone" + "@" + "example.org"), ["email"])

    def test_key_prefix(self):
        self.assertIn("key", rules("token: " + "gh" + "p_" + "A1b2C3d4E5f6G7h8I9j0K1l2M3n4"))

    def test_high_entropy_string(self):
        self.assertIn("key", rules("value " + "q8Zr2LmX0vT9wB4n" + "K7pD1sF6hJ3gY5cA"))

    def test_allowed_public_token(self):
        self.assertEqual(rules("NLI_MODEL: " + next(iter(cp.ALLOWED_TOKENS)) + "\n"), [])

    def test_inline_secret(self):
        self.assertIn("inline-secret", rules("POSTGRES_PASSWORD=" + "hunter2x"))
        self.assertIn("inline-secret", rules("command: redis-server --require" + "pass s3cretvalue"))
        self.assertIn("inline-secret", rules("URL=redis" + "://:" + "plainpass1" + "@redis:6379"))

    def test_private_term_by_hash(self):
        term = "private-host.example.net"
        h = hashlib.sha256(term.encode()).hexdigest()
        self.assertEqual(rules("url: https://api." + term + "/x", {h}), ["private-term"])
        self.assertEqual(rules("url: https://example.com/x", {h}), [])

    def test_main_reports_findings(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "bad.yaml"
            key = "SECRET" + "_TOKEN"
            p.write_text(key + "=" + "abcd1234efgh\n")
            self.assertEqual(cp.main([str(p)]), 1)
            p.write_text(key + "=" + "[[NAME]]\n")
            self.assertEqual(cp.main([str(p)]), 0)


if __name__ == "__main__":
    unittest.main()
