"""Submission validator: checks a staging folder before it becomes a PR.

A submission is laid out like the Submit page's starter kit: the database CSV
(its 4 header rows + one row per new specimen, N_id blank), curve CSVs
named after the specimen name, photos named fig_<kind>_<specimen>.jpg, a
README.txt, and optionally the References CSV with one row per new reference.
Columns are identified by
index, never by name: the Pavia [VI] and EPFL [VII] columns repeat names.
"""

import argparse
import csv
import io
import re
import sys
from collections.abc import Awaitable, Callable
from pathlib import Path

from enacit4r_contrib import Bundle, Issue
from enacit4r_contrib.ingest import format_issue, read_folder

DATABASE_CSV = "ModernMasonryDatabase_EIA_Database.csv"
REFERENCES_CSV = "01_references/ModernMasonryDatabase_EIA_References.csv"
CURVE_FOLDERS = {
    "02_fd_curve": "fd_curve",
    "03_envelope_Pavia": "envelope",
    "04_envelope_EPFL": "envelope",
    "05_bilinear_curve_Pavia": "bilinear",
    "06_bilinear_curve_EPFL": "bilinear",
}
ALLOW: list[str] = [DATABASE_CSV, REFERENCES_CSV, "README.txt"] + [
    f"{d}/*.csv" for d in CURVE_FOLDERS
]
# Photo folder -> file name stem: 07_fig_setup/fig_setup_<specimen>.jpg.
PHOTO_FOLDERS = {
    "07_fig_setup": "fig_setup",
    "08_fig_failmode": "fig_failmode",
    "09_fig_materials": "fig_mat",
    "10_fig_cracks": "fig_cracks",
}
PHOTO_TYPES = ("jpg", "jpeg", "png")
# Web versions beside each photo (frontend/src/lib/photos.ts of the site):
# fig_setup_<specimen>-512.webp. The site backend makes them, not the contributor.
WEB_WIDTHS = ("512", "1920")
MAX_PHOTO_BYTES = 20 * 2**20  # the largest photo of the dataset has 5 MB
# Without Git LFS, the upload drops the photos with a warning.
SKIP: list[str] = [f"{d}/*" for d in PHOTO_FOLDERS]
# With Git LFS, the upload takes the photos. Use them with ignore_case=True:
# cameras write .JPG.
ALLOW_PHOTOS: list[str] = ALLOW + [
    f"{d}/*.{t}" for d in PHOTO_FOLDERS for t in PHOTO_TYPES
]
LFS_POINTER = b"version https://git-lfs.github.com/spec/v1\n"
_MAGIC = {
    "jpg": (b"\xff\xd8\xff",),
    "jpeg": (b"\xff\xd8\xff",),
    "png": (b"\x89PNG\r\n\x1a\n",),
}

_PAVIA = ("neg", "pos", "neg_cycle1", "neg_cycle2", "pos_cycle1", "pos_cycle2")
_EPFL = ("neg", "pos")
SUFFIXES = {
    "02_fd_curve": ("",),
    "03_envelope_Pavia": _PAVIA,
    "04_envelope_EPFL": _EPFL,
    "05_bilinear_curve_Pavia": _PAVIA,
    "06_bilinear_curve_EPFL": _EPFL,
}
# Flag column (row-4 name) -> folders, one of which must hold a file.
FLAGS = {
    "F-d data": ("02_fd_curve",),
    "Env curve": ("03_envelope_Pavia", "04_envelope_EPFL"),
    "Bil curve": ("05_bilinear_curve_Pavia", "06_bilinear_curve_EPFL"),
}
CURVE_HEADER = ["drift [%]", "horizontal_force [kN]"]
N_ID, REFERENCE, SPECIMEN = 0, 1, 4  # 0-based indices
_UNIT = re.compile(r"\[[^\]]*\]$")


def _parse(text: str) -> list[list[str]]:
    return list(csv.reader(io.StringIO(text)))


def _decode(data: bytes) -> str | None:
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return None


def reference_ids(references_csv: bytes) -> set[str]:
    """The "Reference ID" column of the References CSV."""
    rows = csv.DictReader(io.StringIO(references_csv.decode("utf-8-sig")))
    return {r["Reference ID"].strip() for r in rows} - {""}


NEW_REFERENCE = "new reference: complete its citation"


def _filled(v: str) -> bool:
    """Same as `nullable` in convert-data.ts: '' and 'NaN' are empty."""
    return v.strip() not in ("", "NaN")


def _float(v: str) -> bool:
    try:
        float(v)
        return True
    except ValueError:
        return False


def _curve_path(folder: str, specimen: str, suffix: str) -> str:
    tail = f"_{suffix}" if suffix else ""
    return f"{folder}/{CURVE_FOLDERS[folder]}_{specimen}{tail}.csv"


class _Dataset:
    def __init__(self, dataset_csv: bytes, references_csv: bytes | None = None):
        rows = _parse(dataset_csv.decode("utf-8-sig"))
        self.header = rows[:4]
        self.ref_header = (
            _parse(references_csv.decode("utf-8-sig"))[0] if references_csv else None
        )
        names = [c.strip() for c in rows[3]]
        self.width = len(names)
        # EPFL [VII] repeats the Pavia [VI] names: tag the second occurrence.
        self.names = [
            n + " [VII]" if n in names[:i] else n for i, n in enumerate(names)
        ]
        # Placeholder rows (only N_id) are not specimens, as in convert-data.ts.
        self.rows = [
            r + [""] * (self.width - len(r))
            for r in rows[4:]
            if any(c.strip() for c in r[REFERENCE:])
        ]
        col = [[r[j].strip() for r in self.rows] for j in range(self.width)]
        self.numeric = [j for j, n in enumerate(names) if _UNIT.search(n)]
        self.known = [set(c) for c in col]
        # fm,t and Gm hold "x(RILEM)/y (ASTM)" in the dataset: in such a column a
        # new non-number is a warning for the curator, not an error.
        self.textual = {
            j
            for j in self.numeric
            if any(v not in ("", "NaN") and not _float(v) for v in col[j])
        }
        # Reference may stay empty: the curator fills it.
        self.required = [
            j
            for j in range(REFERENCE + 1, self.width)
            if all(_filled(v) for v in col[j])
        ]
        # Crack measurements names a method and needs a 10_fig_cracks photo.
        self.cracks = [n.strip() for n in names].index("Crack measurements")
        self.categorical = [
            j
            for j in range(SPECIMEN + 1, self.width)
            if j not in self.numeric
            and j != self.cracks
            and len({v for v in col[j] if v}) <= 15
            and any(col[j])
        ]
        self.ids = {
            (r[REFERENCE].strip(), r[SPECIMEN].strip()): r[N_ID].strip()
            for r in self.rows
        }
        # A reference of 01_references is known even before its first specimen.
        self.references = set(col[REFERENCE])
        if references_csv is not None:
            self.references |= reference_ids(references_csv)
        self.flags = {f: names.index(f) for f in FLAGS}


def check_submission(
    bundle: Bundle, dataset_csv: bytes, references_csv: bytes | None = None
) -> list[Issue]:
    """Every problem in a submission folder; an empty list means it is clean.
    `references_csv` (01_references) adds its references to the known ones."""
    if DATABASE_CSV not in bundle:
        return [Issue(f"{DATABASE_CSV} is missing", file=DATABASE_CSV)]
    ds = _Dataset(dataset_csv, references_csv)
    issues: list[Issue] = []
    submitted = _check_references(bundle.get(REFERENCES_CSV), ds, issues)
    specimens = _check_database(bundle[DATABASE_CSV], ds, submitted, issues)
    if specimens is not None:
        _check_files(bundle, specimens, ds, issues)
        _check_photos(bundle, specimens, ds, issues)
    # Paths, not items(): a FileBundle reads a file on each access.
    for path in sorted(bundle):
        if path.split("/")[0] in CURVE_FOLDERS and path.endswith(".csv"):
            _check_curve(path, bundle[path], issues)
    return issues


def submitted_references(data: bytes) -> list[tuple[int, dict[str, str]]]:
    """(line, row by column name) of each non-empty row of a submission's
    References CSV."""
    head, *rows = _parse(data.decode("utf-8-sig"))
    names = [c.strip() for c in head]
    return [
        (i, {n: (r[j].strip() if j < len(r) else "") for j, n in enumerate(names)})
        for i, r in enumerate(rows, start=2)
        if any(c.strip() for c in r)
    ]


def _check_references(
    data: bytes | None, ds: _Dataset, issues: list[Issue]
) -> set[str]:
    """The optional References CSV: one row per new reference, Nref blank.
    Returns its Reference IDs."""
    f = REFERENCES_CSV
    if data is None:
        return set()
    text = _decode(data)
    if text is None:
        issues.append(Issue("not UTF-8: save it as CSV UTF-8", file=f))
        return set()
    head = [c.strip() for c in (_parse(text) or [[]])[0]]
    want = [c.strip() for c in ds.ref_header] if ds.ref_header else None
    if (want and head != want) or "Reference ID" not in head:
        issues.append(
            Issue(
                "header differs from the database's: "
                "use the template from the Submit page",
                file=f,
                row=1,
            )
        )
        return set()
    ids: set[str] = set()
    for line, r in submitted_references(data):
        ref = r["Reference ID"]
        if not ref:
            issues.append(Issue("Reference ID is required", f, line, "Reference ID"))
        elif ref in ids:
            issues.append(
                Issue("Reference ID repeated in the file", f, line, "Reference ID", ref)
            )
        elif ref in ds.references:
            issues.append(
                Issue(
                    "already in the database: leave it out",
                    f,
                    line,
                    "Reference ID",
                    ref,
                )
            )
        ids.add(ref)
    return ids


def _check_database(
    data: bytes, ds: _Dataset, submitted: set[str], issues: list[Issue]
) -> dict[str, list[str]] | None:
    """Rules 2-9. Returns specimen name -> row, or None if the file is unusable."""
    f = DATABASE_CSV

    def err(msg: str, row: int, j: int, value: str | None = None, sev="error"):
        col = ds.names[j] if j < ds.width else None
        issues.append(Issue(msg, f, row, col, value, sev))

    text = _decode(data)
    if text is None:
        issues.append(Issue("not UTF-8: save it as CSV UTF-8", file=f))
        return None
    rows = _parse(text)
    for i in range(4):
        got = rows[i] if i < len(rows) else []
        for j, want in enumerate(ds.header[i]):
            have = got[j] if j < len(got) else ""
            if have.strip() != want.strip():
                err(
                    "header differs from the database's: "
                    "use the template from the Submit page",
                    i + 1,
                    j,
                    have,
                )
                return None
    data_rows = [
        (i + 1, r + [""] * (ds.width - len(r)))
        for i, r in enumerate(rows)
        if i >= 4 and any(c.strip() for c in r)
    ]
    if not data_rows:
        issues.append(Issue("no specimen rows after the 4 header rows", file=f))
        return None
    specimens: dict[str, list[str]] = {}
    for line, r in data_rows:
        if r[N_ID].strip():
            err("leave N_id blank: the curator assigns it", line, N_ID, r[N_ID])
        for j in ds.required:
            if not _filled(r[j]):
                err("required: every specimen in the database fills it", line, j)
        for j in ds.numeric:
            v = r[j].strip()
            if v in ("", "NaN") or _float(v) or v in ds.known[j]:
                continue
            if v.count(",") == 1 and _float(v.replace(",", ".")):
                err("use a dot as decimal separator", line, j, v)
            elif j in ds.textual:
                err("not a number: the curator checks it", line, j, v, "warning")
            else:
                err("not a number (leave it empty or write NaN)", line, j, v)
        for j in ds.categorical:
            v = r[j].strip()
            if _filled(v) and v not in ds.known[j]:
                known = ", ".join(sorted(k for k in ds.known[j] if k))
                err(f"new value {v} (known: {known})", line, j, v, "warning")
        ref, name = r[REFERENCE].strip(), r[SPECIMEN].strip()
        if name in specimens:
            err("specimen name repeated in the submission", line, SPECIMEN, name)
        elif name:
            specimens[name] = r
        if (ref, name) in ds.ids:
            err(f"already in the database as N_id={ds.ids[ref, name]}", line, SPECIMEN)
        if ref and ref not in ds.references and ref not in submitted:
            msg = f"{NEW_REFERENCE}, or add its row to {REFERENCES_CSV}"
            err(msg, line, REFERENCE, ref, "warning")
    return specimens


def _check_files(
    bundle: Bundle, specimens: dict[str, list[str]], ds: _Dataset, issues: list[Issue]
) -> None:
    """Rule 10: flags <-> curve files, both ways."""
    expected: dict[str, tuple[str, str]] = {}  # path -> (specimen, flag)
    for flag, folders in FLAGS.items():
        for s in specimens:
            for d in folders:
                for x in SUFFIXES[d]:
                    expected[_curve_path(d, s, x)] = (s, flag)
    for s, r in specimens.items():
        for flag, folders in FLAGS.items():
            if r[ds.flags[flag]].strip() != "Yes":
                continue
            if not any(p in bundle for p in _paths(s, flag)):
                where = " or ".join(f"{d}/" for d in folders)
                issues.append(
                    Issue(
                        f'"{flag}" is Yes but {where} has no file for {s}',
                        file=DATABASE_CSV,
                        column=flag,
                        value=s,
                    )
                )
    for p in sorted(bundle):
        if p.split("/")[0] not in CURVE_FOLDERS:
            continue
        if p not in expected:
            issues.append(
                Issue(
                    "no submitted specimen or unknown suffix for this file",
                    file=p,
                )
            )
            continue
        s, flag = expected[p]
        if specimens[s][ds.flags[flag]].strip() != "Yes":
            issues.append(Issue(f'file present but "{flag}" is not Yes', file=p))


def photo_name(path: str, specimens) -> tuple[str, str, str | None] | None:
    """(folder, specimen, web width or None) of a photo path such as
    07_fig_setup/fig_setup_SW1.jpg or 07_fig_setup/fig_setup_SW1-512.webp,
    or None when the name does not fit a specimen of `specimens`."""
    folder, _, name = path.partition("/")
    stem = PHOTO_FOLDERS.get(folder)
    if stem is None or not name.startswith(stem + "_") or "." not in name:
        return None
    base, ext = name[len(stem) + 1 :].rsplit(".", 1)
    if ext.lower() in PHOTO_TYPES and base in specimens:
        return folder, base, None
    head, _, width = base.rpartition("-")
    if ext == "webp" and width in WEB_WIDTHS and head in specimens:
        return folder, head, width
    return None


def photo_size(data: bytes) -> int:
    """The size of the photo: its own, or the one its Git LFS pointer gives."""
    if data.startswith(LFS_POINTER):
        for line in data.decode("ascii", "replace").splitlines():
            if line.startswith("size ") and line[5:].isdigit():
                return int(line[5:])
    return len(data)


def _check_photos(
    bundle: Bundle, specimens: dict[str, list[str]], ds: _Dataset, issues: list[Issue]
) -> None:
    """Photo names, types and sizes, and the crack photo of a crack method."""
    originals: dict[tuple[str, str], str] = {}
    webs: list[tuple[str, str, str]] = []
    for p in sorted(bundle):
        if p.split("/")[0] not in PHOTO_FOLDERS:
            continue
        found = photo_name(p, specimens)
        if found is None:
            stem = PHOTO_FOLDERS[p.split("/")[0]]
            issues.append(
                Issue(
                    f"name it {stem}_<specimen>.jpg (or .png), with the name of a"
                    " specimen of the submission",
                    file=p,
                )
            )
            continue
        folder, s, width = found
        data = bundle[p]
        ext = p.rsplit(".", 1)[1].lower()
        if photo_size(data) > MAX_PHOTO_BYTES:
            mb = MAX_PHOTO_BYTES // 2**20
            issues.append(Issue(f"photo larger than {mb} MB", file=p))
        if not data.startswith(LFS_POINTER):
            magic = _MAGIC.get(ext, (b"RIFF",))
            if not data.startswith(magic):
                issues.append(Issue(f"not a {ext.upper()} image", file=p))
        if width is not None:
            webs.append((folder, s, p))
        elif (folder, s) in originals:
            issues.append(Issue("one photo per specimen in each folder", file=p))
        else:
            originals[folder, s] = p
    for folder, s, p in webs:
        if (folder, s) not in originals:
            issues.append(Issue("web version without its photo", file=p))
    for s, r in specimens.items():
        v = r[ds.cracks].strip()
        method = _filled(v) and v != "No"
        photo = originals.get(("10_fig_cracks", s))
        if method and photo is None:
            issues.append(
                Issue(
                    f"add the crack photo 10_fig_cracks/fig_cracks_{s}.jpg, or leave"
                    " this column empty",
                    file=DATABASE_CSV,
                    column=ds.names[ds.cracks],
                    value=v,
                    severity="warning",
                )
            )
        elif photo is not None and not method:
            issues.append(
                Issue(
                    f'crack photo present but "Crack measurements" of {s} names'
                    " no method",
                    file=photo,
                )
            )


def _paths(s: str, flag: str) -> list[str]:
    return [_curve_path(d, s, x) for d in FLAGS[flag] for x in SUFFIXES[d]]


def _check_curve(path: str, data: bytes, issues: list[Issue]) -> None:
    """Rule 11: header, at least 2 rows, 2 floats per row."""
    text = _decode(data)
    if text is None:
        issues.append(Issue("not UTF-8", file=path))
        return
    rows = [r for r in _parse(text) if any(c.strip() for c in r)]
    if not rows or [c.strip() for c in rows[0]] != CURVE_HEADER:
        issues.append(
            Issue(f"header must be {','.join(CURVE_HEADER)}", file=path, row=1)
        )
        return
    if len(rows) < 3:
        issues.append(Issue("needs at least 2 data rows", file=path))
    for i, r in enumerate(_parse(text)[1:], start=2):
        if not any(c.strip() for c in r):
            continue
        if len(r) != 2 or not all(_float(c) for c in r):
            issues.append(
                Issue("expected 2 numbers", file=path, row=i, value=",".join(r))
            )


def make_validator(
    load_dataset: Callable[[], Awaitable[bytes]],
    load_references: Callable[[], Awaitable[bytes]] | None = None,
) -> Callable[[Bundle], Awaitable[list[Issue]]]:
    async def validate(bundle: Bundle) -> list[Issue]:
        refs = await load_references() if load_references else None
        return check_submission(bundle, await load_dataset(), refs)

    return validate


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("folder", type=Path)
    ap.add_argument("--data", type=Path, default=Path(__file__).parents[2] / "data")
    ap.add_argument("--dataset", type=Path, help=f"default: <data>/{DATABASE_CSV}")
    a = ap.parse_args(argv)
    dataset = a.dataset or a.data / DATABASE_CSV
    refs = a.data / REFERENCES_CSV
    issues = check_submission(
        read_folder(a.folder),
        dataset.read_bytes(),
        refs.read_bytes() if refs.exists() else None,
    )
    for i in issues:
        print(format_issue(i))
    return 1 if any(i.severity == "error" for i in issues) else 0


if __name__ == "__main__":
    sys.exit(main())
