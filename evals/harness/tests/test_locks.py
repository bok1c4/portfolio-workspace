"""Tests of the comparison of a project's `requirements.lock` with the
harness's (contract C-005, rule C005-10; design task T-01). Standard
library only.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path
from unittest import mock

from portfolio_evals import locks
from portfolio_evals.locks import LockRefused

A, B, C = "a" * 64, "b" * 64, "c" * 64


def entry(name: str, version: str, *hashes: str) -> str:
    lines = [f"{name}=={version} \\"]
    lines += [f"    --hash=sha256:{h} \\" for h in hashes[:-1]]
    lines += [f"    --hash=sha256:{hashes[-1]}"]
    return "\n".join(lines) + "\n"


HARNESS = (
    "# the harness's pins\n\n"
    + entry("idna", "3.20", A)
    + entry("charset-normalizer", "3.5.3", A, B)
)


class Parsing(unittest.TestCase):
    def test_r001_a_lock_is_read_as_packages_with_a_version_and_hashes(self) -> None:
        pins = locks.parse(HARNESS)
        self.assertEqual(pins["idna"].version, "3.20")
        self.assertEqual(pins["charset-normalizer"].hashes, frozenset({A, B}))

    def test_r001_names_are_compared_as_the_index_compares_them(self) -> None:
        pins = locks.parse(entry("Typing_Extensions", "4.16.0", A))
        self.assertIn("typing-extensions", pins)

    def test_r001_an_entry_without_a_hash_is_refused(self) -> None:
        with self.assertRaises(LockRefused):
            locks.parse("idna==3.20\n")

    def test_r001_a_line_that_is_not_a_pin_is_refused(self) -> None:
        for text in (
            "idna>=3.0 \\\n    --hash=sha256:" + A + "\n",
            "--index-url https://example.org\n",
            "-e .\n",
            "idna @ https://example.org/idna.whl\n",
        ):
            with self.subTest(text=text):
                with self.assertRaises(LockRefused):
                    locks.parse(text)

    def test_r001_a_continued_line_with_nothing_on_it_is_refused(self) -> None:
        # A backslash alone, followed by a blank line or the end of the file,
        # joins to an empty line. It is refused, not a crash.
        for text in (
            "\\\n\n",
            entry("idna", "3.20", A) + "\\\n",
            "   \\\n\n" + entry("idna", "3.20", A),
        ):
            with self.subTest(text=text):
                with self.assertRaises(LockRefused):
                    locks.parse(text)

    def test_r042_a_refused_line_is_not_repeated(self) -> None:
        # R-042: a line that is not a pin may be an address with a token in
        # it. The refusal says which entry it is, never what it holds.
        marker = "MARKER-do-not-print"
        text = entry("idna", "3.20", A) + f"https://user:{marker}@example.org/x.whl\n"
        with self.assertRaises(LockRefused) as caught:
            locks.parse(text)
        self.assertNotIn(marker, str(caught.exception))
        self.assertIn("entry 2", str(caught.exception))

    def test_r001_a_package_listed_twice_in_one_file_is_refused(self) -> None:
        with self.assertRaises(LockRefused):
            locks.parse(entry("idna", "3.20", A) + entry("idna", "3.20", A))


class Comparing(unittest.TestCase):
    def compare(self, project: str) -> None:
        locks.compare(locks.parse(HARNESS), locks.parse(project))

    def test_r001_repeating_a_pin_exactly_is_accepted(self) -> None:
        self.compare(entry("idna", "3.20", A))

    def test_r001_listing_fewer_of_the_same_hashes_is_accepted(self) -> None:
        self.compare(entry("charset-normalizer", "3.5.3", B))

    def test_r001_a_package_only_the_project_lists_is_its_own(self) -> None:
        # C005-10: it is installed from the project's file with its own
        # hashes; the comparison has nothing to say about it.
        self.compare(entry("psycopg-binary", "3.3.0", C))

    def test_r001_another_version_is_refused_and_the_package_named(self) -> None:
        with self.assertRaises(LockRefused) as caught:
            self.compare(entry("idna", "3.19", A))
        self.assertIn("idna", str(caught.exception))

    def test_r001_a_hash_the_harness_does_not_list_is_refused(self) -> None:
        with self.assertRaises(LockRefused) as caught:
            self.compare(entry("charset-normalizer", "3.5.3", A, C))
        self.assertIn("charset-normalizer", str(caught.exception))

    def test_r001_every_conflict_is_named_not_only_the_first(self) -> None:
        with self.assertRaises(LockRefused) as caught:
            self.compare(entry("idna", "3.19", A) + entry("charset-normalizer", "3.5.3", C))
        self.assertIn("idna", str(caught.exception))
        self.assertIn("charset-normalizer", str(caught.exception))


class AsACommand(unittest.TestCase):
    def run_main(self, harness: str, project: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            h, p = Path(tmp) / "harness.lock", Path(tmp) / "project.lock"
            h.write_text(harness)
            p.write_text(project)
            err = io.StringIO()
            with redirect_stderr(err):
                status = locks.main([str(h), str(p)])
        return status, err.getvalue()

    def test_r001_two_files_that_agree_end_with_status_zero(self) -> None:
        status, _ = self.run_main(HARNESS, entry("idna", "3.20", A))
        self.assertEqual(status, 0)

    def test_r001_a_refusal_ends_non_zero_and_names_the_package(self) -> None:
        status, err = self.run_main(HARNESS, entry("idna", "3.19", A))
        self.assertNotEqual(status, 0)
        self.assertIn("idna", err)

    def test_r001_a_missing_file_ends_non_zero(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            status = locks.main(["/no/such/harness.lock", "/no/such/project.lock"])
        self.assertNotEqual(status, 0)

    def test_r001_a_file_with_an_empty_continued_line_is_refused_not_a_crash(self) -> None:
        status, err = self.run_main(HARNESS, "\\\n\n")
        self.assertEqual(status, 3)
        self.assertIn("refused", err)
        self.assertNotIn("Traceback", err)

    def test_r001_a_file_that_is_not_text_ends_non_zero_without_a_traceback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            h, p = Path(tmp) / "harness.lock", Path(tmp) / "project.lock"
            h.write_text(HARNESS)
            p.write_bytes(b"\xff\xfe\x00idna")
            err = io.StringIO()
            with redirect_stderr(err):
                status = locks.main([str(h), str(p)])
        self.assertEqual(status, 4)
        self.assertNotIn("Traceback", err.getvalue())

    def test_r042_an_unexpected_error_is_reported_by_its_kind_only(self) -> None:
        # R-042: the text of an error is never written.
        marker = "MARKER-do-not-print"
        err = io.StringIO()
        with mock.patch.object(locks, "compare", side_effect=RuntimeError(marker)):
            with tempfile.TemporaryDirectory() as tmp:
                h, p = Path(tmp) / "harness.lock", Path(tmp) / "project.lock"
                h.write_text(HARNESS)
                p.write_text(entry("idna", "3.20", A))
                with redirect_stderr(err):
                    status = locks.main([str(h), str(p)])
        self.assertEqual(status, 4)
        self.assertIn("RuntimeError", err.getvalue())
        self.assertNotIn(marker, err.getvalue())

    def test_r001_the_harnesss_own_lock_is_read_without_complaint(self) -> None:
        lock = Path(__file__).resolve().parents[1] / "requirements.lock"
        self.assertGreater(len(locks.parse(lock.read_text())), 10)


if __name__ == "__main__":
    unittest.main()
