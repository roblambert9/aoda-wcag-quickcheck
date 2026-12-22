# AODA WCAG 2.0 Quick-Check Report

- Target: examples/issues_demo.html
- Page title: (none)
- Summary: 0 pass, 1 warn, 5 fail (of 6 checks)

| Status | Check | WCAG SC | Level | Result |
|---|---|---|---|---|
| FAIL | html_lang | 3.1.1 Language of Page | A | The <html> element has no lang attribute. |
| FAIL | page_title | 2.4.2 Page Titled | A | A <title> element exists but is empty. |
| FAIL | image_alt | 1.1.1 Non-text Content | A | 1 of 4 image(s) have no alt attribute. |
| WARN | headings | 1.3.1 Info and Relationships / 2.4.6 Headings and Labels | A/AA | 2 heading(s), 1 <h1>. Outline: h1 > h3. |
| FAIL | form_labels | 1.3.1 Info and Relationships / 3.3.2 Labels or Instructions | A | 1 of 5 form control(s) have no programmatic label. |
| FAIL | link_text | 2.4.4 Link Purpose (In Context) | A | 1 of 6 link(s) have no text; 2 have vague text. |

## Details

### image_alt (FAIL)

- line 9: <img src="logo.png"> has no alt attribute

### headings (WARN)

- line 8: heading level jumps from h1 to h3 ("Skipped level heading")

### form_labels (FAIL)

- line 13: <input type="text" name="email"> has no label, wrapping <label>, aria-label, or aria-labelledby
- line 18: <textarea id="message"> relies only on title="Message"

### link_text (FAIL)

- line 22: <a href="/empty"> has no link text or accessible name
- line 24: <a href="/article"> link text is vague: "Click here"
- line 25: <a href="/guide"> link text is vague: "Read more"


---

Automated static HTML quick-check. It does not replace a full manual WCAG 2.0 AA audit and is not legal advice.
