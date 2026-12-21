"""NFR-11: invalid data raise an alert within one control step and safe mode targets the ceiling (legal limit)
through the filter. In the code the alert is the status "fallback", which is written to control_log.csv."""


def test_invalid_segment_is_flagged_in_the_same_step(make_filter):
    safe, status = make_filter(["A"]).apply({"A": 30}, {"A": 82}, {"A": False})
    assert status["A"] == "fallback"
    assert safe["A"] == 82          # the controller's raw 30 km/h is ignored


def test_fallback_returns_to_ceiling_without_breaking_the_step_rule(make_filter):
    f = make_filter(["A"])
    path = [50]
    for _ in range(5):
        safe, status = f.apply({"A": 30}, {"A": path[-1]}, {"A": False})
        assert status["A"] == "fallback"
        path.append(safe["A"])
    assert path == [50, 60, 70, 80, 82, 82]


def test_only_the_invalid_segment_falls_back(make_filter):
    raw, previous = {"A": 60, "B": 60}, {"A": 60, "B": 60}
    safe, status = make_filter(["A", "B"]).apply(raw, previous, {"A": False, "B": True})
    assert status == {"A": "fallback", "B": "accepted"}
    assert safe == {"A": 70, "B": 60}


def test_inputs_are_not_modified(make_filter):
    raw, previous, valid = {"A": 30}, {"A": 50}, {"A": False}
    make_filter(["A"]).apply(raw, previous, valid)
    assert raw == {"A": 30} and previous == {"A": 50} and valid == {"A": False}
