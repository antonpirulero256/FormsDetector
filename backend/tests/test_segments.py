from backend.core.segments import merge_timestamps


def test_merge_segments_gap_and_min_presence():
    hits = [(0.0, 0.4), (0.4, 0.6), (1.0, 0.5), (4.0, 0.9), (4.69, 0.8)]
    out = merge_timestamps(hits, gap_merge_s=0.7, min_presence_s=0.6)
    assert len(out) == 2
    assert out[0]['start'] == 0.0
    assert out[0]['end'] == 1.0
    assert out[1]['start'] == 4.0
