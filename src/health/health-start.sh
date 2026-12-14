#!/bin/sh
# Starts nbt_health (the Car health data reader) once per head-unit boot. Run by the Car health plugin
# (src/idrive/carhealth) each time its page opens; does nothing while a copy already runs or health.off exists.
# Package: /var/opt/hmi/data/rw/NbtCarHealthRT. The program runs from a RAM copy, as every program of the
# Android Auto package did, so the package can be updated while it runs. Errors: /fs/ram3/nbt-health.err
P=/var/opt/hmi/data/rw/NbtCarHealthRT
R=/fs/ram3/nbt-health-bin
test -f $P/nbt_health || exit 0
test -e $P/health.off && exit 0
HP=`sed 1q /fs/ram3/nbt-health.pid 2>/dev/null`
if test -n "$HP" && kill -0 $HP 2>/dev/null; then
  exit 0
fi
mkdir -p $R && cp $P/nbt_health $R/nbt_health && chmod 700 $R/nbt_health || exit 1
# explicit library path (car 2026-11-22: without it nbt_health could not load libsocket.so.3)
cd $R
LD_LIBRARY_PATH=/proc/boot:/lib:/usr/lib:/lib/dll:/opt/sys/lib ./nbt_health </dev/null >/fs/ram3/nbt-health.err 2>&1 &
echo $! > /fs/ram3/nbt-health.pid
