# Shotgun and piercing regression tests

This optional test drives OXCE's New Battle generator, projectile states, map drawing
and damage handling. It needs Python 3, OXCE's normal build dependencies and your own
UFO game files. The source patches leave the test files separate.

The standard comparison on OXCE 8.7.2 uses **796 game launches**
for **3,246 firing actions**. A three-shell burst counts as one action.
Six launches only test ruleset loading. Each build with the shotgun patch
accepts 4,096 pellets and rejects −1 and 4,097 with the offending item ID.
The [mod checks](#mod-checks), [timings](#performance) and [sanitizers](#sanitizers)
are separate runs. See the [upstream review notes](../UPSTREAM.md) for
compatibility decisions. The [Oxce3D comparison](../OXCE3D-COMPATIBILITY.md)
covers a separate set of unmodified mod weapons, playback and training.

| Executable | Launches | Actions | Purpose |
| --- | ---: | ---: | --- |
| Stock OXCE | 33 | 362 | Establish controls and reproduce the original wall and map-edge cases. |
| Shotgun only | 217 | 1,267 | Check independent paths, mixed damage, XP, payloads and presentation. Confirm that the piercing option has no effect. |
| Piercing only | 146 | 167 | Check single rounds, intact walls, permanent marks and stock shotguns. |
| Both independent patches or the unified patch alone | 400 | 1,450 | Repeat the shotgun suite, then test independent piercing budgets, shared openings and mixed bursts. |

### Compatibility with the previous piercing build

For the optional wall rule, we also compared the builds before and after the
change with `pierceWallBreakChance` omitted. We fired 32 shots per case through
two ordinary panels with wall preservation on. The piercing-only build ran
single kinetic rounds and beams. The combined build ran both again and repeated
them with three pellets. All 192 pairs matched, including damage, flight ticks
and the final combat RNG state.

We repeated the same 192 comparisons for the new wall effects against the
previous piercing build. Damage, TU, XP, flight ticks and combat RNG matched
again. The pixel checks below exercise the differences in the rendered map.

## Build the test configurations

Run the following from the OXCEjuice directory on macOS or Linux. Change the first two
paths to point at a local upstream checkout and the original UFO data directory.
The data directory should contain the MAPS, TERRAIN and other game folders.

~~~sh
set -e
oxce=/path/to/OpenXcom
ufo=/path/to/UFO
base=b98e252dac417ffed339aa76c0c2211a26bfe962
work=$(mktemp -d)
echo "Test builds in $work"
# Experimental 9 uses the unified patch. Set combined=both for the independent pair.
combined=unified
for variant in stock patched piercing explosions "$combined"
do
    src="$work/$variant"
    mkdir "$src"
    git -C "$oxce" archive "$base" | tar -xf - -C "$src"
    # Honour OXCE's .gitattributes for CRLF Visual Studio project files.
    git -C "$src" init -q
    case "$variant" in
        explosions) git -C "$src" apply --whitespace=error-all "$PWD/explosions.patch" ;;
        unified) git -C "$src" apply --whitespace=error-all "$PWD/unified-projectiles.patch" ;;
        patched|both) git -C "$src" apply --whitespace=error-all "$PWD/shotgun.patch" ;;
    esac
    case "$variant" in
        piercing|both) git -C "$src" apply --whitespace=error-all "$PWD/piercing.patch" ;;
    esac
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
    "$work/patched/build/bin/openxcom" "$ufo" \
    "$work/piercing/build/bin/openxcom" "$work/${combined:-unified}/build/bin/openxcom"
~~~

The fourth slot uses the [single upstream patch](../UNIFIED.md) by default.
Use the same upstream revision for every build. To repeat the run on
OXCE 8.7.1 set `base=f0134ef8065799c7723953d64b565f7832bfd782`.

Each copy uses a test entry point in place of the usual menu. Supply any additional
CMake flags your installation needs to link SDL and its codecs. The runner creates a
temporary profile, links the UFO folder, copies ShotgunTest and writes temporary rules.
It removes the profile on exit. The build directories remain under the printed path.
To run only the original shotgun suite, build stock and patched, then omit the
last two executable paths. The optional pair runs that suite against the
combined build and then exercises piercing on its own and with pellets.

### Piercing checks

All four sources come from the same revision. The test replays the same
shots with slow flight and with flight skipped. It compares all reported
fields including the final combat RNG state, apart from the animation length.
The [worked examples](../PIERCING.md#what-the-tests-measure) show the expected
damage through two 10-armour barriers and a line of two targets.

| Test scene | Regression caught |
| --- | --- |
| Rules omitted, zero or invalid | Unintentional changes to stock or shotgun-only results |
| Two retained walls, kinetic and beam | Verify damage of 19 and 39 HP respectively. Check the original wall, blocked sight, blocked movement and collision for another shot. |
| Empty lane after two intact walls | Three piercing pellets at six voxels per tick. The visible trail must cross the far face and finish in 19 ticks, with the same result as a skipped shot. |
| Same two walls at 6, 16 and 100 voxels per tick | Flight takes 28, 11 and 2 ticks. A fast round can cross both walls in one tick. Damage, cost and RNG state must agree at all speeds and with skipped playback. |
| Wall-break chance | Omitted, 0 and negative values keep the same marks and combat seed. At 100 and above, qualifying contacts match ordinary destruction. Weak damage still fails. An insufficient budget or disabled preservation consumes no chance roll. |
| 20% wall-break chance | Fixed seeds exercise both outcomes, beam marks and a three-round burst. After round two opens the first panel, damage behind the two walls totals 19 + 19 + 29. Normal and skipped playback agree. |
| Special pellet eligibility | Zero special pellets bypass wall preservation and its chance roll. One special can cross two walls while two ordinary pellets stop. The shotgun-only build ignores the field. |
| Two 7-armour panels with `ToTile: 0.7` | Each costs 10. A 40-power round deals 19 damage past both, with or without skipping. Widening the multiplier before division used to charge 11 per panel. |
| Insufficient budget or failed terrain roll | Mark only walls the projectile actually crossed. Mission objectives still take normal damage. |
| Wall pixels before and after the flash | Check breach chips, puncture highlights, immediate fog changes, chipped or charred rims, redraw, save and reload, replacing a mark, the 16-mark cap and demolition of just one face. Discard saved marks for a floor or a missing wall. |
| Two close punctures and an exit on the same tile | The second puncture shares the first flash. The exit still draws separately and sends its brightest spark in the projected direction of travel. |
| Three special pellets, then one special with two weak ordinary pellets | Three hits versus one. Follow-through cannot share a puncture. |
| Solid wall inserted after aiming | The stock rifle still deals 39 HP. Live checks stop the configured piercing round and the three-pellet group, including arcing shots and skipped playback. |
| Wall behind the projectile, then walls on both sides | A rear wall alone leaves the original hits intact. It cannot mask a new obstacle ahead. |
| Two new 10-armour walls, one already passed | A 40-power penetrator pays for just the front wall and deals 29 HP in this lane. Test the same shot with two additional ordinary pellets. |
| Two visible crossings, then the same shot with hidden tiles | Read map pixels at entry and exit. Count one extra stereo sample only on visible crossings. Compare HP, TU, XP, spawns and RNG across visible, hidden and mono runs. |
| Piercing shell with three pellets | Confirm that zero volume silences the cue and that sound limits of 0, 1 and 2 allow exactly that many early samples in addition to the final impact. |
| Two panels, then the same layout with a waypoint between them | Resetting the budget or spending ammo twice |
| Guided flight with one skip click before a waypoint | Check that the last leg skips too. Compare the frame count with repeated clicks, including one piercing pellet and a three-pellet spread. |
| Guided flight with and without a visible vapour trail | The carrier must leave the final shot's aim, hits, damage, XP and combat RNG unchanged. |
| Armour 255 and a kinetic round with too little budget | Continuing through solid terrain |
| Strong front and weak rear of one armour, then a 2×2 Reaper | Charging for the wrong side or hitting one body repeatedly |
| Allied rear target | Accidentally granting immunity to friendly fire |
| One click to skip a round crossing two panels | Resuming animation at the next contact. A single click and a click on every tick must match even in frame count. |
| Curved shot, burst and skipped playback | Rerolling the path or letting animation affect damage |
| Ctrl-aim over an indestructible wall under open sky | Two straight pellets stop. Two arcing pellets hit for 34 HP total. Repeat with just one piercing pellet. |
| 12 power exhausted by distance | An ordinary lead pellet still dealing damage or an exhausted penetrator spawning a grenade. The original aimed special direct shot retains its stock result. |
| AP entry kill on a round carrying HE | Using the later blast's animation for the earlier fatal wound |
| HE, item and unit payloads, then a map exit | Premature, repeated or off-map payloads |
| Three pellets with 0, 1, 2 or 3 special | Sharing power, or allowing ordinary pellets to pierce |

In this fixture the first unit loses 53 HP to the three pellets. As the
special count rises from zero to three, the rear unit loses 0, 17, 35
and 52 HP. The same shell awards two firing XP in each case.

The [combined wall test](../COMBINED.md#one-wall-two-ways-through) uses the
same staggered spread for every comparison. The first pellet can spend
its own power to cross. A later one can reuse the opening only with
follow-through and a special slot. Each case runs at speed 2 and again
with flight skipped. The runner compares damage, deaths, spawns, XP,
ammunition, TU, blast counts and final RNG state.

## Regression cases

The first battle creates the squad. All comparisons reuse that squad and a fixed terrain
seed. A soldier shoots along a clear lane at a hostile unit. Other units have zero time
units to prevent reaction fire. The test restores health and stun between shots except
in scenarios that need a casualty.

| Case | Expected result |
| --- | --- |
| Ordinary rounds and single-pellet shells | The same hits, damage, stun, firing XP, TU, flight frames, off-map flag and deaths as stock for snap shots and three-round bursts. |
| Seven pellets, both spread modes | A target on the last column can be hit even when the stock aimed pellet left the map. A flight should last more than one frame. |
| Normal versus skipped flight | The same outcomes and final combat RNG state at 11 tiles and at three tiles, including close-range bursts. |
| Ammo, XP and cleanup | One round per snap shot or three per burst. At most two firing XP per shell against one target. No duplicate hits, leftover projectiles or unfinished hit animations. |
| Fatal secondary hit | On seed 10001, with test power raised to 250, the aimed pellet misses the map. A secondary pellet kills the target and the state queue finishes. |
| Pellet sprites | The aimed pellet keeps the rifle trail in a tight group. On seed 10001 the camera follows a secondary pellet with the pistol trail when configured through either `bulletSprite` or `shotgunPelletSprite`. |
| Impact sounds | In mono and stereo, the dummy SDL mixer receives four early samples and a final one. With `shotgunPelletSound: 13` the mix contains four cannon impacts and one rifle hit. With `-1` only the rifle hit remains. Setting just `hitSound: 13` changes all five. |
| Volume and limit | Zero volume or a zero sound limit leaves just the final sound. A limit of two allows two early sounds. A limit of 999 in a twelve-pellet shell is capped at eight early sounds. |
| Impact animation | On a tight hit, frame 36 appears on six early hits and frame 26 on the last hit. Setting `shotgunPelletHitAnimation: -1` leaves only frame 26. |
| Two simultaneous hits | With the first impact visible, sample the pixels around the second. Its sprite must appear on a visible tile and leave explored ground in fog unchanged. |
| Staggered hits | While the last pellet is still flying, the first wall hit advances on flight ticks 4, 7 and 10 after contact. A 50 ms frame spans three or four 16 ms ticks. |
| Cosmetic changes | Swapping trails and using a sound list preserves hits, damage, firing XP, TU, duration, off-map flag and deaths across matched bursts with zero, one and seven pellets. |

### Flight, terrain and special pellets

| Test | Expected result |
| --- | --- |
| Two spread modes, 48 seeds each | Speeds 2, 6 and 20, and a fast round with vapour, agree with skipped playback on every recorded field except animation duration. |
| Seven simultaneous contacts with a west wall | In the stock control, the aimed pellet destroys the wall and six extras hit behind it. The patched group breaks the wall with no rear hits. |
| Normal aim and Ctrl on a solid wall | Count 100 impact sprites in each tightly grouped shot. Both shots must break the full-height wall and leave the unit behind it untouched. Ctrl can change the aim point, so a window or low obstacle would be a different test. |
| Nine staggered contacts, direct and explosive variants | A weak shell leaves the wall standing. The third path stops by default. With `shotgunFollowThrough: true` it reaches the rear target only if special. Test zero, two, three and all special pellets with normal and skipped playback. |
| 2×2 Reaper | Three blasts and seven direct impacts cause 505 damage and two firing XP. Also check three pellets with zero, one and three special. |
| Off-centre Reaper | At radius two the blast misses. At three it deals 11 splash damage. At four the far corner is reached first, yet the stronger near-side exposure still gives exactly 11. |
| Raised 2×2 Reaper | Verify the same body overlaps all four tiles on both levels. Three HE pellets plus seven direct hits still give 505 damage and two firing XP, matching level ground. |
| Raised floor | A Sectoid protruding into the next level takes one hit per blast. Three blasts inflict 164 damage for two firing XP. |
| Two enemies | The aimed explosion earns credit for both hostiles. Extras share one more point, for three firing XP total. |
| Explosive terrain | The shell breaks two explosive panels in succession. The target behind them takes blast damage with no direct pellet hit. The explosion queue drains. |
| Original UFO fuel drums | Use XBASE2 object 25 with its original 12 armour and 60 explosive power. Only the first drum lies on the firing line. One drum leaves the distant target unharmed. With two or three, the target takes blast damage, all drums break and the queue drains. |
| One explosive pellet | The default matches stock including XP and combat RNG. An explicit zero special pellets suppresses splash and spawning. |
| Ten pellets, three special | Ten contacts, three blast sprites, three spawned Sectoids, three smoke grenades and two firing XP. A bystander takes splash damage. |
| Five pellets, zero, one or all special | Unit, item and blast counts match the configured number. No special pellets means no splash damage. Omission, `-1` and an oversized count each give five. |
| Mixed damage | With two HE and three ordinary pellets, switch the ordinary hits between inherited damage, AP and stun. The two blasts and bystander damage stay the same. Check health and stun separately at both playback speeds. |
| Optional fields | Omit either or both, reset inherited overrides with `-1`, set zero base power and check all-special and all-ordinary shells, including a single ordinary pellet. |
| Power modifiers | A base of four with a flat bonus of five matches a base of nine. Range falloff still reduces damage. A weapon with `ignoreAmmoPower` supplies both groups. |
| Fatal impact | Mixed HE and AP shells produce a normal collapse for an AP kill and immediate death for an HE kill, independent of playback speed. |
| Spawn safety | At the end of the shot every newly created unit is at full health with zero stun. |
| Aimed pellet off map | When only the aimed pellet carries a spawn effect, later hits cannot inherit it. With all special, the same shot creates items. |

### Terrain chain timing

A separate instrumented run counted terrain-only calls to
`ExplosionBState::think` and recorded the interval requested at each
blast. The fixture used the one-, two- and three-drum lanes in
`check_chain`. Stock and combined builds fired a single AP round.
The combined build also fired seven pellets. All three groups ran at
fire speeds 2 and 20 and with flight skipped (27 actions).

| Drums | Terrain animation ticks | Scheduled time at 50 ms per tick |
| ---: | ---: | ---: |
| 1 | 13 | 650 ms |
| 2 | 26 | 1,300 ms |
| 3 | 39 | 1,950 ms |

For the three-drum buckshot case, flight fell from 35 ticks to 4, then 1
with skipping. Terrain still took 39 ticks. Damage stayed at 50 HP and
the final combat RNG matched across playback modes. These are scheduled
intervals. The headless test advances the queue without sleeping, so its
CPU time is much shorter than the animation on screen.

OXCE applies the blast, runs its animation, checks casualties and then
queues the next terrain blast. It already shortens the interval to 1 ms
once the chain counter exceeds six. See
[pWWWa's timing note](https://openxcom.org/forum/index.php?msg=179619).
Any experiment with overlapping terrain visuals should preserve that
simulation order, camera behaviour, sound limits and casualty handling.
Neither patch changes the global automatic or reaction-fire cadence.

### Changes during flight and experience

Run these with shotgun alone, piercing alone and both together, comparing
slow playback with skipped flight. The combined three-pellet shell has one
special pellet. The piercing-only control fires one round.

| Situation | Expected outcome |
| --- | --- |
| Replace a 5-armour panel after aiming | The replacement occupies the same voxel. Its 255 armour stops the shot. |
| Destroy an upper floor after launch | OXCE gravity drops a soldier into the lane. The soldier loses 9 HP to one round or 28 to three pellets. The original target takes no hits. |
| Direct friendly casualty | A unit whose original faction is the player's dies with zero training credit. In either piercing build, killing a hostile and then a friendly in one shot awards one firing XP. |
| Scripted training | `experienceTrainingMode: 10` trains firing and throwing. The target's `awardExperience` script returns 0, 100 or 200. Each stat gains 0, 2 or 3 for the shell, and 0, 1 or 1 for the standalone piercing round. |
| Combined three-shell burst | Each shell has one AP penetrator carrying HE and two ordinary AP pellets. Opening the lane permits 1 + 3 + 3 hits. The burst costs three rounds and 22 TU, deals 263 damage and earns 1 + 2 + 2 firing XP. |

### Verifying effects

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

An additional 32 pairs compared normal and skipped flight with 16 and
64 pellets. The shotgun and combined builds each fired straight and
arcing shots into new cover, then encountered solid and breakable panels
on both sides of the moving shot. Both follow-through settings produced
matching results across playback modes.

The four configurations were built on Apple silicon from the same clean
8.7.1 revision. Both install orders produced byte-identical source trees.
Removing either patch left the other intact. The original UFO tests use
the engine's projectile states, terrain and damage routines with dummy SDL
video and audio drivers. The figures below describe the shotgun suite. The speed
check alone compares 384 pairs of actions with the same seeds. An additional
stress run compared 96 slow and skipped pairs with 2, 20 and 64 pellets, both
spread modes and both snap shots and bursts. All matched. Use the unmodified
revision above as the stock control. The grenade and unit counts
depend on the free space in this specific test battle.

A separate instrumented run counted 19 damage applications and five firing
XP on the Reaper before the per-unit correction. With the same ten pellets
the count fell to ten applications and two XP. The first run counted the
Reaper's four tiles separately for each of the three explosions.

## Blast tests

Run after building the default configurations above. The first binary uses `explosions.patch` alone. The optional second binary must be the unified build.

~~~sh
python3 tests/explosions.py "$ufo" "$work/explosions/build/bin/openxcom" "$work/unified/build/bin/openxcom"
~~~

The suite compares played and skipped shots, including final combat RNG. A 50-power shot against 30 effective armour must deal 20 HP. With two ×2 modifiers it deals 80. The script can still force 7. A rotated unit takes 0, 20, 45 and 30 HP from front, left, rear and right hits. It remembers the attacker even when the plate stops the shot. Ground grenades, adjacent units, a wall impact and `IgnoreDirection` are controls. The unified run also exercises two explosive pellets and the explicit Tile override.

## Mod checks

Run the optional mod suite with the same four-build workspace. Supply
one or more local profiles using the keys below. Each profile
needs `UFO/`, `mods/` and a New Battle `battle.cfg` under the master ID
(`piratez/`, `x-com-files/`, `xcom1/` or `40k/`, respectively). Use a
New Battle with a clear firing lane at the east edge of the map.
The runner copies the battle configuration and links game data into a
temporary profile. It writes the ammo overrides there. No mod files or
original game data are bundled here.

~~~sh
python3 tests/mods.py "$work/patched/build/bin/openxcom" \
    "$work/piercing/build/bin/openxcom" "$work/${combined:-unified}/build/bin/openxcom" \
    xp=/profiles/piratez xf=/profiles/files fm=/profiles/final 40k=/profiles/40k
~~~

With Experimental 9, add `--blast-options` to that command to repeat the HE check with Unit mode and directional armour enabled in the unified build.

Each row uses the installed weapon and compatible clip with **controlled**
120-power ammo overrides. HE fires three special pellets with radius two.
AP goes through two retained 10-armour walls. A second run adds an OXCE
`hitUnitAmmo` script returning zero power. All 32 normal/skipped pairs
agreed on combat results and final RNG state. Each HE shot produced three
big impact sprites. Each AP shot left both walls intact. The script kept
the contact counts and reduced target HP loss to zero in all 16 cases.

| Mod and weapon | Shotgun HE | Piercing AP | Both HE | Both AP |
| --- | ---: | ---: | ---: | ---: |
| X-Piratez o2, sawed-off | 334 | 70 | 334 | 210 |
| The X-Com Files 4.2, shotgun | 306 | 46 | 306 | 246 |
| Final Mod Pack 4.1, pump action | 359 | 119 | 359 | 359 |
| 40K 039, shotgun | 358 | 97 | 358 | 295 |

Values are HP lost by a high-health test target before adding the script.
Piercing alone fires one AP round. The combined AP case fires three.
Armour, scripts and weapon rules differ between mods.

### 40K incendiary ammunition

A separate check inspected the loaded OXCE item rules, including inheritance.
Of 145 definitions with more than one pellet (87 X-Piratez, 42 The X-Com
Files, 7 Final Mod Pack and 9 40K), one used area damage. None had a
unit or item spawn rule. This checks the installed versions above and
does not cover effects added by scripts.

The exception was the Arbites shotgun in 40K 039. A local probe fired
`STR_SHOTGUNPD` using its incendiary action (auto, one shot from ammo
slot 2) with `STR_SHOTGUN_SHELLS_INC` at three tiles, seed 10001.
The original clip defines six pellets, 60 power and radius two.
The probe counted calls to `TileEngine::explode`, since several visual
sprites can represent one explosion.

| Rules | Blasts | Target HP lost | Firing XP |
| --- | ---: | ---: | ---: |
| Stock OXCE, original clip | 1 | 18 | 1 |
| Shotgun alone or both patches, original clip | 6 | 86 | 2 |
| Both patches, `shotgunSpecialPellets: 1` | 1 | 48 | 2 |
| Both patches, `shotgunPellets: 1` | 1 | 18 | 1 |

Every shot spent one round and 12 TU. Skipping playback preserved the
results and final combat RNG in each case. The one-pellet override also
matched stock's final RNG. These numbers describe one encounter.
The five ordinary pellets can still hurt a unit when
only one pellet is special.

To repeat the probe, use a throwaway copy of the test runner with
40K 039 active. Load the clip into slot 2 and select `BA_AUTOSHOT` for
both the clip lookup and the action. Leave the runner's burst flag off
because this action spends one round. Use `TEST_NEAR=1`, `TEST_SHOTS=1`,
`TEST_SPEED=2` and the original six pellets. Record one event per call
to `TileEngine::explode` and the target's HP before and after the action.
Restart from the same battle setup for each override in the table and
set the runner's expected pellet count to one for the final row.
Repeat with `TEST_SKIP=1`.

### Earlier checks with unmodified loadouts

These earlier shotgun-only checks used installed mods in separate New Battles.
They do not measure piercing in those mods. They are additional
to the UFO suite above. Each loadout fired 12 seeded snap shots in a clear
lane with normal playback, then repeated them with flight skipped. Combat
results and final RNG state matched in all 120 pairs. With both ordinary
pellet settings absent, all previously recorded combat fields also matched
the build made just before these two overrides were added.

| Mod | Loadouts | Matched pairs |
| --- | --- | ---: |
| X-Piratez o2 | Sawed-off with standard, acid and nuke buckshot, UAC shotgun with nuke shells | 48/48 |
| The X-Com Files 4.2 | Shotgun, human sonic shotgun and toxigun | 36/36 |
| Final Mod Pack 4.1 | Shotgun, pump action and plasma caster | 36/36 |

All ten loadouts resolved as direct damage, even the nuke shells. The
new checks above add explicit HE and AP overrides. Spawning and chain reactions
use controlled UFO fixtures. Campaign balance and other loadouts remain untested.

## Performance

### Drawing trails during flight

On an Apple M4, a local instrumented build timed just `Map::draw()` in the
640×400 UFO test battle. Both patches were active. The baseline was
`98bf0b5`. Each number is the median of 48 shots' mean draw times per
flight frame, alternating build order and discarding three warm-up shots
per run. These figures exclude simulation, display and deliberate delays.

| Scene at speed 6 | Pellets | Before | After |
| --- | ---: | ---: | ---: |
| Tight group | 7 | 0.578 ms | 0.515 ms |
| Tight group | 100 | 2.774 ms | 1.277 ms |
| Choked spread | 100 | 2.781 ms | 2.541 ms |
| Two retained walls | 100 | 2.755 ms | 1.219 ms |
| Different lead and secondary sprites | 64 | 1.928 ms | 0.967 ms |

The renderer skips tiles outside the volley. It also draws consecutive
identical trails once, comparing the sprite, direction and every displayed
voxel. Each pellet still has its own trajectory, collisions and damage.
With hit flashes disabled to isolate the trails, 1,976 flight frames
matched baseline pixel checksums across seven cases and two replays.
In a separate simulation run, a 100-blast shell took 104.3 ms before and
104.7 ms after. Explosive damage processing remains the expensive case.

### Timing the simulation

Use the Release executables built above and run the benchmark on an idle
machine. The runner prints CSV. Zero in the pellet column means an ordinary
single projectile.

~~~sh
python3 tests/benchmark.py "$work/stock/build/bin/openxcom" \
    "$work/patched/build/bin/openxcom" "$ufo" \
    "$work/piercing/build/bin/openxcom" "$work/${combined:-unified}/build/bin/openxcom"
~~~

The timer starts just before projectile creation and stops when the state
queue drains. This includes animation state updates, damage, lighting,
visibility and cleanup. It excludes battle generation, drawing and frame
delays. These times measure total CPU-side work per shot. They cannot
predict FPS. Each case discards three warm-up shots and takes the median
and nearest-rank 95th percentile of 40 shots. The runner verifies contact
and blast counts and compares normal and skipped playback, including RNG.

- **Direct** fires a tight group at a nearby unit with fixed power 6.
- **HE** fires the same group at power 24 with radius two. Every pellet
  explodes. Tile damage is off so the firing lane survives repeated shots.
  Stock OXCE resolves a single HE payload, so only shotgun builds run this case.
- **Through** fires at a more distant unit behind two retained panels.
  The walls still block sight, changing visibility work. Compare timings
  within each scene.

### Apple M4 measurements

Release build, arm64, `-O2`. Each cell gives **median / p95 milliseconds**
for one complete shot at speed 6. The [full CSV](benchmark-m4.csv)
includes skipped playback, single rounds and the Linux Test 4 source
baseline rebuilt on the same Mac.

| Build | Scene | 7 pellets | 64 pellets | 100 pellets |
| --- | --- | ---: | ---: | ---: |
| Stock | direct | 2.24 / 2.26 | 14.38 / 14.78 | 22.10 / 22.46 |
| Shotgun | direct | 2.38 / 2.41 | 14.29 / 14.38 | 21.86 / 22.48 |
| Piercing | direct | 2.30 / 2.33 | 15.03 / 15.24 | 22.69 / 23.19 |
| Both | direct | 2.45 / 2.47 | 14.94 / 15.18 | 23.11 / 24.23 |
| Shotgun | HE | 8.13 / 8.17 | 66.33 / 66.70 | 103.32 / 104.12 |
| Both | HE | 8.35 / 8.40 | 67.63 / 68.12 | 105.11 / 105.69 |
| Both | through | 1.15 / 1.17 | 3.06 / 3.12 | 4.26 / 4.46 |

In the combined build, choosing the collision rule once per ray and reusing
the voxel coordinates reduced the 100-pellet direct median from
24.42 to 23.11 ms (5.4% less). A separate before/after comparison
matched all recorded fields, including animation length and combat RNG,
for 178 actions across the two affected builds.

A 100-blast shell still costs about 105 ms here.
An instrumented baseline run over 900 blasts attributed about 91% of
the measured explosion work to lighting and field-of-view updates.
Batching those updates could change what the next hit observes.
For very large spreads, limit `shotgunSpecialPellets` if only a few
pellets need an explosive payload.

### Rechecking retained walls

On the same M4, `benchmark.measure` ran the through-cover case at speed
6, three times per executable with 60 timed shots after three warm-ups.
The runs alternated baseline and updated binaries in both orders. The
table gives the median of the three run medians in milliseconds. This
isolates simulation work with two intact panels. It excludes drawing.

| Projectiles | Before | After |
| --- | ---: | ---: |
| Single AP round, piercing alone | 0.918 | 0.934 |
| 7 pellets, both patches | 1.073 | 1.082 |
| 100 pellets, both patches | 4.104 | 3.931 |

The updated tracer reserves space for the known path, drops already
passed corner checks and skips unused length calculations. The stress
case improved by about 4%. The small shots were within 0.02 ms of the
baseline. Every result row matched, including contact counts, flight
frames and final combat RNG.

### Guided flight and robustness fixes

The guided three-pellet fixture used to take 42 frames even with a skip
click on the carrier. It now takes 3 frames with one click and 42 without.
In a separate guided shot, enabling vapour changed 44 damage and 1 XP to
48 damage and 2 XP. Both trail settings now give 44 damage and 1 XP and
leave the same combat RNG state.

For the combined build, we alternated revision `2f23342` and the corrected
build in old, new, new, old order. The table gives the mean of two
20-shot medians in milliseconds per action at normal playback speed.
All six differences were within 2.1% on this Mac.

| Scene | Pellets | Before | After |
| --- | ---: | ---: | ---: |
| Direct | 7 | 1.795 | 1.758 |
| Direct | 100 | 22.525 | 22.147 |
| Two retained walls | 7 | 0.502 | 0.508 |
| Two retained walls | 100 | 3.619 | 3.631 |
| HE | 7 | 7.546 | 7.615 |
| HE | 100 | 104.411 | 104.604 |

## Sanitizers

Stock OXCE calls `_battleState->getGame()` in `SavedBattleGame::getGeoscapeSave`
while New Battle is generating a squad. The battle state can still be null
at that point. The [optional startup fix](../fixes/new-battle.patch) makes
the getter static so it can read the existing shared game pointer safely.
Neither gameplay patch requires it.

With that fix applied, the combined executable passed 296 additional
launches under AddressSanitizer and UndefinedBehaviorSanitizer with no
diagnostics. These covered impact visibility and timing, normal and
forced aim, guidance, piercing, wall-break rolls, shared openings, terrain chains, large
targets, casualties and scripted training. Leak detection was disabled.

To run the full suite with the same checks, start a fresh combined source
tree as above. After applying both gameplay patches and before configuring
the build, run this from the OXCEjuice directory.

~~~sh
git -C "$src" apply --whitespace=error-all "$PWD/fixes/new-battle.patch"
~~~

Use Clang and add `-DCMAKE_CXX_FLAGS="-fsanitize=address,undefined -fno-omit-frame-pointer"`
to the CMake invocation. Build the test entry point as above and supply
that executable as the last argument to `check.py`. Set
`ASAN_OPTIONS=detect_leaks=0` and `UBSAN_OPTIONS=halt_on_error=1` for the
test run. To reproduce the original diagnostic, build stock OXCE with
the same flags and leave out the startup fix.
