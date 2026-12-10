"""Ingest an accepted submission into the dataset, numbering its specimens.

Runs after a curator merges a contribution PR: the submission folder's rows are
appended to the Database CSV with the next free N_id, its curve files and photos
are copied under that number, then the folder is deleted. The rows of the
submission's References CSV are appended to 01_references with the next free
Nref; a Reference of the Database rows that is in neither gets a row with no
citation, for the curator to complete. A photo is a Git LFS
pointer file in the checkout: the ingest moves the pointer, and the LFS object
stays where it is (same oid), so it needs no LFS download or upload. All checks
run before the first write, so an error leaves the dataset untouched.
"""

import argparse
import sys
from pathlib import Path

from enacit4r_contrib.ingest import IngestError, Plan, next_number, read_folder, run

from mmw_data.validate import (
    CURVE_FOLDERS,
    DATABASE_CSV,
    N_ID,
    NEW_REFERENCE,
    PHOTO_FOLDERS,
    REFERENCE,
    REFERENCES_CSV,
    SPECIMEN,
    SUFFIXES,
    WEB_WIDTHS,
    _curve_path,
    _decode,
    _filled,
    _parse,
    check_submission,
    photo_name,
    reference_ids,
    submitted_references,
)

__all__ = ["IngestError", "ingest", "main"]

CRACKS = "Crack measurements"


def ingest(
    submission: Path, data: Path, notes: list[str] | None = None
) -> list[tuple[str, int]]:
    """Append the submission to `data/` and delete it; returns [(name, N_id)].
    Appends to `notes` one line per reference whose citation is missing."""
    bundle = read_folder(submission)
    db_path = data / DATABASE_CSV
    db = db_path.read_bytes()
    refs = (data / REFERENCES_CSV).read_bytes()
    issues = check_submission(bundle, db, refs)
    errors = [i for i in issues if i.severity == "error"]
    if errors:
        raise IngestError(f"{submission} does not pass the checks", errors)

    text = _decode(bundle[DATABASE_CSV]) or ""
    rows = [r for r in _parse(text)[4:] if any(c.strip() for c in r)]
    existing = _parse(db.decode("utf-8-sig"))
    new_refs, stubs = _new_references(refs, bundle.get(REFERENCES_CSV), rows, existing)
    width = len(existing[3])
    names = {r[SPECIMEN].strip() for r in rows}
    photos = {p: photo_name(p, names) for p in bundle}
    photos = {p: found for p, found in photos.items() if found is not None}
    originals = {(f, s) for f, s, w in photos.values() if w is None}
    # convert-data.ts of the site needs a 10_fig_cracks photo for this flag.
    cracks = [c.strip() for c in existing[3]].index(CRACKS)
    for r in rows:
        v = r[cracks].strip() if cracks < len(r) else ""
        name = r[SPECIMEN].strip()
        if _filled(v) and v != "No" and ("10_fig_cracks", name) not in originals:
            raise IngestError(
                f'{name}: "{CRACKS}" is {v} but 10_fig_cracks has no photo:'
                " add the photo, or leave the column empty"
            )
    # The site shows the web versions: each photo needs them.
    webs = {(f, s, w) for f, s, w in photos.values() if w is not None}
    for f, s in sorted(originals):
        missing = [w for w in WEB_WIDTHS if (f, s, w) not in webs]
        if missing:
            raise IngestError(
                f"{s}: the {f} photo has no web version {', '.join(missing)}:"
                " run optimize-images of the site, or submit it again"
            )
    # Placeholder rows (only N_id) count too: their N_id is taken.
    n = next_number(r[N_ID] for r in existing[4:] if r)
    plan = Plan()
    done: list[tuple[str, int]] = []
    new: list[list[str]] = []
    for n, r in enumerate(rows, start=n):
        name = r[SPECIMEN].strip()
        r = (r + [""] * width)[:width]
        r[N_ID] = str(n)
        new.append(r)
        done.append((name, n))
        for d in CURVE_FOLDERS:
            for x in SUFFIXES[d]:
                src = _curve_path(d, name, x)
                if src in bundle:
                    plan.create(data / _curve_path(d, f"{n:04d}", x), bundle[src])
        for src, (folder, s, web) in photos.items():
            if s != name:
                continue
            stem = f"{PHOTO_FOLDERS[folder]}_{n:04d}"
            ext = src.rsplit(".", 1)[1].lower()
            dest = f"{stem}-{web}.webp" if web else f"{stem}.{ext}"
            plan.create(data / folder / dest, bundle[src])
    plan.append(db_path, new)
    if new_refs:
        plan.append(data / REFERENCES_CSV, new_refs)
    plan.remove(submission)
    try:
        plan.check()
    except IngestError as e:
        raise IngestError(
            "; ".join(
                f"{Path(i.file or '').relative_to(data)} {i.message}" for i in e.issues
            )
        ) from None
    plan.apply()
    if notes is not None:
        notes += [f"{NEW_REFERENCE}: {ref}" for ref in stubs]
    return done


def _new_references(
    refs: bytes,
    submitted: bytes | None,
    rows: list[list[str]],
    database: list[list[str]],
) -> tuple[list[list[str]], list[str]]:
    """The rows to append to the References CSV, each with the next Nref, and
    the Reference IDs among them that have no citation yet."""
    existing = _parse(refs.decode("utf-8-sig"))
    head = [c.strip() for c in existing[0]]
    known = reference_ids(refs)
    institutions = {
        r[head.index("Institution ID")].strip(): r[head.index("Institution")]
        for r in existing[1:]
        if len(r) == len(head)
    }
    out = [r for _, r in submitted_references(submitted)] if submitted else []
    added = {r["Reference ID"] for r in out}
    names = [c.strip() for c in database[3]]
    inst, year = names.index("Institution"), names.index("Year")
    stubs: list[str] = []
    for r in rows:
        ref = r[REFERENCE].strip()
        if ref and ref not in known and ref not in added:
            i = r[inst].strip() if inst < len(r) else ""
            y = r[year].strip() if year < len(r) else ""
            out.append(
                {
                    "Reference ID": ref,
                    "Institution ID": i,
                    "Institution": institutions.get(i, ""),
                    "Year": y,
                }
            )
            added.add(ref)
            stubs.append(ref)
    n = next_number(r[0] for r in existing[1:] if r)
    rows_out = [
        [str(n + k) if c == "Nref" else r.get(c, "") for c in head]
        for k, r in enumerate(out)
    ]
    return rows_out, stubs


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(add_help=False)
    ap.add_argument("--data", type=Path, default=Path(__file__).parents[2] / "data")
    a, rest = ap.parse_known_args(argv)

    def lines(s: Path) -> list[str]:
        notes: list[str] = []
        done = ingest(s, a.data, notes)
        return [f"ingested {name} as N_id={n}" for name, n in done] + notes

    return run(lines, rest)


if __name__ == "__main__":
    sys.exit(main())
