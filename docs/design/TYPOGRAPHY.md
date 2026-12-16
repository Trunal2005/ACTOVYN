# Typography

The baseline Chromium audit confirmed the variable Inter file loaded. Workspace headings used 37px, 40.7px line height and -1.70px tracking at 1440px. The primary composer button used 11px. Reuse the existing local font and adjust roles at the point of use.

The redesigned Workspace title measured 36px, 43.92px line height and -0.864px tracking at the same width. Sampled token contrasts included 17.45:1 for main text, 7.05:1 for muted text on a panel, and 3.35:1 for the stronger control outline on a panel. The Chromium matrix recorded no page-level horizontal overflow across 117 route and viewport combinations. These checks cover the sampled colors and routes. Raw contrast (local run evidence) · Raw browser matrix (local run evidence)

| Role | Size | Weight | Line height |
| --- | --- | --- | --- |
| Landing headline | 39–72px | 610 | 1.12 |
| Workspace page heading | 29.6–36px | 620 | 1.22 |
| Section heading | 20.8px | 600–610 | 1.35–1.40 |
| Panel heading | 16.8px | 600 | 1.40 |
| Body and controls | 15px and 14px | 400–570 | 1.4–1.65 |
| Secondary labels | 13px | 400–570 | 1.45–1.55 |

Inter stays local. Instrument Serif remains scoped to the landing accent. The stack includes installed Nirmala UI and Mangal for Devanagari, and Cascadia Mono or Consolas for source and diagnostics. Use tabular numerals for model timing and research tables.

Compare the paired Workspace and Landing screenshots under `test-output/part-08/before/` and `test-output/part-08/after/`. The populated Artifact Studio screenshot shows English, code-like text, and Devanagari in a real editor and preview.
