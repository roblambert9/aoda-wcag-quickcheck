#!/usr/bin/env python3
"""AODA WCAG 2.0 quick-checker (Python 3 standard library only, zero pip installs).

Runs deterministic static HTML checks related to WCAG 2.0 Level A and AA
success criteria on a web page URL or a local HTML file.

Usage:
  python3 aoda_check.py https://example.com
  python3 aoda_check.py https://example.com --md report.md --csv report.csv
  python3 aoda_check.py page.html --json report.json

This is an automated static HTML quick-check. It does not replace a full
manual WCAG 2.0 AA audit and it is not legal advice.
"""
import argparse
import csv
import json
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urlparse

USER_AGENT = "aoda-wcag-quickcheck/1.0 (+https://github.com/roblambert9/aoda-wcag-quickcheck)"

HEADINGS = {"h1", "h2", "h3", "h4", "h5", "h6"}
LABELABLE_INPUT_SKIP = {"hidden", "submit", "reset", "button", "image"}
VAGUE_LINK_TEXT = {
    "click here", "here", "read more", "more", "learn more", "details", "more details",
    "link", "this link", "click", "continue", "go", "see more", "view more", "info",
    "more info", "download",
}
SKIP_TEXT_CONTAINERS = {"script", "style", "template", "noscript"}


def norm(text):
    return " ".join((text or "").split())


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.html_seen = False
        self.html_lang = None
        self.title_seen = False
        self.title_parts = []
        self.in_title = False
        self.images = []          # dicts: src, alt_present, line
        self.headings = []        # dicts: level, text, line
        self.open_headings = []
        self.controls = []        # form controls
        self.labels_for = set()
        self.label_depth = 0
        self.links = []
        self.open_links = []
        self.ids = set()
        self.skip_depth = 0

    # helpers
    @staticmethod
    def attrs_dict(attrs):
        out = {}
        for k, v in attrs:
            if k not in out:
                out[k] = v
        return out

    def handle_starttag(self, tag, attrs):
        a = self.attrs_dict(attrs)
        line = self.getpos()[0]
        if a.get("id"):
            self.ids.add(a["id"])
        if tag in SKIP_TEXT_CONTAINERS:
            self.skip_depth += 1
        if tag == "html":
            self.html_seen = True
            self.html_lang = a.get("lang")
        elif tag == "title" and not self.title_seen:
            self.title_seen = True
            self.in_title = True
        elif tag == "img":
            self.images.append({"src": a.get("src") or "", "alt_present": "alt" in a,
                                "alt": a.get("alt"), "role": (a.get("role") or "").lower(),
                                "aria_hidden": (a.get("aria-hidden") or "").lower(), "line": line})
            for link in self.open_links:
                if a.get("alt"):
                    link["img_alt"].append(a.get("alt"))
        elif tag in HEADINGS:
            h = {"level": int(tag[1]), "text": [], "aria_label": a.get("aria-label"), "line": line}
            self.headings.append(h)
            self.open_headings.append(h)
        elif tag == "label":
            self.label_depth += 1
            if a.get("for"):
                self.labels_for.add(a["for"].strip())
        elif tag in ("input", "select", "textarea"):
            itype = (a.get("type") or "text").strip().lower() if tag == "input" else tag
            if tag == "input" and itype in LABELABLE_INPUT_SKIP:
                if itype == "image" and "alt" not in a:
                    self.images.append({"src": a.get("src") or "", "alt_present": False, "alt": None,
                                        "role": "", "aria_hidden": "", "line": line, "input_image": True})
                return
            self.controls.append({
                "tag": tag, "type": itype, "id": (a.get("id") or "").strip(),
                "name": a.get("name") or "", "aria_label": norm(a.get("aria-label")),
                "aria_labelledby": norm(a.get("aria-labelledby")), "title": norm(a.get("title")),
                "wrapped_in_label": self.label_depth > 0, "line": line,
            })
        elif tag == "a" and "href" in a:
            link = {"href": a.get("href") or "", "text": [], "aria_label": norm(a.get("aria-label")),
                    "aria_labelledby": norm(a.get("aria-labelledby")), "title": norm(a.get("title")),
                    "img_alt": [], "line": line}
            self.links.append(link)
            self.open_links.append(link)
        elif tag in ("svg",) and self.open_links:
            pass

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in SKIP_TEXT_CONTAINERS:
            self.skip_depth = max(0, self.skip_depth - 1)
        if tag == "label":
            self.label_depth = max(0, self.label_depth - 1)

    def handle_endtag(self, tag):
        if tag in SKIP_TEXT_CONTAINERS:
            self.skip_depth = max(0, self.skip_depth - 1)
        if tag == "title":
            self.in_title = False
        elif tag in HEADINGS:
            for i in range(len(self.open_headings) - 1, -1, -1):
                if self.open_headings[i]["level"] == int(tag[1]):
                    del self.open_headings[i]
                    break
        elif tag == "label":
            self.label_depth = max(0, self.label_depth - 1)
        elif tag == "a" and self.open_links:
            self.open_links.pop()

    def handle_data(self, data):
        if self.in_title:
            self.title_parts.append(data)
        if self.skip_depth:
            return
        for h in self.open_headings:
            h["text"].append(data)
        for link in self.open_links:
            link["text"].append(data)


def load_source(target, timeout):
    parsed = urlparse(target)
    if parsed.scheme in ("http", "https"):
        req = urllib.request.Request(target, headers={"User-Agent": USER_AGENT,
                                                      "Accept": "text/html,application/xhtml+xml"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
            charset = resp.headers.get_content_charset() or "utf-8"
            final_url = resp.geturl()
            status = resp.status
        try:
            html = raw.decode(charset, errors="replace")
        except LookupError:
            html = raw.decode("utf-8", errors="replace")
        return html, final_url, status
    if parsed.scheme == "file":
        target = urllib.request.url2pathname(parsed.path)
    with open(target, "rb") as fh:
        raw = fh.read()
    return raw.decode("utf-8", errors="replace"), target, None


def finding(check, sc, level, status, message, items=None):
    return {"check": check, "wcag_sc": sc, "level": level, "status": status,
            "message": message, "items": items or []}


def run_checks(parser):
    results = []

    # 1. Page language (SC 3.1.1, Level A)
    lang = (parser.html_lang or "").strip()
    if lang:
        results.append(finding("html_lang", "3.1.1 Language of Page", "A", "pass",
                               'The <html> element declares lang="%s".' % lang))
    else:
        results.append(finding("html_lang", "3.1.1 Language of Page", "A", "fail",
                               "The <html> element has no lang attribute." if parser.html_seen
                               else "No <html> element with a lang attribute was found."))

    # 2. Page title (SC 2.4.2, Level A)
    title = norm("".join(parser.title_parts))
    if parser.title_seen and title:
        results.append(finding("page_title", "2.4.2 Page Titled", "A", "pass",
                               'Page title: "%s".' % title))
    elif parser.title_seen:
        results.append(finding("page_title", "2.4.2 Page Titled", "A", "fail",
                               "A <title> element exists but is empty."))
    else:
        results.append(finding("page_title", "2.4.2 Page Titled", "A", "fail",
                               "No <title> element was found."))

    # 3. Image alt text (SC 1.1.1, Level A)
    missing_alt = [im for im in parser.images if not im["alt_present"]]
    empty_alt = [im for im in parser.images if im["alt_present"] and not norm(im["alt"])]
    img_items = ['line %d: <img src="%s"> has no alt attribute' % (im["line"], im["src"]) for im in missing_alt]
    if missing_alt:
        results.append(finding("image_alt", "1.1.1 Non-text Content", "A", "fail",
                               "%d of %d image(s) have no alt attribute." % (len(missing_alt), len(parser.images)),
                               img_items))
    else:
        results.append(finding("image_alt", "1.1.1 Non-text Content", "A", "pass",
                               "All %d image(s) have an alt attribute (%d with empty alt, treated as decorative)."
                               % (len(parser.images), len(empty_alt))))

    # 4. Headings (SC 1.3.1 Level A, SC 2.4.6 Level AA)
    heads = parser.headings
    h1_count = sum(1 for h in heads if h["level"] == 1)
    problems = []
    if not heads:
        problems.append("No headings (h1 to h6) were found.")
    elif h1_count == 0:
        problems.append("No <h1> heading was found.")
    skips = []
    prev = None
    for h in heads:
        if prev is not None and h["level"] > prev + 1:
            skips.append('line %d: heading level jumps from h%d to h%d ("%s")' % (
                h["line"], prev, h["level"], norm("".join(h["text"])) or norm(h["aria_label"]) or "no text"))
        prev = h["level"]
    problems.extend(skips)
    if h1_count > 1:
        note = " Note: %d <h1> elements found (allowed, but review that the outline is clear)." % h1_count
    else:
        note = ""
    outline = " > ".join("h%d" % h["level"] for h in heads[:40]) + (" > ..." if len(heads) > 40 else "")
    if problems:
        status = "fail" if (not heads or h1_count == 0) else "warn"
        results.append(finding("headings", "1.3.1 Info and Relationships / 2.4.6 Headings and Labels", "A/AA",
                               status, "%d heading(s), %d <h1>.%s Outline: %s.%s" % (
                                   len(heads), h1_count, "".join(" " + p for p in problems if not p.startswith("line")),
                                   outline or "none", note),
                               skips))
    else:
        results.append(finding("headings", "1.3.1 Info and Relationships / 2.4.6 Headings and Labels", "A/AA",
                               "pass", "%d heading(s), %d <h1>, no skipped levels. Outline: %s.%s" % (
                                   len(heads), h1_count, outline, note)))

    # 5. Form labels (SC 1.3.1 Level A, SC 3.3.2 Level A)
    unlabeled = []
    title_only = []
    for c in parser.controls:
        labelled = (c["wrapped_in_label"] or (c["id"] and c["id"] in parser.labels_for)
                    or c["aria_label"] or c["aria_labelledby"])
        desc = 'line %d: <%s%s%s>' % (c["line"], c["tag"],
                                      ' type="%s"' % c["type"] if c["tag"] == "input" else "",
                                      ' name="%s"' % c["name"] if c["name"] else (' id="%s"' % c["id"] if c["id"] else ""))
        if labelled:
            continue
        if c["title"]:
            title_only.append(desc + ' relies only on title="%s"' % c["title"])
        else:
            unlabeled.append(desc + " has no label, wrapping <label>, aria-label, or aria-labelledby")
    if unlabeled:
        results.append(finding("form_labels", "1.3.1 Info and Relationships / 3.3.2 Labels or Instructions", "A",
                               "fail", "%d of %d form control(s) have no programmatic label." % (
                                   len(unlabeled), len(parser.controls)), unlabeled + title_only))
    elif title_only:
        results.append(finding("form_labels", "1.3.1 Info and Relationships / 3.3.2 Labels or Instructions", "A",
                               "warn", "%d of %d form control(s) rely only on a title attribute." % (
                                   len(title_only), len(parser.controls)), title_only))
    else:
        results.append(finding("form_labels", "1.3.1 Info and Relationships / 3.3.2 Labels or Instructions", "A",
                               "pass", "All %d form control(s) have a programmatic label." % len(parser.controls)))

    # 6. Link text (SC 2.4.4, Level A)
    empty_links = []
    vague_links = []
    for lk in parser.links:
        text = norm("".join(lk["text"]))
        accessible = text or lk["aria_label"] or lk["aria_labelledby"] or norm(" ".join(lk["img_alt"]))
        if not accessible:
            if lk["title"]:
                vague_links.append('line %d: <a href="%s"> has no text, only title="%s"' % (lk["line"], lk["href"], lk["title"]))
            else:
                empty_links.append('line %d: <a href="%s"> has no link text or accessible name' % (lk["line"], lk["href"]))
            continue
        key = accessible.lower().strip(" .!?:;>\u00bb\u203a\u2192")
        if key in VAGUE_LINK_TEXT and not lk["aria_label"]:
            vague_links.append('line %d: <a href="%s"> link text is vague: "%s"' % (lk["line"], lk["href"], accessible))
    if empty_links:
        results.append(finding("link_text", "2.4.4 Link Purpose (In Context)", "A", "fail",
                               "%d of %d link(s) have no text; %d have vague text." % (
                                   len(empty_links), len(parser.links), len(vague_links)),
                               empty_links + vague_links))
    elif vague_links:
        results.append(finding("link_text", "2.4.4 Link Purpose (In Context)", "A", "warn",
                               "%d of %d link(s) have vague or title-only text." % (len(vague_links), len(parser.links)),
                               vague_links))
    else:
        results.append(finding("link_text", "2.4.4 Link Purpose (In Context)", "A", "pass",
                               "All %d link(s) have descriptive text." % len(parser.links)))
    return results, title


def summarize(results):
    counts = {"pass": 0, "warn": 0, "fail": 0}
    for r in results:
        counts[r["status"]] += 1
    return counts


def print_report(report):
    print("AODA WCAG 2.0 quick-check:", report["target"])
    if report["final_url"] != report["target"]:
        print("  resolved to:", report["final_url"])
    if report["http_status"] is not None:
        print("  HTTP status:", report["http_status"])
    print()
    for r in report["checks"]:
        print("[%s] %s (WCAG %s, Level %s)" % (r["status"].upper(), r["check"], r["wcag_sc"], r["level"]))
        print("       " + r["message"])
        for item in r["items"][:25]:
            print("       - " + item)
        if len(r["items"]) > 25:
            print("       - ... %d more (see --md, --csv, or --json output)" % (len(r["items"]) - 25))
    c = report["summary"]
    print()
    print("Summary: %d pass, %d warn, %d fail (of %d checks)" % (c["pass"], c["warn"], c["fail"], len(report["checks"])))
    print("Static HTML quick-check only. Not a full WCAG 2.0 AA audit and not legal advice.")


def md_escape(s):
    return str(s).replace("|", "\\|").replace("\n", " ")


def write_md(path, report):
    c = report["summary"]
    lines = ["# AODA WCAG 2.0 Quick-Check Report", "",
             "- Target: %s" % report["target"]]
    if report["final_url"] != report["target"]:
        lines.append("- Resolved to: %s" % report["final_url"])
    if report["http_status"] is not None:
        lines.append("- HTTP status: %s" % report["http_status"])
    lines += ["- Page title: %s" % (report["page_title"] or "(none)"),
              "- Summary: %d pass, %d warn, %d fail (of %d checks)" % (c["pass"], c["warn"], c["fail"], len(report["checks"])),
              "", "| Status | Check | WCAG SC | Level | Result |", "|---|---|---|---|---|"]
    for r in report["checks"]:
        lines.append("| %s | %s | %s | %s | %s |" % (r["status"].upper(), r["check"], r["wcag_sc"], r["level"],
                                                    md_escape(r["message"])))
    details = [r for r in report["checks"] if r["items"]]
    if details:
        lines += ["", "## Details", ""]
        for r in details:
            lines.append("### %s (%s)" % (r["check"], r["status"].upper()))
            lines.append("")
            for item in r["items"]:
                lines.append("- %s" % item)
            lines.append("")
    lines += ["", "---", "",
              "Automated static HTML quick-check. It does not replace a full manual WCAG 2.0 AA audit and is not legal advice.",
              ""]
    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def write_csv(path, report):
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["target", "check", "wcag_sc", "level", "status", "message", "detail"])
        for r in report["checks"]:
            if r["items"]:
                for item in r["items"]:
                    w.writerow([report["target"], r["check"], r["wcag_sc"], r["level"], r["status"], r["message"], item])
            else:
                w.writerow([report["target"], r["check"], r["wcag_sc"], r["level"], r["status"], r["message"], ""])


def main(argv=None):
    ap = argparse.ArgumentParser(description="Static HTML WCAG 2.0 A/AA quick-checks for a URL or local HTML file (stdlib only).")
    ap.add_argument("target", help="URL (http/https) or path to a local HTML file")
    ap.add_argument("--md", metavar="FILE", help="write a Markdown report to FILE")
    ap.add_argument("--csv", metavar="FILE", help="write a CSV report to FILE")
    ap.add_argument("--json", metavar="FILE", help="write a JSON report to FILE")
    ap.add_argument("--timeout", type=float, default=20.0, help="HTTP timeout in seconds (default: %(default)s)")
    ap.add_argument("--strict", action="store_true", help="exit with code 1 if any check fails")
    args = ap.parse_args(argv)

    try:
        html, final_url, status = load_source(args.target, args.timeout)
    except urllib.error.HTTPError as exc:
        print("ERROR: HTTP", exc.code, "fetching", args.target, file=sys.stderr)
        return 2
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        print("ERROR: could not load", args.target, ":", exc, file=sys.stderr)
        return 2

    parser = PageParser()
    parser.feed(html)
    parser.close()
    results, title = run_checks(parser)
    report = {"target": args.target, "final_url": final_url, "http_status": status,
              "page_title": title, "checks": results, "summary": summarize(results)}
    print_report(report)
    if args.md:
        write_md(args.md, report)
        print("Wrote Markdown:", args.md)
    if args.csv:
        write_csv(args.csv, report)
        print("Wrote CSV:", args.csv)
    if args.json:
        with open(args.json, "w", encoding="utf-8") as fh:
            json.dump(report, fh, indent=2)
            fh.write("\n")
        print("Wrote JSON:", args.json)
    if args.strict and report["summary"]["fail"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
