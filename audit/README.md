# Audit and Release Evidence

This file records only verified facts. It is for release review, not a new development guide.

## Overall status

- P01-P08 are implemented offline MVP projects.
- 90 offline tests passed in the final recorded suite.
- P05 completed a real local Chromium demo with 11/11 steps.
- P07 verified happy and injected-input workflows.
- Five security findings were reviewed and remediated.
- Live AI provider calls are NOT TESTED_LIVE.
- The ecosystem is not production-ready.

## Project test results

| Project | Tests |
|---|---:|
| P01 | 11 |
| P02 | 13 |
| P03 | 13 |
| P04 | 9 |
| P05 | 13 |
| P06 | 12 |
| P07 | 12 |
| P08 | 7 |

## Browser evidence

P05 started local Chromium, opened the loopback demo, filled the login and todo fields, clicked buttons, checked text and visibility, and saved a screenshot.

## Security evidence

The final audit found and fixed:

- test execution from an untrusted workspace;
- scenario-controlled browser host expansion;
- missing AWS/private-key/cookie redaction;
- raw test output in reports; and
- URL credential exposure.

## Dependency evidence

`pip check` found no broken requirements in the tested environment. No dependency vulnerability scanner was available, so no vulnerability scan is claimed.

## Live provider evidence

No provider credential is bundled and no real live provider call was run. Use `NOT TESTED_LIVE` in all reports until a real call is verified.

## Handbook claim check

The 14 main handbook claims were checked against actual code and tests:

- 4 claims were fully supported.
- 7 claims were partly supported.
- 3 claims were conceptual or not implemented.
- 8 material changes were needed for test counts or missing features.

Live-provider statements need to say that live providers are not implemented or verified. P01-P08 may use deterministic offline rules.

## Release readiness

The ecosystem is ready for offline learning and demonstration. It is not production-ready.

Before public distribution, consider:

1. a real container or OS sandbox for P07;
2. a real dependency vulnerability scanner;
3. cross-platform setup checks; and
4. actual live-provider integration only with explicit credentials and verification.

## T020 package evidence

The final ZIP contains 122 files and is about 6.2 MB. It excludes caches, virtual environments, local environment files and generated `output/` folders.
