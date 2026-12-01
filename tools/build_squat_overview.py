"""Build the general-audience overview page: SQUAT_OVERVIEW.html, one self-contained file at the repository root.

    python -m tools.build_squat_overview
    python -m tools.build_squat_overview --output SQUAT_OVERVIEW.html

A presentation of the project so far (through Stage D5) for a general audience, first for high-school seniors at a
math and science day (Corbin, Q87). It tells the story in plain language: the squat with its muscles, a predict-then-
reveal question, how the ontology builds the model, the fixed-knee shortfall and its explanation, how two AI models
and a human worked together, the limits, and what comes next.

Presentation only. It changes no model, data or result, and it reads only archived official files and records pinned
to a commit, so it rebuilds byte for byte on any later commit:
- simulation series (joint angles, torques, activations, muscle drawings, reserve torque), checks and oracle
  comparisons: from the official D4 assembled (14 muscles), D4 growth (16), D3 (body points for the figure) and D5
  (43) manifests, each read exactly as archived through the Stage D4 and D5 page builders' loaders (path, archive
  commit, SHA-256);
- hypotheses H1 (D4 growth manifest) and H2-H4 (D5 report); the knee test's outcome from the D4 assembled manifest;
- ontology content (muscle names, functions, crossings, nerves, evidence, the raw entry): from the module files the D5
  run read, by the Git blob IDs its manifest records;
- the review record (verdicts), decision count, pull-request count and stage dates: read from Git at RECORDS_COMMIT;
- plain-language wording, display names and the curated story cards below: presentation text, each card citing its
  record in docs/ (checked to exist at RECORDS_COMMIT).
"""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np
import yaml

from tools import build_squat_demo_d4 as d4page
from tools import build_squat_demo_d5 as d5page
from tools.build_squat_demo_d4 import _git_bytes, pinned_text, r, short

ROOT = Path(__file__).resolve().parents[1]
RECORDS_COMMIT = "ccdde2163a6423f4976b0ba08af16dedc62caab6"   # main after the Stage D5 closeout (PR #57)
JOINTS = d5page.JOINT_LABEL
KNEE = JOINTS["knee"]

# Everyday names for the muscle groups of the Stage D5 page (presentation only).
EVERYDAY = {
    "Hip extensors": "Glutes (buttocks)", "Adductors": "Inner thigh", "Abductors and rotators (out of plane)":
    "Side of the hip", "Hip flexors": "Front of the hip", "Hamstrings": "Back of the thigh",
    "Quadriceps": "Front of the thigh (quads)", "Calf and deep posterior": "Calf", "Lateral leg": "Outside of the shin",
    "Shin": "Front of the shin",
}
QUIZ = ["Hip extensors", "Hamstrings", "Quadriceps", "Calf and deep posterior"]

# The pre-stated predictions, in plain words; the outcome of each is read from its official file.
PREDICTIONS = [
    ("KNEE", "Stage D3", "The male and Gait2392 models fell short on a fixed hinge knee. Let the knee's centre shift as it "
     "bends (OpenSim's moving-centre knee), keep the same squat and 14 muscle units, and their shortfall should drop to "
     "zero."),
    ("H1", "Stage D4", "Adding the iliopsoas (a deep hip flexor) should remove the calf-shin co-activation near standing: "
     "the smaller of the two groups' peak activations should fall to 1% or less."),
    ("H2", "Stage D5", "With all 43 muscle units and the moving-centre knee, all three body models should still have "
     "zero shortfall over the squat."),
    ("H3", "Stage D5", "For the male and Gait2392 models, the middle and lower gluteus maximus should drop below 100% "
     "activation once the other hip muscles are available."),
    ("H4", "Stage D5", "On the hinge knee, the male and Gait2392 shortfalls should shrink. Whether they reach zero gets "
     "reported either way."),
]

# Reviews by ChatGPT of Phase D work, in order (verdicts are read from each file at RECORDS_COMMIT).
REVIEW_LOG = [
    ("D1 squat mechanics", ["2026-10-28_ChatGPT_D058_ReReview_787e5a6.md", "2026-10-28_ChatGPT_Phase_D1_0aa4651.md",
                            "2026-10-28_ChatGPT_Phase_D1_ReReview_9988620.md",
                            "2026-10-28_ChatGPT_Phase_D1_ReReview_3b86cc4.md",
                            "2026-11-04_ChatGPT_D1_Execution_Addendum_3b86cc4.md",
                            "2026-11-04_ChatGPT_D1_Records_Closeout_36603e0.md"]),
    ("D2 first muscles", ["2026-11-04_ChatGPT_D2_Scope_a3efd33.md", "2026-11-10_ChatGPT_D2_Scope_ReReview_936c12c.md",
                          "2026-11-10_ChatGPT_D2_Amendment2_ReReview_7358c2d.md",
                          "2026-11-10_ChatGPT_D2_Build_Review_b9e96ed.md",
                          "2026-11-10_ChatGPT_D2_Fixes_ReReview_9ed7b1f.md"]),
    ("D3 moving knee", ["2026-11-10_ChatGPT_D3_Scope_adae723.md", "2026-11-11_ChatGPT_D3_Build_Review_b06400b.md",
                        "2026-11-11_ChatGPT_D3_Amendment2_ReReview_9805d41.md",
                        "2026-11-11_ChatGPT_D3_Amendment3_ReReview_abed074.md",
                        "2026-11-11_ChatGPT_Squat_Demo_Review_aee9751.md",
                        "2026-11-11_ChatGPT_Squat_Demo_ReReview_3e6104d.md"]),
    ("D4 built from the ontology", ["2026-11-11_ChatGPT_D061_Scope_57bfeaa.md",
                                    "2026-11-16_ChatGPT_D062_D061_Amendment1_ReReview_551efea.md",
                                    "2026-11-16_ChatGPT_D062_Amendment1_ReReview_3dcbb72.md",
                                    "2026-11-16_ChatGPT_D4_Build_Review_d1ef9f2.md",
                                    "2026-11-16_ChatGPT_D4_Build_ReReview_3c1623b.md",
                                    "2026-11-16_ChatGPT_D4_Amendment5_ReReview_0a503d1.md",
                                    "2026-11-16_ChatGPT_D4_Amendment6_Review_a40e7fb.md",
                                    "2026-11-17_ChatGPT_D4_Amendment6_ReReview_c8839e9.md",
                                    "2026-11-17_ChatGPT_D4_Demo_Review_3bbd758.md",
                                    "2026-11-17_ChatGPT_D4_Demo_ReReview_3216c83.md",
                                    "2026-11-17_ChatGPT_D4_Demo_ReReview_8876776.md"]),
    ("D5 all leg muscles", ["2026-11-17_ChatGPT_D063_Scope_Review_c3adca0.md",
                            "2026-11-17_ChatGPT_D063_Amendment1_ReReview_9a8fc44.md",
                            "2026-11-18_ChatGPT_D5_Build_Review_629c6b4.md",
                            "2026-11-18_ChatGPT_D5_Amendment3_ReReview_5e99008.md"]),
]

# Things one model caught in the other's work (presentation text; each cites its record).
CATCHES = [
    ("An explanation that went too far", "D5-B01",
     "Claude wrote that none of the muscle units added in D5 helps straighten the knee. ChatGPT reproduced the D5 run "
     "and checked the knee torque contributions: the Gait2392 tensor fasciae latae path in this model contributes knee "
     "extension. The explanation was corrected before the stage was accepted.",
     "docs/reviews/2026-11-18_ChatGPT_D5_Build_Review_629c6b4.md"),
    ("A second opinion from a different tool", "D2 review",
     "Claude traced the muscle shortfall to the hinge knee. ChatGPT checked that idea in OpenSim: restoring the knee's "
     "shifting centre in the Gait2392 model, with the hinge-knee torque demand held fixed, left no shortfall at any of "
     "the 301 time points. Stage D3 then recalculated the torques as well, for all three bodies.",
     "docs/reviews/2026-11-10_ChatGPT_D2_Build_Review_b9e96ed.md"),
    ("A counterexample that sharpened a test", "D061 review",
     "Claude planned to check that a muscle crosses a joint only if it pulls on it. ChatGPT built a geometric "
     "counterexample: a muscle path can cross a joint right through its centre and pull with zero leverage. The "
     "check was split into two: does it cross, and does it pull.", "docs/reviews/2026-11-11_ChatGPT_D061_Scope_57bfeaa.md"),
    ("A fingerprint check that refused Windows", "D3-B04",
     "On a Windows-style checkout, a file's line endings changed, so its fingerprint no longer matched and the "
     "verification check refused to run. ChatGPT found it; one configuration line fixed it, and the rerun gave the "
     "same outputs and statuses.", "docs/reviews/2026-11-11_ChatGPT_D3_Amendment2_ReReview_9805d41.md"),
    ("A frozen animation", "DEMO-B01",
     "On 120 Hz and 144 Hz screens the first demo page never moved past 0.00 s. ChatGPT reproduced it in a test "
     "harness, and the playback code was fixed.", "docs/reviews/2026-11-11_ChatGPT_Squat_Demo_Review_aee9751.md"),
    ("Roles swap too", "Phase B",
     "In Phase B, ChatGPT built a hip model and Claude reviewed three versions of it: AMEND, AMEND, then AGREE. The "
     "final review links the two before it.", "docs/reviews/2026-10-21_Claude_ReReview_Phase_B_Build_354984c.md"),
]

# The project timeline (Q92). A dated event takes its date from its commit (author date, read from Git); an event
# without a recorded date says so. Upload dates are when a file reached the repository, not when it was written.
ERAS = ["Groundwork", "ChatGPT's original model", "Claude joins; one shared workflow", "The squat",
        "Sharing the work"]
TIMELINE = [
    ("c7846bf", None, 0, "corbin", "The project starts",
     "Corbin creates the repository for his fall 2026 independent study and starts collecting research material."),
    ("045a39c", None, 0, "corbin", "The goal, written down",
     "Apply dynamic systems and control theory to physical therapy: a digital twin of the musculoskeletal system "
     "whose parameters can be tuned to reflect real conditions. His notes list uses: personalized care, studying for "
     "students, and testing treatment plans."),
    (None, "September, by the 23rd (exact date not recorded)", 1, "chatgpt", "The framework",
     "ChatGPT writes the Musculoskeletal Digital Twin Ontological Framework: define what exists before writing "
     "simulation code, and keep the physical human, the model, measurements, tasks and conditions apart (D-001). "
     "Uploaded to the repository on Sep 23."),
    (None, "September, by the 23rd (exact date not recorded)", 1, "chatgpt", "v0.1: the pelvis and hip ontology",
     "The first version of the knowledge map, written up as a document (uploaded Sep 23) with a first machine-readable "
     "implementation (uploaded Sep 30). Its rule: anatomical truth is stored separately from modeling assumptions."),
    ("4a6701f", None, 1, "chatgpt", "The source and evidence standard (uploaded)",
     "ChatGPT's rules for which kinds of source can support which kinds of claim, so a textbook is never cited for a "
     "muscle-model parameter. Exact writing date not recorded."),
    (None, "September, by the 30th (exact dates not recorded)", 1, "chatgpt", "v0.2 to v0.4: schema first, values second",
     "A machine-readable ontology (v0.2), then a quantitative property schema (LB-QPS v0.1 in v0.3, v0.2 in v0.4) "
     "that says what a number must carry, such as its source, units and conditions, before it may be used."),
    ("d7e9af4", None, 1, "chatgpt", "v0.5: gluteus maximus, the reference muscle (uploaded)",
     "The first fully documented muscle, with evidence tied to each individual claim, uploaded with the code of "
     "v0.1 and, the same day, the schema's rationale. This is the work Claude would review."),
    ("d04fb78", None, 2, "claude", "Claude's first review",
     "Corbin shares ChatGPT's work with Claude. Claude's technical review finds real defects, ChatGPT answers it, "
     "the decision log starts, and ChatGPT's v0.5 is frozen as the baseline."),
    ("4abb4f1", None, 2, "claude", "Phase A built: fix what's broken",
     "Nine data defects fixed and a layered validator added, so bad data is rejected instead of silently used."),
    ("2814236", None, 2, "both", "Into one shared GitHub repository",
     "A pilot moves the work into Corbin's repository: branches, pull requests, reviews pinned to exact versions, "
     "and only Corbin merges (D-051)."),
    ("29e256e", None, 2, "chatgpt", "Phase A reviewed by ChatGPT and merged",
     "ChatGPT's first review in the new workflow (AMEND); Claude's fixes; Corbin merges."),
    ("29e10d0", None, 2, "chatgpt", "Phase B: one muscle moves the hip",
     "Roles swapped: ChatGPT builds a one-joint hip model driven by the gluteus maximus, Claude reviews it "
     "(AMEND, AMEND, AGREE). Built from Oct 21; merged on this date."),
    ("9cc3963", None, 2, "both", "One-page role skills",
     "A long protocol is replaced by short Builder and Reviewer rules that both AIs follow (D-054)."),
    ("fe705de", None, 2, "claude", "Phase C: every number traceable",
     "Claude builds the foundations Phase D needs: run records with fingerprints and a gate that refuses untraceable "
     "inputs. ChatGPT reviews."),
    ("a14238e", None, 3, "claude", "The squat is chosen",
     "Phase D plan accepted: a side-view squat, first mechanics, then muscles (D-058)."),
    ("3b6f6e6", None, 3, "claude", "D1: a squatting skeleton obeys Newton's laws",
     "Three bodies, checked two independent ways; ChatGPT re-runs everything and gets identical results."),
    ("ef3df1e", None, 3, "claude", "D2: the first 14 muscles",
     "The muscles come up short at the bottom of the squat for two bodies: the clue behind the knee mystery. "
     "(Merged before its review; the review then found two bugs, both fixed.)"),
    ("d5ebd72", None, 3, "claude", "D3: a knee whose centre moves",
     "The shortfall disappears: hypothesis supported."),
    ("371d437", None, 3, "both", "The goal sharpened",
     "On Nov 11 Corbin narrows the aim: show that work with AI can be real research, and that an ontology can "
     "build a digital twin, using one motion, the squat. The plan (D-061) is reviewed and merged on this date."),
    ("b74d888", None, 3, "claude", "D4: the model is built from the knowledge map",
     "General code with no anatomy in it assembles the model; adding the iliopsoas needs no code change."),
    ("9cda335", None, 3, "claude", "D5: all 43 leg muscles",
     "Every lower-limb muscle enters the map; 27 more muscle units join the model as data only."),
    ("20300ef", None, 4, "both", "This overview",
     "Built for a general audience, reviewed by ChatGPT (AMEND, then AGREE), then extended at Corbin's request."),
    (None, "Friday, December 4, 2026 (planned)", 4, "corbin", "Math and science day",
     "Corbin presents the project to high-school seniors visiting campus."),
]

# Section 5 additions (Q90, Q91). Capabilities as the records show them; dates matter because tools change.
CAPABILITIES = [
    ("Read the project's files at an exact version", "Yes", "Yes, through its GitHub connector",
     "D-051 pilot (PROJECT_STATE.md, 2026-10-20/21)"),
    ("Check out any version and run the code there", "Yes",
     "Not at first: its sandbox could not reach github.com, so it ran archives or a Git bundle that Corbin uploaded; "
     "later it also re-ran the GitHub Actions verification job itself", "D-051 pilot; D1 execution; D-062 Amendment 4"),
    ("Install software packages", "Yes", "Only from offline package files Corbin uploaded (October 2026)",
     "D-051 pilot"),
    ("Run OpenSim, the field's standard tool", "Yes (builds the reference data)", "Yes (re-ran it in its reviews)",
     "D-059 build; D2 review"),
    ("Run tools that need the full Git history", "Yes", "No, archives carry no history", "D-051 pilot"),
    ("Push a branch and open a pull request", "Yes", "Yes", "D-051 pilot; Q11"),
    ("Open the page in a real browser", "Yes (headless Chrome)",
     "Failed in its first overview review, worked in the re-review", "PR #59 reviews"),
]
ROLE_REASONS = [
    ("It could run everything", "Claude could check out any version, install packages, run OpenSim and render pages on "
     "its own, which is what a builder needs every day. ChatGPT's sandbox at first could not reach GitHub."),
    ("Fresh eyes on the design", "ChatGPT wrote the original framework, ontology and code (versions 0.1 to 0.5). As "
     "reviewer it checks someone else's building against the design it knows best, without grading its own code."),
    ("Roles alternate", "In Phase B, ChatGPT built and Claude reviewed. For Phases C and D the roles were swapped, so "
     "both models have done both jobs."),
    ("It worked in practice", "In Corbin's experience the split worked well: the builder kept moving, and the reviewer's "
     "findings were real (17 AMEND verdicts in Phase D, each answered with a fix)."),
]
GITHUB = [
    ("One branch per job", "Every piece of work, and every review, gets its own branch with a name that says who and "
     "what, like phase-d/claude-d5-build or reviews/chatgpt-d5-build-629c6b4."),
    ("Pull requests are the meeting room", "A pull request (PR) shows exactly what changed. The builder's handoff, the "
     "reviewer's verdict and the answers to each finding all live there."),
    ("A fingerprint for every version", "Each commit has a unique ID (its SHA). Every review names the exact SHA it "
     "checked, and any new commit needs a new review. Nobody can quietly change what was approved."),
    ("Only the human merges", "The main branch is protected: changes go in only through a pull request, and history "
     "cannot be rewritten or deleted. Only Corbin merges. Because both AIs work through his account, that last part is "
     "a rule everyone follows, not a lock."),
    ("Robots re-check the work", "GitHub Actions runs the tests on every push, and a second job rebuilds the official "
     "Stage D4 results from scratch with pinned software versions and compares them number by number."),
    ("The records live with the code", "Decisions (DECISIONS.md), status (PROJECT_STATE.md), every review "
     "(docs/reviews/) and every source (sources/SOURCES.md) are files in the same repository, versioned like the code."),
    ("Workarounds, written down", "Both models use Corbin's GitHub account, so GitHub can't tell them apart: every "
     "commit and review says \"Authored by (model)\". When ChatGPT couldn't reach GitHub, Corbin uploaded an archive "
     "of the exact commit instead."),
]
ETHICS = [
    ("A human stays accountable", "The AIs recommend; Corbin decides, accepts and merges. No AI approves its own work.",
     "Role skills (D-054); D-051"),
    ("Say what the AI did", "Every commit, pull request and review names the model that wrote it. This page says so too.",
     "Builder and Reviewer skills"),
    ("Never make things up", "No invented numbers, sources, citations or test results. Every value is labelled as "
     "sourced, derived from sources, or an assumption.", "Builder and Reviewer skills; D-055"),
    ("Credit the sources honestly", "Every source is listed once, marked as read, only seen cited elsewhere, or used "
     "for background.", "D-057"),
    ("Check independently, and admit conflicts", "A reviewer must say when it is checking wording it wrote itself. "
     "ChatGPT did exactly that when reviewing this page.", "Reviewer skill rule 2; PR #59 review"),
    ("Don't overclaim", "Success criteria are written before results. The official run files state that physiological "
     "and clinical validity are not established.", "D-061; run manifests"),
    ("Respect other people's data", "Before using a published dataset, check its licence and reuse terms.",
     "D-061 review (D061-B02)"),
    ("Keep mistakes on the record", "Errors and corrections, including each AI's own, stay in the history.",
     "D-061 (Claim A, item 6)"),
]
LESSONS = [
    ("Review before merging", "Stage D2 was merged before its review; the review then found two configuration bugs. "
     "Since then every build is reviewed first.", "Q60"),
    ("Keep the process light", "A long review protocol was replaced by one-page Builder and Reviewer skills.", "D-054"),
    ("Block only on what matters", "Reviews separate blocking findings from notes, so the project keeps moving: “we "
     "need to make progress not just go back and forth with everything.”", "Q58"),
    ("Pin the whole environment", "Line endings on Windows and last-digit differences between processors tripped the "
     "exact-reproduction checks until the environment and the comparison rules were pinned.", "D3-B04; D-062 Amendment 6"),
    ("Know each AI's tools first", "A short pilot tested what each model could actually do with the repository.",
     "D-051 pilot"),
    ("Write down how you read short answers", "When an approval like “yes” could mean two things, the builder records "
     "its reading and asks if unsure.", "Q31; §4 interpretations"),
    ("Give each AI its own identity", "Sharing one GitHub account means authorship lives only in the text.",
     "D-051 Amendment 3"),
]
IMPROVEMENTS = [
    ("Pre-register publicly", "Post the question, methods and pass/fail criteria in a public registry before any data "
     "is compared.", "Lesson: success criteria written first"),
    ("Separate accounts for each AI", "Each model commits under its own signed identity, so authorship is proven by "
     "the platform, not just stated.", "Lesson: give each AI its own identity"),
    ("Automatic gates on every PR", "Tests, verification and a review must all pass before the merge button works.",
     "Lessons: review before merging; pin the environment"),
    ("Human experts in the loop", "Biomechanics and physical-therapy faculty review the science, and a statistician the "
     "analysis, alongside the AI reviewer.", "Plan: expert reader (D-061, stage D9)"),
    ("Measure the reviews", "Tag every finding by kind (science, numbers, data, code, wording) to learn what AI review "
     "catches and misses.", "Plan: findings log (D-061 §5)"),
    ("Data and ethics plans up front", "Licences checked before download; for any data from patients, consent, privacy "
     "protection and ethics-board approval before anything else.", "Lesson: respect other people's data"),
    ("Release citable versions", "Freeze each result with its code, data and environment so others can rerun it "
     "years later.", "Lesson: pin the whole environment"),
]

TESTS = ("506 passed, 1 skipped (Claude's run at the Stage D5 head, recorded in PROJECT_STATE.md); ChatGPT ran 505 "
         "passed and 1 skipped at 629c6b4")


# ------------------------------------------------------------------ inputs
def load_official():
    """(d5, report, assembled, growth, d3), each exactly as archived."""
    d5 = json.loads(d5page.official_text("d5"))
    report = json.loads(d5page.official_text("report"))
    assembled, growth, d3 = d4page.load_official()
    return d5, report, assembled, growth, d3


def at_records(path):
    return _git_bytes("show", f"{RECORDS_COMMIT}:{path}").decode("utf-8")


VERDICT = re.compile(r"Verdict:?\**\s*\**\s*(AGREE|AMEND|DISAGREE)\b")


def verdict_of(text):
    m = VERDICT.search(text)
    if not m:
        raise SystemExit("a review record states no verdict")
    return m.group(1)


# ------------------------------------------------------------------ runs
def moving(manifest, body):
    return next(x for x in manifest["runs"] if x["body"] == body and x.get("variant", "moving_knee") == "moving_knee")


def fixed(manifest, body):
    return next(x for x in manifest["runs"] if x["body"] == body and x["variant"] == "fixed_knee")


def muscle_sets(d5, assembled, growth, d3):
    """Moving-knee runs with 14, 16 and 43 muscles. All three draw each muscle identically (checked here against D5's
    stored drawings), so the page stores the drawings once, from D5, as the Stage D5 page does."""
    order3 = [a["name"] for a in d3["runs"][0]["actuators"]]
    t = d5["runs"][0]["series"]["t_s"]
    sets = {}
    for key, m in (("14", assembled), ("16", growth), ("43", d5)):
        if m["runs"][0]["series"]["t_s"] != t:
            raise SystemExit(f"the {key}-muscle run has a different time series")
        sets[key] = d5page.runs_of(m, d3, order3)
    for body in d5page.LABELS:
        p43 = moving(d5, body)["series"]["muscle_path_xy_m"]
        o43 = sets["43"][body]["order"]
        for key, m in (("14", assembled), ("16", growth)):
            pk = moving(m, body)["series"]["muscle_path_xy_m"]
            for k, frame in enumerate(pk):
                for j, name in enumerate(sets[key][body]["order"]):
                    if frame[j] != p43[k][o43.index(name)]:
                        raise SystemExit(f"{key}-muscle drawing of {name} ({body}, sample {k}) differs from D5's")
    slim = {}
    for key, runs in sets.items():
        slim[key] = {}
        for body, x in runs.items():
            keep = {k: x[k] for k in ("label", "long", "mass", "stature", "q", "tau", "act")}
            if key == "43":
                keep.update(paths=x["paths"], order=x["order"], pts=x["pts"], foot=x["foot"])
            slim[key][body] = keep
    return slim, r(t, 3)


D2 = ("results/phase_d/2026-11-10_d2_muscle_runs_7ac0f2d.json", "b9e96edb4a2e4a56e35679c8982152d5bc182315",
      "d9e3034340f435ae606c913356e0dcbd8c0ff0f2f073e9e0466d49caf12b76ae")


def official_d2():
    """The official Stage D2 manifest (hinge knee, 14 muscles), exactly as archived."""
    path, commit, digest = D2
    working = ROOT / path
    if working.exists():
        data = working.read_bytes()
        if hashlib.sha256(data).hexdigest() == digest:
            return json.loads(data)
    data = _git_bytes("show", f"{commit}:{path}")
    if hashlib.sha256(data).hexdigest() != digest:
        raise SystemExit(f"{path} at {commit} does not match its recorded SHA-256")
    return json.loads(data)


def knee_story(d5, assembled, d2, d3):
    """Reserve torque (torque the muscles could not supply) over the squat. Hinge knee, 14 muscles: the official D2
    run; moving knee, 14 muscles: the official D3 run. D4's assembled model reproduces both (its A2 regression);
    checked here through D4's stored peaks. Hinge knee, 43 muscles: D5 stores the peak only, so the page shows it as
    one value."""
    out = {}
    for body in d5page.LABELS:
        hinge = next(x for x in d2["runs"] if x["body"] == body)["series"]["t_star_N_m"]
        move = next(x for x in d3["runs"] if x["body"] == body)["series"]["t_star_N_m"]
        for series, run in ((hinge, fixed(assembled, body)), (move, moving(assembled, body))):
            if round(max(series), 6) != round(run["reserve_summary"]["t_star_max_N_m"], 6):
                raise SystemExit(f"D2/D3 reserve for {body} does not match the D4 assembled run")
        s43 = fixed(d5, body)["reserve_summary"]
        out[body] = {"hinge14": {"y": r(hinge, 3), "peak": round(max(hinge), 3)},
                     "moving14": {"y": r(move, 3), "peak": round(max(move), 3)},
                     "hinge43": {"peak": round(s43["t_star_max_N_m"], 3), "time": s43["t_star_max_time_s"]}}
    return out


def bottom_index(d5):
    q = np.array(moving(d5, "male")["series"]["q_rad"][KNEE])
    return int(np.argmax(np.abs(q)))


def quiz(sets, i_bottom):
    """The group with the highest activation at the bottom of the squat (43 muscles), per body."""
    out = {}
    for body, x in sets["43"].items():
        peaks = {g: max(x["act"][m][i_bottom] for m in ms) for g, ms in d5page.GROUPS}
        answer = max(peaks, key=peaks.get)
        full = [m for m in dict(d5page.GROUPS)[answer] if x["act"][m][i_bottom] >= 0.9995]
        out[body] = {"answer": answer, "peaks": {g: round(v, 3) for g, v in peaks.items()}, "full": full}
    return out


# ------------------------------------------------------------------ ontology
def muscles(d5, growth):
    ents, srcs, _, additions = d5page.ontology(d5)
    added = {}
    for x in additions:
        for k, v in x["add"].items():
            added.setdefault(x["entity"], {}).setdefault(k, []).extend(v)
    cons = d5page.consistency_view(d5, ents)
    cards = d5page.muscle_cards(d5, ents, srcs, cons)
    raw = {}
    for k in d5page.MODULES:
        raw.update(yaml.safe_load(pinned_text(d5["inputs"][k]))["entities"])
    group_of = {m: g for g, ms in d5page.GROUPS for m in ms}
    out = {}
    for name, c in cards.items():
        first = c["muscles"][0]["entity"]
        entry = {k: raw[first][k] for k in ("class", "name", "side", "relationships", "mechanical_capabilities",
                                             "evidence") if k in raw[first]}
        if first in added:   # the D4 repair stores some links as relationship_additions; shown merged, and said so
            entry["relationships"] = {k: list(v) for k, v in entry.get("relationships", {}).items()}
            for k, v in added[first].items():
                entry["relationships"][k] = entry["relationships"].get(k, []) + v
        out[name] = {
            "group": group_of[name], "everyday": EVERYDAY[group_of[name]],
            "muscles": [m["name"].replace("Right ", "") for m in c["muscles"]],
            "does": sorted({x for m in c["muscles"] for x in m["capabilities"]}),
            "crosses": sorted({short_joint(j) for m in c["muscles"] for j in m["crosses"]}),
            "nerves": sorted({n for m in c["muscles"] for n in m["nerves"]}),
            "sources": list({e["id"]: {"title": e["title"], "url": e["url"]}
                             for m in c["muscles"] for e in m["evidence"]}.values()),
            "entry_entity": raw[first]["name"],
            "model_notes": [{"joint": short_joint(d["coordinate"].replace(" Flexion/Extension", "")),
                             "drives": d["drives"], "kind": d["kind"], "knees": [v.replace("_knee", "") for v in d["variants"]]}
                            for d in c["deviations"]],
            "entry": yaml.safe_dump({first: entry}, sort_keys=False, allow_unicode=True, width=88).strip(),
            "entry_has_additions": first in added,
            "graph": graph_of(first, entry.get("relationships", {}), {k: v.get("name", k) for k, v in raw.items()},
                              {k: v.get("class", "") for k, v in raw.items()}),
        }
    anat = d5page.anatomy_view(d5, growth, ents)
    return out, {"total": anat["total_muscles"], "before_d5": anat["before_muscles"]}


GRAPH_RELATIONS = ["CROSSES", "INNERVATED_BY", "ORIGINATES_FROM", "INSERTS_ON", "PART_OF"]


def ontology_view(d5):
    """What the knowledge map holds, counted from the module files the D5 run read (by Git blob ID): entities by
    class, relationship links by type (relationship_additions included), and the principles the hip module states."""
    classes, links, entities, modules = {}, {}, 0, []
    principles = None
    for k in d5page.MODULES:
        doc = yaml.safe_load(pinned_text(d5["inputs"][k]))
        head = doc.get("ontology") or doc.get("ontology_module")
        modules.append(head.get("module") or head.get("id"))
        principles = principles or head.get("principles")
        for e in doc["entities"].values():
            entities += 1
            classes[e["class"]] = classes.get(e["class"], 0) + 1
            for rel, targets in (e.get("relationships") or {}).items():
                links[rel] = links.get(rel, 0) + len(targets)
        for x in doc.get("relationship_additions") or []:
            for rel, targets in x["add"].items():
                links[rel] = links.get(rel, 0) + len(targets)
    if not principles:
        raise SystemExit("the hip module states no principles")
    order = lambda d: dict(sorted(d.items(), key=lambda kv: (-kv[1], kv[0])))   # noqa: E731
    return {"entities": entities, "classes": order(classes), "links": order(links), "modules": modules,
            "principles": principles, "total_links": sum(links.values())}


def graph_of(entity_id, rels, names, classes):
    """The selected muscle's links in the knowledge map, with readable names (for the node-link drawing)."""
    out = []
    for rel in GRAPH_RELATIONS:
        for target in rels.get(rel, []):
            out.append({"rel": rel, "id": target, "name": names.get(target, target).replace("Right ", ""),
                        "class": classes.get(target, "")})
    return out


def short_joint(name):
    return name.replace("Right ", "").replace(" Joint", "").lower()


# ------------------------------------------------------------------ records
def predictions(report, growth, assembled):
    hyp = {h["id"]: h for h in report["hypotheses"]}
    hyp["H1"] = growth["hypotheses"][0]
    knee_ok = all(max(moving(assembled, b)["series"]["t_star_N_m"]) == 0 for b in d5page.LABELS)
    peak = lambda run: round(run["reserve_summary"]["t_star_max_N_m"], 1)   # noqa: E731
    h1 = hyp["H1"]["values"]
    h3 = hyp["H3"]["values"]
    h4 = hyp["H4"]["values_N_m"]
    result = {
        "KNEE": "Male {} → {}, Gait2392 {} → {} N·m; female stayed at 0".format(
            peak(fixed(assembled, "male")), peak(moving(assembled, "male")),
            peak(fixed(assembled, "gait2392")), peak(moving(assembled, "gait2392"))),
        "H1": "Smaller group peak: " + ", ".join(f"{d5page.LABELS[b]} {v['comparison']:.2f} → {v['this_run']:.2f}"
                                                 for b, v in sorted(h1.items())),
        "H2": "Largest shortfall: " + ", ".join(f"{d5page.LABELS[b]} {v:g} N·m" for b, v in sorted(hyp["H2"]["values_N_m"].items())),
        "H3": "Peak activation: " + ", ".join(
            f"{d5page.LABELS[b]} {max(x['d4']['peak'] for x in v.values()) * 100:.0f}% → {max(x['d5']['peak'] for x in v.values()) * 100:.0f}%"
            for b, v in sorted(h3.items())),
        "H4": ", ".join(f"{d5page.LABELS[b]} {v['d4']:.1f} → {v['d5']:.1f} N·m" for b, v in sorted(h4.items())) + "; not zero",
    }
    out = []
    for i, stage, text in PREDICTIONS:
        outcome = ("supported" if knee_ok else "not supported") if i == "KNEE" else hyp[i]["outcome"]
        out.append({"id": i, "stage": stage, "text": text, "outcome": outcome, "result": result[i]})
    return out


def records():
    reviews = []
    for stage, files in REVIEW_LOG:
        reviews.append({"stage": stage, "items": [{"file": f, "verdict": verdict_of(at_records(f"docs/reviews/{f}"))}
                                                  for f in files]})
    for c in CATCHES:
        at_records(c[3])   # each cited record exists at RECORDS_COMMIT
    decisions = at_records("docs/DECISIONS.md")
    log = _git_bytes("log", RECORDS_COMMIT, "--format=%s").decode("utf-8")
    merged = {int(n) for n in re.findall(r"Merge pull request #(\d+)", log)}
    timeline = []
    for commit, undated, era, who, title, text in TIMELINE:
        if (commit is None) == (undated is None):
            raise SystemExit(f"timeline event {title!r} needs exactly one of a commit or an undated label")
        date = _git_bytes("show", "-s", "--format=%as", commit).decode().strip() if commit else None
        timeline.append({"commit": commit, "date": date, "undated": undated, "era": era, "who": who,
                         "title": title, "text": text})
    tree = _git_bytes("ls-tree", f"{RECORDS_COMMIT}:docs/reviews").decode().splitlines()
    review_files = [x for x in tree if x.split()[1] == "blob"]
    branches = re.findall(r"Merge pull request #\d+ from \S+?/(\S+)", log)
    by_model = {m: sum(1 for b in branches if f"/{m}-" in f"/{b.split('/', 1)[-1]}") for m in ("claude", "chatgpt")}
    reviews_by_model = {m: sum(1 for x in review_files if f"_{m}_" in x.split(None, 3)[3].lower())
                        for m in ("claude", "chatgpt")}
    return {
        "branches_by_model": by_model, "review_branches": sum(1 for b in branches if b.startswith("reviews/")),
        "reviews_by_model": reviews_by_model,
        "timeline": timeline, "eras": ERAS,
        "reviews": reviews,
        "catches": [{"title": t, "tag": g, "text": x, "record": p} for t, g, x, p in CATCHES],
        "decisions": decision_count(decisions),
        "merged_pull_requests": len(merged), "last_merged_pull_request": max(merged), "review_records": len(review_files), "tests": TESTS,
        "commit": RECORDS_COMMIT,
    }


def decision_count(text):
    """Number of decision entries, which must run D-001 to D-NNN without gaps (several headings per entry are fine:
    status and amendment headings repeat an ID)."""
    ids = sorted({int(x) for x in re.findall(r"^#{2,4} D-(\d{3})\b", text, flags=re.M)})
    if ids != list(range(1, len(ids) + 1)):
        raise SystemExit("decision IDs are not D-001 to D-NNN without gaps")
    return len(ids)


def checks(d5):
    worst = lambda k: max(abs(x["checks"]["residuals"][k]) for x in d5["runs"])   # noqa: E731
    o = d5["oracle_references"].values()
    return {"opensim_length_m": max(v["largest_length_difference_m"] for v in o),
            "opensim_arm_m": max(v["largest_moment_arm_difference_m"] for v in o),
            "two_methods_N_m": worst("newton_euler_vs_kane_N_m"),
            "all_passed": all(v == "passed" for k, v in d5["status"].items() if k.endswith("verification"))}


# ------------------------------------------------------------------ data
def build_data(d5, report, assembled, growth, d3):
    for key, role in (("d5", "d5_manifest"), ("growth", "d4_manifest")):
        if report["inputs"][role]["sha256"] != d5page.OFFICIAL[key][2]:
            raise SystemExit(f"the report was not computed from the official {key} manifest")
    sets, t = muscle_sets(d5, assembled, growth, d3)
    ib = bottom_index(d5)
    cards, anatomy = muscles(d5, growth)
    a2 = d5page.a2_evidence()
    return {
        "t": t, "bottom": ib, "names": d5page.NAMES, "groups": d5page.GROUPS, "everyday": EVERYDAY,
        "bodies": list(d5page.LABELS), "sets": sets, "knee": knee_story(d5, assembled, official_d2(), d3),
        "quiz": {"options": QUIZ, "by_body": quiz(sets, ib)},
        "muscles": cards, "anatomy": anatomy,
        "growth": {"added_d4": len(growth["specification"]["actuators"]) - len(assembled["specification"]["actuators"]),
                   "added_d5": len(d5["specification"]["actuators"]) - len(growth["specification"]["actuators"]),
                   "code_files_changed": sum(len(v["code"]) for v in a2.values()), "data_commits": len(a2)},
        "predictions": predictions(report, growth, assembled),
        "checks": checks(d5), "records": records(), "validity": d5["validity"],
        "ontology": ontology_view(d5),
        "text": {"capabilities": CAPABILITIES, "role_reasons": ROLE_REASONS, "github": GITHUB, "ethics": ETHICS,
                 "lessons": LESSONS, "improvements": IMPROVEMENTS},
        "manifests": {k: {"path": p, "archived_at": c, "sha256": s}
                      for k, (p, c, s) in {**{"d5": d5page.OFFICIAL["d5"], "report": d5page.OFFICIAL["report"]},
                                           **d4page.OFFICIAL, "d2": D2}.items()},
    }


TEMPLATE = (Path(__file__).with_name("squat_overview_template.html")).read_text(encoding="utf-8")


def render(*official):
    data = json.dumps(build_data(*official), separators=(",", ":"), allow_nan=False)
    return TEMPLATE.replace("__DATA__", data.replace("</", "<\\/"))


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--output", type=Path, default=ROOT / "SQUAT_OVERVIEW.html")
    a = p.parse_args()
    html = render(*load_official())
    a.output.write_text(html, encoding="utf-8", newline="\n")
    print(f"Overview written to {a.output} ({len(html.encode()) / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
