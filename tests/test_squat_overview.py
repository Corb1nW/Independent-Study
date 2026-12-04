"""Tests of the general-audience overview page (tools/build_squat_overview.py).

The page is presentation only. These tests check that it rebuilds byte for byte from the archived official files and
pinned records, that the numbers it shows are those files' numbers, and that the builder's own checks fail when they
should.
"""
import copy
import json
from pathlib import Path

import pytest

from tools import build_squat_overview as ov

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "SQUAT_OVERVIEW.html"


@pytest.fixture(scope="module")
def official():
    try:
        return ov.load_official()
    except SystemExit as exc:   # a shallow checkout lacks the archive commits
        pytest.skip(f"official files need Git history: {exc}")


@pytest.fixture(scope="module")
def data(official):
    try:
        return ov.build_data(*official)
    except SystemExit as exc:
        if "is not available" in str(exc):
            pytest.skip(f"pinned inputs need Git history: {exc}")
        raise


def page_data(html):
    start = html.index("const DATA = ") + len("const DATA = ")
    return json.loads(html[start:html.index(";\nconst JOINTS")].replace("<\\/", "</"))


def test_committed_page_rebuilds_byte_for_byte(official, data):
    assert ov.render(*official) == PAGE.read_text(encoding="utf-8")


def test_page_data_equals_builder_data(data):
    assert page_data(PAGE.read_text(encoding="utf-8")) == json.loads(json.dumps(data))


def test_knee_story_matches_the_official_runs(official, data):
    d5, _, assembled, _, _ = official
    for body in ("female", "male", "gait2392"):
        k = data["knee"][body]
        assert k["hinge14"]["peak"] == round(ov.fixed(assembled, body)["reserve_summary"]["t_star_max_N_m"], 3)
        assert k["moving14"]["peak"] == 0.0
        assert k["hinge43"]["peak"] == round(ov.fixed(d5, body)["reserve_summary"]["t_star_max_N_m"], 3)
    assert data["knee"]["male"]["hinge14"]["peak"] == 5.815 and data["knee"]["male"]["hinge43"]["peak"] == 3.372


def test_activations_are_the_manifests(official, data):
    d5, _, assembled, growth, _ = official
    i = data["bottom"]
    for key, m in (("14", assembled), ("16", growth), ("43", d5)):
        run = ov.moving(m, "male")["series"]["activation"]
        assert data["sets"][key]["male"]["act"]["vas_lat_r"][i] == round(run["vas_lat_r"][i], 3)
    assert data["sets"]["43"]["male"]["q"]["knee"][i] == 100.0   # the bottom of the squat


def test_quiz_answer_is_the_most_active_group(data):
    for body, q in data["quiz"]["by_body"].items():
        assert q["answer"] == max(q["peaks"], key=q["peaks"].get)
        assert q["answer"] in data["quiz"]["options"]


def test_predictions_and_counts(data, official):
    assert [p["id"] for p in data["predictions"]] == ["KNEE", "H1", "H2", "H3", "H4"]
    assert all(p["outcome"] == "supported" for p in data["predictions"])
    rec = data["records"]
    assert rec["decisions"] == 63
    assert (rec["merged_pull_requests"], rec["last_merged_pull_request"], rec["review_records"]) == (56, 57, 56)
    assert data["growth"] == {"added_d4": 2, "added_d5": 27, "code_files_changed": 0, "data_commits": 2}
    assert data["anatomy"] == {"total": 102, "before_d5": 56}


def test_prediction_results_and_quiz_units(data):
    res = {p["id"]: p["result"] for p in data["predictions"]}
    assert res["KNEE"] == "Male 5.8 → 0.0, Gait2392 6.4 → 0.0 N·m; female stayed at 0"
    assert res["H4"].endswith("; not zero")
    assert data["quiz"]["by_body"]["male"]["full"] == ["vas_med_r", "vas_int_r", "vas_lat_r"]
    assert data["quiz"]["by_body"]["female"]["full"] == ["vas_med_r", "vas_lat_r"]   # intermedius below 100% there


def test_declared_model_difference_is_on_the_card(data):
    tfl = data["muscles"]["tfl_r"]
    assert "knee flexion" in tfl["does"]   # what the anatomy source says
    assert {"joint": "knee", "drives": "knee extension", "kind": "model and source disagree",
            "knees": ["moving", "fixed"]} in tfl["model_notes"]   # what the model path does (D-063)
    assert data["muscles"]["gem_r"]["entry_entity"] == "Right Superior Gemellus"


def test_decision_count_rejects_gaps():
    assert ov.decision_count("### D-001\n#### D-001\n### D-002\n") == 2
    with pytest.raises(SystemExit):
        ov.decision_count("### D-001\n### D-003\n")


def test_ontology_view_counts_the_modules(data):
    o = data["ontology"]
    assert o["entities"] == 322 and o["classes"]["SkeletalMuscle"] == 102 and len(o["classes"]) == 24
    assert o["links"]["CROSSES"] == 144   # 128 in the entities plus the 16 knee edges of the D4 repair
    assert o["total_links"] == sum(o["links"].values()) == 716
    assert o["modules"] == ["pelvis_hip_complex", "lower_limb_sagittal", "foot"]
    assert "anatomical_fact_is_separate_from_model_assumption" in o["principles"]


def test_muscle_graph_uses_map_names(data):
    g = data["muscles"]["glut_max2_r"]["graph"]
    assert {"rel": "CROSSES", "id": "LB:JOINT:HIP_R", "name": "Hip Joint", "class": "SynovialBallAndSocketJoint"} in g
    assert {e["rel"] for e in g} <= set(ov.GRAPH_RELATIONS)
    knee = {e["id"] for e in data["muscles"]["semiten_r"]["graph"] if e["rel"] == "CROSSES"}
    assert "LB:JOINT:KNEE_R" in knee   # a D4 relationship addition, merged


def test_counts_by_model(data):
    rec = data["records"]
    # by the author slot of the filename: ChatGPT's response to Claude's skill review counts for ChatGPT only
    assert rec["reviews_by_model"] == {"claude": 15, "chatgpt": 41}
    assert sum(rec["reviews_by_model"].values()) == rec["review_records"]
    assert rec["branches_by_model"] == {"claude": 32, "chatgpt": 24} and rec["review_branches"] == 19
    assert rec["branches_by_model"]["claude"] + rec["branches_by_model"]["chatgpt"] == rec["merged_pull_requests"]


def test_section_text_is_complete(data):
    tx = data["text"]
    assert len(tx["role_reasons"]) == 4 and all(len(r) == 4 for r in tx["capabilities"])
    assert all(len(x) == 3 and x[2] for k in ("ethics", "lessons", "improvements") for x in tx[k])   # each cites a record


def test_verdict_parser():
    assert ov.verdict_of("- **Verdict:** **AMEND** on the D4 build.") == "AMEND"
    assert ov.verdict_of("**Verdict AGREE.** No changes required") == "AGREE"
    assert ov.verdict_of("Verdict: AGREE (recommendation)") == "AGREE"
    with pytest.raises(SystemExit):
        ov.verdict_of("No decision here.")


def test_a_different_drawing_stops_the_build(official):
    d5, report, assembled, growth, d3 = official
    # iliacus is not among D3's 14 muscles, so only this builder's own check against D5 can catch the change
    bad = copy.deepcopy(growth)
    j = [a.split(":")[-1].lower() for a in bad["specification"]["actuators"]].index("iliacus_r")
    ov.moving(bad, "male")["series"]["muscle_path_xy_m"][10][j][0][0] += 0.001
    with pytest.raises(SystemExit, match="16-muscle drawing of iliacus_r .* differs from D5's"):
        ov.muscle_sets(d5, assembled, bad, d3)
    with pytest.raises(SystemExit, match="differs from D3's"):   # and a change to one of D3's 14 is caught too
        bad3 = copy.deepcopy(assembled)
        ov.moving(bad3, "male")["series"]["muscle_path_xy_m"][10][0][0][0] += 0.001
        ov.muscle_sets(d5, bad3, growth, d3)


def test_interactive_elements_are_on_the_page():
    """Q95: the explorer, spotlight, speed control and face-off read only the embedded data (no new values)."""
    html = PAGE.read_text(encoding="utf-8")
    for marker in ('id="picker"', 'id="act-chart"', 'id="body-bars"', 'id="speeds"', 'id="spots"', 'id="faceoff"'):
        assert marker in html


def test_face_off_has_pairs_to_draw(data):
    """The face-off draws two units from different groups whose activations at the bottom differ by at least 15
    percentage points, one of them at 20% or more. Every body must offer such pairs."""
    i = data["bottom"]
    group = {m: g for g, ms in data["groups"] for m in ms}
    for body, run in data["sets"]["43"].items():
        a = {m: v[i] for m, v in run["act"].items()}
        pairs = [(x, y) for x in a for y in a if x < y and group[x] != group[y]
                 and abs(a[x] - a[y]) >= 0.15 and max(a[x], a[y]) >= 0.2]
        assert len(pairs) >= 20, body


def test_page_loads_no_scripts_from_outside():
    html = PAGE.read_text(encoding="utf-8")
    assert "<script src" not in html
    assert html.count("https://fonts.googleapis.com") == 2   # fonts only; the page works without them
