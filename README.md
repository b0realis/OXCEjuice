# OXCEjuice

**Independent shotgun pellets and optional projectile piercing for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom).**

| Patch | Install it for |
| --- | --- |
| [shotgun.patch](shotgun.patch) | Separate pellet paths, mixed payloads and optional follow-through. |
| [piercing.patch](piercing.patch) | Opt-in rounds that spend power to cross units or terrain. Optionally keep pierced walls standing. [Rules and examples](PIERCING.md). |
| [Both, in either order](COMBINED.md) | Only special pellets can pierce. Each gets its own budget. [Worked wall example](COMBINED.md#one-wall-two-ways-through). |

[shotgun.patch](shotgun.patch) brings independent pellet flight from
[Oxce3D](https://github.com/b0realis/OpenXcom3D) to OXCE's isometric battlescape.
It also implements Yankes's proposal for special pellets. A mod can put a blast
or spawn effect on all pellets, just the aimed pellet, or any number in between.
The patch needs no Oxce3D files or save conversion.

**[Linux Test 4](https://github.com/b0realis/OXCEjuice/releases/tag/v8.7.1-juice-test.4)** includes both patches. In UFO, enable **Combined test** alone and take a standard rifle into New Battle. [Try firing through a wall](COMBINED.md#try-a-mixed-shell).

**Upgrading from Linux Test 2?** This source patch changes the default for
multi-pellet ammunition. Review shells with a blast radius or spawn effect before
using them in a campaign. The previous binary does not implement these rules.

**[Install either or both patches on a clean OXCE checkout](INSTALL.md)** · Linux, macOS and Windows

| Before: the blast lands the moment it is fired | After: the pellets fly, and land where their paths end |
| :---: | :---: |
| ![Unpatched OXCE: a rifle made to fire seven pellets; the target is hit the instant the shot is fired](pictures/before.png) | ![Patched: the seven pellets fly as a cluster across the desert and land round the target](pictures/after.png) |

## What the shotgun patch changes in play

All pellets leave the muzzle together. Each follows its own path and can hit
even if the aimed pellet leaves the map. A short path can finish while the rest
of the shell is still in flight. Changing playback speed or skipping the flight
preserves the order of impacts.

**What if the map changes in flight?** A door that closes in front of a
pellet can stop it. A door closing behind it cannot. Straight and arcing
pellets keep their aim roll. No new ruleset field is needed.

**Can a later pellet use a hole in a wall?** Removing cover does not extend
a pellet's planned path by default. Set `shotgunFollowThrough: true` to let
a **special** pellet on a straight path fly through a hole made by an earlier
impact. Ordinary pellets can hit new cover sooner but cannot use the hole.
Pellets arriving together cannot open a path for one another. With the
shotgun patch alone, even the pellet that breaks a wall stops there.

**Can a round leave a bullet hole without wrecking cover?** With the
[piercing patch](PIERCING.md#keep-the-wall-standing), add
`pierceKeepWalls: true` to piercing ammunition. A successful kinetic
crossing chips the wall. A beam scorches it. The wall still blocks sight
and movement, and the next round has to earn its own way through.

**What happens to a large target?** Each explosive pellet in a spread can
damage a standing unit once, even if it occupies four tiles or sticks up
through a floor. OXCE rolls damage using the strongest blast that reached it
after cover. A second pellet has its own blast. Terrain and loose items still
take damage per tile. Single-projectile weapons, grenades and secondary terrain
explosions keep their usual OXCE behaviour.

**What does a shell cost?** The weapon pays its usual ammunition and TU cost.
The aimed pellet's first hit keeps its OXCE experience, including credit
for several victims of a blast. Extra pellets and piercing continuations
share at most one more point per stat. A piercing round fired on its own
has one shared cap for all its hits.

## Shotgun rules for modders

Set **`shotgunSpecialPellets`** on the ammo. The count includes the aimed pellet.
The first N pellets in launch order are special. A miss spends its slot. A
special pellet only explodes if the ammo has a blast radius. Ordinary pellets
deal direct damage. They use the ammo's type and power unless you override them.

| Goal | Rules for a ten-pellet shell |
| --- | --- |
| All ten carry the configured effects | Omit `shotgunSpecialPellets` or set it to `-1`. Larger counts stop at ten. |
| Approximate the original OXCE aimed pellet's exclusive payload | Set `shotgunSpecialPellets: 1`. The other nine still fly and deal direct damage. |
| Three explosive pellets and seven direct-damage pellets | Set `shotgunSpecialPellets: 3` on explosive ammunition. |
| Ordinary buckshot like Oxce3D's **Shotgun pellets in flight** | Use direct damage and `shotgunSpecialPellets: 0`. No pellet passes its planned stop, explodes or spawns anything. |
| Allow special pellets to use an earlier opening | Add `shotgunFollowThrough: true`. The default is `false`. With zero special pellets it has no effect. |

On the pinned OXCE revision only direct-damage shells trace extra pellets,
and only after an aimed hit on the map. For **one explosion and no extra
hits** use `shotgunPellets: 1` on explosive ammo. For direct buckshot, setting
one special pellet approximates the old division of roles. It keeps independent
flight and the fix for missed aimed pellets. A one-pellet shell without an
override still uses OXCE's instant path.

### Optional damage for ordinary pellets

**Both settings can be omitted.** Use either on its own or set both on the
ammo. First set `shotgunSpecialPellets` below the total count. If all pellets
are special (the default), these settings have no effect.

| Ammo rule | When set | When omitted |
| --- | --- | --- |
| `shotgunNormalDamageType` | Select a standard OXCE damage type by ID (0–19). This starts from that type's own rules. | Use the ammo's full `damageType`, including its local `damageAlter` changes. |
| `shotgunNormalPower` | Set the base power per ordinary pellet. Zero is a valid base. | Use the ammo's `power`. |

OXCE still applies damage bonuses, range falloff and armour. For compatibility,
the aimed special pellet of a direct, non-piercing shell keeps OXCE's zero-distance
damage calculation. Ordinary and piercing pellets pay for the distance travelled,
including any earlier guided legs. A weapon with
`ignoreAmmoPower: true` supplies the power for both groups. If an inherited
item already sets an override, use `-1` on that field to clear it. An explicit
type ID, even the same ID as the ammo's, selects the base type without the
ammo's `damageAlter`.

Ordinary hits never trigger a blast, spawning or follow-through, even with
an area damage type. Special pellets keep the normal ammunition settings.
For example, the following shell has three HE charges at power 18 and seven
AP pellets at power 12.

### Mixed shell example

This UFO test changes the rifle clip. Use a disposable profile. Power and radius
apply to each blast, so ten full-power blasts can be much stronger than one.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 10
    shotgunSpecialPellets: 3      # Aimed pellet and two others
    shotgunFollowThrough: false   # Set true to let those three use earlier holes
    damageType: 3                 # UFO high explosive
    power: 18                     # Per HE charge
    shotgunNormalDamageType: 1    # Optional. AP for the seven ordinary hits
    shotgunNormalPower: 12        # Optional. Base power of each AP pellet
    blastRadius: 2
    hitAnimation: 0               # Blast frames in X1.PCK
    shotgunPelletHitAnimation: 26  # Direct impact frames in SMOKE.PCK
    # Optional. Each special hit tries once after the whole shell lands.
    # spawnUnit: STR_SECTOID_SOLDIER
    # spawnUnitChance: 100
```

Omit just `shotgunNormalPower` and the AP pellets start at 18. Omit just
`shotgunNormalDamageType` and they deal direct HE damage at 12. Omit both and
they deal direct HE damage at 18. The first three keep their blasts in all
four cases.

| Idea | Special pellet settings | Ordinary pellet settings |
| --- | --- | --- |
| Breaching shell | One HE charge (`damageType: 3`) | AP shot (`shotgunNormalDamageType: 1`) stops at the original wall. The next shell can use the hole. |
| Capture round | One plasma hit (`damageType: 5`) | Stun pellets (`shotgunNormalDamageType: 6`) can knock out a survivor. The plasma hit can still kill. |
| Corrosive canister | Acid (`damageType: 8`) with a small blast radius | Low-power AP fragments (`shotgunNormalDamageType: 1`) |
| Brood shell | One special pellet with `spawnUnit` | Acid droplets (`shotgunNormalDamageType: 8`). The spawn arrives after all hits. |

Unit and item spawns use OXCE's normal chance, faction and placement rules.
Each eligible impact records its own location. All the shell's damage finishes
before any of its spawns appear, so even overlapping blasts cannot hurt those
new units. The next shell in an auto burst can hit them. Other hazards and
terrain chain reactions still use OXCE's rules.

For a ready-to-play example with both patches, see the [fully commented
UFO rifle](test-mod/CombinedTest/Ruleset/combined_test.rul) and the
[wall test](COMBINED.md#try-a-mixed-shell). A pellet emerging into an empty
lane shows up to one more tile of flight after the final contact. The camera
can then return without waiting for a distant map edge.

### Sound and graphics

Use OXCE's `bulletSprite` and `hitSound` for the whole shell. These five optional
rules customize the spread. Each blast gets one large animation. A direct hit
from area ammo needs a separate small impact frame because the two effects
use different sprite sheets.

| Optional ammo rule | What it changes | If omitted |
| --- | --- | --- |
| `shotgunPelletSprite` | Trail for each extra pellet. Uses the same projectile index as `bulletSprite`. | Inherit the ammo's normal trail, then the weapon's. `-1` also restores this fallback. |
| `shotgunPelletSound` | Quiet early impacts. Use one sound ID, a list such as `[13, 19]`, or `-1` to silence them. | Use the normal impact or explosion sound. |
| `shotgunPelletVolume` | Combined volume for early sounds, from 0 to 100 percent. Zero silences them. | 50 |
| `shotgunPelletSoundLimit` | Maximum early sounds per shell, from 0 to 8. Zero disables them. | 4 |
| `shotgunPelletHitAnimation` | First frame in `SMOKE.PCK` for early hits. Set `-1` to hide early flashes. Uses the ammo's `hitAnimFrames` and `explosionSpeed`. | Use the ammo's `hitAnimation` for direct ammo. No small flash for area ammo. |

The [UFO test mod](test-mod/ShotgunTest/Ruleset/shotgun_test.rul) keeps the aimed
pellet's rifle trail and gives the other six pistol trails. Early hits use a laser
flash and up to two quiet heavy cannon sounds. The last hit looks and sounds
like a rifle hit. The flashes are visual only.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 7
    shotgunPelletSprite: 1
    shotgunPelletSound: 13
    shotgunPelletVolume: 35
    shotgunPelletSoundLimit: 2
    shotgunPelletHitAnimation: 36
```

The sprite follows the pellet from launch. Sound and flashes follow impact order.
The engine bounds volume and sound count to the ranges above. It divides the volume
at launch by the smaller of the limit and the number of extra pellets. A miss
doesn't make the remaining impacts louder. Each shell in a burst starts fresh.
The final hit uses its regular sound. OXCE resolves mod
resource offsets and underwater assets as usual. The Ufopaedia's **Stats for Nerds**
debug view shows the special count, follow-through, ordinary damage and presentation settings.

### Other OXCE controls

| Rules | Where | Effect |
| --- | --- | --- |
| `shotgunPellets` | Ammo | Total count including the aimed pellet. Use at least 2 for a moving spread. |
| `shotgunBehavior`, `shotgunSpread` | Ammo | Mode 0 reduces accuracy for successive pellets. Mode 1 groups around the aimed path. Spread defaults to 100. |
| `shotgunChoke` | Weapon | Adjusts grouping in mode 1. Defaults to 100. |
| `fireSound` | Ammo or weapon | Sound at the muzzle. Ammo takes priority. |
| `bulletSpeed` | Ammo and weapon | Adjusts travel speed for every path. |
| `hitAnimation`, `hitAnimFrames`, `explosionSpeed` | Ammo | Impact art, number of frames and animation speed. |
| `vaporColor`, `vaporDensity`, `vaporProbability` | Ammo or weapon | Underwater trails. Append `Surface` to each name for land missions. |

## Based on

OXCE **8.7.1**, commit
[`f0134ef8065799c7723953d64b565f7832bfd782`](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782)
on the `oxce-plus` branch (2026-09-29). On other revisions, check the patch before applying it.

## Quick start for OXCE developers

From a clean OXCE source tree at the revision above, with `OXCEjuice` alongside it, run
the check first. If it succeeds, apply the patch and rebuild your usual target.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/shotgun.patch
git apply --whitespace=error-all ../OXCEjuice/shotgun.patch
git diff --check
```

For piercing only, use `piercing.patch` in both commands. For both features,
repeat with the second patch before building. Keep the two new
`ProjectilePenetration` source files when copying changes.

To undo a patch, run `git apply -R ../OXCEjuice/shotgun.patch` or
`git apply -R ../OXCEjuice/piercing.patch` from OpenXcom and rebuild.
If you applied an older OXCEjuice patch, reverse it with that original patch file first.

## Try it

Copy [ShotgunTest](test-mod/ShotgunTest) to your user mods folder and enable it for UFO.
It turns a rifle clip into a seven-pellet shell for testing. Try snap shots at an alien near
the map edge with clear ground behind it. Watch how the spread changes at close range.
For a comparison, comment out the five optional lines in the test rules and restart.
Keep `shotgunPellets: 7`. Disable the test mod before returning to normal play.

## How a shell works

1. **Launch.** `createPellets` assigns roles and rolls each path once. Mode 0
   uses the original target with successively lower accuracy. Mode 1 groups
   around the aimed endpoint using the weapon's choke. The camera follows
   the hit nearest the aim point. Each trail gets its own visibility check.
2. **Schedule.** `advancePellets` orders straight shots by squared distance
   from the muzzle. For an arcing weapon, every pellet follows its own curve
   and uses the distance travelled along it. Contacts at equal distances
   check cover together, then roll damage in launch order. Playback controls
   how many groups run per tick.
3. **Check cover.** The battle counts changes to tile parts, UFO doors and
   unit occupancy. When the count changes, the scheduler checks the unflown
   part of each remaining path before choosing the next impact. This includes
   diagonal corners. Only straight special pellets with follow-through enabled
   can continue through vanished terrain when they reach it.
4. **Resolve.** `hitPellet` reads the path endpoint and full path length
   independently of the animation cursor. It calls OXCE's `TileEngine::hit`
   or `TileEngine::explode`. Sound variants and vapour use cosmetic randomness.
   One `ExplosionBState` handles casualties, weapon lowering and pending spawns
   for the shell. A fatal AP hit keeps its normal collapse animation even
   when a special pellet in that shell explodes. The next shot starts fresh.

**Why keep piercing separate?** In [pWWWa's piercing prototype](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/713bef7e3b98613d768293508ffd81d0ceebbc60/README.md#L48-L58)
a projectile can spend some of its power on a hit and keep moving. That
revision excludes shotguns. Our [optional implementation](PIERCING.md) also
supports special pellets when both patches are installed. The two rules answer
different questions. Can this round punch through its own obstacle? Can a later
pellet use a hole another pellet made? Both are off by default. See the
[combined guide](COMBINED.md) for a loadout, a wall test and a tour of the code.

Planning the spread before damage can change random-number order and results
relative to stock OXCE. The comparison below measures a specific failure at
the map edge.

## Checked against OXCE

The [four-build test suite](tests/README.md) compares stock OXCE, each
patch alone and both together. See [piercing results](PIERCING.md#what-the-tests-measure)
for the two-wall and two-unit tests.

On Apple silicon, a generated UFO battle put the target 11 tiles away on the last column.
Both builds used the same 48 seeds per mode. The aimed pellet left the map in the same
25 trials per mode. The table counts those trials in which another pellet hit the target.

| Seven-pellet shell | Stock OXCE | With this patch |
| --- | ---: | ---: |
| Standard spread, mode 0 | 0 / 25 | 11 / 25 |
| Mode 1, spread 65 and choke 80 | 0 / 25 | 10 / 25 |

In a tight seven-pellet group fired at a destructible wall, stock OXCE scored
six hits behind it. The patch scored zero for simultaneous contacts. In a wider
spread the third pellet reached the rear target only when it was special
**and** follow-through was enabled. Setting the count to two kept it blocked,
as did setting the count to three with follow-through off.
The [regression checks](tests/README.md) use actual UFO data. They also compare
combat RNG, damage, XP, burst costs, splash damage, spawns and presentation.

## Licence

GPL v3 or later, as OpenXcom (see `LICENSE.txt`).

Thanks to the OpenXcom and OpenXcom Extended teams, whose work this stands on.
