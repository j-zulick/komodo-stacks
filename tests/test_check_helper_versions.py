"""Tests for scripts/check_helper_versions.py. No network: SerpVet's stack file is made up here."""
import contextlib
import importlib.util
import io
import subprocess
import tempfile
import unittest
from pathlib import Path

SPEC = importlib.util.spec_from_file_location(
    "check_helper_versions", Path(__file__).resolve().parent.parent / "scripts" / "check_helper_versions.py"
)
chv = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(chv)

SCORER, READER = "ghcr.io/j-zulick/serpvet-nli-scorer", "ghcr.io/j-zulick/serpvet-camoufox-reader"
PURPOSE = "  # older SerpVet version on purpose: "


def compose(*images, extra=""):
    return "services:\n" + "".join(f"  s{i}:\n    image: {image}\n" for i, image in enumerate(images)) + extra


def stack(*versions):
    return compose(*(f"ghcr.io/j-zulick/serpvet-gateway:{v}" for v in versions))


class Compare(unittest.TestCase):
    def problems(self, *images, released="1.1.7"):
        return chv.compare(chv.image_lines(compose(*images)), released)[0]

    def test_same_version_passes(self):
        self.assertEqual(self.problems(f"{SCORER}:1.1.7", f"{READER}:1.1.7"), [])

    def test_older_version_fails_and_names_both(self):
        (problem,) = self.problems(f"{SCORER}:1.1.3")
        self.assertIn("1.1.3", problem)
        self.assertIn("1.1.7", problem)
        self.assertIn("# older SerpVet version on purpose: <reason>", problem)

    def test_newer_version_fails(self):
        self.assertEqual(len(self.problems(f"{SCORER}:1.1.8")), 1)

    def test_one_of_two_differs(self):
        (problem,) = self.problems(f"{SCORER}:1.1.7", f"{READER}:1.1.3")
        self.assertIn(READER, problem)

    def test_versions_are_compared_as_numbers(self):
        self.assertIn("which is older", self.problems(f"{SCORER}:1.1.10", released="1.1.9")[0])
        self.assertIn("Update it", self.problems(f"{SCORER}:1.1.9", released="1.1.10")[0])

    def test_on_purpose_needs_a_reason(self):
        lines = chv.image_lines(compose(f"{SCORER}:1.1.2{PURPOSE}rollback"))
        problems, notices = chv.compare(lines, "1.1.7")
        self.assertEqual((problems, len(notices)), ([], 1))
        self.assertEqual(len(self.problems(f"{SCORER}:1.1.2{PURPOSE.rstrip()}")), 1)

    def test_on_purpose_allows_only_an_older_version_on_its_own_line(self):
        for version in ("1.1.8", "latest", "1.1.7"):
            self.assertEqual(len(self.problems(f"{SCORER}:{version}{PURPOSE}rollback")), 1, version)
        (problem,) = self.problems(f"{SCORER}:1.1.2{PURPOSE}rollback", f"{READER}:1.1.2")
        self.assertIn(READER, problem)

    def test_a_full_version_is_required(self):
        for image in (SCORER, f"{SCORER}:latest", f"{SCORER}:1.1", f"{SCORER}@sha256:{'a' * 64}", SCORER + ":${VERSION}"):
            self.assertEqual(len(self.problems(image)), 1, image)

    def test_a_digest_after_the_version(self):
        self.assertEqual(self.problems(f"{SCORER}:1.1.7@sha256:{'a' * 64}"), [])
        self.assertEqual(len(self.problems(f"{SCORER}:1.1.3@sha256:{'a' * 64}")), 1)

    def test_quotes_are_read_and_comments_are_not(self):
        text = f'services:\n  a:\n    image: "{SCORER}:1.1.3"\n    # image: {READER}:1.1.2\n'
        self.assertEqual(chv.image_lines(text), [(f"{SCORER}:1.1.3", "")])


class Unread(unittest.TestCase):
    def test_other_ways_to_write_an_image(self):
        for line in (
            f"  a: {{ image: {SCORER}:1.1.3 }}", f'    "image": {SCORER}:1.1.3', f"    image : {SCORER}:1.1.3",
            f"    image: &x {SCORER}:1.1.3", f"    image: >-\n      {SCORER}:1.1.3",
            "    image: ${REG:-ghcr.io}/j-zulick/serpvet-nli-scorer:1.1.3", f"    image: {SCORER}:${{V:?set the V}}",
            f"    image: {SCORER.upper()}:1.1.3",
        ):
            self.assertEqual(len(chv.unread_lines(line)), 1, line)

    def test_readable_local_and_commented_lines_are_fine(self):
        for line in (
            f"    image: {SCORER}:1.1.3{PURPOSE}rollback", f'    image: "{SCORER}:1.1.3"',
            "    image: local/serpvet-nli-scorer:old", "    # image: &x ghcr.io/j-zulick/serpvet-app:1",
            "    image: local/scorer:old  # was serpvet-nli-scorer",
        ):
            self.assertEqual(chv.unread_lines(line), [], line)


class Released(unittest.TestCase):
    def test_one_version_on_several_lines(self):
        self.assertEqual(chv.released_version(stack("1.1.7", "1.1.7") + "  # image: ghcr.io/j-zulick/serpvet-app:1.1.6\n"), "1.1.7")

    def test_none_two_or_unusable(self):
        for text in (stack("1.1.7") + "  b: { image: ghcr.io/j-zulick/serpvet-app:1.1.8 }\n", stack(), stack("1.1.6", "1.1.7"), stack("latest"), "", "<html>not found</html>"):
            with self.assertRaises(chv.CheckError):
                chv.released_version(text)


class Download(unittest.TestCase):
    def opener(self, *answers):
        answers = list(answers)

        def opened(url, timeout):
            answer = answers.pop(0)
            if isinstance(answer, Exception):
                raise answer
            return contextlib.closing(io.BytesIO(answer))

        return opened

    def test_second_try_works(self):
        self.assertEqual(chv.download("x", self.opener(OSError("down"), b"text"), wait=0), "text")

    def test_gives_up_after_three(self):
        with self.assertRaises(chv.CheckError):
            chv.download("x", self.opener(*[OSError("down")] * 3), wait=0)


class InARepo(unittest.TestCase):
    """The whole check, in a temporary git repo."""

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.git("init", "-q", "-b", "main")
        self.fetched = 0

    def git(self, *args):
        subprocess.run(
            ["git", "-C", str(self.root), "-c", "user.name=t", "-c", "user.email=t",
             "-c", "commit.gpgsign=false", *args],
            check=True, capture_output=True,
        )

    def commit(self, text=None, other=None):
        if text is not None:
            path = self.root / chv.COMPOSE
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        if other is not None:
            (self.root / "other.txt").write_text(other)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "change")

    def run_check(self, released="1.1.7", error=None, **options):
        def fetch():
            self.fetched += 1
            if error:
                raise chv.CheckError(error)
            return released if "\n" in released else stack(released)

        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = chv.check(self.root, fetch=fetch, **options)
        return code, out.getvalue()

    def test_squash_commit(self):
        self.commit(compose("local/scorer:old"))
        self.commit(compose(f"{SCORER}:1.1.7"))
        self.assertEqual(self.run_check()[0], 0)
        self.assertEqual(self.run_check(released="1.1.8")[0], 1)

    def test_merge_commit_is_compared_with_its_first_parent(self):
        self.commit(compose("local/scorer:old"))
        self.git("checkout", "-q", "-b", "work")
        self.commit(compose(f"{SCORER}:1.1.3"))
        self.commit(other="last commit of the branch leaves the compose file alone")
        self.git("checkout", "-q", "main")
        self.commit(other="main moved on")
        self.git("merge", "-q", "--no-ff", "-X", "theirs", "-m", "merge", "work")
        self.assertEqual(self.run_check()[0], 1)

    def test_no_parent_fails(self):
        self.commit(compose(f"{SCORER}:1.1.7"))
        self.assertEqual(self.run_check()[0], 1)

    def test_untouched_file_is_skipped_without_a_download(self):
        self.commit(compose(f"{SCORER}:1.1.3"))
        self.commit(other="x")
        code, out = self.run_check()
        self.assertEqual((code, self.fetched), (0, 0))
        self.assertIn("skipped", out)

    def test_missing_compose_file_fails(self):
        self.commit(compose(f"{SCORER}:1.1.7"))
        self.git("mv", chv.COMPOSE, "moved.yaml")
        self.commit(other="x")
        self.assertEqual(self.run_check()[0], 1)
        self.commit(other="later")
        self.assertEqual(self.run_check()[0], 1)

    def test_change_beside_the_images_gives_a_notice(self):
        self.commit(compose(f"{SCORER}:1.1.3"))
        self.commit(compose(f"{SCORER}:1.1.3", extra="  other:\n    image: local/x:2\n"))
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("::notice::", out)
        self.assertNotIn("::error::", out)

    def test_changing_only_the_comment_counts(self):
        self.commit(compose(f"{SCORER}:1.1.3{PURPOSE}rollback"))
        self.commit(compose(f"{SCORER}:1.1.3"))
        self.assertEqual(self.run_check()[0], 1)

    def test_back_to_a_local_image(self):
        self.commit(compose(f"{SCORER}:1.1.7"))
        self.commit(compose("local/scorer:old"))
        code, out = self.run_check(error="must not matter")
        self.assertEqual(code, 0)
        self.assertIn("0 SerpVet images compared", out)

    def test_a_line_it_cannot_read_fails(self):
        self.commit(compose("local/scorer:old"))
        self.commit(compose(extra=f"  a: {{ image: {SCORER}:1.1.3 }}\n"))
        self.assertEqual(self.run_check()[0], 1)
        self.commit(compose(f"{SCORER}:1.1.7", f"&x {READER}:1.1.3"))
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn(READER, out)

    def test_unreadable_stack_file_fails(self):
        self.commit(compose("local/scorer:old"))
        self.commit(compose(f"{SCORER}:1.1.7"))
        self.assertEqual(self.run_check(error="down")[0], 1)
        self.assertEqual(self.run_check(released="<html>\n</html>")[0], 1)


if __name__ == "__main__":
    unittest.main()
