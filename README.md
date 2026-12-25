# Job market radar

**What do companies really ask for in each type of job?** This tool reads job ads straight from company career pages and turns them into one interactive report: skills, salaries, languages, years of experience and remote options for 39 types of job.

![Report for AI and automation roles in Europe](docs/report.png)

## The data (25 December 2026)

- 891,219 job ads read from 8 public job boards: Greenhouse, Lever, Ashby, Workable, SmartRecruiters, Recruitee, Personio and Teamtailor.
- 232,701 distinct open ads from 24,879 companies match one of the 39 job types. 154,196 of them include the full text used to extract skills.
- No LinkedIn, Indeed, Glassdoor or InfoJobs.

**[Open the live report](https://job-market-radar.kyryldubilyer.workers.dev/)** (in Spanish). It is also in `docs/index.html`, a single file that needs no server.

## Ask it from Claude or any MCP client

The same data is available through a public MCP server, a standard way to give AI assistants access to tools. Free, no account, read only.

```
https://job-market-radar.kyryldubilyer.workers.dev/mcp
```

- **Claude Code:** `claude mcp add --transport http job-market-radar https://job-market-radar.kyryldubilyer.workers.dev/mcp`
- **Claude (web or desktop):** Settings, Connectors, add a custom connector and paste the address.

| Tool | Question it answers |
|---|---|
| `job_requirements` | What do companies ask for in technical support jobs open to Spain? |
| `match_jobs` | I know Python, SQL and HubSpot. Which jobs fit me and what am I missing? |
| `compare_jobs` | How do customer success and technical support differ? |
| `skill_demand` | Which jobs ask for n8n? |
| `list_jobs` | Which job types are there? |

It returns totals and percentages, never the text of the ads. It counts which tool is used and from which program, but does not store questions or IP addresses. Each IP address is limited to about 60 requests per minute. The server is in `mcp/`: a Cloudflare Worker with no dependencies that supports MCP version 2026-07-28 and the two before it.

## How it works

1. **Discover** companies and their job boards.
2. **Download** their ads, with at most 5 requests at a time per provider.
3. **Classify** country, remote policy, job family, level and languages.
4. **Extract** 197 skills, salary and years of experience, then build the report.

Everything uses rules and keywords, with no AI model, so each figure can be traced and the whole run costs nothing.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe barrer.py todo            # everything, takes hours the first time
.venv\Scripts\python.exe barrer.py mercado         # add new ads to the report, seconds
```

To run the MCP server on your own machine:

```
cd mcp
npm run dev      # http://localhost:8791/mcp
npm test         # in another terminal
```

## Decisions worth explaining

- **One ad posted in 40 cities counts once.** Otherwise big chains would decide the ranking.
- **A company cannot promote its own tool.** "Stripe" does not count as a skill in ads from Stripe, and each company adds at most 15 ads per job type to the skills and salaries.
- **It says when it does not know.** Under 30 ads with text there are no percentages, and under 15 published salaries there is no median. The report lists what is missing.
- **Ambiguous words get their own rule.** "Excel" is also a verb, "Go" is also a verb, and "première" is not Adobe Premiere.
- **Updating gives the same result as starting over.** Tested by removing the last 30,000 ads, updating, and comparing: identical output.

## Limits

These job boards are used mostly by tech and international companies, so this is not the whole job market. An ad that names a skill does not always require it. SmartRecruiters rarely gives the full text. Salaries are the ones companies choose to publish.

Built by [Kyrylo Dubilyer](https://www.linkedin.com/in/kyrylo-dubilyer), working with AI coding agents (Claude Code). Code comments are in Spanish.
