"""Install, update or remove only the "Car health" page on the NBT, independent of any Android Auto / CarPlay package.

Car health has two folders of its own on the head unit (nothing of an Android Auto install is read or touched):
  /var/opt/hmi/data/rw/Plugins/NbtCarHealth   the iDrive plugin (Vehicle Info > Car health)
  /var/opt/hmi/data/rw/NbtCarHealthRT         nbt_health (reads the car through the gateway), its tables, health-start.sh
The plugin starts nbt_health through health-start.sh when the page opens.

Files come from a scripts/build_open.py output folder (default: the one flash-aa-open.sh --build-only recorded) plus
src/health. Every file is written as .tmp, read back, compared, then renamed; the plugin's .manifest goes last.
Also removes nbt_health and its tables from the Android Auto package folder of older installs (they lived there until
2026-12-14), when that folder still exists.

Usage (at the car, ignition on, ENET cable):
  .venv/bin/python installer/carhealth_installer.py install   [--built build/open-build-...] [--host 169.254.199.99]
  .venv/bin/python installer/carhealth_installer.py uninstall
  .venv/bin/python installer/carhealth_installer.py status
Asks for the NBT root password; restart the head unit afterwards (python3 scripts/nbt_reset.py).
"""
import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_payload                                         # noqa: E402  (same folder)
from nbt_aa_installer import Nbt, InstallError, installed_sums, posix_cksum   # noqa: E402

REPO = make_payload.REPO
PLUGIN_DIR = make_payload.CARHEALTH
RT_DIR = make_payload.CARHEALTH_RT
OLD_AA_RT = '/var/opt/hmi/data/rw/NbtAndroidAutoRT'
OLD_FILES = ('nbt_health', 'health.tab', 'faults.tab', 'health.off')
STAMP = REPO / 'installer' / 'payload' / '.built-by-open-toolchain'   # written by flash-aa-open.sh


def default_built():
    if STAMP.is_file():
        lines = STAMP.read_text().splitlines()
        if len(lines) > 1 and (REPO / lines[1]).is_dir():
            return REPO / lines[1]
    builds = sorted((REPO / 'build').glob('open-build-*'))
    return builds[-1] if builds else None


def car_health_files(built):
    """(data, target, mode) for every Car health file; fails if one is missing."""
    entries = [e for e in make_payload.built_files(built, built) if e[2].startswith((PLUGIN_DIR + '/', RT_DIR + '/'))]
    need = {'nbt_health', 'health.tab', 'faults.tab', 'health-start.sh', 'libNbtCarHealth.so', 'NbtCarHealth.xml',
            'NbtCarHealth.manifest'}
    have = {target.rsplit('/', 1)[1] for _, _, target, _ in entries}
    if need - have:
        raise InstallError('Build folder %s lacks %s. Run ./flash-aa-open.sh --build-only first.'
                           % (built, ', '.join(sorted(need - have))))
    files = []
    for source, _, target, mode in entries:
        data = source.read_bytes()
        if target.endswith('.sh'):
            data = data.replace(b'\r\n', b'\n')
        files.append((data, target, mode))
    return sorted(files, key=lambda f: f[1].endswith('.manifest'))   # the manifest last: never a half plugin


def install(nbt, built):
    files = car_health_files(built)
    print('Car health from %s, %d files' % (built, len(files)))
    if nbt.run("test -d /var/opt/hmi/data/rw", check=False)[0] != 0:
        raise InstallError('HMI data directory /var/opt/hmi/data/rw not found.')
    nbt.run("mkdir -p '%s' '%s'" % (PLUGIN_DIR, RT_DIR))
    sums = installed_sums(nbt, [t for _, t, _ in files])
    for data, target, mode in files:
        name = target.rsplit('/', 1)[1]
        if sums.get(target) == (posix_cksum(data), len(data)):
            nbt.run("chmod %s '%s'" % (mode, target))
            print('  same  %-30s %8d bytes' % (name, len(data)))
            continue
        print('  write %-30s %8d bytes' % (name, len(data)))
        nbt.put(data, target, mode)
    # leftovers of installs before 2026-12-14 (inside the Android Auto package folder, if it is still there)
    nbt.run("cd '%s' 2>/dev/null && rm -f %s" % (OLD_AA_RT, ' '.join(OLD_FILES)), check=False)
    print('Done. Restart the head unit (python3 scripts/nbt_reset.py), then open Vehicle Info > Car health.')


def uninstall(nbt):
    nbt.run('slay -f -Q -s TERM nbt_health', check=False)
    for directory in (PLUGIN_DIR, RT_DIR):
        nbt.run("rm -r '%s'" % directory, check=False)
        still = nbt.run("test -e '%s'" % directory, check=False)[0] == 0
        print('  %s %s' % ('NOT removed' if still else 'removed', directory))
    print('Done. Restart the head unit.')


def status(nbt):
    _, out, _ = nbt.run("ls -l '%s' '%s' 2>&1; echo; pidin -p nbt_health 2>&1 | tail -n +2; "
                        "echo; tail -5 /fs/ram3/nbt-carhealth.log 2>&1; cat /fs/ram3/nbt-health.err 2>&1 | tail -5"
                        % (PLUGIN_DIR, RT_DIR), check=False)
    print(out.decode('utf-8', 'replace'))


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('action', choices=('install', 'uninstall', 'status', 'list'))
    parser.add_argument('--built', type=Path, default=None)
    parser.add_argument('--host', default='169.254.199.99')
    parser.add_argument('--port', type=int, default=22)
    parser.add_argument('--user', default='root')
    args = parser.parse_args()
    built = (args.built or default_built())
    try:
        if args.action == 'list':       # offline: what install would write
            for data, target, mode in car_health_files(built.resolve()):
                print('%s %8d %s' % (mode, len(data), target))
            return
        password = getpass.getpass('NBT %s password: ' % args.user)
        nbt = Nbt(args.host, args.port, args.user, password=password)
        try:
            if args.action == 'install':
                install(nbt, built.resolve())
            elif args.action == 'uninstall':
                uninstall(nbt)
            else:
                status(nbt)
        finally:
            nbt.close()
    except InstallError as exc:
        sys.exit('ERROR: %s' % exc)


if __name__ == '__main__':
    main()
