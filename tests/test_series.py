import kuration
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from cctv_capture import series


@pytest.fixture
def sessions(demo_folder):
    return sorted((demo_folder / "sensor sessions").glob("*.csv"))


def test_columns_are_recognised(sessions):
    found = series.inspect(sessions)
    assert "signal" in found["numeric"] and (found["time"], found["entity"]) == ("t", "device")


def test_parquet_columns_are_recognised(tmp_path):
    path = tmp_path / "log.parquet"
    pq.write_table(pa.table({"t": [0.0, 1.0, 2.0], "load": [1.0, 5.0, 2.0]}), path)
    assert series.inspect([path])["numeric"] == ["load"]


@pytest.mark.parametrize("choose_by", series.CHOOSE_BY)
@pytest.mark.parametrize("measure", series.MEASURES)
def test_every_choice_on_the_page_works(sessions, measure, choose_by):
    options = series.Options(column="signal", measure=measure, choose_by=choose_by, count=6)
    assert series.curate(sessions, options)["selected"] == 6


def test_saved_windows_can_be_read_back(sessions, tmp_path):
    written = series.export(sessions, series.Options(column="signal", count=6), tmp_path)
    assert written == len(list(kuration.iter_shards(tmp_path))) == 6


def test_blank_cells_are_explained(tmp_path):
    path = tmp_path / "gaps.csv"
    path.write_text("t,load\n" + "".join(f"{i},{'' if i == 9 else i}\n" for i in range(40)))
    with pytest.raises(ValueError, match="blank or non-numeric"):
        series.curate([path], series.Options(column="load"))
