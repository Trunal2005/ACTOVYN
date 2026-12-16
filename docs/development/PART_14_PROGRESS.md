# Part 14 publication checkpoint

The source publication was prepared separately from the workstation copy. The workspace, reference folders and private databases stay local.

## Verification

- A newly created Windows virtual environment installed the pinned lock and passed pip check. An independent npm ci populated a new dependency directory. Frontend tests, strict TypeScript and production build passed.
- The first clean backend run skipped three optional native OCR tests. With the existing verified OCR installation explicitly supplied, all 123 backend tests passed. No native binaries or pretrained weights are tracked.
- An isolated production browser run checked 15 routes at four widths, validated the bundled research summary, and exercised an assisted read. The new demo store on port 8013 was seeded from synthetic data.
- The clean checkout exposed a missing browser evidence directory and a misconfigured demo origin. The browser runner now creates its report directory. Production accepts only the loopback origins for its trusted configured port. The development origins retain their existing settings.
- Hashes for the optional CPython 3.13 Windows x64 training wheels matched PyPI release records. Training was outside this milestone. A new release of either model was also outside this milestone.
- The publication replaced the supplied static fallback illustrations with renders of the original procedural VYN rig. It retains the font and Swagger license files and the React Bits in-application notices. See the [licensing status](../../LICENSING.md).

The [public research summaries](../research-results/README.md) omit private run identifiers and logs. The [source audit](../../scripts/audit_publication.py) checks staged paths, structured Office files and local secret patterns. It does not contact external scanners. No GitHub Actions workflow is required. Native acceptance remains documented in the [manual checklist](../final/MANUAL_ACCEPTANCE.md).

## Zero-Cost Compliance Report

Additional expenditure and mandatory additional runtime cost were both ₹0. This part reused Git for Windows, the signed-in GitHub CLI, the existing public repository, current local dependencies and local providers. No billing, subscription, LFS storage, hosted inference, paid asset or hardware purchase was needed. Downloads were limited to locked dependencies and verification of their public metadata.
