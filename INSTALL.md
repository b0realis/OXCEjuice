# Add shotgun pellets to a clean OXCE build

This guide builds **OpenXcom Extended 8.7.1** with the [shotgun patch](shotgun.patch).
It adds independent pellet flight and per-pellet effects. The game keeps its
isometric view. No OpenXcom3D installation or save conversion is required.

**Already building OXCE?** Put the `OXCEjuice` folder beside your clean checkout.
If you are on the [tested revision](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782),
[apply the patch](#2-apply-the-patch) and rebuild your usual target.
The [test mod](test-mod/ShotgunTest) is optional.

**Starting with a downloaded game?** The patch changes C++ source. Copying it
into `mods` cannot change an existing executable. Follow the steps below to
build a separate copy and keep your current installation intact.

## 1. Prepare a clean checkout

You need Git, a C++17 compiler and the normal OXCE build dependencies.
For the in-game check you also need your own original UFO game files.

Unpack the OXCEjuice ZIP once. Open a terminal in the folder **containing**
`OXCEjuice`. On Windows use Git Bash for the Git commands.

```sh
git clone --branch oxce-plus https://github.com/MeridianOXC/OpenXcom.git OpenXcom
cd OpenXcom
git status --short
```

The last command should print nothing. If it lists changes, use a fresh clone
so you can keep your existing work. Create a local branch at the tested revision.

```sh
git checkout -b shotgun-test f0134ef8065799c7723953d64b565f7832bfd782
```

Your folders should now look like this. Keep the terminal in `OpenXcom` for
the remaining steps.

```text
workspace/
├── OpenXcom/
│   ├── CMakeLists.txt
│   └── src/
└── OXCEjuice/
    ├── shotgun.patch
    └── test-mod/ShotgunTest/
```

## 2. Apply the patch

First check that the patch fits the source. This command makes no changes.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/shotgun.patch
```

If it finishes without errors, apply it once and inspect the result.
If you have an older patch installed, use that patch file to reverse it
first, or start with a fresh clone.

```sh
git apply --whitespace=error-all ../OXCEjuice/shotgun.patch
git diff --check
git diff --stat
```

`git diff --check` should print nothing. On the tested revision the summary
lists **13 files**.

| Files under `src/` | Purpose |
| --- | --- |
| `Battlescape/ProjectileFlyBState.cpp` and `.h` | Trace each pellet, advance the flight and resolve hits in order. |
| `Battlescape/Projectile.cpp` and `.h` | Track flight distance and recheck cleared terrain without rerolling aim. |
| `Battlescape/ExplosionBState.cpp` and `.h` | Finish casualties and spawn attempts once all impacts have resolved. |
| `Battlescape/Map.cpp` and `.h` | Draw visible trails and their shadows. |
| `Engine/Sound.cpp` | Keep early impacts quiet in mono. |
| `Mod/RuleItem.cpp` and `.h` | Load and validate the special count and five presentation rules. |
| `Savegame/BattleUnit.h` | Preserve the aimed pellet's XP when it lands early. |
| `Ufopaedia/StatsForNerdsState.cpp` | Show the overrides alongside OXCE's existing properties in debug mode. |

## 3. Build the game

### Linux and macOS

Install CMake, Make, pkg-config, zlib and the development libraries for
SDL 1.2, SDL_image, SDL_mixer and SDL_gfx. The checkout includes dependency
notes in `README.md` and `README-macOS.md`. If you already have a working OXCE
toolchain, keep its library paths and linker flags.

```sh
cmake -S . -B ../build-shotgun -DCMAKE_BUILD_TYPE=Release -DDEV_BUILD=OFF -DBUILD_PACKAGE=OFF -DCREATE_BUNDLE=OFF -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build ../build-shotgun --config Release --parallel 6
```

With Make or Ninja the executable is `../build-shotgun/bin/openxcom`.
On macOS this builds a standalone executable for testing. Keep the adjacent
`common` and `standard` directories with it.

<details>
<summary>macOS with static SDL_image and SDL_mixer libraries</summary>

If the linker reports missing PNG, Vorbis or audio symbols, the Apple
silicon test build used the following extra libraries. Run these commands
after the initial CMake configuration. Your SDL installation must provide
the corresponding libraries.

```sh
cmake -S . -B ../build-shotgun '-DEXTRA_XCOM_LIBS=png;vorbisfile;vorbis;ogg;z;-framework Cocoa;-framework CoreFoundation;-framework AudioToolbox'
cmake --build ../build-shotgun --config Release --parallel 6
```

</details>

### Windows

Open `src\OpenXcom.2010.sln` in Visual Studio with the C++ desktop tools.
Select **Release** and **x64**, then **Build → Build Solution**.
The project writes `OpenXcom.exe` to `bin\x64\Release` and DLLs to `bin\x64`.

For a separate test installation, create `build-shotgun\bin` beside the
`OpenXcom` and `OXCEjuice` folders. Copy the executable and the x64 DLLs into it, along with
the `common`, `standard`, `UFO` and `TFTD` folders from `OpenXcom\bin`.

## 4. Verify the change in a battle

For a quick check with vanilla UFO, create a separate `shotgun-profile`
folder beside `OpenXcom`. Copy the original UFO data into its `UFO` folder
and copy the entire `OXCEjuice/test-mod/ShotgunTest` folder into `mods`.
Create an empty `config` folder too.

```text
shotgun-profile/
├── UFO/
│   ├── MAPS/
│   ├── TERRAIN/
│   └── … other original UFO folders
├── config/
└── mods/
    └── ShotgunTest/
        ├── metadata.yml
        └── Ruleset/shotgun_test.rul
```

Launch the new executable from the `OpenXcom` source directory. The explicit
paths keep the test settings, mods and saves separate from your campaign.

**Linux and macOS**

```sh
../build-shotgun/bin/openxcom -data "$PWD/../build-shotgun/bin/" -user "$PWD/../shotgun-profile/" -config "$PWD/../shotgun-profile/config/" -master xcom1
```

**Windows PowerShell**

```powershell
..\build-shotgun\bin\OpenXcom.exe -data "$PWD\..\build-shotgun\bin" -user "$PWD\..\shotgun-profile" -config "$PWD\..\shotgun-profile\config" -master xcom1
```

1. Open **Mods**, select UFO and enable **Shotgun test**. Apply the changes.
2. Start **New Battle**. Equip a rifle and a standard rifle clip. The test
   mod makes each round fire seven pellets.
3. Fire a snap shot across open ground. Look for several trails moving
   together. Some may overlap. The rifle should spend **one round**.
4. Shoot towards an enemy near the map edge. Even when the aimed pellet
   flies off the map, another pellet can still hit. Try several shots.

![Seven rifle pellets crossing the battlescape in the test mod](pictures/after.png)

The included mod uses different trails and laser flashes for easy comparison.
To try the defaults, comment out the five lines below `shotgunPellets: 7`
in `ShotgunTest/Ruleset/shotgun_test.rul` and restart.
Set `shotgunPelletSoundLimit: 0` to hear just the final hit. See the
[shotgun rules](README.md#shotgun-rules-for-modders) for more examples.
Disable the test mod after the check.
Review any multi-pellet ammo with a blast radius or spawn effect before playing.
Each pellet now carries those effects by default. Use `shotgunSpecialPellets: 1`
to reserve them for the aimed pellet, or `0` for fixed direct hits. For repeatable
comparisons, see the [automated test instructions](tests/README.md).

## 5. Undo the patch

Keep the exact patch you applied. If the source files are still as patched,
run the following from `OpenXcom`. Stop if the reverse check reports an error.

```sh
git apply --reverse --check ../OXCEjuice/shotgun.patch
git apply --reverse ../OXCEjuice/shotgun.patch
git diff --stat
```

On the original clean checkout the diff should now be empty. Rebuild using
step 3 to replace the patched executable. On Windows copy the rebuilt executable
to the test installation again.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Git cannot open the patch | From `OpenXcom`, confirm that `../OXCEjuice/shotgun.patch` exists. Some ZIP tools create an extra folder. |
| Patch does not apply | Run `git rev-parse HEAD` and compare it with step 1. If the reverse check in step 5 succeeds, the patch is already present. Avoid forcing a partial application. |
| CMake cannot find SDL | Check that pkg-config can see the SDL 1.2 development files. For a custom prefix, add its `lib/pkgconfig` directory to `PKG_CONFIG_PATH` before configuring. |
| UFO or the test mod is missing | Check the profile tree above. `MAPS` belongs directly under `UFO`, and `metadata.yml` directly under `ShotgunTest`. |
| The rifle still fires one bullet | Confirm that you launched the new executable and enabled **Shotgun test** in the test profile. The normal UFO rifle fires a single bullet. |
| A modded shell hits without a visible trail | Check `bulletSprite` on the ammo or weapon. An optional `shotgunPelletSprite` changes the extra paths only. |
