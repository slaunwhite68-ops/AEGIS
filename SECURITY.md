# Security policy (vulnerability disclosure)

AEGIS is a research prototype (v0.4.x). It has no certification or approval of any kind.

## Reporting a vulnerability
Please report suspected vulnerabilities privately. Do not use public issues.
* Use the repository host's private vulnerability reporting ("Report a vulnerability" on the Security tab), or
* email Sarah Lynne at slaunwhite68@gmail.com, with "AEGIS security" in the subject.

Please include affected version or commit, platform, reproduction steps, and impact. If you need encryption, ask for
a key in your first message.

## What to expect
* Acknowledgement within 5 working days. This is a goal, not a contractual commitment.
* An assessment and an expected fix timeline within 20 working days.
* Credit in the CHANGELOG if you want it.
* We ask for up to 90 days before public disclosure, or less by agreement.

## Scope
In scope: the `aegis` package, the packaging scripts, and the release bundles. Especially relevant: anything that
makes AEGIS read private-key material, modify a scanned system, accept a forged report or audit chain, or execute
content from scanned files.

Out of scope: findings in third-party dependencies that are already public (please report those upstream; we will
update pins), and the research code in `SOURCE/` used only for offline experiments.

## Safe harbour
We will not pursue action against good-faith research that follows this policy, avoids privacy violations and
service disruption, and only tests systems you own or are authorised to test.
