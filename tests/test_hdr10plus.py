"""Preserve source HDR10+ metadata in Kodi Piers while retaining Omega compatibility."""
import pytest

from jellyfin_kodi.helper.api import API


@pytest.mark.parametrize("version,stream,expected", [
    (20, {"VideoRangeType": "HDR10Plus"}, "hdr10"),
    (21, {"VideoRangeType": "HDR10Plus"}, "hdr10"),
    (22, {"VideoRangeType": "HDR10Plus"}, "hdr10plus"),
    (23, {"VideoRangeType": "HDR10Plus"}, "hdr10plus"),
    (22, {"VideoRangeType": "HDR10"}, "hdr10"),
    (22, {"VideoRangeType": "HLG"}, "hlg"),
    (22, {"VideoRangeType": "DOVIWithHDR10Plus", "DvProfile": 8}, "dolbyvision"),
    (22, {"VideoRangeType": "SDR"}, ""),
    (22, {}, ""),
])
def test_hdr_mapping(monkeypatch, version, stream, expected):
    monkeypatch.setattr("jellyfin_kodi.helper.api.kodi_version", lambda: version)
    api = API.__new__(API)
    api.item = {"RunTimeTicks": 10000000}
    stream = {"Codec": "hevc", "Width": 3840, "Height": 2160, **stream}
    video = api.video_streams([stream])[0]
    assert video["hdrtype"] == expected
    assert video["codec"] == "hevc"
    assert video["width"] == 3840


@pytest.mark.parametrize("version,expected", [(21, "hdr10"), (22, "hdr10plus")])
def test_synced_library_stream_metadata(monkeypatch, version, expected):
    import sqlite3
    from jellyfin_kodi.objects.kodi.kodi import Kodi

    monkeypatch.setattr("jellyfin_kodi.helper.api.kodi_version", lambda: version)
    monkeypatch.setattr("jellyfin_kodi.objects.kodi.kodi.kodi_version", lambda: version)
    api = API.__new__(API)
    api.item = {"RunTimeTicks": 10000000}
    video = api.video_streams([{
        "VideoRangeType": "HDR10Plus", "Codec": "hevc", "Width": 3840, "Height": 2160
    }])
    con = sqlite3.connect(":memory:")
    con.execute("""CREATE TABLE streamdetails (
        idFile INTEGER, iStreamType INTEGER, strVideoCodec TEXT,
        fVideoAspect REAL, iVideoWidth INTEGER, iVideoHeight INTEGER,
        iVideoDuration INTEGER, strStereoMode TEXT, strHdrType TEXT
    )""")
    kodi = Kodi.__new__(Kodi)
    kodi.cursor = con.cursor()
    kodi.add_streams(1, api.media_streams(video, [], []), 1)
    assert con.execute("SELECT strHdrType FROM streamdetails WHERE idFile=1").fetchone() == (expected,)
    con.close()
