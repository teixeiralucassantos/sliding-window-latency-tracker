import pytest

from latency_tracker.tracker import SlidingWindowLatencyTracker


def make_clock(start=0.0):
    state = {"now": start}

    def clock():
        return state["now"]

    def advance(seconds):
        state["now"] += seconds

    return clock, advance


def test_no_samples_returns_none_for_percentile_and_mean():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    assert tracker.percentile(50) is None
    assert tracker.mean() is None
    assert tracker.count() == 0


def test_single_sample_returns_itself_for_any_percentile():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    tracker.record(100.0)
    assert tracker.percentile(50) == 100.0
    assert tracker.percentile(99) == 100.0


def test_median_of_known_distribution():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    for value in [10, 20, 30, 40, 50]:
        tracker.record(value)
    assert tracker.percentile(50) == 30.0


def test_p0_returns_minimum_and_p100_returns_maximum():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    for value in [10, 20, 30, 40, 50]:
        tracker.record(value)
    assert tracker.percentile(0) == 10.0
    assert tracker.percentile(100) == 50.0


def test_percentile_interpolates_between_samples():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    tracker.record(10.0)
    tracker.record(20.0)
    # com 2 amostras, p50 deve interpolar exatamente no meio
    assert tracker.percentile(50) == 15.0


def test_mean_reflects_average_of_samples():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    for value in [10, 20, 30]:
        tracker.record(value)
    assert tracker.mean() == pytest.approx(20.0)


def test_old_samples_outside_window_are_excluded():
    clock, advance = make_clock()
    tracker = SlidingWindowLatencyTracker(window_seconds=60, clock=clock)
    tracker.record(1000.0)  # outlier antigo

    advance(61)
    tracker.record(10.0)
    tracker.record(20.0)

    assert tracker.mean() == pytest.approx(15.0)
    assert tracker.count() == 2


def test_count_reflects_samples_within_window():
    clock, advance = make_clock()
    tracker = SlidingWindowLatencyTracker(window_seconds=60, clock=clock)
    tracker.record(10.0)
    advance(30)
    tracker.record(20.0)
    assert tracker.count() == 2

    advance(31)  # a primeira amostra (timestamp 0) saiu da janela de 60s
    assert tracker.count() == 1


def test_high_percentile_detects_tail_latency_outliers():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    for _ in range(99):
        tracker.record(50.0)
    tracker.record(5000.0)  # 1 outlier entre 100 amostras

    assert tracker.percentile(50) == 50.0
    assert tracker.percentile(99) > 50.0


def test_negative_latency_raises():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    with pytest.raises(ValueError):
        tracker.record(-5.0)


def test_invalid_percentile_raises():
    tracker = SlidingWindowLatencyTracker(window_seconds=60)
    tracker.record(10.0)
    with pytest.raises(ValueError):
        tracker.percentile(101)
    with pytest.raises(ValueError):
        tracker.percentile(-1)


def test_invalid_window_seconds_raises():
    with pytest.raises(ValueError):
        SlidingWindowLatencyTracker(window_seconds=0)
