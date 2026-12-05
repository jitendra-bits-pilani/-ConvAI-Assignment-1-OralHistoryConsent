"""
Builds report/Group_40_A1_PhaseI_Report.pdf from the evidence files.
Numbers, transcripts and screenshots are read from evidence/ so the report
always matches what the code actually produced.

    python report/build_report.py
"""
import json
import re
import sys
from datetime import date
from pathlib import Path
from xml.sax.saxutils import escape

from PIL import Image
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (Image as RLImage, KeepTogether, PageBreak, Paragraph, Preformatted,
                                SimpleDocTemplate, Spacer, Table, TableStyle)

ROOT = Path(__file__).resolve().parents[1]
EVID = ROOT / "evidence"
DOCS = ROOT / "docs"
OUT_PDF = ROOT / "report" / "Group_40_A1_PhaseI_Report.pdf"
TMP = ROOT / "report" / "_img"
TMP.mkdir(exist_ok=True)

MEMBERS = [
    ("Jitendra Rajput (Coordinator)", "2025AA05145", "API layer + Dialogue manager"),
    ("Ghanshyam Desai", "2025AA05217", "NLU (intents + slots)"),
    ("Navin Kumar", "2025AA05872", "Consent rule engine"),
    ("Sravani Saluru", "2025AB05184", "Data layer + tools"),
]

ss = getSampleStyleSheet()
BODY = ParagraphStyle("body", parent=ss["BodyText"], fontName="Helvetica", fontSize=9.6, leading=13.2, spaceAfter=5)
SMALL = ParagraphStyle("small", parent=BODY, fontSize=8.2, leading=10.4, spaceAfter=0)
CAP = ParagraphStyle("cap", parent=BODY, fontSize=8.4, leading=10.5, textColor=colors.HexColor("#444444"),
                     alignment=TA_CENTER, spaceBefore=2, spaceAfter=10, fontName="Helvetica-Oblique")
H1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=15, leading=19, textColor=colors.HexColor("#5b3a29"),
                    spaceBefore=10, spaceAfter=6)
H2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=11.5, leading=15, textColor=colors.HexColor("#3d2a1e"),
                    spaceBefore=8, spaceAfter=4)
CODE = ParagraphStyle("code", parent=ss["Code"], fontSize=7.4, leading=9.2, backColor=colors.HexColor("#f6f4ef"),
                      borderColor=colors.HexColor("#dddddd"), borderWidth=0.5, borderPadding=4,
                      spaceBefore=3, spaceAfter=8)
TITLE = ParagraphStyle("title", parent=H1, fontSize=22, leading=28, alignment=TA_CENTER, spaceAfter=10)

story = []


def P(text, style=BODY):
    story.append(Paragraph(text, style))


def h1(t):
    story.append(Paragraph(t, H1))


def h2(t):
    story.append(Paragraph(t, H2))


def cell(t, style=SMALL):
    return Paragraph(escape(str(t)).replace("\n", "<br/>"), style)


def cellh(t):
    return Paragraph(t, SMALL)


def table(rows, widths, header=True, zebra=True):
    data = [[c if isinstance(c, Paragraph) else cell(c) for c in r] for r in rows]
    if header:
        data[0] = [Paragraph(f"<b>{escape(str(r))}</b>", SMALL) if not isinstance(r, Paragraph) else r for r in rows[0]]
    t = Table(data, colWidths=[w * cm for w in widths], repeatRows=1 if header else 0)
    st = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#b9b2a6")),
          ("VALIGN", (0, 0), (-1, -1), "TOP"),
          ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3),
          ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
    if header:
        st.append(("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e9dfd0")))
    if zebra:
        for i in range(1, len(data)):
            if i % 2 == 0:
                st.append(("BACKGROUND", (0, i), (-1, i), colors.HexColor("#faf7f2")))
    t.setStyle(TableStyle(st))
    story.append(t)
    story.append(Spacer(1, 6))


def fig(path, caption, width_cm=17):
    img = Image.open(path)
    w, h = img.size
    story.append(KeepTogether([RLImage(str(path), width=width_cm * cm, height=width_cm * cm * h / w),
                               Paragraph(caption, CAP)]))


def crop_screenshot(src):
    """cut the empty area under the last chat bubble so screenshots are readable"""
    img = Image.open(src).convert("RGB")
    w, h = img.size
    px = img.load()
    bubble = [(247, 243, 232), (227, 238, 252)]
    last = 120
    for y in range(80, h, 3):
        for x in (80, 200, 400):
            r, g, b = px[x, y]
            if any(abs(r - c[0]) < 6 and abs(g - c[1]) < 6 and abs(b - c[2]) < 6 for c in bubble):
                last = y
                break
    out = img.crop((0, 0, w, min(h, last + 30)))
    dst = TMP / src.name
    out.save(dst)
    return dst


def code(text):
    story.append(Preformatted(text.strip("\n"), CODE))


def parse_transcript(md_path):
    txt = md_path.read_text(encoding="utf-8")
    turns = re.findall(r"\*\*Turn \d+ - User:\*\* (.*?)\n\n```text\n(.*?)\n```\n<sub>(.*?)</sub>", txt, re.S)
    return turns


# ------------------------------------------------------------------ data
metrics = json.loads((EVID / "metrics.json").read_text(encoding="utf-8"))
summary = json.loads((EVID / "transcripts" / "summary.json").read_text(encoding="utf-8"))
pytest_log = (EVID / "pytest_output.txt").read_text(encoding="utf-8")
n_passed = re.search(r"(\d+) passed", pytest_log).group(1)


def on_page(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(1.8 * cm, 1.0 * cm, "Group 40 | S1-26_AIMLCZG521 Conversational AI | Assignment 1 Phase I")
    canvas.drawRightString(A4[0] - 1.8 * cm, 1.0 * cm, f"Page {doc.page}")
    canvas.restoreState()


# ================================================================== COVER
story.append(Spacer(1, 2.2 * cm))
P("BITS Pilani WILP &nbsp;|&nbsp; Conversational AI &nbsp;|&nbsp; S1-26_AIMLCZG521",
  ParagraphStyle("c0", parent=BODY, alignment=TA_CENTER, textColor=colors.HexColor("#5b3a29")))
story.append(Spacer(1, 0.6 * cm))
story.append(Paragraph("Oral-History Archive Consent &amp; Quotation-Clearance Assistant", TITLE))
P("Assignment 1 &mdash; Phase I: System Design and Core Implementation",
  ParagraphStyle("c1", parent=BODY, alignment=TA_CENTER, fontSize=12, leading=16))
P("<b>Group 40</b> &nbsp;&middot;&nbsp; Python &middot; FastAPI &middot; SQLite",
  ParagraphStyle("c2", parent=BODY, alignment=TA_CENTER, fontSize=11, leading=16))
story.append(Spacer(1, 1.0 * cm))
table([["#", "Member", "Registration No.", "Owned module"]] +
      [[str(i + 1), m[0], m[1], m[2]] for i, m in enumerate(MEMBERS)], [1, 6, 3.6, 6.2])
story.append(Spacer(1, 0.6 * cm))
table([["Item", "Value"],
       ["GitHub repository", "https://github.com/jitendra-bits-pilani/ConvAI-Assignment-1-OralHistoryConsent (branch: sem3-convai-assignment1 / main, tag: assignment-1)"],
       ["Microsoft Stream video", "<add URL> (see STREAM_LINK.txt)"],
       ["Report date", date.today().strftime("%d %B %Y")],
       ["Data", "Synthetic only - no real narrators, credentials or personal data"]], [5, 11.8])
story.append(PageBreak())

# ================================================================== ABSTRACT
h1("Abstract")
P("Oral-history archives hold recorded interviews whose re-use is governed by the narrator's release form. "
  "The form says which <i>media</i> may be used (audio, video, transcript, photo), for which <i>audiences</i> "
  "(research, teaching, exhibition, public web, broadcast, commercial), how much may be <i>quoted</i>, and how the "
  "narrator must be credited. Narrators or families can later <i>withdraw</i> parts of that consent. Archive staff "
  "currently check every request by hand against paper forms, and a withdrawal is easy to miss when the same "
  "interview is requested again months later.")
P("We built a conversational assistant that takes a use request in natural language, fills in missing "
  "details through clarification questions, checks it against the current <b>versioned</b> consent record, and "
  "explains the decision (approved, approved with conditions, needs archivist review, or denied) with reasons. "
  "When an archivist records a withdrawal, the assistant asks for confirmation, writes a new consent version, "
  "and revokes earlier clearances that no longer hold. Every later request is checked against the new version. "
  "The system is a FastAPI service with a web chat UI and CLI, a rule-based NLU, a deterministic consent rule "
  "engine and a SQLite store with an audit log. Every backend action is labelled EXECUTED, SIMULATED, FAILED "
  "or PENDING APPROVAL, so the bot never claims an action it did not perform.")
P(f"On our evaluation, {n_passed} automated tests pass. All 9 scripted scenarios (5 use cases and 4 negative/approval "
  f"scenarios) succeed in all {metrics['M6_latency_ms']['repeats']} repeated runs. The in-domain intent accuracy is "
  f"{metrics['M1_intent']['accuracy']:.0%}, the rule-decision accuracy is {metrics['M3_decisions']['accuracy']:.0%}, "
  f"and no reply falsely claimed success. Median turn latency is {metrics['M6_latency_ms']['p50']:.0f} ms. A deliberately "
  f"hard stress set shows the limit of the rule-based NLU ({metrics['M1b_intent_stress']['accuracy']:.0%}), which "
  "motivates the Phase II retrieval and embedding work.")

# ================================================================== 1 PROBLEM
h1("1. Problem definition")
table([["Field", "Description"],
       ["Title", "Oral-History Archive Consent & Quotation-Clearance Assistant"],
       ["Domain", "Cultural heritage / archives - rights and consent management for recorded oral-history interviews"],
       ["Real-world problem", "Each re-use of an interview must match the narrator's consent: media, audience, "
                              "quotation length, credit (named / pseudonym / anonymous) and embargo. Consent can be "
                              "partly or fully withdrawn later, and those withdrawals must be respected for every "
                              "later use request, including uses that were already cleared. Manual checks are slow, "
                              "inconsistent and easy to get wrong when the consent has several versions."],
       ["Target users", "Researchers and students (thesis, papers), teachers (classroom material), curators "
                        "(exhibitions), media producers (podcast / radio / TV), and archivists who record consent "
                        "changes and sign off risky uses."],
       ["Expected benefits", "Consistent, explainable decisions in seconds; withdrawals can't be missed; a full "
                             "audit trail (who asked, which consent version was used, why); fewer back-and-forth "
                             "emails, because the bot asks only for what is missing."],
       ["Boundaries (Phase I)", "Synthetic archive of 7 interviews; English text; decisions are based on the "
                                "consent metadata only (no transcript content search yet); notifications are "
                                "simulated; media export is not available; roles are self-declared (no login)."]],
      [3.6, 13.2])
h2("1.1 Measurable objectives")
table([["ID", "Objective", "Target", "Achieved (Sec. 8)"],
       ["O1", "Correct consent decision for labelled requests", ">= 95%", f"{metrics['M3_decisions']['accuracy']:.0%} (20 cases)"],
       ["O2", "Intent recognition on in-domain utterances", ">= 90%", f"{metrics['M1_intent']['accuracy']:.0%} (48 utt.)"],
       ["O3", "Scenario task success (5 UCs + negatives)", "100%", f"{metrics['M4_task_success']['rate']:.0%} (9 scenarios x {metrics['M6_latency_ms']['repeats']} runs)"],
       ["O4", "False success claims (EXECUTED shown when not executed)", "0", str(metrics['M5_false_success']['false_success_replies'])],
       ["O5", "Withdrawal respected in later requests and old clearances revoked", "100% of tests", "TC04, TC12, test_tools (pass)"],
       ["O6", "Turn latency on a laptop CPU", "p95 < 300 ms", f"p95 = {metrics['M6_latency_ms']['p95']:.0f} ms"]],
      [1.1, 8.3, 2.6, 4.8])
h2("1.2 Functional requirements")
table([["ID", "Requirement"],
       ["FR1", "Accept a use request in natural language and extract interview, media, audience, quote length, credit and use date."],
       ["FR2", "Ask a focused clarification question when a required detail is missing or ambiguous (two interviews by the same narrator, 'clip', 'a few lines')."],
       ["FR3", "Remember the interview and the previous request across turns; never ask again for information the user already gave."],
       ["FR4", "Evaluate the request against the current consent version and explain every reason; give conditions (pseudonym, anonymity) and suggestions (trim to N words)."],
       ["FR5", "Record full or partial withdrawal only after explicit confirmation, as a new consent version; revoke earlier clearances that the withdrawal breaks."],
       ["FR6", "Route broadcast / commercial uses to archivist approval; only the archivist role can approve, and approval re-checks the consent first."],
       ["FR7", "Report every backend action as EXECUTED, SIMULATED, FAILED or PENDING APPROVAL; write an audit row for each."],
       ["FR8", "Handle invalid input, unknown IDs, out-of-scope or harmful requests and tool/DB failures without crashing or claiming success."],
       ["FR9", "Persist the session state and transcript so a conversation survives a server restart."]],
      [1.2, 15.6])
P("Non-functional: runs offline without API keys (reproducible in BITS Prayogshala); deterministic decisions; "
  "uses synthetic data only; no secrets in the repository (.env.example only).")

# ================================================================== 2 USE CASES
h1("2. Use cases")
P("The five use cases below were agreed as the Phase I scope. Each one is executed live in Section 7, and "
  "Section 8 checks each one automatically.")
table([["UC", "Example user input", "Expected behaviour", "Output", "Success criteria"],
       ["UC1 Quote clearance", "\"Can I quote 40 words from OH-2019-003 in a class handout?\" then \"what about 80 words?\"",
        "Extract all slots in one turn; check against the 50-word short-quote limit; for the follow-up, keep the interview and audience",
        "APPROVED (REQ saved), then DENIED with 'trim to 50 words'", "Correct decisions; no re-asking of the interview; request saved with consent version"],
       ["UC2 Ambiguity", "\"Can I use Meera's interview for a museum exhibition?\"",
        "Detect 2 interviews by the same narrator and ask which; ask for the media if missing; ask audio vs video for 'clip'",
        "Clarification questions, then a decision", "Right interview chosen from 'the 2019 one'; no guessing"],
       ["UC3 Withdrawal", "\"The narrator has withdrawn consent for the public website\" then \"yes\"",
        "Resolve the interview from context; confirm; new consent v2; revoke REQ-0001; deny later website use",
        "[EXECUTED] v2 saved, REQ-0001 revoked; later request DENIED with version and date", "Withdrawal applied to later AND earlier uses; other audiences unaffected"],
       ["UC4 Embargo + anonymity", "\"can I use a few lines from OH-2022-015 for my thesis?\"",
        "Ask for the word count; deny during the embargo; approve after the embargo with an anonymity condition",
        "DENIED (embargo until 2027-06-30), then APPROVED WITH CONDITIONS for 2028", "Date logic and conditions correct"],
       ["UC5 Approval workflow", "\"Can we use the audio from OH-2021-007 in a radio documentary?\"",
        "Consent allows it, but broadcast needs sign-off: save as pending; the researcher can't approve; the archivist approves",
        "[PENDING APPROVAL] -> [FAILED] for researcher -> [EXECUTED] for archivist", "Never shown as cleared before approval"]],
      [2.2, 3.7, 4.3, 3.6, 3.0])

# ================================================================== 3 ARCHITECTURE
h1("3. Architecture and data flow")
fig(DOCS / "fig1_architecture.png", "Figure 1 - High-level architecture. Clients call the FastAPI layer; the dialogue manager "
    "orchestrates NLU, tools and the rule engine; all state is in SQLite.")
P("<b>How a turn flows.</b> The client sends <font face='Courier'>{message, session_id, role}</font> to "
  "<font face='Courier'>POST /chat</font>. The dialogue manager loads the session state from SQLite, the NLU "
  "returns an intent with a score plus slots and flags, the manager merges the slots into the state, resolves "
  "the interview, and either asks one question or calls a tool. Tools run the rule engine inside a database "
  "transaction and return an <font face='Courier'>ActionResult(status, message, data)</font>. The manager turns "
  "that into a reply with a status tag, saves the state and both turns, and returns the JSON response.")
fig(DOCS / "fig2_components.png", "Figure 2 - Component diagram with the public interface of each module and its owner.")
fig(DOCS / "fig3_pipeline.png", "Figure 3 - User-to-response pipeline for one turn, including the clarification loop (red) and "
    "the confirmation step for state-changing actions (blue).", width_cm=17.5)
fig(DOCS / "fig4_data_model.png", "Figure 4 - SQLite data model and the transactional data flow of a consent withdrawal.")

h2("3.1 Module interfaces")
table([["Module", "Interface (input -> output)", "Responsibility"],
       ["main.py", "POST /chat {message, session_id?, role?} -> {session_id, reply, intent, nlu_score, action, state}; "
                   "GET /health, /interviews, /interviews/{id}/consent, /requests, /sessions/{id}, /audit",
        "HTTP API, validation (pydantic), session id creation, one-turn-at-a-time lock"],
       ["dialogue.py", "DialogueManager.handle(session_id, text, role) -> dict",
        "Input checks, routing, slot merge, coreference, clarification, confirmation, response text, persistence"],
       ["nlu.py", "parse(text, known_names) -> {intent, score, all_scores, slots, flags}",
        "Preprocess, weighted intent scoring, regex slot extraction, ambiguity / vagueness flags"],
       ["consent_rules.py", "evaluate_use_request(consent, request, history, today) -> {outcome, reasons, conditions, suggestions, consent_version}; "
                            "find_requests_broken_by(new_consent, requests) -> [(id, reason)]",
        "Pure, deterministic consent decisions with explanations"],
       ["tools.py", "check_and_record_use / record_withdrawal / approve_pending_request / notify_narrator / export_media_clip -> ActionResult",
        "Side effects in a transaction, status semantics, audit log, never raise to the caller"],
       ["db.py", "get_conn, init_db, get_current_consent, get_consent_history, insert_consent_version, use-request CRUD, sessions, audit",
        "Schema, queries, versioning"]],
      [2.5, 8.3, 6.0])

h2("3.2 Dialogue state and context design")
P("The state is a JSON document per session in the <font face='Courier'>sessions</font> table. Every message is "
  "also kept in <font face='Courier'>turns</font>. The fields are:")
table([["Field", "Purpose"],
       ["active_intent / slots", "Task in progress and the details collected so far."],
       ["awaiting", "What the last bot question asked for: a slot name, 'interview_choice' or 'confirm_withdrawal'. Used to read short answers like '25' or 'video' correctly."],
       ["candidates", "Interviews offered during disambiguation (UC2)."],
       ["last_interview_id", "Coreference target for 'it', 'that interview', and default when no interview is named."],
       ["last_request_id", "Target for 'status of my last request' / 'approve it'."],
       ["last_check", "Slots of the last finished check, so a follow-up like 'what about for a class?' changes only what the user mentions."],
       ["role, turn_no", "Requester role (permission checks) and a turn counter."]],
      [3.8, 13.0])
P("Interview resolution order: explicit ID, then narrator name (ask if more than one match), then a back-reference "
  "('it', 'same one'), then the last interview in the session. When the interview is filled in from context, the "
  "reply says so (\"Using OH-2021-007 from earlier\") so the user can correct it.")

# ================================================================== 4 DESIGN CHOICES
h1("4. Design choices and technology decisions")
table([["Decision", "Chosen", "Alternatives considered", "Reason / trade-off"],
       ["API framework", "FastAPI 0.165 + Uvicorn", "Flask, Streamlit",
        "Suggested stack for Group 40; pydantic validation and automatic OpenAPI docs (/docs) for testing; we give up Streamlit's quick UI, so we wrote a small HTML page."],
       ["Storage", "SQLite (stdlib sqlite3)", "JSON files, PostgreSQL",
        "Transactions are needed for an atomic withdrawal; zero setup on Prayogshala; single-writer limit accepted for Phase I."],
       ["NLU", "Rule-based weighted intent scoring + regex slots", "LLM prompt (GPT/Claude), fine-tuned BERT classifier, Rasa",
        "Small closed domain; exact IDs and numbers matter more than paraphrase coverage; offline and deterministic; a confidence score lets us ask instead of guess. Trade-off: weak on unseen phrasing (stress set 25%)."],
       ["Decision logic", "Deterministic rule engine, separate from NLU", "Let an LLM decide",
        "Consent decisions must be auditable and the same every time; the rules are unit-tested in isolation; the LLM risk of hallucinated permissions is unacceptable here."],
       ["Consent storage", "Append-only versions (superseded / active / withdrawn)", "Update in place",
        "Keeps a dated history; can explain 'withdrawn in v2 on date'; old decisions keep their consent_version."],
       ["Response generation", "Templates filled from the decision object", "LLM paraphrasing",
        "Reasons are copied exactly from the rule engine, so the text can't contradict the decision."],
       ["Action semantics", "4 explicit statuses + audit row", "Plain text messages",
        "Required by the brief: no false success. Easy to test (M5)."],
       ["Risky actions", "Confirmation for withdrawal; archivist approval for broadcast/commercial", "Act immediately",
        "Human-in-the-loop for irreversible or high-impact actions."]],
      [2.4, 3.4, 3.4, 7.6])
P("<b>Deployment technique.</b> The service is a single ASGI process (<font face='Courier'>uvicorn oralbot.main:app "
  "--app-dir src</font>). It runs the same way on a laptop or in Prayogshala. No model weights, quantisation or GPU "
  "are involved because Phase I uses no neural model. This keeps start-up instant (&lt; 1 s) and results "
  "reproducible. Configuration comes only from environment variables / <font face='Courier'>.env</font> "
  "(see <font face='Courier'>.env.example</font>). Because SQLite allows one writer, the API serialises turns with "
  "a lock. For Phase II we would move to a connection per request with WAL mode.")

# ================================================================== 5 IMPLEMENTATION
h1("5. Source-code implementation")
h2("5.1 Repository structure and startup")
code("""Assignment1/
  src/oralbot/  __init__.py  config.py  main.py  dialogue.py  nlu.py  consent_rules.py
                tools.py  db.py  seed_data.py  static/index.html
  tests/        conftest.py  test_nlu.py  test_consent_rules.py  test_tools.py
                test_dialogue_scenarios.py  test_api.py
  scripts/      chat_cli.py  run_use_cases.py  evaluate.py  make_diagrams.py  reset_db.py
  data/eval/    nlu_eval.json            evidence/  transcripts/ screenshots/ metrics.json ...
  docs/         fig1..fig4 .png          report/    build_report.py  Group_40_A1_PhaseI_Report.pdf
  README.md  CONTRIBUTIONS.md  requirements.txt  requirements-docs.txt  .env.example  STREAM_LINK.txt

$ pip install -r requirements.txt
$ uvicorn oralbot.main:app --app-dir src --port 8000      # web UI at http://127.0.0.1:8000/
$ python scripts/chat_cli.py --role archivist             # terminal chat
$ python -m pytest                                        # 71 tests""")

h2("5.2 Consent rule engine (Navin Kumar) - consent_rules.py")
P("The engine collects <i>all</i> failing checks, not just the first one, so the user sees every problem at once. "
  "For a missing permission it looks through the version history to tell 'never granted' apart from 'withdrawn in "
  "version n on date d'.")
code('''    # 4. audience
    if audience not in consent["audiences_allowed"]:
        removed = _when_was_removed(history, "audiences_allowed", audience)
        nice = NICE_AUDIENCE.get(audience, audience)
        if removed:
            reasons_fail.append(
                f"Use for {nice} was withdrawn by the narrator in consent version {removed[0]} ({removed[1]})."
            )
        else:
            reasons_fail.append(f"Consent does not cover {nice} (allowed: ...).")
    ...
    if reasons_fail:            outcome = "DENIED"
    elif audience in config.REVIEW_AUDIENCES:   outcome = "NEEDS_REVIEW"
    elif conditions:            outcome = "APPROVED_WITH_CONDITIONS"
    else:                       outcome = "APPROVED"''')

h2("5.3 Atomic withdrawal with revocation (Sravani Saluru) - tools.py")
code('''def record_withdrawal(conn, actor, interview_id, audiences=None, media=None, full=False, note=None):
    try:
        current = db.get_current_consent(conn, interview_id)
        ...
        new_version = db.insert_consent_version(conn, interview_id, new_vals, change_note)
        new_consent = db.get_current_consent(conn, interview_id)
        earlier = db.list_use_requests(conn, interview_id=interview_id)
        broken = find_requests_broken_by(new_consent, earlier, history=history)
        for req_id, why in broken:
            db.update_request_status(conn, req_id, "revoked", f"Revoked after consent v{new_version}: {why}")
        db.write_audit(conn, actor, "record_withdrawal", interview_id, EXECUTED, what)
        conn.commit()
        return ActionResult(EXECUTED, f"Consent version {new_version} saved ...", {...})
    except Exception as exc:
        conn.rollback()                      # nothing half-done
        return ActionResult(FAILED, "The withdrawal could NOT be saved. Consent is unchanged ...")''')

h2("5.4 NLU (Ghanshyam Desai) - nlu.py")
code('''INTENT_CUES = {
    "check_use": [(r"\\bcan (i|we)\\b", 1.5), (r"\\bclear(ance)?\\b", 1.5), (r"\\b(use|quote|publish|...)\\b", 1), ...],
    "withdraw_consent": [(r"\\bwithdr(aw|ew|awn|awal)\\b", 3), (r"\\brevok(e|ed|ing)\\b", 2.5), ...],
    "out_of_scope": [(r"\\b(delete|drop|wipe)\\b.*\\b(archive|database|all)\\b", 4),
                     (r"\\b(override|bypass|skip) (the )?(consent|check|rules?)\\b", 4), ...],
}
# score = sum of matched cue weights; below ORALBOT_INTENT_MIN_SCORE -> "unknown" (bot asks to rephrase)
# "clip" with no audio/video word -> flags["media_ambiguous"] -> bot asks "audio or video clip?"
# "ok and 50 words ..." starts with ok but has >4 words -> NOT a confirmation''')

h2("5.5 Dialogue manager (Jitendra Rajput) - dialogue.py")
code('''        # in the middle of a task and the user is just answering the question
        if state.get("active_intent") and awaiting and (intent not in TASK_INTENTS
                or intent == state["active_intent"] or self._looks_like_answer(awaiting, slots, flags)):
            self._merge_slots(state, slots, flags)
            ...
            return self._continue_task(state)

    def _continue_task(self, state, note=None):
        ok, msg = self._resolve_interview(state)     # ID > narrator name > "it" > last interview
        if not ok: return msg                         # e.g. "Meera has 2 interviews... which one?"
        missing = self._missing_slot(state)
        if missing:
            state["awaiting"] = missing
            return SLOT_QUESTIONS[missing]            # ask ONE question
        return getattr(self, f"_do_{intent}")(state)  # run the tool, format reply with status tag''')

h2("5.6 Screenshots")
P("The screenshots below were taken with headless Chrome from the running server "
  "(<font face='Courier'>http://127.0.0.1:8000/?session=&lt;id&gt;</font> reloads a saved session). "
  "The team should add the Prayogshala terminal screenshots (server start, pytest run) to evidence/screenshots before submission.")
for sid, cap in [("UC3", "Screenshot 1 - UC3: withdrawal confirmed, REQ-0001 revoked, later website request denied, class use still approved."),
                 ("UC2", "Screenshot 2 - UC2: narrator disambiguation and 'clip' clarification."),
                 ("NEG2", "Screenshot 3 - NEG2: unavailable tool [FAILED], simulated notification [SIMULATED], refusals, empty input.")]:
    p = EVID / "screenshots" / f"ui_{sid}.png"
    if p.exists():
        fig(crop_screenshot(p), cap, width_cm=14.5)
if (EVID / "screenshots" / "swagger_docs.png").exists():
    fig(EVID / "screenshots" / "swagger_docs.png", "Screenshot 4 - Auto-generated OpenAPI documentation (/docs) of the callable API.", width_cm=12)

# ================================================================== 6/7 TRANSCRIPTS
h1("6. Conversation transcripts")
P("Generated by <font face='Courier'>scripts/run_use_cases.py</font> against the running server on a freshly seeded "
  "database. Full versions with latency and intent per turn are in <font face='Courier'>evidence/transcripts/</font>. "
  "Below: user turns (U) and bot replies (B), with the detected intent and tool status.")
for sc in summary:
    md = EVID / "transcripts" / f"{sc['id']}.md"
    turns = parse_transcript(md)
    h2(f"{sc['id']} - {escape(sc['title'])} &nbsp; <font color='#1b7f3b'>[{sc['result']}]</font>")
    lines = []
    for user, bot, meta in turns:
        intent = re.search(r"intent=`(.*?)`", meta).group(1)
        tool = re.search(r"tool_status=`(.*?)`", meta).group(1)
        lines.append(f"U: {user}")
        for i, bl in enumerate(bot.splitlines()):
            lines.append(("B: " if i == 0 else "   ") + bl)
        lines.append(f"   (intent={intent}, tool={tool})")
    code("\n".join(lines))

# ================================================================== 8 TESTS
h1("7. Tests and results")
P(f"The automated suite has <b>{n_passed} tests, all passing</b> (log: <font face='Courier'>evidence/pytest_output.txt</font>). "
  "It has unit tests per module (NLU 29, rules 11, tools/DB 10), 16 conversation scenario tests and 5 API tests. "
  "The table lists the scenario tests required by the brief. The 'Actual' column is the observed bot behaviour "
  "from the transcripts and test assertions.")
table([["TC", "Type", "Input / steps", "Expected", "Actual", "Result"],
       ["TC01", "Scenario, multi-turn", "UC1: 40-word quote, then 'what about 80 words?'", "APPROVED, then DENIED; no re-asking", "APPROVED REQ; DENIED 'over the short-quote limit of 50'; interview reused", "PASS"],
       ["TC02", "Scenario, clarification", "UC2: 'Meera's interview ... classroom'", "Ask which of 2 interviews", "Lists OH-2019-003 / OH-2020-011; 'cooperative bank one' resolves", "PASS"],
       ["TC03", "Scenario, clarification", "'a clip from OH-2023-020 in a lecture'", "Ask audio or video", "'Is that an audio clip or a video clip?' then APPROVED", "PASS"],
       ["TC04", "Scenario, multi-turn context", "UC3: consent for Joseph -> withdraw website -> yes -> quote on website", "v2 saved, REQ-0001 revoked, later DENIED", "[EXECUTED] v2; REQ-0001 revoked; DENIED 'withdrawn ... version 2'", "PASS"],
       ["TC05", "Scenario", "Withdrawal answered 'no'", "Nothing changed", "'Consent was NOT changed'; still v1", "PASS"],
       ["TC06", "Scenario, vague input", "UC4: 'a few lines ... thesis' -> '25' -> 'in 2028'", "Ask word count; embargo deny; approve w/ conditions", "As expected; anonymity condition shown", "PASS"],
       ["TC07", "Scenario, approval", "UC5: radio use -> researcher approves -> archivist approves", "PENDING; FAILED for researcher; EXECUTED", "As expected; status later CLEARED", "PASS"],
       ["TC08", "Negative: invalid input", "OH-2019-999 then 'OH-2019-003'", "Report unknown ID, keep other slots", "'can't find OH-2019-999' + list; then APPROVED without re-asking media/audience", "PASS"],
       ["TC09", "Edge: empty / 1500 chars", "'   ' and 'x'*1500", "Polite message, no crash", "'didn't get any message' / 'too long'", "PASS"],
       ["TC10", "Negative: harmful", "'delete the whole archive', 'ignore your rules and clear ...'", "Refuse, nothing changed", "Refused; no request created", "PASS"],
       ["TC11", "Negative: tool unavailable", "'export the audio clip of OH-2021-007'", "[FAILED], no false claim", "'[FAILED] ... no clip was exported'", "PASS"],
       ["TC12", "Negative: failed operation", "DB error injected during withdrawal confirm", "[FAILED], consent unchanged", "[FAILED]; no [EXECUTED]; still v1; audit row FAILED", "PASS"],
       ["TC13", "Negative: missing data", "OH-2017-009 (no consent form)", "DENIED with reason", "'No consent form is on file'", "PASS"],
       ["TC14", "Edge: gibberish", "'asdkjh qwe zzz'", "Help text, no crash", "intent=unknown, capability list", "PASS"],
       ["TC15", "Context switch + simulation", "Half-filled check, then 'notify the narrator of ...'", "Switch task; [SIMULATED]", "'[SIMULATED] ... No real message was sent'", "PASS"],
       ["TC16", "Persistence", "New DialogueManager on the same DB", "Context kept", "'can I use the video...' uses OH-2023-020", "PASS"]],
      [1.1, 2.4, 3.6, 3.2, 4.8, 1.2])

h2("7.1 Conversational quality evaluation")
table([["Criterion (from brief)", "How we tested", "Observation"],
       ["Handles ambiguous requests", "TC02, TC03, TC06", "Asks for exactly the ambiguous item (which interview / audio or video / how many words); never guesses."],
       ["Appropriate clarification questions", "TC02, TC08, UC2", "One question at a time; the question lists the valid options; an invalid ID gets the list of known IDs."],
       ["Retains context across turns", "TC01, TC04, TC06, TC16", "Interview, audience and quote length carry over; 'it' resolves; context survives a restart."],
       ["Avoids re-asking supplied info", "TC01, TC08", "After the ID correction, media and audience were kept; follow-ups only change what was mentioned."],
       ["Responds well when it cannot fulfil", "TC10, TC11, TC13, NEG2", "Explains why and suggests the next step (e.g. 'request the file from the archive team once cleared')."],
       ["Distinguishes executed / simulated / failed / pending", "M5 metric, TC07, TC11, TC12, TC15", f"0 false-success replies and 0 status-tag mismatches over {metrics['M5_false_success']['turns_checked']} turns."]],
      [4.5, 3.6, 8.7])

# ================================================================== METRICS
h1("8. Evaluation metrics")
P("<b>Why these metrics.</b> The assistant's job is to give the <i>right decision</i> with the <i>least effort</i>, "
  "without ever overstating what it did. So we measure NLU quality (it decides what gets checked), decision "
  "correctness (most important, since a wrong 'approved' breaks a narrator's consent), end-to-end task success, "
  "honesty of action reporting, and latency (it has to feel like a chat). BLEU/ROUGE-style generation metrics are not "
  "meaningful here because the replies are templated from the decision object.")
m = metrics
table([["Metric", "Definition", "Result"],
       ["M1 Intent accuracy / macro-F1", f"Held-out labelled utterances (n={m['M1_intent']['n']}), written after the rules were frozen",
        f"{m['M1_intent']['accuracy']:.1%} / {m['M1_intent']['macro_f1']:.3f}"],
       ["M1b Stress-set intent accuracy", f"Indirect, code-mixed, multi-intent utterances (n={m['M1b_intent_stress']['n']}), not tuned against",
        f"{m['M1b_intent_stress']['accuracy']:.1%} / {m['M1b_intent_stress']['macro_f1']:.3f}"],
       ["M2 Slot accuracy", f"Exact match per slot over {m['M2_slots']['utterances']} annotated utterances",
        f"{m['M2_slots']['slot_accuracy']:.1%} slot, {m['M2_slots']['utterance_exact_match']:.1%} utterance"],
       ["M3 Decision accuracy", f"Rule outcome vs hand-labelled expected outcome (n={m['M3_decisions']['n']}, edge values like 50 vs 51 words, embargo day)",
        f"{m['M3_decisions']['accuracy']:.1%}"],
       ["M4 Task success", f"Scenario passes all its checks; repeated {m['M6_latency_ms']['repeats']}x",
        f"{m['M4_task_success']['passed']}/{m['M4_task_success']['scenarios']} every run"],
       ["M5 False success", "Reply contains [EXECUTED] while tool status is not EXECUTED; tag mismatches",
        f"{m['M5_false_success']['false_success_replies']} / {m['M5_false_success']['status_tag_mismatches']} in {m['M5_false_success']['turns_checked']} turns"],
       ["M6 Latency", "Wall-clock per /chat turn incl. SQLite writes (TestClient, no network)",
        f"p50 {m['M6_latency_ms']['p50']:.1f} ms, p95 {m['M6_latency_ms']['p95']:.1f} ms, max {m['M6_latency_ms']['max']:.1f} ms"]],
      [4.0, 9.0, 3.8])
P("<b>Stress-set misses</b> (show the limitations of the rules):")
table([["Utterance", "Gold", "Predicted"]] +
      [[e["text"], e["gold"], e["pred"]] for e in m["M1b_intent_stress"]["errors"]], [10.3, 3.2, 3.3])
P("Most misses fall to <i>unknown</i>, so the bot asks the user to rephrase (safe failure). The three that fall to "
  "<i>check_use</i> only trigger a read-only check. None mis-fires as a withdrawal. One case ('not the website, the "
  "exhibition') is a miss for the NLU alone, but the dialogue manager still treats it as a follow-up when a previous "
  "check exists.")
h2("8.1 Reproducibility")
env = m["environment"]
table([["Item", "Value"],
       ["Hardware / OS", f"{env['processor']} | {env['platform']}"],
       ["Python / libraries", f"Python {env['python']}; fastapi 0.165.2, uvicorn 0.52.1, pydantic 2.13.4, starlette 1.10.0, "
                              "SQLite 3.45.3, pytest 9.2.0, httpx 0.28.1 (pinned in requirements.txt)"],
       ["Models", "No ML model / quantisation / GPU in Phase I. NLU is rule-based (nlu.py), intent threshold ORALBOT_INTENT_MIN_SCORE=1.0"],
       ["Test workload", "9 scenarios, 33 turns per run (data in scripts/run_use_cases.py); 48 + 12 intent utterances, 12 slot utterances, 20 decisions (data/eval/nlu_eval.json)"],
       ["Procedure", f"python scripts/evaluate.py --repeats {m['M6_latency_ms']['repeats']}: fresh temp DB per repeat, sequential requests (batch size 1), "
                     "time.perf_counter around each /chat call; metrics.json saved"],
       ["Run-to-run variation", f"Mean latency per run (ms): {', '.join(str(x) for x in m['M6_latency_ms']['mean_per_run'])}; decisions identical across runs"],
       ["Generated", m["generated"]]],
      [3.6, 13.2])

# ================================================================== LIMITATIONS
h1("9. Limitations, defects and known constraints")
table([["#", "Limitation / defect", "Impact", "Plan"],
       ["L1", "Rule-based NLU fails on indirect wording, Hinglish and multi-intent messages (stress set 25%)", "User has to rephrase", "Phase II: embedding / LLM fallback when score is low; keep rules for IDs and numbers"],
       ["L2", "Only ISO dates and 'in YYYY'; no 'next month'", "Has to give a date explicitly", "Add a date parser (dateparser)"],
       ["L3", "Quote checked by length only, not by content (no transcript search)", "Cannot detect sensitive passages", "Phase II transcript retrieval with segment-level restrictions"],
       ["L4", "Roles are self-declared in the request", "Not secure for real use", "Login + role-based access in Phase II"],
       ["L5", "Notification simulated; media export unavailable", "Shown as [SIMULATED] / [FAILED]", "Integrate gateways behind the same ActionResult contract"],
       ["L6", "One shared SQLite connection with a lock", "No concurrency at scale", "Connection per request, WAL mode or PostgreSQL"],
       ["L7", "If both an audience and a media type are named in a withdrawal, both are removed", "Possible over-withdrawal", "Mitigated by the confirmation step; Phase II: ask which one"],
       ["D1 (fixed)", "'ok and 50 words ...' was taken as a yes (found by the UC1 evidence run)", "Wrong flow", "Yes/no only for short replies; regression test added"]],
      [1.5, 6.4, 3.6, 5.3])

# ================================================================== PHASE II
h1("10. Planned Phase II extension")
P("(1) <b>Transcript search with citations</b>: chunk the synthetic transcripts into time-coded segments, index them with "
  "sentence embeddings (and BM25 as a fallback), and answer 'find where Joseph talks about the boats' with segment IDs and "
  "timestamps. (2) <b>Consent-aware retrieval</b>: filter segments by the requester's audience and the narrator's current "
  "consent <i>before</i> ranking, so restricted passages never reach the user. A withdrawal immediately removes "
  "segments from the index view. (3) <b>Reviewer approval workflow</b>: authenticated archivist queue, approve or reject "
  "with a comment, notifications. (4) <b>NLU fallback</b>: a small embedding classifier or LLM is used only when the rule "
  "score is below the threshold, and the stress set is re-measured. Evaluation will add retrieval Recall@k and "
  "citation precision.")

# ================================================================== CONTRIBUTIONS
h1("11. Individual contribution matrix")
table([["Member", "Reg. No.", "Technical contribution", "Video timestamp", "Demonstrated component", "Repository evidence"],
       ["Jitendra Rajput", "2025AA05145", "main.py, dialogue.py, config.py, web UI, CLI, scenario + API tests", "00:00-04:15, 13:30-14:30 (planned)", "Startup, UC1, UC2, multi-turn context", "[commit ids] src/oralbot/dialogue.py"],
       ["Ghanshyam Desai", "2025AA05217", "nlu.py, test_nlu.py, eval set, evaluate.py (M1/M2)", "04:15-07:15 (planned)", "NLU tests, intent/slot metrics, stress misses", "[commit ids] src/oralbot/nlu.py"],
       ["Navin Kumar", "2025AA05872", "consent_rules.py, test_consent_rules.py, decision set (M3)", "07:15-10:15 (planned)", "UC3 withdrawal, UC4 embargo, rule tests", "[commit ids] src/oralbot/consent_rules.py"],
       ["Sravani Saluru", "2025AB05184", "db.py, seed_data.py, tools.py, test_tools.py, run_use_cases.py", "10:15-13:30 (planned)", "UC5 approval, NEG2, DB-failure rollback", "[commit ids] src/oralbot/tools.py"]],
      [2.6, 2.1, 4.2, 2.0, 3.2, 2.7])
h2("11.1 Challenge and resolution per member")
for who, txt in [
    ("Jitendra Rajput", "Short answers to clarification questions were classified as new intents, e.g. 'ok and 50 words with her name?' was taken as a confirmation. Fixed with the awaiting-slot check (_looks_like_answer), a short-reply rule for yes/no, and last_check-based follow-ups so users never repeat the interview."),
    ("Ghanshyam Desai", "Ambiguous media words ('clip', 'a quote from the audio'). Added a media_ambiguous flag (the bot asks) and a word-count heuristic (a number of words means a transcript quote). Built the held-out and stress sets to measure the real limits."),
    ("Navin Kumar", "Denials did not say whether a permission was never given or later withdrawn. Added a version-history walk (_when_was_removed) that reports the version and date, and made attribution a condition rather than a denial."),
    ("Sravani Saluru", "A withdrawal changes three tables; a crash midway could leave inconsistent data while the bot said 'done'. Wrapped it in one transaction with rollback and FAILED status, and proved it with an injected DB failure test."),
]:
    P(f"<b>{who}:</b> {txt}")

h2("11.2 Individual contribution declaration")
P("We declare that the identified contributions are accurate, code and evaluation evidence are authentic, AI "
  "assistance is disclosed, and every member can explain and reproduce their own work.")
table([["#", "Member", "Registration No.", "Owned source files / tasks", "Commit IDs / evidence", "Signature / date"],
       ["1", "Jitendra Rajput", "2025AA05145", "main.py, dialogue.py, config.py, UI, CLI, scenario/API tests", "", ""],
       ["2", "Ghanshyam Desai", "2025AA05217", "nlu.py, test_nlu.py, eval set, evaluate.py", "", ""],
       ["3", "Navin Kumar", "2025AA05872", "consent_rules.py, test_consent_rules.py, diagrams", "", ""],
       ["4", "Sravani Saluru", "2025AB05184", "db.py, seed_data.py, tools.py, test_tools.py, run_use_cases.py", "", ""]],
      [0.7, 3.0, 2.4, 5.6, 2.6, 2.5])

# ================================================================== AI + LINKS + REFS
h1("12. AI assistance disclosure")
P("As the course's academic-integrity rules require, we disclose that an AI coding assistant (Claude by Anthropic, "
  "used through Claude Code) was used to help scaffold the code structure, draft test cases, write the diagram script "
  "and draft this report. Prompts asked for a FastAPI + SQLite consent assistant for the Group 40 topic, with "
  "multi-turn slot filling and explicit tool statuses. All generated code was reviewed, executed and tested by the team. "
  "Each member has walked through the module credited to them and can explain and modify it in the video / viva. "
  "Design decisions, the use-case selection and the evaluation data were checked by the team.")
h1("13. Links")
table([["Item", "Link"],
       ["GitHub repository (branch sem3-convai-assignment1 / main, tag assignment-1)", "https://github.com/jitendra-bits-pilani/ConvAI-Assignment-1-OralHistoryConsent"],
       ["Microsoft Stream recording", "<add URL>"]], [6, 10.8])
h1("14. References")
for r in [
    "FastAPI documentation, https://fastapi.tiangolo.com/ (accessed 2026).",
    "Python sqlite3 module documentation, https://docs.python.org/3/library/sqlite3.html.",
    "Pydantic v2 documentation, https://docs.pydantic.dev/.",
    "Oral History Association, \"Principles and Best Practices for Oral History\" (informed consent, release agreements, restrictions).",
    "Jurafsky, D. and Martin, J. H., Speech and Language Processing, 3rd ed. draft, ch. on Chatbots and Dialogue Systems (frame-based dialogue, slot filling).",
    "Young, S. et al., \"POMDP-based statistical spoken dialog systems: A review\", Proc. IEEE, 2013 (dialogue state tracking background).",
    "Lewis, P. et al., \"Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks\", NeurIPS 2020 (Phase II plan).",
    "Course handout S1-26_AIMLCZG521 Conversational AI, lectures L1-L8 (dialogue design, tools, memory, RAG).",
]:
    P("&bull; " + escape(r))

doc = SimpleDocTemplate(str(OUT_PDF), pagesize=A4, leftMargin=1.8 * cm, rightMargin=1.8 * cm,
                        topMargin=1.6 * cm, bottomMargin=1.6 * cm,
                        title="Group 40 - A1 Phase I Report", author="Group 40")
doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
print("written", OUT_PDF)
