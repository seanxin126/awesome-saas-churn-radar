# Awesome SaaS Churn Radar 📡

**A weekly, evidence-verified log of real B2B buyers publicly abandoning expensive SaaS tools — mined from Hacker News, Reddit, G2, and GitHub.**

No fake testimonials. Every entry includes the **exact verbatim quote**, **buying intent score (1–5)**, **pain category**, and **direct source URL**.

> ⚡ **Want this radar running 24/7 for YOUR specific competitors?**  
> Run it in 1 click on Apify Store: [**SignalRadar (`seanxin/b2b-buying-intent-pain-radar`)**](https://apify.com/seanxin/b2b-buying-intent-pain-radar)  
> *(From $0.015 per qualified signal — noise is filtered before billing. Apify's free $5 credit covers ~330 clean leads.)*

---

## Latest Issue
- [Issue #01 (2026-11-27): Datadog 2x Renewal Shock, HubSpot Trial Fatigue, Parallels & Airtable Churn](./ISSUE_01_2026-11-27.md)

## Weekly Reports & Intel
- [🚨 Special Issue 01: Instantly & Lemlist Deliverability Collapse & Churn Intel (5 Verified Leads)](reports/special_issue_01.md)

## Pain Categories Tracked
- `switching_now`: Subscription expired, canceled, or actively shortlisting alternatives.
- `pricing`: Renewal hikes, hidden fees, or forced tier upgrades.
- `deliverability`: Email bounce rates, domain reputation damage.
- `account_risk`: Sudden bans, locked domains, or forced migrations.
- `evaluation`: Comparing tools and asking peers for recommendations.

## ⚡ Automate This Radar

Want the exact pipeline that mines these reports running daily against **your** competitors, pinging **your** Slack?

- **[Import the n8n SignalRadar workflow →](https://github.com/seanxin126/signalradar-n8n-workflow)** — one-click import, ~2 minutes to set up: daily schedule → [SignalRadar Apify actor](https://apify.com/seanxin/b2b-buying-intent-pain-radar) → `intentScore >= 4` gate → Slack alert with the verbatim quote, source link, and a safe first-reply angle. Noise is filtered *before* billing ($0.015 per qualified signal; Apify's $5 free credit covers ~330 leads).
- Prefer GitHub Actions over n8n? [Automate Your Own Repo](#automate-your-own-repo) below: fork this repo and run the weekly radar from a GitHub secret.

## Automate Your Own Repo
Fork this repo, add `APIFY_TOKEN` to your GitHub Actions secrets, and `.github/workflows/weekly-radar.yml` will auto-update `reports/latest.md` every Monday.
