=========
Changelog
=========

Unreleased changes in master branch
===================================

New features
------------
- ``smos l2 update_img`` also downloads days that are available on the server
  but missing in the local record (gaps, e.g. from failed downloads). Option
  ``--startdate`` to only check for gaps after a certain day.
  New methods ``SmosDissEoFtp.missing_days``, ``local_day_exists`` and
  ``sync_days``.

Changes
-------
- SMOS L2 downloads (``SmosDissEoFtp.sync_period`` / ``sync_days``,
  ``smos l2 download`` / ``update_img``) raise an error if lftp fails for any
  day (after the other days were downloaded). Before, failed days were skipped
  silently and never downloaded by later updates.

Bug fixes
---------
- ``smos l2 update_ts`` (``smos.smos_l2.reshuffle.extend_ts``) appended the
  default variables of ``qa4sm_preprocessing`` (e.g. ``Chi_2`` instead of
  ``Chi_2_P``) and no ``Overpass`` flag instead of the variables of the existing
  time series. **Existing SMOS L2 time series that were extended with
  ``update_ts`` have no ``Chi_2_P`` and ``Overpass`` values (NaN) for the
  appended period and additional variables; they must be recreated with
  ``smos l2 reshuffle`` (at least from the first appended day on).**
- ``SmosDissEoFtp.list_all_available_days`` failed (wrong ``tqdm`` argument).


v0.5
====
- New SMOS L3 support (CATDS CLF3x products): download, image reader and
  time series conversion/update, including automatic handling of processing
  campaigns.
- SMOS IC: download from CATDS (no account needed) and support for v106
  (v2.0); the latest file version is used by default for IC and L3.
- New ``smos`` command line program (``smos l2/ic/l3/l4``) replacing the
  never-installed ``smos_repurpose``; ``smos_l2`` is kept.
- SMOS L4: operational files supported; quality filtering now uses a
  ``(min, max)`` range of ``QUAL``. SMOS IC: ``read_flags`` removed (v106 has
  no quality flag).
- Important fixes: wrong pixels were read for land-only grids, and L4 quality
  filtering dropped valid observations. **SMOS L4 time series made with
  older versions should be re-created.** Also fixed missing-date handling for
  integer variables, file handles left open, and robustness of L3 archive
  extraction.
- Packaging: moved to ``pyproject.toml`` and pip-only installs (conda
  environment removed), Python 3.11–3.14, pip-based CI on Linux/Windows,
  slimmer non-root Docker image.
- Documentation: new download and test data pages, tested examples for L3/L4,
  Markdown README with quickstart.

v0.4
====
- pass only_land bool to SMOSL2Reader in qa4sm-preprocessing
- add only_land option to L4 grid creation and reshuffling
- Add Grid_Point_Mask_USGS.nc to be used for masking (Geo2d mask)
- Add ipynb scripts to convert regular global grid.nc to flat land masked grid.nc for smos ic and smos l3

v0.3.2
======
- Fixed a bug that led to failing SMOS L2 downloads

v0.3.1
======
- Changed the default variables reshuffled for SMOS L2 and added option to select variables

v0.3.0
======
- Add support for SMOS L4 RZSM product (`PR #11 <https://github.com/TUW-GEO/smos/pull/11>`_)
- Update pyscaffold to v4, Replace Travis CI with GithubActions (`PR #11 <https://github.com/TUW-GEO/smos/pull/11>`_)
- Add support for SMOS L2 product
- Add scripts for operational data updates of SMOS L2 (download and time series extension)

v0.2
====
- Add option read data for spatial subsets
- Add option to add time stamps to time series index
- Add function to write images/stacks down
- Add function to reshuffle by bounding box
- Update docs and travis, automatic pypi deployment
- Update tests
- By default also reshuffle if Scene_Flag is 2
- Switch to pyscaffold 3 package structure
- Drop support for python 2

v0.1
====
- First version of L3 SMOS IC image and TS reader
- Include time series reshuffling
- Include tests and CI
- Basic documentation
