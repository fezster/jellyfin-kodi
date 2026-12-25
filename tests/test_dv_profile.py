"""Verify source profile mapping and native streamdetails writes on Piers."""
import sqlite3
import pytest
from jellyfin_kodi.helper.api import API, dolby_vision_detail
from jellyfin_kodi.objects.kodi.kodi import Kodi


@pytest.mark.parametrize("track,expected", [
    ({"DvProfile": 5, "DvBlSignalCompatibilityId": 0}, "5"),
    ({"DvProfile": 7, "ElPresentFlag": 1}, "7"),
    ({"DvProfile": 7, "ElPresentFlag": 0}, "7"),
    ({"DvProfile": 8, "DvBlSignalCompatibilityId": 0}, "8.0"),
    ({"DvProfile": 8, "DvBlSignalCompatibilityId": 1}, "8.1"),
    ({"DvProfile": 8, "DvBlSignalCompatibilityId": 2}, "8.2"),
    ({"DvProfile": 8, "DvBlSignalCompatibilityId": 4}, "8.4"),
    ({"DvProfile": 8}, "8"),
    ({"DvProfile": 10}, "10"),
    ({"DvProfile": 0}, ""),
    ({"DvProfile": None}, ""),
    ({"DvProfile": True}, ""),
    ({"DvProfile": 8, "DvBlSignalCompatibilityId": -1}, "8"),
    ({}, ""),
])
def test_profile_detail(track, expected):
    assert dolby_vision_detail(track) == expected


@pytest.mark.parametrize("version,has_column,hdr_range,profile,expected", [
    (22, True, "DOVIWithHDR10", 8, ("dolbyvision", "8.1")),
    (22, True, "DOVIWithEL", 7, ("dolbyvision", "7")),
    (22, True, "HDR10Plus", None, ("hdr10plus", "")),
    (22, True, "HDR10", None, ("hdr10", "")),
    (22, False, "DOVIWithHDR10", 8, ("dolbyvision",)),
    (21, False, "DOVIWithHDR10", 8, ("dolbyvision",)),
    (21, False, "HDR10Plus", None, ("hdr10",)),
])
def test_library_profile_metadata(monkeypatch, version, has_column, hdr_range, profile, expected):
    monkeypatch.setattr("jellyfin_kodi.helper.api.kodi_version", lambda: version)
    monkeypatch.setattr("jellyfin_kodi.objects.kodi.kodi.kodi_version", lambda: version)
    api = API.__new__(API)
    api.item = {"RunTimeTicks": 10000000}
    stream = {"VideoRangeType": hdr_range, "Codec": "hevc", "Width": 3840, "Height": 2160}
    if profile is not None:
        stream.update(DvProfile=profile, DvBlSignalCompatibilityId=1)
    streams = api.media_streams(api.video_streams([stream]), [], [])
    c = sqlite3.connect(":memory:")
    columns = """idFile INTEGER, iStreamType INTEGER, strVideoCodec TEXT,
        fVideoAspect REAL, iVideoWidth INTEGER, iVideoHeight INTEGER,
        iVideoDuration INTEGER, strStereoMode TEXT, strHdrType TEXT"""
    c.execute("CREATE TABLE streamdetails (" + columns +
              (", strHdrDetail TEXT" if has_column else "") + ")")
    kodi = Kodi.__new__(Kodi)
    kodi.cursor = c.cursor()
    kodi.add_streams(1, streams, 1)
    fields = "strHdrType" + (", strHdrDetail" if has_column else "")
    assert c.execute("SELECT " + fields + " FROM streamdetails WHERE idFile=1").fetchone() == expected
    c.close()
