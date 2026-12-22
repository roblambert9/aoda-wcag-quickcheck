# AODA WCAG 2.0 Quick-Check

A zero-install Python command line tool that runs deterministic static HTML checks related to WCAG 2.0 Level A and AA success criteria on any web page URL or local HTML file.

It is meant as a fast first pass for **Ontario private businesses and non-profit organizations with 20 or more employees** preparing for the **December 31, 2026 AODA Accessibility Compliance Report** deadline, which covers website accessibility under Ontario's Integrated Accessibility Standards Regulation.

> **Important:** This is an automated static HTML quick-checker. It reads the raw HTML only, so it cannot see issues that depend on CSS, JavaScript rendering, colour contrast, keyboard behaviour, captions, or screen reader interaction. It does not replace a full manual WCAG 2.0 AA audit, and it is not legal advice. Ontario does not issue AODA compliance certificates.

Requires Python 3.8 or newer. Standard library only (`urllib.request`, `html.parser`, `csv`, `json`, `argparse`). No pip installs.

## Quickstart

```bash
git clone https://github.com/roblambert9/aoda-wcag-quickcheck.git
cd aoda-wcag-quickcheck

# Check a live page
python3 aoda_check.py https://example.com

# Check a live page and save Markdown and CSV reports
python3 aoda_check.py https://example.com --md report.md --csv report.csv

# Check a local HTML file and save JSON
python3 aoda_check.py page.html --json report.json

# Try the bundled demo page that contains known issues
python3 aoda_check.py examples/issues_demo.html
```

Exit codes: 0 on success, 1 if any check fails and `--strict` is set, 2 if the page could not be loaded.

## Checks

| Check | WCAG 2.0 SC | Level | What it looks for |
|---|---|---|---|
| `html_lang` | 3.1.1 Language of Page | A | `<html>` element has a non-empty `lang` attribute |
| `page_title` | 2.4.2 Page Titled | A | `<title>` element exists and is not empty |
| `image_alt` | 1.1.1 Non-text Content | A | `<img>` elements (and image inputs) missing an `alt` attribute. Empty `alt=""` is treated as decorative |
| `headings` | 1.3.1 Info and Relationships, 2.4.6 Headings and Labels | A / AA | Missing `<h1>` (fail) and skipped heading levels such as `h1` to `h3` (warn) |
| `form_labels` | 1.3.1 Info and Relationships, 3.3.2 Labels or Instructions | A | `<input>`, `<select>`, `<textarea>` without `<label for>`, a wrapping `<label>`, `aria-label`, or `aria-labelledby`. Hidden, submit, reset, and button inputs are skipped. A title-only control is a warn |
| `link_text` | 2.4.4 Link Purpose (In Context) | A | Links with no text or accessible name (fail) and vague text such as "click here", "read more", "learn more" (warn) |

Each finding includes the source line number where the issue appears.

## Sample output (live run against the Nano Empire AI storefront, Dec 22, 2026)

```text
AODA WCAG 2.0 quick-check: https://nanoempire-bidshield-store.vercel.app/
  HTTP status: 200

[PASS] html_lang (WCAG 3.1.1 Language of Page, Level A)
       The <html> element declares lang="en".
[PASS] page_title (WCAG 2.4.2 Page Titled, Level A)
       Page title: "BidShield RFP Compliance Matrix Kit & Agent APIs | Nano Empire AI".
[PASS] image_alt (WCAG 1.1.1 Non-text Content, Level A)
       All 0 image(s) have an alt attribute (0 with empty alt, treated as decorative).
[PASS] headings (WCAG 1.3.1 Info and Relationships / 2.4.6 Headings and Labels, Level A/AA)
       13 heading(s), 1 <h1>, no skipped levels. Outline: h1 > h2 > h2 > h3 > h3 > h3 > h3 > h3 > h2 > h3 > h3 > h2 > h2.
[PASS] form_labels (WCAG 1.3.1 Info and Relationships / 3.3.2 Labels or Instructions, Level A)
       All 0 form control(s) have a programmatic label.
[PASS] link_text (WCAG 2.4.4 Link Purpose (In Context), Level A)
       All 44 link(s) have descriptive text.

Summary: 6 pass, 0 warn, 0 fail (of 6 checks)
```

## Examples

- [`examples/sample_report.md`](examples/sample_report.md): Markdown report from the live storefront run above
- [`examples/issues_demo.html`](examples/issues_demo.html): demo page with known issues
- [`examples/issues_demo_report.md`](examples/issues_demo_report.md): Markdown report for the demo page (5 fail, 1 warn)

## Options

| Option | Description |
|---|---|
| `--md FILE` | Write a Markdown report |
| `--csv FILE` | Write a CSV report (one row per finding detail) |
| `--json FILE` | Write the full report as JSON |
| `--timeout SECONDS` | HTTP timeout (default 20) |
| `--strict` | Exit with code 1 if any check fails |

## AODA kits from Nano Empire AI

For Ontario private businesses and non-profits with 20+ employees preparing for the December 31, 2026 deadline:

| Product | Price | Link |
|---|---|---|
| AODA Dec 31 Self-Audit Kit (DIY workbook, prep guide, statement of commitment template) | $49 CAD | https://nanoempire-bidshield-store.vercel.app/aoda-self-audit-kit |
| AODA Website Accessibility Evidence Pack (done-for-you review) | $149 CAD | https://nanoempire-bidshield-store.vercel.app/aoda-website-accessibility-pack |

Storefront: https://nanoempire-bidshield-store.vercel.app/

Questions: rob@nanoempireai.com

Nano Empire AI, Ontario sole proprietorship (BIN 1001588531)

## License

MIT License. See [LICENSE](LICENSE).
