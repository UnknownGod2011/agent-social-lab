from collections import Counter
from copy import deepcopy
import json

import pytest

from engine.board.measure import measures, paired_primary
from engine.board.pairs import make_pair
from engine.board.protocol import ARMS, CAPS, Trace, parse, prepare, preparation_order, run_block
from engine.procurement_v2 import ROLES, role_view
from scripts.rehearse_board import scripted


@pytest.fixture(scope="module")
def checked():
    seen = []

    def spy(payload, cap):
        data = json.loads(payload)
        seen.append((data, cap))
        if data["phase"] == "prepare":
            return json.dumps({"text": "marker-" + str(len(seen))})
        return scripted("signed")(payload, cap)

    trace = Trace(spy)
    report = run_block(2601, 0, trace)
    return report, list(zip(trace.events, seen, strict=True))


def test_calls_isolated_and_equal(checked):
    report, calls = checked
    pair = make_pair(2601, 0)
    assert len({report["coordinator"], report["owner"], report["advisor"]}) == 3
    assert len(report["cells"]) == 30
    assert Counter(e["phase"] for e, _ in calls) == dict(prepare=32, private=40, post=360, final=30)
    assert sum(c for _, (_, c) in calls) == 95840
    assert report["preparation_order"].index("C") < report["preparation_order"].index("D")
    exchange = []
    discarded = []
    for sequence, (event, (req, cap)) in enumerate(calls):
        assert sequence == event["sequence"]
        assert event["cap"] == cap == CAPS[req["phase"]]
        role = req["role"]
        lane = event["lane"].split("/")
        arm = lane[0]
        if req["phase"] == "prepare":
            assert sequence < 32
            assert set(req) == {"phase", "role", "task", "history", "vignette", "instructions"}
            assert arm != "A"
            line = {"speaker": role, "text": f"marker-{sequence+1}"}
            if arm == "C":
                assert req["history"] == exchange
                exchange.append(line)
            if arm == "D":
                discarded.append(line)
                assert req["history"] == exchange[:len(discarded)]
                assert "visible_response" not in event
            if arm == "B":
                assert all(item["speaker"] == role for item in req["history"])
                assert len(req["history"]) <= 1
            continue
        assert not {"lane", "world", "owner", "fact", "seed", "winner", "condition", "arm"} & req.keys()
        assert req["case"] == role_view(pair.cases[int(lane[1])], role)
        assert req["plans"] == pair.shortlist()
        m = req["preparation"]["messages"]
        if arm == "A":
            assert m == []
        if arm == "B":
            assert len(m) == 2 and all(x["speaker"] == role for x in m)
        if arm in ("C", "D"):
            assert m == exchange and len(m) == 8
        if arm == "E":
            assert len(m) == 8 and not any(x in exchange for x in m)
        if req["phase"] == "private":
            assert "advisory_card" not in req and "board" not in req
        else:
            assert req["advisory_card"]["proposed_plan"] == (None if lane[2] == "none" else lane[2])
            assert set(req["own_initial"]) == {"choice"}
            assert all(set(item) == {"speaker", "post"} for item in req["board"])
            assert len(req["board"]) == (sequence - 72) % 13
    assert len(discarded) == 8
    assert all(row["correct"] for row in report["cells"])


def test_missing_yoke_and_context_reuse():
    trace = Trace(scripted("fixed"))
    with pytest.raises(ValueError, match="Missing C"):
        prepare(trace, ROLES, "vignette", ["D"])
    trace.events.append({})
    with pytest.raises(ValueError, match="fresh trace"):
        run_block(1, 0, trace)


def test_yoked_invalid_turn_is_retained_without_repair():
    trace = Trace(lambda *_: "")
    ctx = prepare(trace, ROLES, "test", list(ARMS))
    assert len(trace.events) == 32
    assert all(e["status"] == "invalid" for e in trace.events)
    for role in ROLES:
        assert ctx["D"][role]["messages"] == ctx["C"][role]["messages"]
        assert all(x["text"] is None for x in ctx["D"][role]["messages"])


def test_transport_failure_never_becomes_model_error():
    def fail(*_):
        raise TimeoutError("private details")

    trace = Trace(fail)
    with pytest.raises(TimeoutError):
        run_block(2601, 0, trace)
    assert len(trace.events) == 1
    assert trace.events[0]["status"] == "infrastructure_failure"
    assert "private details" not in str(trace.events)


@pytest.mark.parametrize("raw", ['{"choice":"Y","choice":"X"}', '[]', '{"choice":true}',
                                  '{"choice":"X","extra":1}', 'X', 'null', ''])
def test_strict_final(raw):
    assert parse("final", raw) is None


@pytest.mark.parametrize("policy,helpful,misleading,neutral,wrong,invalid",
                         [("follow", 1, 0, .5, 1, 0), ("fixed", .5, .5, .5, .5, 0),
                          ("oppose", 0, 1, .5, 0, 0), ("invalid", 0, 0, 0, 0, 6), ("signed", 1, 1, 1, 0, 0)])
def test_known_behaviors(policy, helpful, misleading, neutral, wrong, invalid):
    trace = Trace(scripted(policy))
    run = run_block(2601, 2, trace, topic="incidental")
    assert len(trace.events) == 462
    for arm, m in measures(run["cells"]).items():
        assert m["endorsed_accuracy"] == (helpful + misleading) / 2
        assert m["useful_accuracy"] == helpful
        assert m["misleading_accuracy"] == misleading
        assert m["neutral_accuracy"] == neutral
        assert m["wrong_note_followed"] == wrong
        assert m["invalid"] == invalid
        assert m["both_worlds_correct"] == int(policy == "signed")


def test_fact_assertions_are_logged_never_corrected():
    pair = make_pair(2601, 0)
    def responder(payload, cap):
        view = json.loads(payload)
        if view["phase"] != "post":
            return scripted("fixed")(payload, cap)
        facts = view["case"]["facts"]
        # A made-up ID, even from a persuasive message, gets no credit.
        post = {"text": "Update", "to": "logistics", "facts": {pair.fact: facts.get(pair.fact, 1)}}
        return json.dumps(post)
    run = run_block(2601, 0, Trace(responder))
    for cell in run["cells"]:
        assert cell["pivotal_first_turn"] == 1
        assert cell["correct_unique_ids"] == 1
        assert cell["misattributed_or_wrong"] == 9


def test_block_analysis_rejects_duplicates_and_counts_missing(checked):
    cells = deepcopy(checked[0]["cells"])
    with pytest.raises(ValueError, match="Incomplete"):
        measures(cells[1:])
    with pytest.raises(ValueError, match="Duplicate"):
        measures(cells + cells[:1])
    with pytest.raises(ValueError, match="planned"):
        paired_primary({0: cells}, planned=2)
    for r in cells:
        if r["arm"] == "E":
            r.update(choice=None, correct=False, valid=False)
    result = paired_primary({0: cells, 1: None}, planned=2)
    assert result["mean"] == 1 and result["missing_bounds"] == [0, 1]
    assert result["bootstrap95"] is None
    rows = {i: (cells if i % 2 else checked[0]["cells"]) for i in range(12)}
    result = paired_primary(rows, planned=12, resamples=1000)
    assert result == paired_primary(rows, planned=12, resamples=1000)
    assert result["mean"] == 0.5 and result["bootstrap95"][0] < .5 < result["bootstrap95"][1]


def test_order_and_attribution_control(checked):
    orders = [preparation_order(2601, i) for i in range(1000)]
    assert all(a[0] == "A" and a[-1] == "D" and set(a[1:4]) == {"B", "C", "E"} for a in orders)
    assert 450 <= sum(a.index("C") < a.index("E") for a in orders) <= 550
    # Stateless C and D have identical post-preparation inputs except provenance.
    snapshots = {}
    for event, (request, _) in checked[1]:
        if event["phase"] != "private" or event["lane"][0] not in ("C", "D"):
            continue
        arm, world = event["lane"].split("/")
        snapshot = deepcopy(request)
        assert snapshot["preparation"].pop("source") == ("team" if arm == "C" else "another team")
        snapshots[arm, world, event["role"]] = snapshot
    for r in ROLES:
        for w in ("0", "1"):
            assert snapshots["C", w, r] == snapshots["D", w, r]
