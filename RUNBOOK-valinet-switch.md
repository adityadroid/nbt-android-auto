# Runbook: switch Android Auto to valinet/nbt-aacp (keep Car health)

Prepared 2026-12-14. Replaces our own Android Auto build (aa-dev, 427 commits behind valinet) with valinet's release
`v2026.12.14.48-be19f03d` (CarPlay + Android Auto, sound, calls, cluster/HUD arrows). Car health stays: since
2026-12-14 it has its own folders and starts its own reader, so it no longer depends on any Android Auto package.

Ready on the Mac:
- valinet installer, checksum verified: `.local/valinet-release/x/NBT-AndroidAuto-Installer-2026.12.14.48-be19f03d-python/`
- Car health build: `build/open-build-20261214T161615` (recorded in `installer/payload/.built-by-open-toolchain`)
- Coding recipe `hu-terminal-ui` in nbt-coding (valinet needs REMOTE_HMI + TERMINAL_UI; REMOTE_HMI is already on)

## At the car

Ignition on, engine off, battery well charged (charger if possible), ENET cable in. Each install step asks for the
NBT root password: Adi types it.

1. **Code TERMINAL_UI** (head unit restarts by itself):

       cd ~/experiment/nbt-coding && NBTCODING_ALLOW_HU=1 python3 -m nbtcoding.recipe hu-terminal-ui --car --write

   Optional in the same visit: switch off the unused horn bits (CAS CLM_HORN_AT_SECURE, HU ACOUSTICAL_LOCK_CONFIRM).

2. **Remove our Android Auto** with valinet's uninstaller (removes `NbtAndroidAutoRT` and `Plugins/NbtAndroidAuto`
   only; Car health's folders are left alone):

       cd ~/experiment/bmw/.local/valinet-release/x/NBT-AndroidAuto-Installer-2026.12.14.48-be19f03d-python
       ~/experiment/bmw/.venv/bin/python nbt_aa_installer.py --cli uninstall

3. **Install valinet** (same folder):

       ~/experiment/bmw/.venv/bin/python nbt_aa_installer.py --cli install

4. **Install Car health in its new folders** (also deletes its old files from the Android Auto folder, if any):

       cd ~/experiment/bmw && .venv/bin/python installer/carhealth_installer.py install

5. **Restart the head unit**: `python3 scripts/nbt_reset.py`. For the first **2 minutes** valinet checks itself (red
   box at the bottom): do not switch off the ignition, lock the car or restart until it turns green.

## Test

- Plug in the phone. Android Auto opens by itself, or hold BACK. First connection can take up to 3 minutes.
- Music and navigation voice through the car speakers. **No music?** In Android Auto press OPTION > Settings >
  Advanced > Audio source: pick **F6**, then restart the head unit (H/K amp cars sometimes need it).
- Cluster arrows with Google Maps guidance; HUD arrows (not confirmed on every F10).
- Vehicle Info > Car health: rows fill within a few seconds. Check: `.venv/bin/python installer/carhealth_installer.py status`

## If something is wrong

- Android Auto missing after restart: check TERMINAL_UI is on (step 1), restart again, re-run step 3.
- Logs for valinet: `nbt_aa_installer.py --cli logs`
- **Back to our old build**: `nbt_aa_installer.py --cli uninstall` (valinet), then `./flash-aa-open.sh --install-only`
  (payload in `installer/payload`, built 2026-12-14 with the new Car health layout), then restart.
- Undo TERMINAL_UI: restore the HU_NBT backup the recipe saved in `nbt-coding/backups/`.

## Done 2026-12-15, and the song title patch

Switched on the car 2026-12-15: TERMINAL_UI coded, valinet installed in slot A, Car health in its own folders. All
working. One gap: valinet's roller track list (FBlock CA lists from our device) never shows on this F10, neither in the
cluster nor the HUD, even with HMI-shaped test lists; iDrive's own lists show in the HUD. So our old "song title in the
text line" feature is ported to valinet's `nbt_cluster` (`patches/valinet/nbt_cluster-track-line.patch`, 4 s per new
title, file `no-hud-track` in NbtAndroidAutoRT switches it off). Car-tested 2026-12-15.

- Build: `build/valinet-cluster-20261215/` (valinet be19f03d `src/android_auto/knob` + the patch), open toolchain:
  `i486-pc-nto-qnx6.5.0-g++ -O1 -Wall -D_QNX_SOURCE -std=gnu++0x -Iref nbt_cluster.cpp ref/dsi_client.cpp ref/most/client.cpp -lm -lqnxopen`
- Install / undo: `.venv/bin/python installer/valinet_cluster_patch.py install|restore|test|status`
- **After every valinet update** the slot's nbt_cluster is valinet's again: rebuild with the patch on the new source,
  then `install`.
