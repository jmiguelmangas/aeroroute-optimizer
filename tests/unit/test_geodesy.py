import pytest

from aeroroute_optimizer.geodesy import distance_m, sample_baseline
from aeroroute_optimizer.models import GeoPoint
from aeroroute_optimizer.units import m_to_nm


def test_mad_to_jfk_distance_is_within_reference_tolerance() -> None:
    mad = GeoPoint(40.4722, -3.5608)
    jfk = GeoPoint(40.6413, -73.7781)
    assert m_to_nm(distance_m(mad, jfk)) == pytest.approx(3115, rel=0.005)


def test_distance_is_symmetric_and_zero_for_same_point() -> None:
    a = GeoPoint(35.0, 179.5)
    b = GeoPoint(35.0, -179.5)
    assert distance_m(a, b) == pytest.approx(distance_m(b, a))
    assert distance_m(a, a) == 0.0


def test_baseline_crosses_antimeridian_on_short_path() -> None:
    points = sample_baseline(GeoPoint(35.0, 179.5), GeoPoint(35.0, -179.5), 4)
    assert len(points) == 5
    assert max(abs(point.longitude_deg) for point in points) > 179.0
