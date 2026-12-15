# BMW Car Projects — root guide

This repo is the root for Adi's BMW hacking/feature projects. We clone upstream tools here,
add our own setup, notes, and scripts, and drive everything from **one Mac** (Apple Silicon,
macOS 26).

## The car

- **BMW F10 530d M Sport, 2014, India spec.**
- Head unit: **original NBT** (QNX 6.5, x86) — confirmed by VIN decode. **Not** NBT Evo, **not** CIC.
- Head unit software level (from *Software update* screen): Media `MN-002.045.001`,
  Telephone `TN-002.045.001`.
- Key options (VIN decode): `609` Nav Professional (NBT), `6WB` colour cluster, `610` HUD,
  `6FH` rear-seat entertainment Pro, `696` DVD changer, `688` Harman/Kardon, `6NS` enhanced
  telephony, `3AG` rear camera, `825` radio Oceania, `8LA` India version.
- Full car profile + VIN decode PDF: `.local/car/options.md` and `.local/car/vin-decode-2026-11-16.pdf`
  (git-ignored — they contain the VIN; never commit or post them).
- Connection to the car: **ENET cable** (OBD-II to Ethernet). NBT answers at `169.254.199.99`
  (link-local). Car gateway (ZGW) is usually `169.254.199.x` too.

## Projects

| # | Project | Status | Notes |
|---|---------|--------|-------|
| 1 | Wired Android Auto on NBT | **on the car: valinet/nbt-aacp** (2026-12-15) | See "Android Auto now" below. History: [PLAN-android-auto.md](PLAN-android-auto.md) |
| 2 | Car Health screen on NBT (CDS) | on the car | Own folders `NbtCarHealthRT` + `Plugins/NbtCarHealth`, `installer/carhealth_installer.py` |

## Android Auto now (since 2026-12-15) — read before updating it

The car runs **valinet/nbt-aacp** release `v2026.12.14.48-be19f03d` (slot A), installed with valinet's own
installer, **plus one local patch**. Steps and rollback: [RUNBOOK-valinet-switch.md](RUNBOOK-valinet-switch.md).

**Local patch — re-apply after every valinet update or reinstall.** valinet's installer overwrites the slot's
`nbt_cluster`, which removes our song-title feature without any error.
- What: each new song title shows for **4 s** in the HUD / cluster text line (the street-name line of the turn
  arrows). Adi wants this; 4 s is his choice (our old build used 8 s).
- Why it's needed: valinet's own roller "track list" (FBlock CA lists sent from our MOST device to the cluster 0101)
  **never shows on this F10**, neither in the cluster nor the HUD, even with lists built exactly like iDrive's
  (car test 2026-12-15). iDrive's own lists do show (in the HUD). The HUDTerminal text line works.
- Patch: `patches/valinet/nbt_cluster-track-line.patch` (on valinet's `src/android_auto/knob/nbt_cluster.cpp`).
- Update procedure:
  1. Install the new valinet release as in the runbook.
  2. Check the patch still applies to the new `nbt_cluster.cpp`; fix it if valinet changed that code.
  3. Build only `nbt_cluster` with the open toolchain (command in the runbook).
  4. `.venv/bin/python installer/valinet_cluster_patch.py test`, confirm the title shows, then `install`.
     Undo: `restore`. Check: `status`.
- If valinet ever makes its own track list work on F10, drop the patch instead.

Other things to keep after an update:
- Head unit coding `TERMINAL_UI` must stay on (nbt-coding recipe `hu-terminal-ui`).
- Car health is separate (own folders, own installer); valinet installs and uninstalls don't touch it.
- Mac: if the car doesn't answer, Wi-Fi has taken the 169.254 routes. Fix (Adi types the Mac password):
  `sudo route -n change -net 169.254.0.0/16 -interface en7`.
- The NBT has no `scp`: copy files with `ssh ... 'cat file' > local`.

## Old project 1 notes: our own Android Auto build (replaced 2026-12-15)

Working copy is on branch **`aa-audio`**, tracking the audio fork
`manakievska-source/nbt-android-auto` branch `aa-audio-a2i-route` (remote `audio`). That fork is one commit
on top of upstream `JayJay3071/nbt-android-auto` `main` (remote `upstream`) and is open upstream as PR #6
(not merged as of 2026-11-16).

What it does: wired Android Auto on the stock NBT — phone picture through the NBT's own hardware video
path, iDrive controller as input, Google Maps arrows in the cluster — **plus Android Auto audio over USB**
(music, nav voice, system sounds; calls and mic stay on Bluetooth). The fork adds `audioconn`, which asks the
car's audio ConnectionMaster (MOST FBlock 0x03) for browser connection 0xb8 only (0xb8..0xba hard-limited),
and writes PCM to A2I `input_stereo_3`. It falls back to Bluetooth by itself if the route is refused;
`touch /var/opt/hmi/data/rw/NbtAndroidAutoRT/bt-audio` forces Bluetooth. If the radio stays muted:
`/var/opt/hmi/data/rw/NbtAndroidAutoRT/audioconn -r 0xb8`.

Both upstream and fork are tested on one car only (F07 2014). F10 shares the same NBT, so it should work,
but it is unverified on F10 / India spec / with our `6FH` rear entertainment and `688` H/K amp.

**The fork has no release.** Its binaries must be built in a **QNX 6.5.0 x86 VM** (see upstream
`docs/DEVELOPMENT.md`). The build also needs two HMI libraries copied read-only from our own NBT
(`libAppFramework.A.so`, `libCoreFramework.A.so`) — so SSH access comes first.

**No VM needed any more:** branch `build/open-qnx-toolchain` (on top of `aa-audio`) adds an open GCC 4.4.2
QNX 6.5 toolchain in Docker ([toolchain/README.md](toolchain/README.md)) and **`./flash-aa-open.sh`**, which
builds the fork and installs it end to end (`--build-only` at home, `--install-only` at the car). It reuses the
HMI plugin and `accessory_window` from the release, so no HMI libraries from the car are needed. Not yet
car-tested. `install-aa.sh` (install a zip someone else built) is unchanged.

Full step-by-step: **[PLAN-android-auto.md](PLAN-android-auto.md)**.

## Mac setup already done (don't redo)

- Python venv at `.venv/` with **paramiko 3.5.1** (pinned `>=3.4,<4`; paramiko 4+ rejects the NBT's
  old ssh-rsa host key). Run tools with `./.venv/bin/python`.
- Upstream release `v2026.11.10.2` (video only, Bluetooth audio) downloaded + checksum-verified in
  `.local/release/`, Python installer unzipped to `.local/python-installer/NBT-AndroidAuto-Python-2026.11.10.2/`
  (CLI works on this Mac; the Tk GUI does not — Homebrew python has no tkinter, so use `--cli`).
  Used as the first, known-good install before the self-built audio payload.

## Working rules (from upstream DEVELOPMENT.md — read before touching the car)

- **Never stop/restart stock NBT processes** (`io-nme`, `HmiMain3D`, Cinemo). Only your own, with SIGTERM.
- Test new things in RAM (`/fs/ram3/...`) first; gone after restart.
- Write files as `.tmp`, read back, compare, then rename.
- If the head unit hangs: hold the power/volume knob ~30 s to restart iDrive (does not harm the car).
- Never commit secrets: car root password, SSH keys, `known_hosts` for the car, VIN, BMW/Harman/Cinemo
  binaries pulled off the unit. `.local/` and `build/` are git-ignored for exactly this.

## Caveman note

Chat replies in this session are terse (caveman mode). Files written for humans/the car — CLAUDE.md,
plans, commit messages, code — stay normal English.
