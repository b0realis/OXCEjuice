# Shotgun regression test

This optional test drives OXCE's New Battle generator, projectile states, map drawing
and damage handling. It needs Python 3, OXCE's normal build dependencies and your own
UFO game files. The game patch installs none of these test files.

## Build the two test executables

Run the following from the OXCEjuice directory on macOS or Linux. Change the first two
paths to point at a local upstream checkout and the original UFO data directory.
The data directory should contain the MAPS, TERRAIN and other game folders.

~~~sh
set -e
oxce=/path/to/OpenXcom
ufo=/path/to/UFO
base=f0134ef8065799c7723953d64b565f7832bfd782
work=$(mktemp -d)
echo "Test builds in $work"
for variant in stock patched
do
    src="$work/$variant"
    mkdir "$src"
    git -C "$oxce" archive "$base" | tar -xf - -C "$src"
    if [ "$variant" = patched ]; then
        git -C "$src" apply --whitespace=error-all "$PWD/shotgun.patch"
    fi
    mv "$src/src/main.cpp" "$src/src/oxce-main.inc"
    cp tests/shotgun.cpp "$src/src/main.cpp"
    # The test supplies its own main, so omit the Cocoa launcher on macOS.
    touch "$src/empty.m"
    cmake -S "$src" -B "$src/build" -DCMAKE_BUILD_TYPE=Release \
        -DCMAKE_POLICY_VERSION_MINIMUM=3.5 -DCREATE_BUNDLE=OFF \
        -DMACOS_SDLMAIN_M_PATH="$src/empty.m"
    cmake --build "$src/build" -j4
done
python3 tests/check.py "$work/stock/build/bin/openxcom" \
    "$work/patched/build/bin/openxcom" "$ufo"
~~~

The two copies use a test entry point in place of the usual menu. Supply any additional
CMake flags your installation needs to link SDL and its codecs. The runner creates a
temporary profile, links the UFO folder, copies ShotgunTest and writes temporary rules.
It removes the profile on exit. The two build directories remain under the printed path.

## Regression cases

The first battle creates the squad. All comparisons reuse that squad and a fixed terrain
seed. A soldier shoots along a clear lane at a hostile unit. Other units have zero time
units to prevent reaction fire. The test restores health and stun between shots except
for the fatal hit check.

| Case | Expected result |
| --- | --- |
| Ordinary rounds and single-pellet shells | The same hits, damage, firing XP, TU, flight frames, off-map flag and deaths as stock for snap shots and three-round bursts. |
| Seven pellets, both spread modes | A target on the last column can be hit even when the stock aimed pellet left the map. A flight should last more than one frame. |
| Normal versus skipped flight | The same outcomes and final combat RNG state at 11 tiles and at three tiles, including close-range bursts. |
| Ammo, XP and cleanup | One round per snap shot or three per burst. At most two firing XP per shell in this fixture. No duplicate hits, leftover projectiles or unfinished hit animations. |
| Fatal secondary hit | On seed 10001, with test power raised to 250, the aimed pellet misses the map. A secondary pellet kills the target and the state queue finishes. |
| Pellet sprites | The aimed pellet keeps the rifle trail in a tight group. On seed 10001 the camera follows a secondary pellet with the pistol trail when configured through either `bulletSprite` or `shotgunPelletSprite`. |
| Impact sounds | In mono and stereo, the dummy SDL mixer receives four early samples and a final one. With `shotgunPelletSound: 13` the mix contains four cannon impacts and one rifle hit. With `-1` only the rifle hit remains. Setting just `hitSound: 13` changes all five. |
| Volume and limit | Zero volume or a zero sound limit leaves just the final sound. A limit of two allows two early sounds. A limit of 999 in a twelve-pellet shell is capped at eight early sounds. |
| Impact animation | On a tight hit, frame 36 appears on six early hits and frame 26 on the last hit. Setting `shotgunPelletHitAnimation: -1` leaves only frame 26. |
| Cosmetic changes | Swapping trails and using a sound list preserves hits, damage, firing XP, TU, duration, off-map flag and deaths across matched bursts with zero, one and seven pellets. |

### Flight, terrain and special pellets

| Test | Expected result |
| --- | --- |
| Two spread modes, 48 seeds each | Speeds 2, 6 and 20, and a fast round with vapour, agree with skipped playback on every recorded field except animation duration. |
| Seven simultaneous contacts with a west wall | In the stock control, the aimed pellet destroys the wall and six extras hit behind it. The patched group breaks the wall with no rear hits. |
| Nine staggered contacts, direct and explosive variants | A weak shell leaves the wall standing. With higher power and two special pellets, the third path stops. With three special pellets or the default it hits the rear target once. The result survives fast-forward. |
| One explosive pellet | The default matches stock including XP and combat RNG. An explicit zero special pellets suppresses splash and spawning. |
| Ten pellets, three special | Ten contacts, three blast sprites, three spawned Sectoids, three smoke grenades and two firing XP. A bystander takes splash damage. |
| Five pellets, zero, one or all special | Unit, item and blast counts match the configured number. No special pellets means no splash damage. Omission, `-1` and an oversized count each give five. |
| Spawn safety | At the end of the shot every newly created unit is at full health with zero stun. |
| Aimed pellet off map | When only the aimed pellet carries a spawn effect, later hits cannot inherit it. With all special, the same shot creates items. |

The tests use two different counters for effects. The map exposes big impact
sprites in a tight group. The adjacent unit's health separately verifies the
blast itself. The item check counts only smoke grenades so a body left by a
casualty cannot count as a spawn. OXCE's ordinary one-pellet explosion can
have several sprites, so that control compares directly with the stock run.

To check presentation, play a normal build with ShotgunTest enabled. Fire towards a
wall at an angle so some pellets land earlier than others. Watch the later trails as
the first hits animate. The supplied mod uses laser flashes and up to two quiet
cannon impacts followed by one normal rifle hit. Try it with stereo enabled
and disabled. The automated checks count samples by pausing the
dummy audio driver and inspecting the mixer channels. They cannot judge appearance or loudness.

## Additional validation on the pinned revision

The paired suite passed on Apple silicon with original UFO data. The speed
check alone compares 384 pairs of actions with the same seeds. An additional
stress run compared 96 slow and skipped pairs with 2, 20 and 64 pellets, both
spread modes and both snap shots and bursts. All matched. Use the unmodified
revision above as the stock control. The grenade and unit counts
depend on the free space in this specific test battle.

AddressSanitizer reported no memory-access errors during the paired checks. Leak detection
was disabled. UndefinedBehaviorSanitizer found a pre-existing null member call while New
Battle generates the squad. Stock OXCE reproduces it before shooting. On this revision,
`SavedBattleGame.cpp` line 3032 calls `getGame()` before a battle state is attached.
The pellet patch leaves that startup code alone.
