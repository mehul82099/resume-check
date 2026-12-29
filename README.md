# resume-check

The parts of a plain-text resume a parser is likely to drop: no email or phone it can find, a missing section heading, table pipes, column layout, decorative bullets, and the words from a job posting that never appear.

One Python file, no dependencies, no network, no clock reads, and nothing uploaded anywhere.

## The problem

Razorpay's Fix My Itch list carries this one in **EdTech**: "Why do resumes fail ATS filters despite candidates being qualified for roles?", itch score 76.5. Checked on the live list on **2026-12-29** (`razorpay.com/m/fix-my-itch`, ALL PROBLEMS, EdTech filter).

The list is curated by Razorpay from what people submitted. The score is theirs, not a demand survey, and this repo does not claim the problem is big or that anyone asked for this tool.

Most ATS advice is about a particular product's quirks. This tool only checks the things that are true of a plain-text resume whatever the parser is: whether contact details are findable at all, whether the standard section headings exist, whether the layout is a table or a column grid that gets flattened into one line, and whether the words the job posting repeats appear anywhere in your resume.

## What it does

```
python3 resume_check.py check resume.txt [--job posting.txt]
```

Save the resume as plain text first (`.txt`, UTF-8). The tool reads it, never writes to it, and prints what it found.

Nothing else: no PDF parsing, no scoring, no rewriting, no keyword stuffing suggestions, no upload.

## Quick start

The sample resume and job posting used below are in `demo/resume.txt` and `demo/job.txt` in this repo.

```
$ python3 resume_check.py check resume.txt
resume.txt: 17 lines
  sections found: summary, experience, education, skills
  MISSING SECTION: no PROJECTS heading
  line 9: table pipes, which most parsers flatten
  line 10: decorative bullet '•'
  line 11: decorative bullet '•'
  line 17: column layout (three or more spaces inside the line)
5 findings
$ python3 resume_check.py check resume.txt --job job.txt
resume.txt: 17 lines
  sections found: summary, experience, education, skills
  MISSING SECTION: no PROJECTS heading
  line 9: table pipes, which most parsers flatten
  line 10: decorative bullet '•'
  line 11: decorative bullet '•'
  line 17: column layout (three or more spaces inside the line)
  keywords: 4 of 5 from the job posting appear (80%), missing: terraform
5 findings
```

## What each finding means

| Finding | The rule applied |
| --- | --- |
| `MISSING CONTACT` | no email matching the usual pattern, or no run of digits that looks like a phone number |
| `MISSING SECTION` | no line that is a heading for SUMMARY, EXPERIENCE, EDUCATION, SKILLS or PROJECTS (short line, matched at the start, colon optional) |
| table pipes | a line containing `|`, which most parsers flatten into one unreadable row |
| column layout | three or more spaces inside a line, the shape a two-column layout leaves behind in text |
| decorative bullet | `•`, `▪`, `●`, `◦`, `‣` or `⁃`; a plain `-` or `*` is not flagged |
| keywords | with `--job`, the words of four or more letters that the posting repeats, and how many of them appear in the resume |

A finding is a prompt to look, not proof of failure. The tool never claims a resume will pass any particular system.

## Limits

- **It does not know how any real ATS parses.** No product is named, none is tested, and the rules are structural heuristics: what tends to survive plain text. A resume with no findings can still be rejected.
- **Plain text only.** A PDF or DOCX is not read; convert it yourself first, and accept that the conversion may already have destroyed or created the layout problems.
- The keyword check is frequency in the posting, not importance: a word repeated in boilerplate counts as much as a required skill, and the stopword list is a plain one in the file.
- Missing sections are judged by headings only. A resume with a "Work history" heading instead of "Experience" will be flagged even if it is perfectly clear.
- No scoring, no ranking, no advice about what to write.
- No state: nothing is written, nothing is stored, nothing leaves the machine.
- Python 3.9 or newer. No third-party packages.

## Landscape, checked 2026-12-29

None of these were used, tested or compared; they are what a search for this problem turns up, so that nobody mistakes this repo for the only option.

- **ATS resume checkers and scanners** on the web, usually free with an account, which upload the resume and score it against one vendor's rules.
- **Career-service reviews** that read the resume for you, for a fee.
- **Word processors and templates**, which avoid the problem by keeping the layout simple.

The web checkers need your resume uploaded and score against a product you may never be screened by. This one runs offline on a text file you can read, and prints findings with line numbers you can act on.

## Tests

```
python -m unittest -v
```

17 tests, standard library only. They cover a clean resume and its line count, each finding on its own (missing email and phone, missing section, table pipes, column layout, a decorative bullet, and a plain hyphen bullet that must not be flagged), the singular finding line, keyword coverage with and without a job file, the repeat-only keyword rule, a trailing period not becoming part of a word, a missing resume, an empty resume, a missing job file and no command at all.

CI runs the same suite on ubuntu-24.04 and windows-latest with Python 3.9 and 3.13.

## License

MIT. Copyright (c) 2026 Mehul Jhabak.
