import pytest

from backend.app.etl.coordinates import MAPS, calibration, fit, project, zone_at


@pytest.mark.parametrize("name,expected", [("Ascent", (.1, .6)), ("Haven", (.4, .1))])
def test_projection(name, expected):
    spec = MAPS[name]
    matrix, error = calibration(spec)
    assert error < 1e-10
    assert project(matrix, 10, 40) == expected
    assert project(matrix, None, 40) is None
    assert project(matrix, 101, 40) is None
    assert zone_at(spec["zones"], (.1, .6)) == "A"
    assert zone_at(spec["zones"], None) is None


def test_bad_fit():
    with pytest.raises(ValueError):
        fit([[i, i, i, i] for i in range(4)])
    with pytest.raises(ValueError):
        calibration(dict(MAPS["Ascent"], validation=[[20, 70, .7, .2]]))

def test_shared_boundary_is_unassigned():
    zones = {"left": [(0,0), (.5,0), (.5,1), (0,1)],
             "right": [(.5,0), (1,0), (1,1), (.5,1)]}
    assert zone_at(zones, (.5,.5)) is None
    assert zone_at(zones, (.49,.5)) == "left"
    assert zone_at(zones, (.51,.5)) == "right"
