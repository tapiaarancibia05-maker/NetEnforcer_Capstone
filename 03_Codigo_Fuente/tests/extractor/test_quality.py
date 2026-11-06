"""Tests de filtros de calidad del extract (sin dependencias Nornir)."""

from netenforcer.extractor.quality import is_extract_incomplete, is_vtysh_error_output


def test_vtysh_error_no_es_config() -> None:
    assert is_vtysh_error_output(
        "vtysh: error reading from zebra: Connection reset by peer\n"
    )
    assert is_vtysh_error_output("!\nhostname r1\n") is False


def test_extract_incompleto_por_ratio() -> None:
    sot = "\n".join(f"line-{i}" for i in range(100))
    extract = "\n".join(f"line-{i}" for i in range(10))
    assert is_extract_incomplete(extract, sot) is True


def test_extract_completo_ok() -> None:
    sot = "\n".join(f"line-{i}" for i in range(100))
    extract = "\n".join(f"line-{i}" for i in range(80))
    assert is_extract_incomplete(extract, sot) is False
