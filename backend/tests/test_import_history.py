"""Testes do importador do dataset real IO-Link (parsing puro)."""

from app.scripts.import_history import MOTOR_COLUMNS, parse_row


def test_naive_csv_time_has_explicit_source_timezone():
    from datetime import UTC, datetime
    row = ["2026-05-19T11:46:10.921", "", "", "1", "2", "3"]
    assert parse_row(row, MOTOR_COLUMNS)[0]["time"] == datetime(2026, 5, 19, 14, 46, 10, 921000, tzinfo=UTC)


def test_explicit_csv_offset_is_preserved_as_instant():
    from datetime import UTC, datetime
    row = ["2026-05-19T11:46:10+02:00", "", "", "1", "2", "3"]
    assert parse_row(row, MOTOR_COLUMNS)[0]["time"] == datetime(2026, 5, 19, 9, 46, 10, tzinfo=UTC)


def test_csv_source_timezone_can_be_overridden():
    from datetime import UTC, datetime
    row = ["2026-05-19T11:46:10", "", "", "1", "2", "3"]
    assert parse_row(row, MOTOR_COLUMNS, source_timezone="UTC")[0]["time"] == datetime(2026, 5, 19, 11, 46, 10, tzinfo=UTC)


def test_parse_row_maps_both_motors():
    row = ["2026-05-19T11:46:10.921", "bytes1", "bytes2", "0.04", "0", "27", "6.5", "0.1", "45"]
    samples = parse_row(row, MOTOR_COLUMNS)
    assert len(samples) == 6
    by = {(s["asset_tag"], s["variable"]): s["value"] for s in samples}
    assert by[("MTR-F01", "Vibracao_Velocidade_RMS")] == 0.04
    assert by[("MTR-F01", "Temperatura")] == 27
    assert by[("MTR-F02", "Vibracao_Velocidade_RMS")] == 6.5
    assert by[("MTR-F02", "Temperatura")] == 45


def test_parse_row_skips_header_and_blank():
    assert parse_row([], MOTOR_COLUMNS) == []
    assert parse_row(["", "x"], MOTOR_COLUMNS) == []  # sem timestamp
    assert parse_row(["Byte[]", "a", "b"], MOTOR_COLUMNS) == []  # cabecalho
