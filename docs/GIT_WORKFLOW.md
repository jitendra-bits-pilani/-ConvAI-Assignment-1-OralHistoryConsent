# Git workflow – one history, four real authors

The rubric checks that commits match the contribution matrix, and it forbids falsified commits. So **each member
pushes their own files from their own laptop or Prayogshala account, with their own GitHub login**. Nobody commits
in someone else's name. The order below keeps the project runnable after every step.

## 0. One-time setup (each member, on their own machine)

```bash
git config --global user.name  "Your Full Name"
git config --global user.email "your-github-email"
```

Jitendra creates an empty GitHub repo `group40-oral-history-consent-bot` and adds the other three as collaborators
(Settings → Collaborators). Everyone gets the project folder (shared zip/drive) to copy their files from.

Each commit below follows the same pattern:

```bash
git pull                       # always start from latest
# copy YOUR files from the shared folder into the same paths
git add <your files only>
git commit -m "<message>"
python -m pytest -q            # optional: check it still runs
git push
```

## 1. Jitendra – project skeleton

```bash
git clone https://github.com/jitendra-bits-pilani/ConvAI-Assignment-1-OralHistoryConsent.git && cd ConvAI-Assignment-1-OralHistoryConsent
git add .gitignore README.md requirements.txt requirements-docs.txt .env.example pytest.ini \
        src/oralbot/__init__.py src/oralbot/config.py STREAM_LINK.txt
git commit -m "Project skeleton: config, requirements, env example"
git push
```

## 2. Sravani – database layer + seed data

```bash
git add src/oralbot/db.py src/oralbot/seed_data.py scripts/reset_db.py tests/conftest.py
git commit -m "SQLite schema with versioned consent records, synthetic seed data"
```

## 3. Ghanshyam – NLU

```bash
git add src/oralbot/nlu.py tests/test_nlu.py data/eval/nlu_eval.json
git commit -m "Rule based NLU: intent scoring, slot extraction, ambiguity flags + tests"
```

## 4. Navin – consent rule engine

```bash
git add src/oralbot/consent_rules.py tests/test_consent_rules.py
git commit -m "Consent rule engine: media/audience/quote/embargo/withdrawal checks + tests"
```

## 5. Sravani – tool layer

```bash
git add src/oralbot/tools.py tests/test_tools.py
git commit -m "Tool layer with EXECUTED/SIMULATED/FAILED/PENDING_APPROVAL statuses, atomic withdrawal"
```

## 6. Jitendra – dialogue manager + API + UI

```bash
git add src/oralbot/dialogue.py src/oralbot/main.py src/oralbot/static/index.html scripts/chat_cli.py \
        tests/test_dialogue_scenarios.py tests/test_api.py
git commit -m "Dialogue manager (state, slot filling, clarification, confirmation) + FastAPI + chat UI"
```

## 7. Evidence and docs (each member adds their own part)

```bash
# Sravani
git add scripts/run_use_cases.py evidence/transcripts evidence/screenshots
git commit -m "Use-case runner and generated transcripts/screenshots"
# Ghanshyam
git add scripts/evaluate.py evidence/metrics.json evidence/evaluate_output.txt
git commit -m "Evaluation script and metrics"
# Navin
git add scripts/make_diagrams.py docs/*.png
git commit -m "Architecture, component, pipeline and data diagrams"
# Jitendra
git add report/build_report.py report/Group_40_A1_PhaseI_Report.pdf CONTRIBUTIONS.md docs/VIDEO_SCRIPT.md docs/GIT_WORKFLOW.md evidence/pytest_output.txt
git commit -m "Phase I report, contribution matrix, video script"
git tag assignment-1
git push && git push origin assignment-1
```

**Fixing something later:** the owner of the file makes the fix and the commit (e.g. Navin fixes `consent_rules.py`).
That way `git log --author="Navin"` keeps matching the matrix. After all commits are in, copy the commit IDs into
`CONTRIBUTIONS.md` (`git log --oneline --author="<name>"`).

Never commit `.env` or `data/oralbot.db` (they are already in `.gitignore`).
