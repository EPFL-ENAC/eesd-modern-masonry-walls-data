import asyncio
import csv
import io
from collections import Counter
from collections.abc import Mapping
from pathlib import Path

import pytest

from mmw_data.validate import (
    ALLOW,
    ALLOW_PHOTOS,
    DATABASE_CSV,
    N_ID,
    REFERENCES_CSV,
    SKIP,
    SPECIMEN,
    _Dataset,
    check_submission,
    main,
    make_validator,
)

DATA = Path(__file__).parents[2] / "data"
DATASET = (DATA / DATABASE_CSV).read_bytes()
REFERENCES = (DATA / REFERENCES_CSV).read_bytes()
NAME = "SW0.1-new"


def _rows(data: bytes) -> list[list[str]]:
    return list(csv.reader(io.StringIO(data.decode("utf-8-sig"))))


def _csv(rows: list[list[str]]) -> bytes:
    out = io.StringIO()
    csv.writer(out, lineterminator="\r\n").writerows(rows)
    return ("﻿" + out.getvalue()).encode()


HEADER = _rows(DATASET)[:4]
COL = {n.strip(): j for j, n in enumerate(HEADER[3])}  # first occurrence


def _example() -> list[str]:
    row = next(r for r in _rows(DATASET)[4:] if r[N_ID] == "227")
    row = ["", *row[1:SPECIMEN], NAME, *row[SPECIMEN + 1 :]]
    # SW0.1 has a crack method, which needs a crack photo: the kit has none.
    row[_rows(DATASET)[3].index("Crack measurements")] = ""
    return row


def _kit(*rows: list[str]) -> dict[str, bytes]:
    bundle = {DATABASE_CSV: _csv(HEADER + list(rows or [_example()]))}
    bundle["README.txt"] = b"note"
    for p in DATA.glob("0[2-6]_*/*_0227*.csv"):
        rel = p.relative_to(DATA).as_posix().replace("0227", NAME)
        bundle[rel] = p.read_bytes()
    return bundle


def _msgs(bundle, severity="error") -> list[str]:
    return [
        i.message for i in check_submission(bundle, DATASET) if i.severity == severity
    ]


def _with(col: str, value: str) -> dict[str, bytes]:
    row = _example()
    row[COL[col]] = value
    return _kit(row)


def test_starter_kit_is_clean():
    assert check_submission(_kit(), DATASET) == []


def test_rule1_missing_database():
    assert _msgs({"README.txt": b"x"}) == [f"{DATABASE_CSV} is missing"]


def test_non_utf8():
    b = _kit()
    b[DATABASE_CSV] = "é".encode("latin-1")
    assert any("UTF-8" in m for m in _msgs(b))


def test_rule2_header_mismatch_stops():
    head = [list(r) for r in HEADER]
    head[3][COL["H [m]"]] = "H [cm]"
    b = _kit()
    b[DATABASE_CSV] = _csv(head + [_example()])
    issues = [i for i in check_submission(b, DATASET) if i.file == DATABASE_CSV]
    assert len(issues) == 1
    assert (issues[0].row, issues[0].column) == (4, "H [m]")
    assert "template from the Submit page" in issues[0].message


def test_rule3_no_data_rows():
    b = _kit()
    b[DATABASE_CSV] = _csv(HEADER + [[""] * len(HEADER[3])])
    assert "no specimen rows" in _msgs(b)[0]


def test_rule3_no_limit_on_the_number_of_specimens():
    ex = _example()
    for flag in ("F-d data", "Env curve", "Bil curve"):
        ex[COL[flag]] = "No"
    rows = [[*ex[:SPECIMEN], f"{NAME}-{i}", *ex[SPECIMEN + 1 :]] for i in range(30)]
    assert _msgs({DATABASE_CSV: _csv(HEADER + rows)}) == []  # no error


def test_rule4_n_id_filled():
    assert "leave N_id blank" in _msgs(_with("N_id", "300"))[0]


def test_no_n_column():
    """N_id is the number: the N column of the old layout is gone."""
    assert HEADER[3][N_ID] == "N_id" and "N" not in COL


@pytest.mark.parametrize("col", ["Specimen name", "Unit type", "H [m]"])
def test_rule5_required(col):
    issues = check_submission(_with(col, ""), DATASET)
    assert any(i.message.startswith("required") and i.column == col for i in issues)


def test_rule5_required_is_computed():
    req = {_Dataset(DATASET).names[j] for j in _Dataset(DATASET).required}
    assert {"Specimen name", "Unit type"} <= req
    assert "Reference" not in req  # the curator may fill it


def test_rule5_reference_may_be_empty():
    assert check_submission(_with("Reference", ""), DATASET, REFERENCES) == []


def test_rule6_comma_decimal():
    issues = check_submission(_with("H [m]", "1,4"), DATASET)
    assert [(i.row, i.column) for i in issues] == [(5, "H [m]")]
    assert "dot as decimal separator" in issues[0].message


def test_rule6_not_a_number():
    assert "not a number" in _msgs(_with("L [m]", "abc"))[0]


def test_rule6_new_text_in_a_textual_column_warns():
    issues = check_submission(_with("Gm [MPa]", "900(RILEM)"), DATASET)
    assert [(i.severity, i.column) for i in issues] == [("warning", "Gm [MPa]")]


def test_rule6_dataset_rows_pass():
    ds = _Dataset(DATASET)
    rows = [r for r in _rows(DATASET)[4:] if any(c.strip() for c in r[N_ID + 1 :])]
    b = {DATABASE_CSV: _csv(HEADER + rows)}
    numeric = {ds.names[j] for j in ds.numeric}
    bad = [i for i in check_submission(b, DATASET) if i.column in numeric]
    assert bad == []
    # Only these columns hold non-floats in the dataset; any new one must fail here.
    mixed = set()
    for j in ds.numeric:
        for r in ds.rows:
            v = r[j].strip()
            try:
                float(v) if v not in ("", "NaN") else None
            except ValueError:
                mixed.add(ds.names[j])
    assert mixed == {"fm,t [MPa]", "Gm [MPa]"}


def test_rule7_new_value_warns():
    w = _msgs(_with("Unit type", "XYZ"), "warning")
    assert w and w[0].startswith("new value XYZ (known: AAC")


def test_rule8_duplicate_in_submission():
    assert any("repeated" in m for m in _msgs(_kit(_example(), _example())))


def test_rule8_already_in_dataset():
    msgs = _msgs(_with("Specimen name", "SW0.1"))
    assert "already in the database as N_id=227" in msgs


def test_rule9_new_reference_warns():
    w = _msgs(_with("Reference", "Doe et al. (2027)"), "warning")
    assert w == [NEW_REF_WARNING]


NEW_REF_WARNING = (
    "new reference: complete its citation, or add its row to " + REFERENCES_CSV
)


def test_rule9_reference_of_01_references_is_known():
    """A reference with a row in 01_references and no specimen yet is known."""
    b = _with("Reference", "Doe et al. (2027)")
    refs = REFERENCES.rstrip(b"\r\n") + b"\r\n99,Doe et al. (2027),EPFL,,2027,,,,\r\n"
    assert [i.message for i in check_submission(b, DATASET)] == [NEW_REF_WARNING]
    assert check_submission(b, DATASET, refs) == []


REF_HEADER = _rows(REFERENCES)[0]


def _refs(*rows: list[str]) -> bytes:
    return _csv([REF_HEADER, *rows])


def _ref(ref: str, nref: str = "") -> list[str]:
    row = [""] * len(REF_HEADER)
    row[REF_HEADER.index("Nref")] = nref
    row[REF_HEADER.index("Reference ID")] = ref
    row[REF_HEADER.index("Reference")] = "Doe J. (2027). A wall test."
    return row


def _ref_issues(*rows: list[str], header: bytes | None = None) -> list[tuple]:
    b = _with("Reference", "Doe et al. (2027)")
    b[REFERENCES_CSV] = header or _refs(*rows)
    issues = check_submission(b, DATASET, REFERENCES)
    return [(i.severity, i.file, i.row, i.message) for i in issues]


def test_references_file_is_optional_and_may_be_empty():
    assert check_submission(_kit(), DATASET, REFERENCES) == []
    b = _kit()
    b[REFERENCES_CSV] = _refs()
    assert check_submission(b, DATASET, REFERENCES) == []


def test_submitted_reference_is_known_and_nref_may_be_blank():
    assert _ref_issues(_ref("Doe et al. (2027)")) == []
    assert _ref_issues(_ref("Doe et al. (2027)", nref="99")) == []


def test_references_header_must_match():
    bad = _csv([["Nref", "Reference ID", "Citation"], ["", "Doe et al. (2027)", "x"]])
    [(sev, file, row, msg), warn] = _ref_issues(header=bad)
    assert (sev, file, row) == ("error", REFERENCES_CSV, 1)
    assert "header differs" in msg
    assert warn[-1] == NEW_REF_WARNING  # the file is unusable: the Reference is new


def test_reference_id_required_unique_and_new():
    got = _ref_issues(
        _ref("Doe et al. (2027)"),
        _ref(""),
        _ref("Doe et al. (2027)"),
        _ref("Inzunza Araya et al. (2027c)"),
    )
    assert got == [
        ("error", REFERENCES_CSV, 3, "Reference ID is required"),
        ("error", REFERENCES_CSV, 4, "Reference ID repeated in the file"),
        ("error", REFERENCES_CSV, 5, "already in the database: leave it out"),
    ]


def test_rule10_flag_without_file():
    b = _kit()
    del b[f"02_fd_curve/fd_curve_{NAME}.csv"]
    assert _msgs(b) == [f'"F-d data" is Yes but 02_fd_curve/ has no file for {NAME}']


def test_rule10_file_without_flag():
    b = _with("Bil curve", "No")
    assert {m for m in _msgs(b)} == {'file present but "Bil curve" is not Yes'}


def test_rule10_unknown_specimen_or_suffix():
    b = _kit()
    b["03_envelope_Pavia/envelope_other_neg.csv"] = b"x"
    b["04_envelope_EPFL/envelope_SW0.1-new_neg_cycle1.csv"] = b"x"
    errs = [i.file for i in check_submission(b, DATASET) if "no submitted" in i.message]
    assert sorted(errs) == [
        "03_envelope_Pavia/envelope_other_neg.csv",
        "04_envelope_EPFL/envelope_SW0.1-new_neg_cycle1.csv",
    ]


def test_rule11_curves():
    b = _kit()
    p = f"02_fd_curve/fd_curve_{NAME}.csv"
    b[p] = b"drift,force\n0,1\n1,2\n"
    assert [i.row for i in check_submission(b, DATASET)] == [1]
    b[p] = b"drift [%],horizontal_force [kN]\n0,1\n"
    assert _msgs(b) == ["needs at least 2 data rows"]
    b[p] = b"drift [%],horizontal_force [kN]\n0,1\n1,x\n2,3\n"
    assert [(i.row, i.value) for i in check_submission(b, DATASET)] == [(3, "1,x")]


def test_make_validator():
    async def load() -> bytes:
        return DATASET

    async def refs() -> bytes:
        return REFERENCES

    assert asyncio.run(make_validator(load)(_kit())) == []
    b = _with("Reference", "Inzunza Araya et al. (2027c)")
    assert asyncio.run(make_validator(load, refs)(b)) == []


def test_cli_exit_codes(tmp_path, capsys):
    for rel, data in _kit().items():
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_bytes(data)
    assert main([str(tmp_path)]) == 0
    # The CLI reads 01_references of the data folder: (2027c) is known.
    row = _example()
    row[COL["Reference"]] = "Inzunza Araya et al. (2027c)"
    (tmp_path / DATABASE_CSV).write_bytes(_csv(HEADER + [row]))
    assert main([str(tmp_path)]) == 0
    assert capsys.readouterr().out == ""
    (tmp_path / f"02_fd_curve/fd_curve_{NAME}.csv").unlink()
    assert main([str(tmp_path), "--dataset", str(DATA / DATABASE_CSV)]) == 1
    assert '"F-d data" is Yes' in capsys.readouterr().out


def test_crack_method_warns_that_a_photo_is_needed():
    issues = check_submission(_with("Crack measurements", "DIC + ACDM v2.0"), DATASET)
    assert [(i.severity, i.column) for i in issues] == [
        ("warning", "Crack measurements")
    ]
    assert "crack photo" in issues[0].message
    assert check_submission(_with("Crack measurements", "No"), DATASET) == []


JPEG = b"\xff\xd8\xff\xe0 a jpeg"
WEBP = b"RIFF\x00\x00\x00\x00WEBPVP8 "


def _lfs_pointer(size: int) -> bytes:
    oid = "0" * 64
    return (
        f"version https://git-lfs.github.com/spec/v1\noid sha256:{oid}\nsize {size}\n"
    ).encode()


def _photos(method: str = "DIC + ACDM v2.0") -> dict[str, bytes]:
    b = _with("Crack measurements", method)
    for kind in ("07_fig_setup/fig_setup", "08_fig_failmode/fig_failmode"):
        b[f"{kind}_{NAME}.jpg"] = JPEG
    b[f"09_fig_materials/fig_mat_{NAME}.png"] = b"\x89PNG\r\n\x1a\n..."
    b[f"10_fig_cracks/fig_cracks_{NAME}.JPG"] = JPEG
    return b


def test_photos_are_accepted_and_the_crack_photo_satisfies_the_method():
    assert check_submission(_photos(), DATASET) == []


def test_web_versions_and_lfs_pointers_are_accepted():
    """In the pull request, each photo is a Git LFS pointer, with its web
    versions beside it (the checkout of CI does not download LFS objects)."""
    b = {p: _lfs_pointer(1000) if "fig_" in p else d for p, d in _photos().items()}
    b[f"07_fig_setup/fig_setup_{NAME}-512.webp"] = WEBP
    b[f"07_fig_setup/fig_setup_{NAME}-1920.webp"] = _lfs_pointer(900)
    assert check_submission(b, DATASET) == []


@pytest.mark.parametrize(
    "path, data, message",
    [
        (f"07_fig_setup/setup_{NAME}.jpg", JPEG, "name it fig_setup_<specimen>"),
        ("07_fig_setup/fig_setup_other.jpg", JPEG, "name it fig_setup_<specimen>"),
        (f"07_fig_setup/fig_setup_{NAME}.gif", JPEG, "name it fig_setup_<specimen>"),
        (f"07_fig_setup/fig_setup_{NAME}.jpeg", b"text", "not a JPEG image"),
        (f"07_fig_setup/fig_setup_{NAME}.jpg", _lfs_pointer(21 * 2**20), "20 MB"),
        (f"07_fig_setup/fig_setup_{NAME}.jpg", JPEG + bytes(21 * 2**20), "20 MB"),
        (f"07_fig_setup/fig_setup_{NAME}.png", b"\x89PNG\r\n\x1a\n", "one photo"),
        (f"09_fig_materials/fig_mat_{NAME}-512.webp", WEBP, "without its photo"),
    ],
)
def test_bad_photo(path, data, message):
    b = _photos()
    del b[f"09_fig_materials/fig_mat_{NAME}.png"]
    if "one photo" not in message:
        del b[f"07_fig_setup/fig_setup_{NAME}.jpg"]
    b[path] = data
    msgs = _msgs(b)
    assert len(msgs) == 1 and message in msgs[0], msgs


class _Reads(Mapping):
    """Counts the reads of each file. items() and values() read every file."""

    def __init__(self, files):
        self.files, self.reads = files, Counter()

    def __getitem__(self, path):
        self.reads[path] += 1
        return self.files[path]

    def __contains__(self, path):
        return path in self.files

    def __iter__(self):
        return iter(self.files)

    def __len__(self):
        return len(self.files)

    def items(self):
        raise AssertionError("items() reads every file at once")

    values = items


@pytest.mark.parametrize("on_disk", [False, True])
def test_each_file_is_read_once_at_most(tmp_path, on_disk):
    """Never all the photos at once: the check reads a file when it needs it."""
    from enacit4r_contrib.bundle import read_upload

    files = _photos()
    if on_disk:
        items = list(files.items())
        allow = {"allow": ALLOW_PHOTOS, "ignore_case": True}
        files, _ = read_upload(items, **allow, dir=tmp_path)
    b = _Reads(files)
    assert check_submission(b, DATASET) == []
    assert sum("fig_" in p for p in b.reads) == 4
    assert max(b.reads.values()) == 1 and "README.txt" not in b.reads


def test_crack_photo_without_a_method_is_an_error():
    msgs = _msgs(_photos(method=""))
    assert len(msgs) == 1 and "names no method" in msgs[0]


def test_upload_lists():
    """Without Git LFS the upload skips the photos. With it, it takes them."""
    from enacit4r_contrib.bundle import read_upload

    photo = (f"masonry_walls/07_fig_setup/fig_setup_{NAME}.JPG", JPEG)
    csv_ = (f"masonry_walls/{DATABASE_CSV}", b"x")
    bundle, issues = read_upload([csv_, photo], allow=ALLOW, skip=SKIP)
    assert list(bundle) == [DATABASE_CSV]
    assert [i.severity for i in issues] == ["warning"]
    bundle, issues = read_upload([csv_, photo], allow=ALLOW_PHOTOS, ignore_case=True)
    assert len(bundle) == 2 and issues == []
