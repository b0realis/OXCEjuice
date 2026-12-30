# Add shotguns, piercing or blast rules to clean OXCE

This guide builds **OpenXcom Extended 8.7.2** with independent shotgun flight,
optional piercing and blast controls. The game keeps its isometric view.
No OpenXcom3D installation or save conversion is required.

**Already building OXCE?** Put the `OXCEjuice` folder beside your clean checkout.
If you are on the [tested revision](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962),
[apply the patch](#2-apply-the-patch) and rebuild your usual target.
The [test mod](test-mod/ShotgunTest) is optional. For OXCE 8.7.1, the [same patch](UNIFIED.md) also applies at `f0134ef`.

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
git checkout -b shotgun-test b98e252dac417ffed339aa76c0c2211a26bfe962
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
    ├── piercing.patch
    ├── explosions.patch
    ├── unified-projectiles.patch
    └── test-mod/ShotgunTest/
```

## 2. Apply the patch

Choose **one** block below and build once. Use a Git checkout so Git handles
Windows project file line endings. The first command checks the source without
changing it. If that check fails, stop. Reverse any older patch with the exact
file originally applied, or start from a clean checkout.

**Experimental 9 and upstream review**

This [single patch](UNIFIED.md) includes all three features. Apply it alone on a fresh checkout.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git apply --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
```

**Explosions only**

Use this [standalone patch](EXPLOSIONS.md) on a fresh checkout. It overlaps the other patches. Use the unified version above to combine the features.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/explosions.patch
git apply --whitespace=error-all ../OXCEjuice/explosions.patch
```

**Shotgun only**

```sh
git apply --check --whitespace=error-all ../OXCEjuice/shotgun.patch
git apply --whitespace=error-all ../OXCEjuice/shotgun.patch
```

**Piercing only**

```sh
git apply --check --whitespace=error-all ../OXCEjuice/piercing.patch
git apply --whitespace=error-all ../OXCEjuice/piercing.patch
```

**Both independent patches** (either order works)

```sh
git apply --check --whitespace=error-all ../OXCEjuice/shotgun.patch ../OXCEjuice/piercing.patch
git apply --whitespace=error-all ../OXCEjuice/shotgun.patch ../OXCEjuice/piercing.patch
```

Inspect the result before building.

```sh
git diff --check
git status --short
```

`git diff --check` should print nothing. The shotgun patch changes the 20 files
in this table. The unified patch covers 36 files in total. Both the piercing
and unified patches add `src/Battlescape/ProjectilePenetration.h` and `.cpp`.
Keep these new files when moving or committing the change. CMake and the
Visual Studio project include them.

The optional [wall marks](PIERCING.md#keep-the-wall-standing) use the
existing palette. There are no extra assets to install. Battles with marks
store them in an optional `wallMarks` field. Older saves start with none.

| Files under `src/` | Purpose |
| --- | --- |
| `Battlescape/ProjectileFlyBState.cpp` and `.h` | Trace each pellet, advance the flight and resolve hits in order. |
| `Battlescape/Projectile.cpp` and `.h` | Track flight distance and recheck cleared terrain without rerolling aim. |
| `Battlescape/BattlescapeGame.cpp` and `.h` | Keep each victim's death animation consistent with the pellet that killed it. |
| `Battlescape/ExplosionBState.cpp` and `.h` | Finish casualties and spawn attempts once all impacts have resolved. |
| `Battlescape/TileEngine.cpp` and `.h` | Recheck changed paths and apply each blast once per standing unit at its strongest exposure. |
| `Battlescape/Map.cpp` and `.h` | Draw visible trails and their shadows. |
| `Engine/Sound.cpp` | Keep early impacts quiet in mono. |
| `Mod/RuleItem.cpp` and `.h` | Load the special count, follow-through, ordinary damage overrides and presentation rules. |
| `Savegame/SavedBattleGame.h`, `Savegame/Tile.cpp` and `.h` | Invalidate flight paths when cover or unit occupancy changes. The counter stays out of saves. |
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

**For blast testing**, open [the New Battle walkthrough](EXPLOSIONS.md#try-it-in-new-battle). No rifle demo is required. With only the explosion patch you can skip the shotgun instructions below.

**Piercing is disabled by default.** To try it alone use the [rifle clip
example](PIERCING.md#try-it-in-ufo) in the optional test mod below. For both
patches try the [combined rifle clip](COMBINED.md#try-a-mixed-shell). The unchanged test mod demonstrates
shotgun flight only.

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

For the shotgun patch with the supplied test mod unchanged, check the following.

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
to reserve them for the aimed pellet, or `0` for direct hits only. New cover can
shorten a path. Set `shotgunFollowThrough: true` to let special pellets on straight
paths use holes opened by earlier impacts in the same shell.

You can omit both `shotgunNormalDamageType` and `shotgunNormalPower`. Ordinary
pellets then inherit the ammo's full damage rules and power. The [mixed shell
example](README.md#mixed-shell-example) shows how to override either. For repeatable
comparisons, see the [automated test instructions](tests/README.md).

## 5. Undo the patch

For a single patch, substitute its filename in both commands below and reverse it once. For the independent versions, either patch can be removed
first. To remove piercing, substitute
`piercing.patch` in both commands below. To remove both, repeat with the other file.

Keep the exact patch you applied. If the source files are still as patched,
run the following from `OpenXcom`. Stop if the reverse check reports an error.

```sh
git apply --reverse --check ../OXCEjuice/shotgun.patch
git apply --reverse ../OXCEjuice/shotgun.patch
git diff --stat
```

After removing all patches, `git status --short` should be empty. Rebuild using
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
