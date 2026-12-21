"""NFR-9: an ordinary change is at most 10 km/h per decision in either direction, e.g. 82 -> 80 -> 70."""


def walk(f, target, start, decisions=10):
    """Ask for the same target every decision and return the limits the filter applies, start included."""
    path = [start]
    for _ in range(decisions):
        safe, _ = f.apply({"A": target}, {"A": path[-1]}, {})
        path.append(safe["A"])
        if path[-1] == target:
            break
    return path


def test_sharp_drop_is_limited_to_one_step(make_filter):
    safe, status = make_filter(["A"]).apply({"A": 30}, {"A": 80}, {})
    assert safe["A"] == 70
    assert status["A"] == "limited"


def test_drop_from_82_follows_srs_example(make_filter):
    """72 is not an allowed value, so the first step down from 82 is 80 (SRS example 82 -> 80 -> 70)."""
    assert walk(make_filter(["A"]), target=30, start=82)[:3] == [82, 80, 70]


def test_repeated_drop_requests_go_down_one_step_at_a_time(make_filter):
    assert walk(make_filter(["A"]), target=30, start=82) == [82, 80, 70, 60, 50, 40, 30]


def test_release_back_to_legal_limit_is_gradual(make_filter):
    assert walk(make_filter(["A"]), target=82, start=30) == [30, 40, 50, 60, 70, 80, 82]


def test_no_decision_changes_more_than_10_kmh(make_filter):
    f = make_filter(["A"])
    for path in (walk(f, 30, 82), walk(f, 82, 30), walk(f, 50, 82), walk(f, 70, 40)):
        assert all(abs(b - a) <= 10 for a, b in zip(path, path[1:])), path
