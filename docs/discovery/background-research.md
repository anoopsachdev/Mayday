# Background research (public sources)

> Desk research by Claude, 22 December 2026. This is NOT a discovery session and does
> not count towards the M0 gate. Nothing here was said by the mentor. All figures
> describe other companies, not Mayday.

## What the sources say

| Finding | Source | What it suggests for Mayday |
|---|---|---|
| Binary pushes triggered 37% of outages and configuration pushes 31%, in a sample of thousands of Google postmortems | [Google SRE Workbook, Appendix C](https://sre.google/workbook/postmortem-analysis) | Checking recent deployments early is sensible. B0 may be a strong baseline |
| Common mistakes: chasing irrelevant symptoms, assuming a past cause has returned, and trusting coincidental correlations | [Google SRE Book, chapter 12](https://sre.google/sre-book/effective-troubleshooting/) | Supports adding a misleading clue to every fault |
| In a major outage, reduce the impact before looking for the root cause | [Google SRE Book, chapter 12](https://sre.google/sre-book/effective-troubleshooting/) | Challenges our metric: time to root cause may matter less than time to mitigation. Ask the mentor |
| Code or config bugs caused about 40% of the incidents studied. Nearly 80% of those were mitigated without a code or config fix | [Microsoft Research](https://www.microsoft.com/en-us/research/articles/towards-highly-reliable-services-with-aiops/) | Restoring service and fixing the bug are different things. Supports proposing a rollback |
| LLM hypotheses about root causes should not be taken at face value; check that the evidence is sufficient | [Reasoning failures in LLMs for RCA, arXiv 2601.22208](https://arxiv.org/html/2601.22208) | Supports checking evidence in code |
| Engineers are more inclined to trust high-confidence predictions, so wrong ones do the most harm | [PACE-LM, arXiv 2309.05833](https://arxiv.org/pdf/2309.05833) | Supports tracking the confidently wrong rate |

Limits: Google and Microsoft are far larger than our three-service shop. I read
extracts of these pages, not every paper in full.

## Candidate postmortems for case variants

From [danluu/post-mortems](https://github.com/danluu/post-mortems). Chosen from the
summaries in that list. Read each original before basing a case on it.

| Fault type | Candidate | Why it fits |
|---|---|---|
| 1 Bad config | None chosen yet | The list has a whole section on config errors |
| 2 Code regression | None chosen yet | |
| 3 Connection pool | [incident.io](https://incident.io/blog/database-performance) | Many small transactions used up the pool; no single slow query to blame |
| 4 Slow dependency | [CircleCI, 2020](https://discuss.circleci.com/t/postmortem-march-26-april-10-workflow-delay-incidents/30060) | An unrelated upgrade hid the database problem |
| 5 Memory leak | [Amazon EBS](https://aws.amazon.com/message/680342/) | Slow leak that monitoring missed. No restart pattern, so that part is ours |
| 6 Credential | [Cloudflare R2, 2025](https://blog.cloudflare.com/cloudflare-incident-march-21-2025/) | New credentials were deployed to the wrong environment |

The Cloudflare case is also a deployment mistake, so it is a good test for the
labelling tie-break rule (D12).

## What only the mentor can answer

1. What happened in their last real incident, and what misled them?
2. Which metric do they agree to: time to root cause, or time to mitigation?
3. What evidence would they need before approving a rollback?
4. What would make them stop trusting the tool?
5. Which tools do they use, and is a GitHub issue the right output?

Not found publicly: the FDE Launchpad requirements, rejection rules or scorecard.
Ask Xebia for them.
