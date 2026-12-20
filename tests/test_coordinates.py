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
