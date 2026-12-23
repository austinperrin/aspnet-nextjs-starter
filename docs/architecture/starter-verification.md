# Starter Repository Verification

[Docs](../README.md) > [Architecture](README.md) > Starter Repository Verification

This record captures setup evidence for this repository. The
[repository settings checklist](repository-settings.md) owns the required
controls. A project created from this starter must verify its own settings and
checks; the [initialization runbook](../runbooks/initialize-repository.md)
removes this repository-specific record during project setup.

## Target and Review Policy

On 2026-12-23, the repository was public, used `main` as its default branch, and
was not yet enabled as a GitHub template. The active
[Main branch review and checks ruleset](https://github.com/austinperrin/aspnet-nextjs-starter/rules/30343326)
targeted `main` with no bypass actors. It required pull requests, resolved review
conversations, an up-to-date branch, and the three GitHub Actions checks listed in
the [settings checklist](repository-settings.md#required-pull-request-checks).
It blocked branch deletion and force pushes and allowed squash merges only.

The required approval count was zero for the sole maintainer; required CODEOWNERS
approval was disabled. Repository settings allowed squash merging only, used the
PR title as the squash commit title, and deleted merged branches. The Actions
policy required full commit SHA pins and allowed the reviewed checkout action;
the default workflow token was read-only. Dependabot alerts and security updates
were enabled. These observations do not verify every enforcement scenario.

## Observed Results

| Area | Evidence |
| :--- | :--- |
| Repository and external checks | The [repository and external checks](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51445937705) passed for commit `6e7f2e4` on [PR #1](https://github.com/austinperrin/aspnet-nextjs-starter/pull/1). The earlier [external check](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51439943636/job/158954363085) failed on Vale spelling; the reviewed vocabulary update resolved it. |
| Renamed checks | The [renamed repository and tool and security checks](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51453768707) passed for commit `63d5595`. The active ruleset was updated to require those names from GitHub Actions; its other controls remained unchanged. |
| PR-title validation | A temporary [invalid title failed](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51440146826); restoring the original title [passed](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51440191263). |
| Credential scan | A [manual run on main](https://github.com/austinperrin/aspnet-nextjs-starter/actions/runs/51440048661) passed at `6f45a3f`. This does not verify scheduled execution. |
| Local checks | The local repository suite passed before the vocabulary update; five optional external-tool integrations were skipped. The pinned Vale and Google prose rules passed locally after the update. |
| Reporting and template paths | The maintainer confirmed that the listed address is monitored for both security and conduct reports. The issue and PR template files and their linked policy and contribution files exist on the initialization branch. |

## Remaining Verification

Verify issue-form and pull-request-template rendering and links in GitHub after
the initialization changes reach the default branch. Verify scheduled scanner
activation, an applicable Dependabot update job, and external-fork contribution
behavior when available.
CODEOWNERS is assigned on the initialization branch; review requests and owner
approval cannot be verified as an independent review with the sole maintainer.
On 2026-12-23, the PR was still a draft and had not been merged.

## Related Documents

- [Repository settings and verification](repository-settings.md) - Required controls and evidence.
- [CI workflows and enforcement](ci-cd.md) - Jobs and activation boundaries.
- [Repository foundation](../roadmap/milestone-0-repository-foundation.md) - Baseline and project progress.
- [GitHub configuration runbook](../runbooks/configure-github.md) - Live setup and review procedure.
