import hashlib
import os
import shutil
import subprocess
from pathlib import Path

import pytest

from mmw_data.ingest import IngestError, ingest, main
from mmw_data.validate import (
    DATABASE_CSV,
    REFERENCE,
    REFERENCES_CSV,
    SPECIMEN,
    check_submission,
)
from tests.test_validate import (
    DATASET,
    NAME,
    _example,
    _kit,
    _lfs_pointer,
    _ref,
    _refs,
    _rows,
)


def _max_n(data: Path) -> int:
    text = (data / DATABASE_CSV).read_text(encoding="utf-8-sig")
    return max(int(r.split(",")[0]) for r in text.splitlines()[4:] if r[:1].isdigit())


CRACKS = [c.strip() for c in _rows(DATASET)[3]].index("Crack measurements")


def proof_row() -> list[str]:
    """The kit's row with no crack method, so no crack photo is needed."""
    row = _example()
    row[CRACKS] = "No"
    return row


def _write(
    tmp_path: Path, name: str = NAME, ref: str | None = None, cracks: str = "No"
) -> Path:
    row = _example()
    row[SPECIMEN] = name
    row[CRACKS] = cracks
    if ref:
        row[REFERENCE] = ref
    sub = tmp_path / "submissions" / name
    for p, b in _kit(row).items():
        p = p.replace(NAME, name)
        (sub / p).parent.mkdir(parents=True, exist_ok=True)
        (sub / p).write_bytes(b)
    return sub


def _tree(d: Path) -> dict[str, str]:
    return {
        p.relative_to(d).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
        for p in sorted(d.rglob("*"))
        if p.is_file()
    }


def test_ingest_kit(tmp_path, data):
    old = (data / DATABASE_CSV).read_bytes()
    n = _max_n(data) + 1
    sub = _write(tmp_path)
    assert ingest(sub, data) == [(NAME, n)]
    new = (data / DATABASE_CSV).read_bytes()
    assert new.startswith(old)
    added = new[len(old) :]
    assert added.count(b"\n") == 1 and added.endswith(b"\n")
    assert added.startswith(f"{n},{_example()[REFERENCE]},".encode())
    assert (data / f"02_fd_curve/fd_curve_{n:04d}.csv").exists()
    assert (data / f"03_envelope_Pavia/envelope_{n:04d}_pos.csv").exists()
    assert not [p for p in data.rglob(f"*{NAME}*")]
    assert not sub.exists()
    again = check_submission(_kit(), new)
    assert any(i.message == f"already in the database as N_id={n}" for i in again)


def test_two_submissions_do_not_conflict(tmp_path, data):
    n = _max_n(data)
    assert ingest(_write(tmp_path), data) == [(NAME, n + 1)]
    assert ingest(_write(tmp_path, NAME + "2"), data) == [(NAME + "2", n + 2)]


def _ref_rows(data: Path) -> list[list[str]]:
    return _rows((data / REFERENCES_CSV).read_bytes())[1:]


def test_unknown_reference_gets_a_row_without_citation(tmp_path, data):
    """Nobody et al. (2099) is neither in 01_references nor in the submission."""
    before = _ref_rows(data)
    notes: list[str] = []
    ingest(_write(tmp_path, ref="Nobody et al. (2099)"), data, notes)
    after = _ref_rows(data)
    assert after[: len(before)] == before
    nref = str(int(before[-1][0]) + 1)
    lab = "Federal School of Technology in Lausanne"
    assert after[len(before) :] == [
        [nref, "Nobody et al. (2099)", "EPFL", lab, "2026", "", "", "", ""]
    ]
    assert notes == ["new reference: complete its citation: Nobody et al. (2099)"]


def test_submitted_references_are_appended_with_the_next_nref(tmp_path, data):
    before = _ref_rows(data)
    sub = _write(tmp_path, ref="Doe et al. (2027)")
    extra = _ref("Roe et al. (2028)", nref="7")  # Nref is the ingest's
    (sub / REFERENCES_CSV).parent.mkdir()
    (sub / REFERENCES_CSV).write_bytes(_refs(_ref("Doe et al. (2027)"), extra))
    notes: list[str] = []
    ingest(sub, data, notes)
    added = _ref_rows(data)[len(before) :]
    n = int(before[-1][0])
    assert [(r[0], r[1], r[5]) for r in added] == [
        (str(n + 1), "Doe et al. (2027)", "Doe J. (2027). A wall test."),
        (str(n + 2), "Roe et al. (2028)", "Doe J. (2027). A wall test."),
    ]
    assert notes == []
    assert not sub.exists()


def test_empty_reference_adds_no_reference(tmp_path, data):
    before = (data / REFERENCES_CSV).read_bytes()
    notes: list[str] = []
    assert ingest(_write(tmp_path, ref=" "), data, notes)
    assert (data / REFERENCES_CSV).read_bytes() == before and notes == []


def test_reference_already_in_the_database_writes_nothing(tmp_path, data):
    sub = _write(tmp_path)
    (sub / REFERENCES_CSV).parent.mkdir()
    (sub / REFERENCES_CSV).write_bytes(_refs(_ref("Inzunza Araya et al. (2027c)")))
    before = _tree(data)
    with pytest.raises(IngestError) as e:
        ingest(sub, data)
    assert [i.message for i in e.value.issues] == [
        "already in the database: leave it out"
    ]
    assert _tree(data) == before and sub.exists()


def test_crack_photo_flag_writes_nothing(tmp_path, data):
    before = _tree(data)
    with pytest.raises(IngestError, match="Crack measurements"):
        ingest(_write(tmp_path, cracks="DIC"), data)
    assert _tree(data) == before


def test_existing_curve_file_writes_nothing(tmp_path, data):
    n = _max_n(data) + 1
    (data / f"02_fd_curve/fd_curve_{n:04d}.csv").write_bytes(b"x")
    before = _tree(data)
    with pytest.raises(IngestError, match="already exists"):
        ingest(_write(tmp_path), data)
    assert _tree(data) == before


def test_failing_check_writes_nothing(tmp_path, data):
    sub = _write(tmp_path)
    (sub / "02_fd_curve" / f"fd_curve_{NAME}.csv").write_bytes(b"bad")
    before = _tree(data)
    with pytest.raises(IngestError) as e:
        ingest(sub, data)
    assert e.value.issues
    assert _tree(data) == before


def test_cli_exit_codes(tmp_path, data, capsys):
    assert main([str(_write(tmp_path)), "--data", str(data)]) == 0
    assert f"ingested {NAME} as N_id=" in capsys.readouterr().out
    sub = _write(tmp_path, NAME + "2", ref="Nobody et al. (2099)")
    assert main([str(sub), "--data", str(data)]) == 0
    out = capsys.readouterr().out
    assert "new reference: complete its citation: Nobody et al. (2099)" in out
    assert main([str(_write(tmp_path)), "--data", str(data)]) == 1
    assert "already in the database" in capsys.readouterr().out


ROOT = Path(__file__).parents[2]


def _pointer(text: str) -> bytes:
    """A Git LFS pointer file, as the checkout of the ingest workflow has it."""
    oid = hashlib.sha256(text.encode()).hexdigest()
    return _lfs_pointer(len(text)).replace(b"0" * 64, oid.encode())


def _with_photos(sub: Path, webs: bool = True) -> dict[str, bytes]:
    photos = {}
    for folder, stem in (
        ("07_fig_setup", "fig_setup"),
        ("10_fig_cracks", "fig_cracks"),
    ):
        photos[f"{folder}/{stem}_{NAME}.jpg"] = _pointer(stem)
        if webs:
            for w in ("512", "1920"):
                photos[f"{folder}/{stem}_{NAME}-{w}.webp"] = _pointer(stem + w)
    for p, b in photos.items():
        (sub / p).parent.mkdir(parents=True, exist_ok=True)
        (sub / p).write_bytes(b)
    return photos


def test_ingest_moves_the_photo_pointers(tmp_path, data):
    n = _max_n(data) + 1
    sub = _write(tmp_path, cracks="DIC")
    photos = _with_photos(sub)
    assert ingest(sub, data) == [(NAME, n)]
    for p, b in photos.items():
        assert (data / p.replace(NAME, f"{n:04d}")).read_bytes() == b
    assert not sub.exists()


def test_photo_without_web_versions_writes_nothing(tmp_path, data):
    sub = _write(tmp_path, cracks="DIC")
    _with_photos(sub, webs=False)
    before = _tree(data)
    with pytest.raises(IngestError, match="no web version 512, 1920"):
        ingest(sub, data)
    assert _tree(data) == before


def _git(repo: Path, *args: str) -> str:
    # No global or system config: the test sets the LFS filter itself.
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
    out = subprocess.run(
        ["git", "-C", str(repo), *args], env=env, capture_output=True, check=True
    )
    return out.stdout.decode()


@pytest.mark.parametrize("lfs_filter", [False, True])
def test_ingest_commits_the_same_pointers(tmp_path, data, lfs_filter):
    """The ingest workflow checks out with `lfs: false`, then runs `git add -A`.
    With or without the git-lfs filter, git stores the pointer, with the same
    blob, so the LFS object needs no new upload."""
    if lfs_filter and shutil.which("git-lfs") is None:
        pytest.skip("git-lfs is not installed")
    repo = tmp_path / "repo"
    repo.mkdir()
    shutil.copy(ROOT / ".gitattributes", repo)
    shutil.copytree(data, repo / "data")
    sub = _write(repo, cracks="DIC")
    photos = _with_photos(sub)
    _git(repo, "init", "-q")
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "user.email", "t@example.org")
    if lfs_filter:
        _git(repo, "lfs", "install", "--local", "--skip-smudge")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "submission")
    rel = sub.relative_to(repo).as_posix()
    blobs = {p: _git(repo, "rev-parse", f"HEAD:{rel}/{p}") for p in photos}

    [(_, n)] = ingest(sub, repo / "data")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "ingest")

    for p, b in photos.items():
        moved = "data/" + p.replace(NAME, f"{n:04d}")
        assert _git(repo, "rev-parse", f"HEAD:{moved}") == blobs[p]
        assert _git(repo, "cat-file", "blob", f"HEAD:{moved}").encode() == b
        attr = _git(repo, "check-attr", "filter", "--", moved, f"{rel}/{p}")
        assert attr.count(": filter: lfs") == 2, attr
