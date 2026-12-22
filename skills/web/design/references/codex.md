# Design in Codex

Use the same design rules. The files below are in the parent design folder. Apply only the rows for the work at hand.

| Claude step | In Codex |
|---|---|
| Publish an Artifact ([artifact.md](../artifact.md)) | No Artifacts. For my eyes only, use local HTML. For a page others will open, follow [publish.md](../publish.md) and `$publish-aws-static-site` for deployment and the Website Library. Use one route, Falconshire Publisher (`publish_static_site` on falconshire-publisher) or `E:\Claude\sites\publish.py`. In both local and published files, use the kit and `apply_kit.py` as in the Artifact instructions. |
| artifact-design skill | Not in Codex. Its contract that matters off claude.ai: a 2–4 word `<title>`, an explicit `body` background, no horizontal scroll at 375 px, 16px side gutter. The kit already meets the rest. |
| dataviz skill (chart method) | Unavailable in Codex. Follow [charts.md](../charts.md), including its annotation and source exceptions. |
| Images through the codex-gpt skill ([images.md](../images.md)) | Use Codex's own image generation with the same prompt template, saving into the project. |
| Verdict ([review.md](../review.md) §3) | Use the current global independent-review instructions and skill for model, effort, eligibility, fallbacks and records. Require a reviewer who can see the images. Keep §3's evidence, comparisons and four questions. Respect the marathon gate and worker roles. If independent review is required but unavailable, report 独立复核未完成. Self-review cannot fill that gap. |
| design_guard hook | The sync installs the same reminder hook for Codex (`required_hooks` in ai-config `sync/config.json`). Nothing to run. It reminds until the current text of `SKILL.md` has been read in this chat, and again after the rules change. |

Use `~/.codex/skills/design/scripts/` for `shoot.py`, `tokens.py` and the other design scripts. Keep scratch and screenshots in the project's `.tmp`. Pass `--out <project>/.tmp/shoot/<run>` on every `shoot.py` call, including verdict recording. Keep the site's delivery log as in §1.
