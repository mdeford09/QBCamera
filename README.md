# QBCamera

**Recoil smoothing for Quantum Break · Steam DX11 x64 · Standalone plugin 1.0.0**

On high refresh rate displays, the camera can visibly step as it settles after a heavy pistol or shotgun blast. QBCamera smooths that return between the game's 30 Hz updates. It preserves the initial kick and live mouse movement, leaving weapon timing and simulated aim unchanged.

This repository preserves the separate ASI implementation. It contains source code, tests and technical notes. The game, compiled plugin, ASI loader and third-party mods are excluded.

## Compatibility

- Requires an x64 ASI loader and [Raw Input Mouse Fix 1.0.0 by slopkhayzo](https://www.nexusmods.com/quantumbreak/mods/18) with raw input enabled. QBCamera checks that specific binary before reading its internal counters. A different build may disable smoothing.
- Use right mouse to aim and left mouse to fire. Controllers, remapped buttons and the Microsoft Store DX12 build are unsupported.
- The two validated profiles are heavy pistol and shotgun. The effect only changes the rendered view during recovery. It can briefly differ from simulated aim. Stutter while aiming without firing is outside the scope of this fix.

## Build and try it

From the repository root on Linux with Python 3.10+ and ziglang 0.13.0 installed, run the following command.

```sh
sh source/build.sh
```

With the game closed, copy the resulting `QBCamera.asi` beside `QuantumBreak.exe` in the game's `dx11` folder. Allow a few seconds after entering gameplay. Smoothing starts enabled. Press **F7** to compare the same shot with smoothing off and on. Leave the mouse fix enabled for both shots.

See [installation and diagnostics](INSTALL.txt) for controls, logging and removal. That file records the original playtest setup, including other mods used during testing.

## Development and testing

The plugin adjusts pitch and position on a temporary copy of the renderer view. The heavy pistol returns over 14 ticks and the shotgun over 11. See [technical notes](NOTES.md) and [recorded verification output](evidence/verification.txt) for the detection logic, regression results and test requirements.

To run the offline simulations with Python and GCC with sanitizer support, use the following command from the repository root.

```sh
ASAN_OPTIONS=detect_leaks=0 python -B source/test.py
```

The separate binary verification and replay tools require local game files or original capture logs. Those inputs are excluded. The author also played through several areas with 1.0.0 and reported no major issues with the heavy pistol or shotgun. A burst-fire variant was tried during casual play and has no separate validated profile.

## Acknowledgments

Thanks to slopkhayzo for Raw Input Mouse Fix, which made this work possible. QBCamera was developed with assistance from ChatGPT.
