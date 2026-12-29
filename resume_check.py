#!/usr/bin/env python3
"""resume-check - the parts of a plain-text resume a parser is likely to drop.

Reads a resume as text and reports the things that make an applicant tracking
system lose information: no email or phone it can find, a missing section
heading, table pipes, column layout, decorative bullet glyphs, and - with a
job posting - the words from the posting that never appear. No dependencies,
no network, no clock reads.
"""

from __future__ import annotations

import argparse
import re
import sys

SECTIONS = ("summary", "experience", "education", "skills", "projects")
GLYPHS = ("\u2022", "\u25aa", "\u25cf", "\u25e6", "\u2023", "\u2043")
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
PHONE_RE = re.compile(r"(?:\+?\d[\d\s-]{8,}\d)")
WORD_RE = re.compile(r"[a-z][a-z+#.]{3,}")
STOPWORDS = frozenset(
    """with that this from have will your you are our and the for job role work team teams
    experience years year strong good must should ability able knowledge using across into
    their them they who what when where which while about above after again also because
    been before being between both each other some such than then there these those through
    under very well were would candidates candidate company including required preferred
    responsibilities requirements skills plus etc india remote full time part""".split()
)
COLUMN_RE = re.compile(r"\S {3,}\S")


class UserError(Exception):
    """Something the person running the tool can fix."""


def read_text(path, what):
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()
    except FileNotFoundError:
        raise UserError("error: no %s file %r" % (what, path))
    except UnicodeDecodeError:
        raise UserError("error: %s is not UTF-8 text; save it as plain text first" % path)


def has_heading(lines, name):
    for line in lines:
        stripped = line.strip().lower().strip(":").strip()
        if not stripped or len(stripped) > 40:
            continue
        if stripped == name or stripped.startswith(name + " ") or stripped.startswith(name + "s "):
            return True
    return False


def keywords(text):
    counts = {}
    for raw in WORD_RE.findall(text.lower()):
        word = raw.rstrip(".")
        if word in STOPWORDS:
            continue
        counts[word] = counts.get(word, 0) + 1
    repeated = {word: count for word, count in counts.items() if count >= 2}
    return sorted(repeated, key=lambda word: (-repeated[word], word))


def check_resume(text, job_text=None):
    lines = text.splitlines()
    findings = []
    if not EMAIL_RE.search(text):
        findings.append("MISSING CONTACT: no email address the pattern can find")
    if not PHONE_RE.search(text):
        findings.append("MISSING CONTACT: no phone number the pattern can find")
    missing = [name for name in SECTIONS if not has_heading(lines, name)]
    for name in missing:
        findings.append("MISSING SECTION: no %s heading" % name.upper())
    for number, line in enumerate(lines, start=1):
        if "|" in line:
            findings.append("line %d: table pipes, which most parsers flatten" % number)
        if COLUMN_RE.search(line):
            findings.append("line %d: column layout (three or more spaces inside the line)" % number)
        for glyph in GLYPHS:
            if glyph in line:
                findings.append("line %d: decorative bullet %r" % (number, glyph))
                break
    summary = {
        "lines": len(lines),
        "sections_found": [name for name in SECTIONS if name not in missing],
        "sections_missing": missing,
    }
    keyword_line = None
    if job_text is not None:
        wanted = keywords(job_text)[:20]
        if wanted:
            resume_words = set(word.rstrip(".") for word in WORD_RE.findall(text.lower()))
            present = [word for word in wanted if word in resume_words]
            absent = [word for word in wanted if word not in resume_words]
            share = (len(present) * 100 + len(wanted) // 2) // len(wanted)
            keyword_line = (
                "keywords: %d of %d from the job posting appear (%d%%)"
                % (len(present), len(wanted), share)
            )
            if absent:
                keyword_line += ", missing: " + ", ".join(absent[:8])
    return summary, findings, keyword_line


def cmd_check(args):
    text = read_text(args.resume, "resume")
    if not text.strip():
        raise UserError("error: %s is empty" % args.resume)
    job_text = read_text(args.job, "job posting") if args.job else None
    if job_text is not None and not job_text.strip():
        raise UserError("error: %s is empty" % args.job)
    summary, findings, keyword_line = check_resume(text, job_text)
    lines = ["%s: %d lines" % (args.resume, summary["lines"])]
    if summary["sections_found"]:
        lines.append("  sections found: %s" % ", ".join(summary["sections_found"]))
    for item in findings:
        lines.append("  " + item)
    if keyword_line:
        lines.append("  " + keyword_line)
    lines.append("%d finding%s" % (len(findings), "" if len(findings) == 1 else "s"))
    return lines


def build_parser():
    parser = argparse.ArgumentParser(
        prog="resume-check",
        description="The parts of a plain-text resume a parser is likely to drop.",
    )
    sub = parser.add_subparsers(dest="command")
    check = sub.add_parser("check", help="a resume saved as plain text")
    check.add_argument("resume")
    check.add_argument("--job", help="a job posting, to check which of its words never appear")
    check.set_defaults(func=cmd_check)
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if not getattr(args, "command", None):
        parser.print_help(sys.stderr)
        return 2
    try:
        for line in args.func(args):
            print(line)
    except UserError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    except OSError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
