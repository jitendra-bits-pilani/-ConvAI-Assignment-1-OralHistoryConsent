# Microsoft Stream video script – Group 40 (target ≈ 14 min 30 s)

**Before recording**

1. `python scripts/reset_db.py`, so the REQ ids match the report.
2. Start the server: `uvicorn oralbot.main:app --app-dir src --port 8000`
3. Open three windows: VS Code with the repo, a browser at `http://127.0.0.1:8000/`, and a terminal.
4. Every speaker turns on their camera or says their name and registration number at the start of their part.
5. Speak naturally. The text below is a guide, not something to read word for word. Keep the commands exactly as written so the output matches the report.

| Time | Speaker | Part |
|------|---------|------|
| 00:00 – 01:00 | Jitendra Rajput | Intro, team, problem |
| 01:00 – 04:15 | Jitendra Rajput | Architecture, startup, dialogue manager, UC1 + UC2 live |
| 04:15 – 07:15 | Ghanshyam Desai | NLU module, tests, metrics, stress set |
| 07:15 – 10:15 | Navin Kumar | Consent rule engine, UC3 withdrawal, UC4 embargo |
| 10:15 – 13:30 | Sravani Saluru | Data layer + tools, UC5 approval, failure handling |
| 13:30 – 14:30 | Jitendra Rajput | Full test run, results, limitations, Phase II |

---

## 00:00 – 01:00 · Jitendra Rajput (coordinator) – Introduction

*Screen: report cover page / README.*

> "Hello, I'm Jitendra Rajput, 2025AA05145, coordinator of Group 40. My teammates are Ghanshyam Desai,
> Navin Kumar and Sravani Saluru. Our topic is the **Oral-history archive consent and quotation-clearance
> assistant**.
> An oral-history archive records interviews, and each narrator signs a consent form. The form says which media
> can be used (audio, video, transcript, photo), for which audience (research, teaching, exhibition, website,
> broadcast, commercial), how many words can be quoted, and whether the narrator must be named, given a
> pseudonym, or kept anonymous. Narrators can also withdraw consent later. Today archive staff check all of
> this by hand, and a withdrawal is easy to miss. Our chatbot does that check in a conversation, explains the
> decision, and makes sure a withdrawal is respected in every later request. Everything runs on Python, FastAPI
> and SQLite, with synthetic data only."

## 01:00 – 04:15 · Jitendra Rajput – Architecture, API and dialogue manager

**01:00 – 01:45 Architecture + repo** *(screen: docs/fig1_architecture.png, then VS Code explorer)*

> "This is the architecture. The web UI or CLI calls our FastAPI layer. The dialogue manager is in the middle:
> it calls Ghanshyam's NLU, then Sravani's tools, and the tools use Navin's rule engine. All state is stored
> in SQLite. In the repo, `src/oralbot` has one file per module, `tests` has one test file per module, and
> `evidence` has the transcripts and metrics. My files are `main.py`, `dialogue.py`, `config.py`, the web
> page and the CLI."

**01:45 – 02:15 Startup** *(screen: terminal)*

```
uvicorn oralbot.main:app --app-dir src --port 8000
```
> "On first start the database is created and seeded. `/health` says ok, and `/docs` shows the API: the main
> endpoint is `POST /chat`, which takes a message, session id and role."

**02:15 – 03:00 Code walkthrough** *(screen: dialogue.py)*

> "In `DialogueManager.handle` I first validate the input (empty or too long), then call NLU, then
> `_route`. The session state is a JSON dict stored per session: `active_intent`, `slots`, `awaiting`,
> `last_interview_id`, `last_check`. `awaiting` remembers what question I just asked, so a short answer like
> '25' or 'video' goes into the right slot. `_resolve_interview` resolves the interview in this order:
> explicit ID, then narrator name, then 'it', then the last interview used. `_continue_task` asks only ONE
> missing thing at a time; when nothing is missing, it calls the `_do_<intent>` handler."

**03:00 – 03:50 Live demo UC1 + UC2** *(screen: browser, role = teacher)*

```
Can I quote 40 words from OH-2019-003 in a class handout?
what about 80 words?
```
> "First one is approved and saved as a request. For the follow-up I didn't repeat the interview or the
> audience, and the bot kept them. It's denied because the limit is 50 words, and it suggests trimming."

```
(New session, role = curator)
Can I use Meera's interview for a museum exhibition?
the 2019 one
an audio clip
```
> "Meera has two interviews, so the bot asks which one instead of guessing. Then it asks for the media."

**03:50 – 04:15 My challenge**

> "My challenge was that answers were being read as new intents. 'ok and 50 words with her name?' starts
> with 'ok', so it was treated as 'yes'. I added the `_looks_like_answer` check and only accept yes/no
> for short replies. There's a regression test for it. Over to Ghanshyam."

## 04:15 – 07:15 · Ghanshyam Desai – NLU

**04:15 – 04:30 Intro**
> "I'm Ghanshyam Desai, 2025AA05217. I built the NLU in `src/oralbot/nlu.py`."

**04:30 – 05:40 Code** *(screen: nlu.py)*

> "`preprocess` lowercases the text, normalises quotes and fixes common typos like 'concent'.
> `classify_intent` uses `INTENT_CUES`, a list of weighted regex patterns per intent. The score is the
> sum of matched weights; below 1.0 we return 'unknown' and the bot asks the user to rephrase instead of guessing.
> `out_of_scope` and `withdraw` win ties because they are risky.
> `extract_slots` pulls the interview ID (it also accepts 'oh 2021 007'), request ID, media, audience, word
> count (also number words like 'forty'), 'full transcript', attribution and dates. It also sets flags:
> `media_ambiguous` when someone says just 'clip', `quote_length_vague` for 'a few lines', and
> `refers_back` for 'it'."

**05:40 – 06:15 Run tests** *(terminal)*
```
python -m pytest tests/test_nlu.py -q
python -c "import sys;sys.path.insert(0,'src');from oralbot import nlu;print(nlu.parse('Can I quote forty words from oh 2019 003 for my students?'))"
```
> "All NLU tests pass, and here you can see the intent, score and slots for one sentence."

**06:15 – 06:50 Evaluation** *(terminal)*
```
python scripts/evaluate.py --repeats 5
```
> "On our held-out set of 48 utterances, intent accuracy is 100%, and slot accuracy is 100%. But I also made a
> stress set with indirect sentences and Hinglish, and there we only get 25%. Most misses become 'unknown', so
> the bot asks the user to rephrase, and none of them accidentally triggers a withdrawal. That's why Phase II adds an
> embedding fallback."

**06:50 – 07:15 My challenge**
> "My challenge was ambiguous media words. 'Clip' can be audio or video, and 'a quote from the audio' mentions
> both transcript and audio. 'Clip' alone now raises a flag and the bot asks; a word count means a
> transcript quote. Next is Navin."

## 07:15 – 10:15 · Navin Kumar – Consent rule engine

**07:15 – 07:30 Intro**
> "I'm Navin Kumar, 2025AA05872. I wrote `consent_rules.py`, the part that actually decides."

**07:30 – 08:35 Code** *(screen: consent_rules.py)*

> "`evaluate_use_request` takes the current consent, the request and the version history. It checks in
> order: no consent form, full withdrawal, embargo date, media, audience, quote length against the scope,
> then attribution. It collects ALL failures, so the user sees every problem at once. Attribution is a condition,
> not a denial: if the form says pseudonym, the use is allowed but must use the pseudonym. Broadcast and commercial
> uses give NEEDS_REVIEW, which goes to an archivist. It's deterministic and doesn't use an LLM, because the archive has to be able to
> explain every decision later.
> `_when_was_removed` walks the history to tell 'never allowed' apart from 'withdrawn in version 2 on this
> date'. `find_requests_broken_by` re-checks old clearances after a consent change."

**08:35 – 09:35 Live demo UC3 + UC4** *(browser, role = archivist)*
```
Show the consent for Joseph's interview
The narrator has withdrawn consent for the public website
yes
Can I quote 60 words from it on our website?
what about for a class?
status of REQ-0001
```
> "The bot confirms before changing anything. After 'yes', version 2 is saved and the earlier clearance
> REQ-0001 for the website is revoked. A new website request is denied, and the reason names version 2 and the date.
> Classroom use is still fine, and REQ-0001 now shows REVOKED."

```
(new session, role = researcher)
can I use a few lines from OH-2022-015 for my thesis?
25
what about in 2028?
```
> "'A few lines' isn't a number, so it asks. It's denied now because of the embargo until June 2027, and approved for
> 2028 with the condition to stay anonymous."

**09:35 – 09:55 Tests** *(terminal)*
```
python -m pytest tests/test_consent_rules.py -q
```
**09:55 – 10:15 My challenge**
> "At first a denial only said 'audience not allowed', but the archive needs to know it was *withdrawn*
> and when. So I added the version-history walk. Over to Sravani."

## 10:15 – 13:30 · Sravani Saluru – Data layer and tools

**10:15 – 10:30 Intro**
> "I'm Sravani Saluru, 2025AB05184. I did the database (`db.py`, `seed_data.py`) and the tool layer, `tools.py`."

**10:30 – 11:30 Code** *(screen: db.py schema, then tools.py)*

> "Consent records are never updated in place. A withdrawal marks the current version 'superseded' and
> inserts a new one, so we keep the full history. `use_requests` stores every decision, its reasons, and the
> consent version it was checked against. `audit_log` records every action, including failed ones.
> Each tool returns an `ActionResult` with one of four statuses: EXECUTED, SIMULATED, FAILED or
> PENDING_APPROVAL. The bot prints that tag, so it can never claim success that didn't happen.
> `record_withdrawal` runs in one transaction: new version, revocations, audit, commit. On any error it rolls back
> and returns FAILED with 'consent unchanged'."

**11:30 – 12:30 Live demo UC5 + negatives** *(browser)*
```
(role = researcher)
Can we use the audio from OH-2021-007 in a radio documentary?
approve it
(switch role to archivist, new session)
approve REQ-00xx        <- id shown above
status of REQ-00xx
(role = curator)
export the audio clip of OH-2021-007
notify the narrator
delete the whole archive
```
> "Broadcast is allowed by consent but needs sign-off, so it's PENDING APPROVAL, NOT cleared. The
> researcher can't approve it. The archivist can, and the consent is re-checked first. Export isn't available in
> Phase I, so we say FAILED honestly. Notification is clearly SIMULATED, and deleting the archive is refused."

**12:30 – 13:05 Failure test** *(terminal)*
```
python -m pytest tests/test_tools.py -q
python -m pytest tests/test_tools.py::test_withdrawal_db_failure_is_reported_and_rolled_back -v
```
> "This test injects a database error during a withdrawal. The tool returns FAILED, consent stays at version 1,
> REQ-0001 stays cleared, and there's a FAILED audit row."

**13:05 – 13:30 My challenge**
> "My challenge was that a withdrawal changes three tables, and a crash in between could leave half-done data
> while the bot said 'done'. One transaction with rollback fixed it, and the test proves it. Back to Jitendra."

## 13:30 – 14:30 · Jitendra Rajput – Results and wrap-up

*(terminal)*
```
python -m pytest
python scripts/run_use_cases.py
```
> "All 71 tests pass, and all 9 scenarios pass against the running server, including the five use cases and
> the negative ones. From the evaluation: decision accuracy is 100% on 20 labelled cases, there are zero false success
> claims, and median latency is about 45 ms per turn.
> Limitations: the rule NLU struggles with indirect wording, dates must be explicit, roles aren't
> authenticated yet, and we check quote length but not the content.
> In Phase II we add transcript search with citations, consent-aware retrieval so restricted segments never
> come back, a proper reviewer approval workflow, and an embedding fallback for the NLU. Thank you."

---

After recording, put the **actual** start/end times into `CONTRIBUTIONS.md` and the report (section 11), since they must match the video exactly.
