import os
from datetime import datetime
from types import SimpleNamespace
from tempfile import TemporaryDirectory
from unittest import mock
import pytest
from smos.smos_l2.download import SmosDissEoFtp
from smos.smos_l2.cli import update_local_record
from smos.misc import read_summary_yml

ROOT = '/SMOS/L2SM/MIR_SMUDP2_nc'

def test_download_l2():
    with TemporaryDirectory() as tempdir:
        ftp = SmosDissEoFtp(local_root=tempdir, username='asd', password='asd',
                            skip_lftp_verify=True)
        c = ftp.sync(2022, 1, 1, opts='-e --testflag 1 2 3', dry_run=True)
        assert c == f'mirror -c -e --testflag 1 2 3 /SMOS/L2SM/MIR_SMUDP2_nc/2022/01/01 {os.path.join(tempdir, "2022", "01", "01")} --no-perms'



def test_download_l2_period():
    with TemporaryDirectory() as tempdir:
        ftp = SmosDissEoFtp(local_root=tempdir, username='asd', password='asd',
                            skip_lftp_verify=True)
        cmds = ftp.sync_period('2022-01-01', '2022-01-03', dry_run=True)

        for d in [1, 2, 3]:
            assert cmds[d-1] == f'mirror -c /SMOS/L2SM/MIR_SMUDP2_nc/2022/01/0{d} {os.path.join(tempdir, "2022", "01", f"0{d}")} --no-perms'

        props = read_summary_yml(tempdir)
        assert props['first_day'] is None
        assert props['last_day'] is None
        assert props['last_update'] is not None


def _fn(d):
    return f"SM_OPER_MIR_SMUDP2_{d}T003630_{d}T012943_700_001_1.nc"


def _add_local(root, d):
    # create a local (dummy) file for day d (YYYYMMDD)
    path = os.path.join(root, d[:4], d[4:6], d[6:])
    os.makedirs(path, exist_ok=True)
    open(os.path.join(path, _fn(d)), 'w').close()


def _fake_server(days, synced, fail=()):
    # Replacement for SmosDissEoFtp.exec: serves `cls` for the passed days
    # (YYYYMMDD) and fakes `mirror` by creating a file for each synced day.
    def _exec(self, cmd):
        if cmd.startswith('cls '):
            sub = cmd[4:].replace(ROOT, '').strip('/')
            n = len(sub.split('/')) if sub else 0
            prefix = sub.replace('/', '')
            names = sorted({
                d[:4] if n == 0 else d[4:6] if n == 1 else d[6:]
                for d in days
                if d.startswith(prefix)
            })
            out = '\n'.join(
                f"{ROOT}/{sub}/{x}/".replace('//', '/') for x in names)
            return SimpleNamespace(
                stdout=out.encode(), stderr=b'', returncode=0)
        assert cmd.startswith('mirror -c ')
        remote = cmd.split(' ')[2].replace(ROOT, '').strip('/')
        prefix = remote.replace('/', '')
        synced.append(remote)
        if prefix in fail:
            return SimpleNamespace(
                stdout=b'', stderr=b'Access failed', returncode=1)
        for d in days:
            if d.startswith(prefix):
                _add_local(self.local_root, d)
        return SimpleNamespace(stdout=b'', stderr=b'', returncode=0)

    return _exec


SERVER_DAYS = [f"202201{d:02}" for d in range(1, 7)]


def test_missing_days():
    with TemporaryDirectory() as tempdir, \
            mock.patch.object(SmosDissEoFtp, 'exec',
                              _fake_server(SERVER_DAYS, [])):
        ftp = SmosDissEoFtp(
            tempdir, username='asd', password='asd', skip_lftp_verify=True)
        _add_local(tempdir, '20220101')
        _add_local(tempdir, '20220102')
        os.makedirs(os.path.join(tempdir, '2022', '01', '03'))  # empty
        assert ftp.local_day_exists(datetime(2022, 1, 1))
        assert not ftp.local_day_exists(datetime(2022, 1, 3))
        assert ftp.list_all_available_days(
            '2022-01-02', '2022-01-04', progressbar=False) == \
            [datetime(2022, 1, d) for d in (2, 3, 4)]
        assert ftp.missing_days('2022-01-01', '2022-01-04') == \
            [datetime(2022, 1, 3), datetime(2022, 1, 4)]


def test_update_fills_gaps():
    # Day 3 is missing locally (e.g. a failed download), it must be
    # downloaded together with the new days. The last day on the server
    # (6) is incomplete and excluded, the last local day (4) is synced again.
    synced = []
    with TemporaryDirectory() as tempdir, \
            mock.patch.object(SmosDissEoFtp, 'exec',
                              _fake_server(SERVER_DAYS, synced)):
        for d in ['20220101', '20220102', '20220104']:
            _add_local(tempdir, d)
        ftp = SmosDissEoFtp(
            tempdir, username='asd', password='asd', skip_lftp_verify=True)
        dates = update_local_record(ftp)
        assert dates == [datetime(2022, 1, d) for d in (3, 4, 5)]
        assert synced == ['2022/01/03', '2022/01/04', '2022/01/05']
        assert ftp.missing_days('2022-01-01', '2022-01-05') == []
        props = read_summary_yml(tempdir)
        assert props['first_day'] == '2022-01-01'
        assert props['last_day'] == '2022-01-05'

        # gaps before the start date are not checked
        synced.clear()
        os.remove(os.path.join(tempdir, '2022', '01', '02', _fn('20220102')))
        update_local_record(ftp, startdate='2022-01-03')
        assert synced == ['2022/01/05']


def test_failed_download_raises():
    # a failed day must not pass silently, other days are still downloaded
    synced = []
    with TemporaryDirectory() as tempdir, \
            mock.patch.object(SmosDissEoFtp, 'exec',
                              _fake_server(SERVER_DAYS, synced,
                                           fail=('20220103', ))):
        ftp = SmosDissEoFtp(
            tempdir, username='asd', password='asd', skip_lftp_verify=True)
        with pytest.raises(RuntimeError, match='2022-01-03: Access failed'):
            ftp.sync_period('2022-01-02', '2022-01-04')
        assert synced == ['2022/01/02', '2022/01/03', '2022/01/04']
        assert ftp.local_day_exists(datetime(2022, 1, 4))
        assert read_summary_yml(tempdir)['last_day'] == '2022-01-04'
        # the next update finds the gap
        assert ftp.missing_days('2022-01-01', '2022-01-05') == \
            [datetime(2022, 1, 1), datetime(2022, 1, 3), datetime(2022, 1, 5)]


def test_list_failure_raises():

    def _exec(self, cmd):
        return SimpleNamespace(
            stdout=b'', stderr=b'Login failed', returncode=1)

    with TemporaryDirectory() as tempdir, \
            mock.patch.object(SmosDissEoFtp, 'exec', _exec):
        ftp = SmosDissEoFtp(
            tempdir, username='asd', password='asd', skip_lftp_verify=True)
        with pytest.raises(IOError, match='Login failed'):
            ftp.list()
