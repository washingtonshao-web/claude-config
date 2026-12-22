# Publishing and protected pages

For inspection of a locked page, go straight to “Protected pages”. For a release follow the agent's standing shipping instructions, project permissions and `review.md`. Preserve the canonical slug. Commit and push source before publishing.

## Release

- Publish a single self-contained HTML page with the Falconshire Publisher connector when it is available. A site with local images, data files, map tiles or several pages, or any site when the connector is missing, goes through python "E:\Claude\sites\publish.py" <site-dir>. Use one publishing route per release. Preserve the existing fixed-IP sites server (AWS Singapore), access setup, and Bunnynook mirror unless I explicitly request a change.
- Before publishing, declare `<meta name="page-type">` and clear every `fails` and `unfinished` entry from `python scripts/page_check.py <built page>`. After release, `publish.py` checks every declaration, measures up to eight pages including home and records the home type in `pages/<slug>/SITE.json`. After Publisher, `pages_commit.py` checks the recorded file (use `--no-type-check` for bulk re-recording). Both report under `page_type` without affecting the release or exit code.
- After a connector publish, run `E:\Claude\sites\pages_commit.py` with the page, URL, owner and agent per the standing site instructions. Verify the source and release record reached GitHub. Read warnings and actual results on either route. `page_type` measures local files. The `publish.py` mobile check covers iPhone and 375px in light mode and may fall back to the local build behind login. Neither summary proves the live page works.
- Verify the deployed version and actual page over HTTPS. For qc-site projects run `site.live` right after release and follow up on findings. Distinguish what was compared, sampled, skipped or inaccessible. A missing or refused login cookie leaves the authenticated view unknown even if server files match.

## Generated sites and auto-publish

- A site rebuilt by a script (the daily auto-publish list below, the monthly report, the 小红书 radar, any generator) carries the type in its template, so every rebuild is checked the same way; put the tag in the template when you add one. `E:\Claude\sites\page-types.json` lists these sites, where each one's tag lives, and a fallback type `publish.py` uses when a page arrives without it. When a type's contract changes, rerun `page_check.py` on each site in that list.
- Auto-publish from GitHub (daily on WIN-SRN4BNNK79B, right after the 04:00 AI Config Sync; result in Falcon Toolkit's AI Config Sync status): a site listed in `E:\Claude\sites\autopublish.json` is rebuilt from its newest version tag and published with publish.py when that tag is newer than the live site. Commits on main never publish by themselves. To release such a site, push a version tag (`gh release create v1.2.1` or `git tag v1.2.1 && git push --tags`); to add a site, give it build steps in that file (never one whose live data comes from elsewhere, such as quota). By hand: `python E:\Claude\sites\site_autopublish.py --dry-run`.

## Website Library and delivery

- A site's library title, description, category and tags follow `publisher/METADATA-STYLE.md` in the GitHub repo washingtonshao-web/model-switchboard.
- Website Library card icon: a new site's card shows two letters until its icon file exists, and a renamed site loses its icon (the file is named after the subdomain). `publish.py` and the Publisher connector say so after a publish; on any route, add the icon then with `python E:/Claude/sites/library_icon.py <slug> <image>` (`--style` and `--reference` give the look, `--from <old-slug>` carries an icon over after a rename, `--missing` lists every card without one). It shows on the next page load; no Library release is needed.
- Report a published page as a labelled markdown link, `[站点名](https://<slug>.falconshire.com/)`; say 密码保护 or the version in a separate sentence, never straight after a bare URL.

## Protected pages

- Password-protected `*.falconshire.com` pages (any PC with the `static-sites-prod` SSH key; no password, nothing for me to do): the sites host signs fresh one-year login cookies (`falconshire-ops login-cookies`) and `scripts/falcon_login.py` uses them. Screenshots: `shoot.py <url> --login`. Read a page: `python scripts/falcon_login.py --text <url>`; check access: `--check <url>`. A site's own in-page PIN (health: `hr-unlock`) goes in `--storage KEY=VALUE`. Interactive Playwright MCP browser: run `python scripts/falcon_login.py` while that browser is closed (it writes `~\.claude\playwright-profile`; refuses when another session has the profile open). Don't use curl or WebFetch for these pages, and don't type the password.
