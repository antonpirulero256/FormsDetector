from backend.core.sam2 import refine_with_fake_masks


def test_sam2_refine_returns_segment():
    s = refine_with_fake_masks({'start':1,'end':2,'score':0.8}, [0.8], [0.02,0.03], 0.01, 2, 0.3)
    assert s is not None
    assert s['score'] > 0.0


def test_sam2_refine_filters_weak_presence():
    s = refine_with_fake_masks({'start':1,'end':2,'score':0.8}, [0.8], [0.0,0.005], 0.01, 2, 0.3)
    assert s is None
