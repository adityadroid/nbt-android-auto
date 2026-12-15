#!/usr/bin/env python3
"""Swap valinet's nbt_cluster for our patched build (song title in the HUD / cluster text line for 4 s).

Why: on this F10 the cluster and HUD ignore valinet's roller track list (FBlock CA lists from our device; car
2026-12-15, even HMI-shaped test lists were ignored), but they show the HUDTerminal text line that nbt_cluster
already uses for the street name. Our old build (aa-dev) showed each new title there; this ports it to valinet's
nbt_cluster (release v2026.12.14.48-be19f03d), 4 s instead of 8 s.

Actions:
  test     copy the patched binary to RAM and restart only nbt_cluster from it (gone at the next iDrive restart)
  install  keep valinet's original as <slot>/nbt_cluster.valinet, write the patched one into the running slot
  restore  put valinet's original back into the slot
  status   which binary the slot holds, and the end of /fs/ram3/nbt-cluster.log

Only nbt_cluster (our own program, valinet's package) is stopped and started; no stock NBT process is touched.
A later valinet install overwrites the slot file again: run `install` again after it.
"""
import argparse
import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from nbt_aa_installer import Nbt, InstallError, posix_cksum   # noqa: E402

REPO = Path(__file__).resolve().parent.parent
DEFAULT_BIN = REPO / 'build' / 'valinet-cluster-20261215' / 'out' / 'nbt_cluster'
RT_DIR = '/var/opt/hmi/data/rw/NbtAndroidAutoRT'
RAM_DIR = '/fs/ram3/nbt-aa-native'
START = ("slay nbt_cluster 2>/dev/null; sleep 1; cd %s && cp nbt_cluster.track nbt_cluster && chmod 700 nbt_cluster && "
         "(LD_LIBRARY_PATH=/opt/sys/lib:/lib:/usr/lib ./nbt_cluster </dev/null > /fs/ram3/nbt-cluster.log 2>&1 &); "
         "sleep 2; pidin -p nbt_cluster 2>/dev/null | tail -1" % RAM_DIR)


def slot_dir(nbt):
    _, out, _ = nbt.run("cat '%s/slot' 2>/dev/null" % RT_DIR, check=False)
    s = out.decode(errors='replace').strip() or 'a'
    if s not in ('a', 'b'):
        raise InstallError('unexpected slot %r' % s)
    return '%s/slot-%s' % (RT_DIR, s)


def remote_sum(nbt, path):
    _, out, _ = nbt.run("cksum '%s' 2>/dev/null" % path, check=False)
    parts = out.decode(errors='replace').split()
    return (int(parts[0]), int(parts[1])) if len(parts) >= 2 else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('action', choices=('test', 'install', 'restore', 'status'))
    ap.add_argument('--bin', type=Path, default=DEFAULT_BIN)
    ap.add_argument('--host', default='169.254.199.99')
    ap.add_argument('--port', type=int, default=22)
    ap.add_argument('--user', default='root')
    args = ap.parse_args()

    data = args.bin.read_bytes() if args.action in ('test', 'install') else b''
    if data:
        print('patched nbt_cluster: %s (%d bytes, cksum %d)' % (args.bin, len(data), posix_cksum(data)))
    nbt = Nbt(args.host, args.port, args.user, password=getpass.getpass('NBT %s password: ' % args.user))
    slot = slot_dir(nbt)
    orig, keep = slot + '/nbt_cluster', slot + '/nbt_cluster.valinet'

    if args.action == 'test':
        nbt.put(data, RAM_DIR + '/nbt_cluster.track', '700')
        _, out, _ = nbt.run(START, check=False)
        print(out.decode(errors='replace').strip() or 'nbt_cluster not running?')
        print('Running the patched copy from RAM until the next iDrive restart. Play a song with Android Auto as the source.')
    elif args.action == 'install':
        if remote_sum(nbt, keep) is None:
            nbt.run("cp '%s' '%s'" % (orig, keep))
            print('kept valinet original:', keep, remote_sum(nbt, keep))
        nbt.put(data, orig, '700')
        if remote_sum(nbt, orig) != (posix_cksum(data), len(data)):
            raise InstallError('slot file does not match after writing')
        print('written:', orig)
        nbt.put(data, RAM_DIR + '/nbt_cluster.track', '700')
        _, out, _ = nbt.run(START, check=False)
        print(out.decode(errors='replace').strip())
        print('Installed. It stays across restarts until the next valinet install.')
    elif args.action == 'restore':
        if remote_sum(nbt, keep) is None:
            raise InstallError('no %s: nothing to restore' % keep)
        nbt.run("cp '%s' '%s.tmp' && mv '%s.tmp' '%s'" % (keep, orig, orig, orig))
        print('restored valinet original into', orig, '- restart iDrive (python3 scripts/nbt_reset.py)')
    _, out, _ = nbt.run("cksum '%s' '%s' 2>/dev/null; tail -8 /fs/ram3/nbt-cluster.log" % (orig, keep), check=False)
    print(out.decode(errors='replace'))


if __name__ == '__main__':
    try:
        main()
    except InstallError as e:
        sys.exit('error: %s' % e)
