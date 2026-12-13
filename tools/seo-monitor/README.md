# SEO / GEO monitoring and developer acquisition

This directory is operational tooling, not product runtime. Never commit access tokens, personal data, private dashboard exports or unredacted model transcripts.

## Measurement contract

- Search Console: use Page indexing report and indexed URL Inspection (not live-test eligibility). Retain property, report date, actual indexed/unknown states, selected canonical, last crawl and source evidence. Record submitted-sitemap totals separately from index counts. Bing: use Site Explorer / URL Inspection and sitemap reports, not IndexNow acceptance. Import both as private evidence using the inspection template.
- Weekly: compare actual Google/Bing impressions, clicks and landing-page counts, branded vs non-branded queries, public stars/forks, authorized GitHub traffic and referral export, qualified issues/discussions and install intent. Public counters alone do not establish conversion or attribution.
- GEO: rerun the fixed unbranded queries in geo_queries.csv in the chosen search-enabled products and record date, locale, region, engine/version and exact cited URL. Preserve redacted source answer or evidence reference. Count exact verified Hardfence citations divided by completed answer runs; unknown/blocked runs are separate. Verify links and whether claims distinguish schema estimates from actual costs. Mentions without a link are separate. Do not fabricate answers, scrape restricted dashboards, or call paid APIs automatically.
- Focus on the highest-intent developer tasks: GitHub MCP context overhead, Claude Code/Codex tool discovery, video/creative workflows and write reliability. Start with English and Chinese. Link each specific article to methodology, JSON data, an appropriate reproducible command, and the GitHub repository. Share only relevant evidence in existing developer communities; no mass outreach or fabricated endorsements.
- Campaign example: `utm_source=github_discussion&utm_medium=organic&utm_campaign=mcp_schema_evidence`. Use on external campaign links, never in canonical/sitemap. GitHub traffic/registries cannot be directly attributed to a campaign without supporting evidence. The CSV tracks real observations only.
- The weekly Actions job stores public metrics and the live audit as artifacts for 90 days. Export them periodically to an authorized private evidence store for longer retention. Private source connectors and engine accounts must be explicitly authorized before retrieving data; until then all private metrics remain null.

## Phase 2 operational checks

- Use FLAGSHIP.md as a ready-to-review distribution draft. No outreach is sent automatically.
- The query set has 30 fixed unbranded cases. Keep failed/blocked runs separate; never substitute a mention for a verified citation.
- For Google and Bing, verify the URL-prefix property and submit the canonical sitemap. Inspect 30 stratified URLs first (one index, one tool, one roundup per language). Obtain account authorization before reading/exporting indexed status. Record unknown until an actual report is retrieved.
- Missing previous deployed manifest blocks automatic deployment; a first-time bootstrap is an explicit workflow_dispatch input only. If notification fails after deploy, retain the prior manifest and audit artifact; reconcile and replay the changed URLs deliberately rather than treating deployment as a successful notification.
