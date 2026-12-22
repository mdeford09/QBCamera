# QBCamera 1.0.0

Steam DX11 x64 · 20 December 2026

## Release baseline

The player reported smooth rapid pistol fire and smooth shotgun recovery at both aim limits and intermediate elevations in 0.8.3. The final live take, T0002 at 18:31:19, contained 21 left-button presses and 17 supported discharges. The two timers distinguish shots from extra clicks.

| Weapon | Shots covered | Full returns | Handoffs | Adjusted views |
|---|---:|---:|---:|---:|
| Heavy pistol | 12/12 | 11 | 1 | 973 |
| Shotgun | 5/5 | 5 | 0 | 316 |
| Total | 17/17 | 16 | 1 | 1,289 |

Both weapons reached approximately ±60° of aim. Shot 11 handed recovery directly to shot 12. All 5,252 sampled views passed matrix validation. The capture had no buffer overflow and both renderer imports were restored. These are CPU observations. They do not measure display timing.

The 1.0.0 source keeps compare.h, pose.h and measure.h byte-for-byte identical to 0.8.3. This preserves the initial kick, live aim, pitch-dependent position estimate, short-tap detection, and the 14-tick pistol and 11-tick shotgun recovery profiles. The plugin only substitutes a temporary renderer view during a recognized recovery. It does not change the firing direction, mouse input, weapon timers or game files.

## What changed for normal play

- The worker starts enabled. It waits for focus, the matching mouse fix and renderer modules, and evidence of gameplay from world updates or the aim button. The search runs at below-normal priority. The reference search took 1.68 seconds in the last 0.8.3 capture. The actual time can vary.
- Normal play uses two alternating samples, skips expensive view reads outside aim and writes only state changes to one small session log. Explicit diagnostics temporarily allocate the larger capture buffers. The log is optional for play.
- The worker checks references about once per second. It retries a lost context with delays of 2, 8, 30 and then 60 seconds while gameplay is detected. Once a supported weapon is known, losing an unrelated weapon object alone does not force a new search. Toggling off and on forces a fresh search.
- F7 toggles normal play. F6 and Shift+F6 still provide numbered diagnostic captures. A completed recording now returns to the previous setting automatically.
- The same file fingerprints, class checks, renderer import checks, matching camera, paired timers and click validation remain in force. A mismatch bypasses the effect. The worker stops if it cannot verify a clean detach. The plugin is pinned for the process lifetime.

## Verification

The Windows x64 ASI passed static checks against the supplied executable, renderer, math library and QBMouseFix. The offline tests exercised the worker, both renderer callbacks and the smoothing code with Windows services simulated on Linux. These results predate in-game playtesting of 1.0.0. See README.md for subsequent player feedback.

- Eight recordings cover 85 supported shots across the two weapons. The normal two-sample path reproduced all 5,252 correction decisions in the final capture. Submitted pitch and all three position coordinates agreed within 0.000001 degrees and world units. Replay reconstructs missing projection depth values.
- Worker simulations covered the menu wait, silent activation, toggles, partial and full recordings, play beyond the capture limit, loss and replacement of the player camera, an unwritable log directory, unsupported modules, and rollback. Additional tests cover 1,050 synthetic full-range cases and 56 moving-aim cases at 90–240 Hz.
- Disabled input, absent shots, invalid timers, camera cuts and inconsistent views were tested separately. Results are in evidence/verification.txt.

This release addresses the return from recoil. Stutter while aiming without firing, unrelated frame pacing problems and other weapons remain separate questions.

## Rebuild and test

Run from the package root with Python 3.10+, ziglang 0.13.0, pefile and GCC with address and undefined behavior sanitizers. GAME_DIR contains the original QuantumBreak.exe and QBMouseFix.asi. RENDERER_DIR contains renderer_x64_f.dll and rl_x64_f.dll. LOG_DIR contains the eight local test recordings referenced by source/replay.py. None of these inputs is distributed here.

```sh
sh source/build.sh
python -B source/verify.py GAME_DIR RENDERER_DIR
ASAN_OPTIONS=detect_leaks=0 python -B source/test.py
python -B source/replay.py LOG_DIR replay
python -B source/analyze.py NEW_CAPTURE.log
```

The checksum in `evidence/original-binary.sha256` identifies the original ASI, which is omitted from this source tree. A rebuild may have a different PE timestamp.
