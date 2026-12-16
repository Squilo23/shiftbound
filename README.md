# Shiftbound

A minimal, tested foundation for a 2D platformer in Python with
[pygame-ce](https://pyga.me/). It provides character movement, collisions and a
set of traversal abilities that can each be enabled or disabled independently,
plus basic health, damage, death and reset. Graphics are flat placeholder
shapes.

This repository is a starting point. It deliberately contains **no** levels,
rooms, world topology, procedural generation, progression or enemies.

## Requirements

- Linux with Python **3.10 or newer** (developed on Ubuntu 26.04 / WSL2 with Python 3.14.4)
- The `venv` module (on Debian/Ubuntu: `sudo apt install python3-venv` if `python3 -m venv` fails)
- A desktop session (X11 or Wayland) to play. Tests and headless smoke runs need no display.
- Optional, on Windows: WSL 2 with WSLg (Windows 11, or Windows 10 with WSL from the
  Microsoft Store) to start the game by double-clicking `Launch Shiftbound.cmd`.

Dependencies are pinned in `pyproject.toml`:

| Package     | Version | Used for              |
|-------------|---------|-----------------------|
| `pygame-ce` | 2.5.8   | window, input, drawing |
| `pytest`    | 9.2.0   | tests (`dev` extra)   |

**Why pygame-ce?** It is the community edition of Pygame, with the same
`import pygame` API. Upstream `pygame` 2.6.1 has no wheels for Python 3.14, so
it would need a source build against system SDL2 development packages.
pygame-ce ships self-contained manylinux wheels for CPython 3.10–3.15. Don't
install `pygame` and `pygame-ce` in the same environment: both provide the
`pygame` module.

## Installation

From the repository root:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -e ".[dev]"
```

Everything goes into the project-local `.venv/`; the system Python is not
touched. The commands below use the `run.sh` launcher or explicit
`.venv/bin/...` paths, so activating the environment
(`source .venv/bin/activate`) is optional.

## Running

```bash
./run.sh
```

`run.sh` is a small launcher at the repository root:

- It can be started from any directory. It finds its own location, following
  symlinks.
- It runs `.venv/bin/python -m shiftbound` from the repository root.
- It forwards all of its arguments unchanged, e.g. `./run.sh --help`.
- If `.venv` is missing, or doesn't have the dependencies installed, it prints
  the setup commands above and exits with status 1.

Without the launcher, run `.venv/bin/python -m shiftbound` from the repository
root (or the console script `.venv/bin/shiftbound`).

The app opens a 960×540 window with an empty environment: a single wide floor.
Walking off either end drops you onto a kill plane, which kills the player and
respawns them.

To run without a display, for example as an automated smoke test:

```bash
SDL_VIDEODRIVER=dummy ./run.sh --max-frames 600
```

`--max-frames N` quits after N frames.

### From Windows (WSL + WSLg)

When the repository lives inside WSL, you can start the game from Windows
without a terminal:

1. Set up `.venv` inside WSL once (see [Installation](#installation)).
2. In File Explorer, open the project folder in WSL. It is under **Linux** in
   the sidebar, at `\\wsl.localhost\<distribution>\<path to the repository>`.
3. Double-click **`Launch Shiftbound.cmd`**.

The launcher runs `run.sh` inside WSL through `wsl.exe`, and the game window
opens through WSLg.

- **No configuration.** The WSL distribution and project directory are worked
  out from the launcher's own location.
- **Desktop shortcuts work too.** Right-click the launcher → *Send to* →
  *Desktop (create shortcut)*. On Windows 11 that's under *Show more options*.
- **Console window.** A console window stays open while the game runs, and
  closes by itself when the game exits normally.
- **Errors stay visible.** If something fails, the console shows the error and
  waits for a key press. Examples: the distribution can't be started, `run.sh`
  is missing, `.venv` isn't set up, or the game crashes.
- **The UNC notice is harmless.** When started from a `\\wsl.localhost` folder,
  the console first shows Windows' "UNC paths are not supported" notice. The
  game runs inside WSL, not from that folder.
- **Arguments.** Started from a terminal, the launcher forwards its arguments
  to `run.sh`, e.g. `"Launch Shiftbound.cmd" --max-frames 600`.

**Machine-specific settings.** You need these only if the launcher is copied
outside WSL (e.g. onto the Windows desktop), or to override the detected
values. Create `Launch Shiftbound.local.cfg` next to the launcher:

```ini
WSL_DISTRO=Ubuntu
PROJECT_DIR=/home/<you>/path/to/shiftbound
```

Each line is optional and replaces the detected value. Lines starting with `#`
are comments, and `wsl.exe --list` shows the distribution names. Git ignores
`*.local.cfg`, so these settings never enter the repository.

## Controls

| Action                 | Keys                        |
|------------------------|-----------------------------|
| Move                   | ← / → or A / D              |
| Aim air dash           | ↑ / ↓ or W / S (with ← / →) |
| Jump (hold for higher) | Space or Z                  |
| Air dash               | Left Shift or X             |
| Slide (on the ground)  | Left Ctrl or C              |
| Quit                   | Esc                         |

### Debug controls (temporary, for manual testing)

| Key | Effect                                                                  |
|-----|-------------------------------------------------------------------------|
| 1   | Toggle **Double jump**                                                  |
| 2   | Toggle **Wall jump** (includes wall slide)                              |
| 3   | Toggle **Air dash**                                                     |
| 4   | Toggle **Slide**                                                        |
| B   | Toggle the **test bench**: a low block to slide under, a wall-jump shaft and a red hazard strip, to the right of the spawn. It swaps the world and resets the player. |
| H   | Take 1 damage (respects invulnerability)                                |
| K   | Kill the player                                                         |
| R   | Reset: respawn with full health; owned abilities are kept               |

The HUD shows health, each ability's ON/OFF state, whether the bench is on,
the player's velocity and contact state, and FPS. The player's color shows
its state: cyan normally, yellow while dashing, orange while sliding or
crouched, blinking while invulnerable and dark red when dead.

## Testing

```bash
.venv/bin/python -m pytest
```

The suite runs headless in under a second:

| File                  | Covers                                                                 |
|-----------------------|------------------------------------------------------------------------|
| `test_geometry.py`    | Overlap rules, swept movement, flush contact, no tunneling at any speed |
| `test_movement.py`    | Gravity, landing, running, jump height, variable jump, coyote time, jump buffer, frame-rate independence |
| `test_collision.py`   | Walls, ceilings, platforms, and a randomized check that the player never ends a step inside solids |
| `test_abilities.py`   | Each ability enabled and disabled, interactions between them, independence (each works alone and is absent when only it is missing), runtime toggling |
| `test_health.py`      | Hazard damage, invulnerability, death, input ignored while dead, automatic respawn, manual reset, kill plane |
| `test_camera.py`      | Following, convergence, update-rate independence, snapping on reset    |
| `test_world.py`       | Spawn is valid in both the floor world and the test bench              |
| `test_headless.py`    | The simulation modules never import pygame                             |
| `test_game_smoke.py`  | The pygame layer under SDL's dummy driver: frames render, keys jump, toggle abilities and the bench, hurt, kill, reset and quit |

Test geometry is built inside the tests (`tests/support.py`). It is
independent of the app's floor world and test bench.

## Project layout

```
run.sh                 Launcher: runs the game with .venv, forwarding arguments
Launch Shiftbound.cmd  Windows double-click launcher: runs run.sh in WSL via wsl.exe
shiftbound/
  config.py            PlayerConfig: every movement, ability and health parameter; FIXED_DT
  geometry.py          Rect (float AABB) and swept per-axis collision
  abilities.py         Ability enum
  controls.py          Controls: device-independent input for one step
  world.py             World (solids, hazards, spawn, kill plane); floor_world(), bench_world()
  player.py            Player state and movement rules
  camera.py            Smooth-follow camera
  simulation.py        Simulation: fixed-timestep loop, reset; owns world, player and camera
  render.py            pygame drawing (placeholder shapes and HUD)
  game.py              pygame window, keyboard mapping, debug keys, main loop
  __main__.py          Command-line entry point
tests/                 pytest suite (see above)
```

## Design notes

- **Simulation and rendering are separate.** Everything above `render.py` in the
  layout is plain Python and never imports pygame, so the whole simulation can
  be driven and inspected headlessly. `render.py` only reads simulation state,
  and `game.py` turns keyboard state into `Controls`.
- **Fixed timestep.** The simulation always advances in 1/120 s steps.
  `Simulation.advance(frame_dt, controls)` runs as many whole steps as the
  elapsed time allows. It carries over leftover time and caps very long frames
  at 0.25 s. One-shot presses go to exactly one step, and they are kept if a
  frame was too short to run any step. As a result, movement is identical at
  any frame rate, and the tests check this. Rendering is capped at 60 FPS.
- **Collision** moves along X, then Y. Each axis is a swept test against solid
  rectangles, so fast movement cannot pass through thin walls. Ground and wall
  contact are 1 px probes.
- **Abilities** are a plain `set[Ability]` on the player. They are checked
  whenever an action would start. Disabling an ability stops new uses; a dash
  or slide already in progress finishes. Ownership survives death and reset.
  - *Jump priority:* ground jump (including coyote time), then wall jump (in
    the air against a wall), then double jump.
  - *Wall jump:* pushes away from the wall. Horizontal input is ignored for a
    moment afterward. Holding toward a wall while falling caps fall speed
    (wall slide).
  - *Air dash:* only in the air, once per airtime, in 8 directions (none held
    means the facing direction). No gravity while dashing. Velocity is scaled
    down at the end. Landing ends a dash early.
  - *Slide:* only on the ground. The hitbox halves in height, with the feet
    fixed. If a ceiling prevents standing when the slide ends, the player stays
    low and crawls until there is room. Jumping needs headroom.
  - Landing refills air jumps and the dash.
- **Health:** damage grants a short invulnerability window. At 0 HP the player
  is frozen and respawns after a delay. `Simulation.reset()` restores
  everything except owned abilities.
- **Tuning:** all parameters live in `PlayerConfig` (frozen dataclass). Pass a
  variant to the simulation, e.g.
  `Simulation(world, dataclasses.replace(PlayerConfig(), jump_speed=800))`.

## Known limitations

- The tuning values are reasonable starting points but haven't been playtested
  for feel.
- The camera follows the player only; it has no dead zone, look-ahead or world
  bounds.
- There is no render interpolation: the screen shows the latest 120 Hz step,
  at up to 60 FPS.
- Collision handles static axis-aligned rectangles only: no slopes, one-way
  platforms or moving platforms.
- Damage has no knockback. Input is keyboard only. There is no audio.
