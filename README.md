# EESD Modern Masonry Walls data

This repository holds the dataset of the Modern Masonry Database: in-plane
shear-compression tests on modern unreinforced masonry walls, collected by
EPFL's Earthquake Engineering and Structural Dynamics lab (EESD).
[eesd-modern-masonry-walls-db](https://github.com/EPFL-ENAC/eesd-modern-masonry-walls-db)
is the site that shows it. The data has its own repository for two reasons.
A data release does not need a code release. Tests on the dev site never
touch the real data
([#62](https://github.com/EPFL-ENAC/eesd-modern-masonry-walls-db/issues/62)).

## Layout

| Path | Content |
| --- | --- |
| `data/ModernMasonryDatabase_EIA_Database.csv` | One row per test, numbered by its N_id. The 4 header rows give the column number, the category, the number in the category and the name. |
| `data/ModernMasonryDatabase_EIA_Fields.csv` | The definition and the unit of each column. |
| `data/01_references/` | The references, as CSV and BibTeX. |
| `data/02_fd_curve/` … `data/06_bilinear_curve_EPFL/` | The curves of each test, named after its number N_id. |
| `data/07_fig_setup/` … `data/10_fig_cracks/` | The photos, as git-lfs objects. |
| `submissions/` | Contributions that wait for their ingest. |

The CSV files are UTF-8 with a BOM, so that Excel on Windows shows σ, δ and μ.

## Branches

- `main` holds the real data. The prod site shows it.
- `dev` holds the test data that the dev site shows. After the tests, a
  maintainer resets it to `main`.

## Get the data

The photos are on the ENAC-IT git-lfs server (`.lfsconfig`). From outside the
EPFL network, you need its credentials.

```bash
git config --global http.https://enac-it-git-lfs.epfl.ch/.version HTTP/1.1
git clone git@github.com:EPFL-ENAC/eesd-modern-masonry-walls-data.git
```

## Change the data

- New tests come from the Submit page of the site. Each one opens a pull
  request that adds `submissions/<id>/`. When a curator merges it, the ingest
  gives the next free N_id to each new test and moves its files into `data/`.
- A contribution can hold `01_references/ModernMasonryDatabase_EIA_References.csv`,
  with the header of `data/01_references` and one row per new reference. The
  contributor leaves Nref blank and gives the citation if they have it. A
  reference that is already in `data/01_references` is an error. The ingest
  appends these rows with the next free Nref.
- The Reference of a test can stay empty. A Reference that is in neither file
  gives a warning. The ingest then adds a row with its Reference ID,
  institution and year, and no citation, and prints "new reference: complete
  its citation". A curator completes that row.
- A contribution can hold any number of tests.
- A contribution can hold photos, named like the curves:
  `07_fig_setup/fig_setup_<specimen>.jpg`, `08_fig_failmode/fig_failmode_…`,
  `09_fig_materials/fig_mat_…` and `10_fig_cracks/fig_cracks_…` (JPEG or
  PNG, 20 MB at most, one per folder and test). The site uploads each photo
  and its two WebP web versions to the LFS server, and the pull request holds
  their pointer files. The ingest moves the pointer files: it needs no LFS
  download or upload. A test with a crack method needs its crack photo.
- A correction is a pull request that edits the files in `data/`. A test keeps
  its N_id forever, and the number of a removed test is not used again.
- A withdrawal removes tests from the dataset. Each row becomes a placeholder
  that holds only its N_id, and the curves and photos of the test are deleted.
  The withdrawn numbers stay retired: the ingest never gives them again.

## Tools

The tools are a Python package in `tools/` (`mmw_data`). You need
[uv](https://docs.astral.sh/uv/). Run the targets from the repository root.

| Target | What it does |
| --- | --- |
| `make install` | Installs the tools. |
| `make test` | Runs the tests. |
| `make lint` | Checks the style of the code with ruff. |
| `make check SUBMISSION=submissions/<id>` | Checks a submission. It shows each problem. It fails if there is an error. |
| `make ingest SUBMISSION=submissions/<id>` | Gives the next free N_id to each test of the submission, moves its files into `data/` and deletes the submission. |
| `make withdraw N="238 239"` | Withdraws the tests 238 and 239. |

An ingest or a withdrawal checks all the changes first. If one change fails,
it writes nothing.

## Workflows

| Workflow | Who starts it | What it does |
| --- | --- | --- |
| `ci.yml` | Each pull request and each push to `main` or `dev`. | Runs ruff and the tests. In a pull request, it checks each changed submission. |
| `ingest.yml` | The merge of a `contrib/*` pull request into `main` or `dev`. | Ingests the submissions of the pull request and pushes the result to the same branch. |
| `withdraw.yml` | A maintainer, by hand, on `main` or `dev`. The inputs are the numbers and the reason. | Withdraws the numbers and pushes one commit. The reason goes into the commit message. |
| `changed.yml` | A push to `dev`, a `data-*` tag, or the ingest and withdraw workflows. | Starts the deploy of the site. A change on `dev` deploys the dev site. A `data-*` tag deploys prod. A change on `main` deploys nothing until you add a tag. |
| `reset-dev.yml` | A maintainer, by hand. The maintainer must type `reset`. | Resets `dev` to `main`. |

An ingest and a withdrawal on the same branch never run at the same time.

## Release the data to prod

The prod site shows the newest `data-*` tag on `main`. To publish the
current `main`, tag it with the date. The `changed` workflow then deploys
prod.

```bash
git fetch origin
git tag data-2026-12-01 origin/main
git push origin data-2026-12-01
```

If two releases fall on one day, add a letter: `data-2026-12-01b`.

## License

EESD has not chosen the license of the data yet. Until then, cite the
publication that is listed for each test
([#35](https://github.com/EPFL-ENAC/eesd-modern-masonry-walls-db/issues/35)).
