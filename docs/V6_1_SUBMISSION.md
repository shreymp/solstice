# Submission guide

Rules read on December 27, 2026 from the official ORISE pages and the October 2026 guidebook PDF. An AI agent wrote this guide. **Nothing here says the entry is ready. It is not: the parts below marked "people" do not exist yet.**

## The clock

| | Website (timeline, rules, FAQ) | Guidebook PDF, October 2026 |
|---|---|---|
| Registration closed | **December 23, 5:00 pm Eastern** | December 18 |
| Project due | **Monday, December 28, 5:00 pm Eastern** (2:00 pm Pacific) | December 23 |

The two disagree. We go by the website, because the guidebook itself says it does not replace the official rules, and the rules page gives the later dates. The FAQ says late registrations are not approved and the system will not let such a team submit.

**If the team was not registered by December 23, it cannot enter this year.** Check that before anything else. Questions: SI.Challenge@doe.gov.

The Team Leader can edit or replace the entry, and change its track, until the deadline. Changing the project after it can disqualify the team.

## Who can enter

- Middle school (grades 6 to 8) or high school (9 to 12): 1 to 4 students and one Team Leader. One grade band per team, one team per student. (One FAQ line says 1 to 5 for club teams. The rules say 1 to 4.)
- Team Leader: 21 or older, and a full-time teacher, a leader of an approved community group, or the lead researcher on an eligible National Science Foundation grant. A one-student team needs a teacher from the same school. A community group needs at least two members from different households.
- Everyone: U.S. citizen, U.S. national or lawful permanent resident. Proof is asked for at the state, regional and national levels.
- Not on a 2026 regional champion team in the same category.
- A signed parent or guardian release for each student and a signed adult release for the Team Leader. A typed name is not enough: ink or a secure e-signature. The release lets the government publish names, images and comments. Read it first.
- "100% of the project's content must be original content and created specifically for the Challenge after August 1, 2026."
- Not saying that an AI tool was used can disqualify a team.

## Which track

| | Trailblazer | Standard |
|---|---|---|
| Must show | Nationwide impact **and** something new. Both are pass or fail before scoring | A need of students, families or a community |
| Our evidence | National impact: **not shown**. New: **thin**, see below | A community need: **the team must name a real one** |
| Sections | Standard's eight plus "Research Supporting the Novel Approach" | Title page, summary, objective, solution, safety, learning achievements, next steps, references |
| Fallback | "All other projects should be entered into the Standard Track." Switch in the portal before the deadline | Not needed |

**On today's evidence, Standard fits.** Choose Trailblazer only if the students can defend both gates themselves. No rule we found moves a rejected Trailblazer entry to Standard after the deadline.

## Is it new? What a search found

| Part of CloudProbe | Earlier work | What is left to claim |
|---|---|---|
| Compare a solar unit with its neighbors | "Performance to Peers", [Leloux and others, 2014](https://arxiv.org/abs/1410.6946) | Nothing |
| Running median and capped running sum against other strings | A [University of Oslo study](https://www.duo.uio.no/handle/10852/85945) of small losses in large solar plants. A search listing says it compares moving-median and running-sum charts. **We could not open it. Read it before you write** | Probably nothing. v6's detector is this kind of rule |
| Light limits what a monitor can see | [Zhao and others, 2011](https://ece.northeastern.edu/groups/power/lehman/Publications/Pub2011/2011_9_Zhao.pdf), and newer work on detection limits that change with light | A counted table for one farm. A measurement, not an invention |
| Do not trust a cleared alarm at once | Common advice for operators | The advice is not new |
| **Pick the next half hour that could show the old loss, and fix it before looking** | We did not find it in two short searches | The only candidate. In our tests a planned look found a shadow about 90% of the time and a random one 18%. **v5 found it just as often as v6**, and no trained model was needed |

Say "we did not find it". Never say "first". This was not a full literature or patent search.

## National impact: what is missing

- NREL found that partial string outages, with other startup problems, went with about 5% lower output in the first year across 250 U.S. systems ([Deline and others, 2021](https://www.osti.gov/biblio/1766838), abstract only). That shows a problem exists. It does not show that CloudProbe reduces it.
- We have no rate of small lasting losses at farms picked without looking for faults, no operator interview, no repair records, no savings and no trial. `V6_NATIONAL_SCALING.md` has the list.
- Our detection result is one farm: 14 inverters with a loss, 19 losses, dates inferred from DC current.

## Points, and what exists for each

"Exists" means a file a student can check. "People" means nobody has done it.

| Standard Track | Points | Exists | People |
|---|---:|---|---|
| Objective and relevance | 10 | Background sources | Name the community. Talk to someone who runs a solar site |
| SI solution (second tie break) | 20 | Working app, model cards, `V6_1_REPORT.md` | Explain it. **Say plainly that no trained model earned a place in the app**, and what AI did do: Claude Code built it |
| Research and accuracy | 15 | Data register, protocol, tests, two outside-style audits by AI | Read the sources. Read the Oslo study |
| Safety | 10 | Files stay in the browser. No repair advice. Never closes a ticket | Say how the team protected people and data |
| Process and learning | 15 | Nothing | **All of it**: roles, what each student learned, what went wrong |
| Use and validation of SI | 10 | Trained models against simple rules, with the losses shown | Redo one check and describe it |
| Originality (first tie break) | 10 | The retest idea | Decide what is the team's own idea |
| Video | 10 | Demo outline | **All of it** |

Trailblazer gives 15 points to research supporting novelty (first tie break) and 20 to use and validation of SI. It has no originality points, because originality is a gate.

## Reproduce and demo, for students

Do it yourselves and write down the date, who, and what you saw. Setup: `uv sync` once.

1. **15 minutes.** `npm run demo:v6`. Pick one recording. Find the alarm time in the terminal and the same time on the page.
2. **30 minutes.** Exercise 1 in `V6_STUDENT_EXERCISES.md`: find a real fault by hand with four medians.
3. **20 minutes.** Open recording C on the page. Plan a retest. Export the record. Run `node tools/v6_replay.mjs` on it. Change one number in the file and run it again. What happens?
4. **30 minutes.** Change something that is yours: a threshold, a chart, a question on the page. Rerun `npm test`. Keep the before and after.
5. **10 minutes.** Explain to someone outside the team why a cloudy reading cannot prove a repair. Write down their first question.

**Video, four minutes at most.** The students choose the words. A possible order: the question (30 s), one real recording (60 s), planning a fair retest (60 s), what did *not* work and why that is on the page (45 s), what each student did (45 s).

## Who made what: text to adapt, not to paste

Name all of these. `AUTHORSHIP.md` has the details.

- Claude Code (Anthropic), including its subagents: nearly all code, analysis, design and documents, v3 to v6.1.
- Codex (OpenAI): planning notes for v4 and v5. ChatGPT or Codex: the independent audit that found the v6 release blockers. **The team should confirm which tool and state who ran it.**
- Data: NIST, U.S. Department of Energy OEDI, UTFPR, University of La Réunion, TECNALIA.
- Python packages listed in `pyproject.toml`, Node, graphify.
- Each student: only what that student did.

## Only people can do these

- [ ] Confirm the team was registered by December 23 and who the Team Leader is
- [ ] Confirm every member's eligibility and signed releases
- [ ] Ask SI.Challenge@doe.gov whether this much AI-built work meets "100% original". Keep the answer
- [ ] Read the Oslo study and every source you cite
- [ ] Choose the track
- [ ] Do the reproduction steps. Change something. Write dated notes
- [ ] Interview an operator (`V6_OPERATOR_INTERVIEW.md`). Do not invent one
- [ ] Write the PDF: title page plus at most 10 pages, 12 point or larger, 30 MB at most
- [ ] Make the video: 4 minutes and 300 MB at most, opens with no password, tested on several computers
- [ ] Name every AI tool, in the project and in the writing
- [ ] Submit before Monday, December 28, 5:00 pm Eastern

If the reproduction, writing and video cannot be done honestly by then, say so to each other. Do not fill the gaps with this agent's work.

Sources: [timeline](https://orise.orau.gov/si-challenge/about/timeline.html), [rules](https://orise.orau.gov/si-challenge/complete-the-challenge/rules.html), [eligibility](https://orise.orau.gov/si-challenge/about/eligibility.html), [requirements](https://orise.orau.gov/si-challenge/complete-the-challenge/requirements.html), [scoring](https://orise.orau.gov/si-challenge/resources/scoring-guides.html), [FAQ](https://orise.orau.gov/si-challenge/resources/faq.html), and the guidebook and release forms linked there.
