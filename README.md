# OXCEjuice

**Shotguns, piercing and blast damage for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom) 8.7.2** · Experimental 9 · Linux x86-64

[**Linux releases**](https://github.com/b0realis/OXCEjuice/releases) · [Blast settings](EXPLOSIONS.md) · [Play the demos](#try-it) · [For modders](#for-modders) · [Build from source](INSTALL.md) · [Tests](#checked-against-oxce) · [Upstream review](UPSTREAM.md) · [Credits](#with-thanks)

A shell can scatter buckshot, carry a handful of explosive pellets or punch through cover. Each pellet follows its own path. You decide which ones can explode, spawn something or keep going after a hit.

**New in Experimental 9** · Try a rocket against a tank’s front plate, then a grenade underneath it. Under **Options → Advanced → OXCE → Battlescape**, set **Blast hits** to **Unit** and **Directional explosive hits** to **Yes**. Each blast now hits the body once. A direct rocket uses the plate it strikes. The grenade still tests the underside. **Auto** and **No** keep the old behaviour.

Thanks to **Mumble** for [#3](https://github.com/b0realis/OXCEjuice/issues/3) and [#4](https://github.com/b0realis/OXCEjuice/issues/4). [See the damage calculation](EXPLOSIONS.md) or try the [UFO tank, Reaper and rocket example](examples/blast-armour.rul).

Single rounds and shotgun pellets share one impact handler on OXCE 8.7.2. Thanks to **pWWWa** for the grouped flight and piercing design, and **Mumble** for testing individual pellet effects and suggesting that repeated punctures could eventually bring down a wall.

**Try a mixed shell against thin cover.** If the aimed pellet flies off the map, the other pellets still land. Pellets arriving together meet the same wall. With follow-through enabled, a later special pellet can use a real opening.

**For upstream review** · Choose [explosions.patch](explosions.patch) for just the blast changes or [unified-projectiles.patch](unified-projectiles.patch) for all three features. Apply one file to a clean checkout. [Follow one shot through the code](UNIFIED.md#where-to-start-the-review).

**Reading a hit** · A gold ring opens around the point of impact. Sparks follow the round through the wall. A panel that holds keeps a bullet hole or beam scorch. A panel that breaks throws chips through the gap. Nearby pellets share a flash, while each hit still resolves independently. No ruleset changes are needed.

<a name="four-shots-with-the-ufo-rifle"></a>

## Five replays with the UFO rifle

The first two cases show [shotgun pellets](shotgun.patch) in flight. The last three show [piercing](piercing.patch) through brickwork. Compare a clean breach, an intact wall and a burst that does both.

[Watch the Test 7 recording of Cases 3–5 at capture speed with a close-up of both walls (MP4)](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.1-juice-test.7/OXCEjuice-8.7.1-test7-cases-3-4-5.mp4). The individual replays below slow down the impacts.

### 1. Classic shotgun · Oxce3D style

<p>
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/classic-buckshot.png">
  <img src="pictures/classic-buckshot.gif" alt="Seven red trails fan out across a jungle clearing. A pellet strikes the ground before another hits the Sectoid.">
</picture>
</p>

Watch the ground just short of the Sectoid. One pellet lands while the others are still flying. All seven stop at their first impact. In this shot, only one hits the Sectoid.

[MP4 replay](https://raw.githubusercontent.com/b0realis/OXCEjuice/main/pictures/classic-buckshot.mp4) · [Still frame](pictures/classic-buckshot.png) · [Config (.rul)](examples/classic-buckshot.rul)

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 7
    shotgunSpecialPellets: 0
    damageType: 1
    power: 12
```

### 2. Explosive shotgun · five HE pellets

<p>
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/explosive-shot.png">
  <img src="pictures/explosive-shot.gif" alt="The first blast kicks up sand in front of a Reaper. More explosions overlap around its feet.">
</picture>
</p>

The first blast kicks up sand in front of the Reaper. All five pellets explode, but only three blasts reach it. Each pellet carries its own high-explosive charge with a two-tile radius.

[MP4 replay](https://raw.githubusercontent.com/b0realis/OXCEjuice/main/pictures/explosive-shot.mp4) · [Still frame](pictures/explosive-shot.png) · [Config (.rul)](examples/explosive-shot.rul)

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 5
    shotgunSpecialPellets: 5
    damageType: 3
    power: 24
    blastRadius: 2
    hitAnimation: 0
```

### 3. Classic penetration · breach both walls

<p>
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/ap-breach.png">
  <img src="pictures/ap-breach.gif" alt="One armour-piercing round knocks a panel out of each brick wall and hits the Sectoid beyond.">
</picture>
</p>

One armour-piercing (AP) round opens two gaps and costs the Sectoid **19 HP**. Watch the brick chips fall as the round flies on. The next shot has a clear path. With `pierceKeepWalls: false`, the usual terrain damage rules decide which panels break.

[MP4 replay](https://raw.githubusercontent.com/b0realis/OXCEjuice/main/pictures/ap-breach.mp4) · [Still frame](pictures/ap-breach.png) · [Config (.rul)](examples/ap-breach.rul)

```yaml
items:
  - type: STR_RIFLE_CLIP
    damageType: 1
    power: 40
    pierceType: 1
    pierceKeepWalls: false
    damageAlter:
      RandomType: 3
      ToTile: 1.0
```

### 4. Piercing AP · keep both walls standing

<p>
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/ap-puncture.png">
  <img src="pictures/ap-puncture.gif" alt="Sparks flash on both brick walls. The round hits the same Sectoid and leaves two small impact marks in the intact walls.">
</picture>
</p>

Watch the **gold ring** open around each bullet hole. A spray of sparks follows the round out the other side. Same shot, same **19 HP** lost. Only `pierceKeepWalls` changed. The marks stay on the brickwork, and both panels still block sight and movement. The next round has to pierce them again.

[MP4 replay](https://raw.githubusercontent.com/b0realis/OXCEjuice/main/pictures/ap-puncture.mp4) · [Still frame](pictures/ap-puncture.png) · [Config (.rul)](examples/ap-puncture.rul)

```yaml
items:
  - type: STR_RIFLE_CLIP
    damageType: 1
    power: 40
    pierceType: 1
    pierceKeepWalls: true
    damageAlter:
      RandomType: 3
      ToTile: 1.0
```

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/ap-puncture-detail.png">
  <img src="pictures/ap-puncture-detail.gif" alt="Slow close-up of the two flashes. The bullet passes through and the first mark stays on the brickwork.">
</picture>

*The same shot up close, slowed down.* [Replay both wall strikes](pictures/ap-puncture-detail.gif)

**Why the same damage?** Both tests fix the damage roll with `RandomType: 3`. Each wall has 10 armour. With `ToTile: 1.0`, the round spends 10 power crossing each panel, even when the wall stays up. That leaves 20 power to hit the Sectoid before armour. [How piercing works](PIERCING.md#rules)

<a name="three-rounds-through-two-walls"></a>

### 5. Piercing AP with a chance to break walls

<p>
<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/ap-break-chance.png">
  <img src="pictures/ap-break-chance.gif" alt="A rifle burst hits a Reaper behind two brick walls. The first shot leaves both panels standing, the second opens the near wall and the third opens the far wall.">
</picture>
</p>

**Three rounds through two walls.** Each eligible wall hit has a 20% chance to try a breach. In this burst all three rounds hit the Reaper. The first round leaves two marks. The second knocks out the near panel. The third travels through that gap and breaks the far panel.

[Watch the burst (MP4)](https://raw.githubusercontent.com/b0realis/OXCEjuice/main/pictures/ap-break-chance.mp4) · [Still frame](pictures/ap-break-chance.png) · [Rifle and clip (.rul)](examples/ap-break-chance.rul)

**Try it in Experimental 9.** Enable **Wall break test** alone in UFO. Equip a rifle, hold **Ctrl** to aim beyond two thin walls and fire an auto burst. Keep friendlies clear of the far side.

#### Wall break rifle configuration

These are the exact UFO rifle and clip rules used in the replay. Each round in the burst gets its own chance at each wall. For normal rifle accuracy and damage rolls, omit `accuracyAuto` and `RandomType`.

```yaml
# UFO rifle demonstration. Use this file on its own with the piercing patch.
items:
  - type: STR_RIFLE
    accuracyAuto: 500      # Tight group for the wall comparison. Omit for normal aim.
  - type: STR_RIFLE_CLIP
    damageType: 1          # AP
    power: 40
    pierceType: 1          # Kinetic. Each panel costs penetration power.
    pierceKeepWalls: true
    pierceWallBreakChance: 20  # Each eligible contact can try normal destruction.
    damageAlter:
      RandomType: 3        # Fixed damage isolates the chance roll.
      ToTile: 1.0
```

The rifle rolls **once per eligible wall contact**. It has a 20% chance to try breaking the panel with normal OXCE terrain damage. The other 80% of the time it tries to punch through and leave a mark. Both outcomes require enough power to overcome the armour. A round hitting two panels gets a separate roll at each.

<details>
<summary>Wall settings and the odds over several shots</summary>

The replay shows one possible outcome. The wall never loses armour from a puncture. If every hit can break the same panel, the chance of a breach by the third hit is **48.8%**, by the fifth **67.2%** and by the tenth **89.3%**. Each new attempt still has the same 20% chance.

| Try this on ammo with piercing enabled | What happens at a qualifying wall |
| --- | --- |
| `pierceKeepWalls: false` (default) | OXCE handles terrain damage normally. The chance setting has no effect. |
| `pierceKeepWalls: true`, chance omitted or `0` | Keep the wall intact on a successful crossing. A bullet chips it and a beam scorches it. |
| `pierceKeepWalls: true`, chance `1`–`99` | Give each eligible contact a chance to break the panel. Try `20` for the rifle above or `60` for a heavy autocannon. |
| `pierceKeepWalls: true`, chance `100` | Always try normal destruction on eligible contacts. A weak shot can still stop. |

Omitted fields inherit from the parent rule. Set the chance to `0` to cancel an inherited value. [Eligible walls, damage checks and more examples](PIERCING.md#give-a-wall-a-chance-to-break)

</details>

## Try it

Use the Experimental 9 AppImage or Linux archive, or [build from source](INSTALL.md). Both packages contain classic isometric OXCE 8.7.2 built with the unified patch. Supply your own **UFO** or **TFTD** data. The rifle demos use **UFO**.

1. Make the AppImage executable and launch it, or unpack the archive and run `play.sh`. The launcher looks for the original game in common OpenXcom and Steam locations.
2. In **UFO → Mods**, enable **one** demo and apply. All four change the rifle clip. They start disabled.
3. Start **New Battle** with a rifle. Save before firing so you can replay the shot after editing the rules.

### Bundled demos

| Enable one | What to watch for |
| --- | --- |
| **[Wall break test](examples/ap-break-chance.rul)** | Fire through thin brick. A chipped panel still counts as cover. A missing panel leaves a clear path. |
| **[Shotgun test](test-mod/ShotgunTest)** | Aim near the map edge. Other pellets can still hit if the aimed pellet flies off the map. |
| **[Piercing test](PIERCING.md#try-it-in-ufo)** | Line up two targets. Check how much power the round has left after hitting the first. |
| **[Combined test](test-mod/CombinedTest)** | Fire three AP penetrators and seven stun pellets at the same wall. Only the AP pellets can cross it. |

### Test profile

Experimental 9 uses `~/.local/share/oxcejuice/8.7.2-test9/` or `$XDG_DATA_HOME/oxcejuice/8.7.2-test9/`. If the launcher misses your data, put the original game folders under `UFO/` or `TFTD/` there. Your regular campaigns and earlier test profiles stay separate. The launcher prints the test number and commit. The game menu shows the upstream OXCE version.

## For modders

**Large targets.** In Unit mode, OXCE picks the strongest exposure, then subtracts armour once. Set `blastDamageModifier` on a unit and `blastVsLargeModifier` on the damage item to adjust HP loss. Both default to 1. In Mumble’s example, 50 damage minus 30 armour leaves 20. A Reaper with ×2 vulnerability and a grenade with ×2 effectiveness produce **80 HP loss**. The damage scripts still have the final say. [Settings, defaults and examples](EXPLOSIONS.md#mod-rules)

**Try a recipe.** In the [test profile](#test-profile), back up `mods/ShotgunTest/Ruleset/shotgun_test.rul` outside the mod. Replace the original file with **one** example from the table. Enable only **Shotgun test** and restart. The five files also ship in `usr/share/doc/oxcejuice/examples/` in the Linux archive.

| I want to make… | Start with | First change to try |
| --- | --- | --- |
| Ordinary buckshot | [Seven pellets](examples/classic-buckshot.rul) | Keep `shotgunSpecialPellets: 0` and tune the power **per pellet**. |
| A shell with one HE charge | [Five HE pellets](examples/explosive-shot.rul) | Set `shotgunSpecialPellets: 1`. The other four deal direct damage. |
| A round that opens cover | [AP breach](examples/ap-breach.rul) | Set `pierceType: 1` and let normal terrain damage decide what breaks. |
| A beam that leaves scorch marks | [Intact walls](examples/ap-puncture.rul) | Switch `pierceType` to `2`. Keep `pierceKeepWalls: true`. |
| A rifle that sometimes breaches | [Rifle configuration](#wall-break-rifle-configuration) · [File](examples/ap-break-chance.rul) | Compare `pierceWallBreakChance` at `0`, `20` and `100` on the same panel. |

**Adapt it to your mod.** Use the ammo ID in place of `STR_RIFLE_CLIP`. A self-powered weapon takes the ammo fields itself. Put `shotgunChoke` on the weapon. The wall demo raises `accuracyAuto` and fixes the damage roll to isolate the chance setting. Leave those test overrides out to keep your weapon’s usual accuracy and damage rolls.

**Before porting an existing mod**, check explosive and spawning ammo. Unless a parent sets a different count, **all pellets are special**. Use `shotgunSpecialPellets: 1` for one payload plus direct hits, or `shotgunPellets: 1` for one projectile with no extras. Piercing and follow-through both default to off.

[Pellet roles](#shotgun-rules-for-modders) · [Mixed payloads](#mixed-shell-example) · [Damage overrides](#optional-damage-for-ordinary-pellets) · [Sounds and effects](#sound-and-graphics) · [Spread and choke](#other-oxce-controls) · [Piercing rules](PIERCING.md#rules) · [Both features](COMBINED.md)

**Test one change at a time.** Compare an open lane with a thin wall, then replay at normal speed and with flight skipped. Check the target behind the wall as well as the wall itself. The Ufopaedia's **Stats for Nerds** view shows the loaded rules. Restore your backup or disable the demos before playing a campaign.

<details>
<summary>Why did my round stop at the wall?</summary>

- **Check the build.** The [piercing patch](PIERCING.md) handles single rounds. For piercing shotgun pellets use [both independent patches](COMBINED.md) or the [unified patch alone](UNIFIED.md).
- **Check the pellet.** AP is a damage type. To continue after impact, a pellet also needs special status and `pierceType: 1` or `2`. Ordinary pellets stop even if they destroy the panel.
- **Check the budget.** At `ToTile: 1.0`, crossing a 10-armour panel costs 10 power. A projectile with exactly 10 left cannot continue. A higher `piercePowerCap` alone cannot make weak terrain damage beat armour.
- **Check the opening.** A chip or scorch leaves solid cover. `shotgunFollowThrough: true` only lets a later straight special pellet use a real gap. Pellets arriving together still encounter the same cover.

</details>

## What the shotgun patch changes in play

![A seven-pellet spread crossing a jungle clearing toward a Sectoid. Several trails pass above the target.](pictures/seven-pellets.png)

*Seven pellets in flight.* Watch the red trails spread apart. The dark dots underneath are their shadows. [Watch the shot in slow motion](pictures/seven-pellets.gif)

All pellets leave the muzzle together. Each follows its own path. A nearby pellet can hit cover while the others are still flying. Even if the aimed pellet leaves the map, the rest can hit. Skipping the flight or changing playback speed preserves the order of impacts.

The weapon spends one round per shell and the usual time units for the action. Each shell in a burst sees what the previous one did to the map.

## What gets through a wall?

**Piercing** lets a projectile carry on after its own hit if it has enough power left. **Follow-through** lets a later special pellet use a real opening made earlier in the same shell. Both features are off by default.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/through-cover.png">
  <img src="pictures/through-cover.gif" alt="The first panel takes several hits. Three pellets travel on through a second panel. Both walls remain standing.">
</picture>

*One shell, two walls, three hits.* In this slowed replay, seven stun pellets stop at the first wall. Three armour-piercing pellets cross both panels and hit the Sectoid. [Watch the mixed shot](pictures/through-cover.gif) · [Exact rifle settings](test-mod/CombinedTest/Ruleset/combined_test.rul)

| Kinetic | Beam | Breach |
| :---: | :---: | :---: |
| [![Chipped edge of a kinetic impact on brick](pictures/kinetic.png)](pictures/kinetic.png) | [![A beam leaves a darker rim on the same panel](pictures/beam.png)](pictures/beam.png) | [![A gap where the struck panel was destroyed](pictures/breach.png)](pictures/breach.png) |

*The first wall after the shot, magnified.* With `pierceKeepWalls: true`, a kinetic hit chips the brick and a beam scorches it. Switching wall preservation off lets this round break the panel. [Compare the rules](COMBINED.md#one-wall-two-ways-through)

- **A mark leaves the wall solid.** It still blocks movement and sight. Each subsequent projectile has to pay its own way through. Chips and scorches survive saving and loading.
- **A breach leaves a gap.** With `shotgunFollowThrough: true`, a later special pellet on a straight path can use it. Pellets arriving together see the same wall. Ordinary pellets stop at their original obstruction or sooner.
- **New cover matters.** A door closing ahead of a round can stop it. A door closing behind it cannot.

Wall preservation applies to [ordinary wall panels](PIERCING.md#keep-the-wall-standing). Doors, floors, mission objectives and explosive scenery keep their regular behaviour. A separate blast or an ordinary pellet can still bring the wall down.

For **units**, a round must cause HP loss and have enough power to cross the body and armour. A survivor can still be pierced. [How OXCEjuice calculates the cost](PIERCING.md#rules)

## Shotgun rules for modders

`shotgunPellets` sets the total. `shotgunSpecialPellets` decides how many get the ammo's full effects, including blasts, spawning and optional piercing. Ordinary pellets deal direct damage.

> In the [40K Arbites incendiary test](tests/README.md#40k-incendiary-ammunition), six pellets can deliver six blasts. Setting `shotgunSpecialPellets: 1` leaves one blast and up to five direct hits.

| `shotgunSpecialPellets` | On a ten-pellet shell |
| --- | --- |
| Omitted | Inherit the parent count. With no override, all ten are special. |
| `0` | All ten are ordinary. No piercing, blasts, spawns, follow-through or wall-break rolls. |
| `1` | Only the aimed pellet carries the payload. The other nine still fly. |
| `3` | The aimed pellet and two others carry the payload. Seven deal direct damage. |
| `N` | The first N pellets, including the aimed one, up to the total count. |
| `-1` | All ten are special. Use this to reset an inherited count. |

The game assigns roles **at launch**. If the aimed pellet flies off the map, its payload goes with it. Another pellet cannot take its place.

### Which pellets can pierce?

In either combined build, only special pellets can pierce. Set `pierceType: 1` for kinetic rounds or `2` for beams. Each special pellet has its own power budget. Leave `pierceType` at `0` to disable piercing for this ammo.

For example, with `shotgunPellets: 10`, `shotgunSpecialPellets: 3` and `pierceType: 1`, only three pellets can pierce. If you also use the [20% wall rule](#5-piercing-ap-with-a-chance-to-break-walls), each of those three gets its own chance at each eligible wall. **Want just buckshot?** Set the special count to zero.

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 10
    shotgunSpecialPellets: 0   # All ten fly and deal direct damage. None can pierce.
    damageType: 1              # AP damage alone does not grant piercing.
    power: 12
```

An ordinary pellet can **break** a wall with direct damage but **stops** there. It can fly through a gap already open when the shell was fired. Only a later straight special pellet with `shotgunFollowThrough: true` can use a new opening made earlier in the same shell. A puncture mark leaves no opening.

For **one conventional round**, set `shotgunPellets: 0`. That round uses `pierceType` directly. The special count only applies to shells with pellets. [Compare the combinations](COMBINED.md#one-wall-two-ways-through)

### Mixed shell example

| In flight | At impact |
| :---: | :---: |
| ![A spread of red projectiles closing on a Reaper in the desert](pictures/mixed-flight.png) | ![Overlapping high-explosive blasts and small direct-hit flashes around the Reaper](pictures/mixed-impact.png) |

*Three HE charges and seven AP pellets.* The large flashes come from the explosive pellets. The smaller flashes are direct hits. [Watch the slowed replay](pictures/mixed-shell.gif)

This clip needs only the shotgun patch. To try it, replace the contents of `mods/ShotgunTest/Ruleset/shotgun_test.rul` in the test profile and restart with **Shotgun test** enabled.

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

The clip gives each HE charge its own blast. In Auto or Unit mode, each pellet blast damages a standing unit once using the strongest exposure that reaches it, even for a four-tile Reaper. Terrain and loose items still take damage per tile.

If you enable spawning, OXCE resolves the whole shell's damage before placing its new units or items. A hatchling is safe from the shell that spawned it. The next shell in an auto burst can hit it.

For the [piercing and stun replay](#what-gets-through-a-wall), see the [fully commented clip](test-mod/CombinedTest/Ruleset/combined_test.rul). Each of the three penetrators starts with its own power budget.

### Optional damage for ordinary pellets

Omit both fields to inherit the ammo's damage and power. In the example above, omitting only `shotgunNormalPower` gives the AP pellets power 18. Omitting only `shotgunNormalDamageType` gives them direct HE damage at power 12. Neither change adds blasts.

<details>
<summary>Damage types, inheritance, range and four more shell ideas</summary>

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

| Idea | Special pellet settings | Ordinary pellet settings |
| --- | --- | --- |
| Breaching shell | One HE charge (`damageType: 3`) | AP shot (`shotgunNormalDamageType: 1`) stops at the original wall. The next shell can use the hole. |
| Capture round | One plasma hit (`damageType: 5`) | Stun pellets (`shotgunNormalDamageType: 6`) can knock out a survivor. The plasma hit can still kill. |
| Corrosive canister | Acid (`damageType: 8`) with a small blast radius | Low-power AP fragments (`shotgunNormalDamageType: 1`) |
| Brood shell | One special pellet with `spawnUnit` | Acid droplets (`shotgunNormalDamageType: 8`). The spawn arrives after all hits. |

</details>

### Sound and graphics

The [seven-pellet UFO demo](test-mod/ShotgunTest/Ruleset/shotgun_test.rul) keeps the aimed rifle trail and gives the other six pellets pistol trails. Early impacts get a laser flash and up to two quiet heavy cannon sounds. The last impact keeps the rifle effect.

<details>
<summary>Trail, sound, volume, sound limit and hit animation settings</summary>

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

</details>

### Other OXCE controls

<details>
<summary>Pellet count, spread, choke, fire sound, speed and vapour trails</summary>

| Rules | Where | Effect |
| --- | --- | --- |
| `shotgunPellets` | Ammo | Total count including the aimed pellet. Use 0 for a normal round or at least 2 for a spread. The shotgun patch rejects counts outside 0–4,096 when loading the rules. |
| `shotgunBehavior`, `shotgunSpread` | Ammo | Mode 0 reduces accuracy for successive pellets. Mode 1 groups around the aimed path. Spread defaults to 100. |
| `shotgunChoke` | Weapon | Adjusts grouping in mode 1. Defaults to 100. |
| `fireSound` | Ammo or weapon | Sound at the muzzle. Ammo takes priority. |
| `bulletSpeed` | Ammo and weapon | Adjusts travel speed for every path. |
| `hitAnimation`, `hitAnimFrames`, `explosionSpeed` | Ammo | Impact art, number of frames and animation speed. |
| `vaporColor`, `vaporDensity`, `vaporProbability` | Ammo or weapon | Underwater trails. Append `Surface` to each name for land missions. |

</details>

## Quick start for OXCE developers

Experimental 9 uses [OXCE 8.7.2 at `b98e252`](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962). The unified patch also works on [8.7.1 at `f0134ef`](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782). Use a clean checkout for each variant.

| Source | What it adds |
| --- | --- |
| [`shotgun.patch`](shotgun.patch) | Independent pellet flight, mixed payloads, follow-through and presentation controls. |
| [`piercing.patch`](piercing.patch) | Optional piercing through units and terrain, power costs, entry and exit sparks, wall marks and a chance to breach. |
| [Both independent patches](COMBINED.md) | Special pellets can pierce independently. Either patch can be applied or removed first. |
| [`explosions.patch`](explosions.patch) | [Blast options and large-unit damage](EXPLOSIONS.md) on stock OXCE. Apply alone. |
| [`unified-projectiles.patch`](unified-projectiles.patch) | Shared projectile processing with shotgun, piercing and explosion support. Use this file alone on a clean checkout. |

To test the **unified version**, follow the [single-patch instructions](UNIFIED.md#apply-and-inspect). For **shotgun and piercing only**, run the commands below from clean OXCE with `OXCEjuice` alongside it. Omit the pair for any feature you don't need.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/shotgun.patch
git apply --whitespace=error-all ../OXCEjuice/shotgun.patch

git apply --check --whitespace=error-all ../OXCEjuice/piercing.patch
git apply --whitespace=error-all ../OXCEjuice/piercing.patch
git diff --check
```

Rebuild once. Keep both new `ProjectilePenetration` source files if you copy changes by hand. To upgrade an older patch, [reverse the old version](INSTALL.md#5-undo-the-patch) using its original file first.

### How a shell works

<details>
<summary>Launch, contact timing, changing cover, damage and experience</summary>

1. **Launch.** `addShell` assigns roles and rolls each path once. Mode 0
   uses the original target with successively lower accuracy. Mode 1 groups
   around the aimed endpoint using the weapon's choke. The camera follows
   the hit nearest the aim point. Each trail gets its own visibility check.
2. **Schedule.** `advanceVolley` orders straight shots by squared distance
   from the muzzle. For an arcing weapon, every pellet follows its own curve
   and uses the distance travelled along it. Contacts at equal distances
   check cover together, then roll damage in launch order. Playback controls
   how many groups run per tick.
3. **Check cover.** The battle counts changes to tile parts, UFO doors and
   unit occupancy. When the count changes, the scheduler checks the unflown
   part of each remaining path before choosing the next impact. This includes
   diagonal corners. Only straight special pellets with follow-through enabled
   can continue through vanished terrain when they reach it.
4. **Resolve.** `resolveContact` uses each pellet’s contact and travelled distance. It calls OXCE's `TileEngine::hit`
   or `TileEngine::explode`. Sound variants and vapour use cosmetic randomness.
   One `ExplosionBState` handles casualties, weapon lowering and pending spawns
   for the shell. A fatal AP hit keeps its normal collapse animation even
   when a special pellet in that shell explodes. The next shot starts fresh.

The aimed pellet's first hit keeps the normal OXCE experience, including credit for several victims of a blast. Extra pellets and piercing continuations share at most one more XP per stat. A piercing round fired on its own has one shared cap for all its hits.

On the tested stock revision only direct-damage shells trace extra pellets, and only after an aimed hit on the map. For **one explosion and no extra hits**, use `shotgunPellets: 1` on explosive ammo. For direct buckshot, one special pellet approximates the old division of roles while retaining independent paths. A one-pellet shell without an override still uses OXCE's instant path.

</details>

## Checked against OXCE

The [blast suite](tests/README.md#blast-tests) uses real New Battle units to check direct hits from four sides, a grenade beneath a large body, near misses, scripted damage, shooter spotting and skipped shots.

The [regression suite](tests/README.md) compares stock OXCE, shotgun only, piercing only and the unified build. It checks 3,246 firing actions across 796 launches, including Ctrl fire, impact visibility, guided shots and skipped playback. A separate [mod check](tests/README.md#mod-checks) compares scripted and unscripted damage in X-Piratez, The X-Com Files, 40K and Final Mod Pack. See the [timings](tests/README.md#performance) for drawing and simulation costs.

The replays above use controlled firing lanes in UFO battles. For these captures the test makes both sides of the wall visible. In play, sparks appear only where your squad can see.

**When the aimed pellet misses the map, can another still hit?** A target stood 11 tiles away on the last column. Of 48 matched trials per spread mode, the aimed pellet left the map in 25. Here are the hits another pellet scored in those 25 trials.

| Seven-pellet shell | Stock OXCE | Shotgun patch |
| --- | ---: | ---: |
| Standard spread | 0 / 25 | 11 / 25 |
| Grouped, spread 65 and choke 80 | 0 / 25 | 10 / 25 |

**Can simultaneous pellets tunnel through a wall?** In one tight seven-pellet group, stock OXCE scored six hits behind a destructible wall. The shotgun patch scored zero. In a staggered spread, the third pellet used the opening only when it was special and follow-through was on.

[Two-wall and two-unit results](PIERCING.md#what-the-tests-measure) · [Combined wall tests](COMBINED.md#one-wall-two-ways-through) · [Original stock frames](pictures/before.png) · [Original patched frames](pictures/after.png)

## With thanks

**Yankes**, thank you for taking the shotgun behaviour apart with us and proposing the special-pellet count. Being able to give three pellets out of ten a payload comes directly from that suggestion.

**Mumble** ([mumble on the forum](https://openxcom.org/forum/index.php?topic=13299.0) · [mumblezmumblez on GitHub](https://github.com/mumblezmumblez)), thank you for starting the discussion, testing the builds and pushing for individual pellet effects. Your idea that repeated hits could bring down a pierced wall led to `pierceWallBreakChance`. The sounds, trails and impact flashes owe a great deal to your feedback.

**[pWWWa](https://github.com/pwwwa)**, thank you for sharing your [original piercing implementation and rules](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/713bef7e3b98613d768293508ffd81d0ceebbc60/README.md#L48-L70). Your work on carrying a projectile through a hit with power to spare is the basis for this patch. OXCEjuice extends that approach to individual shotgun pellets. Your [grouped flight loop](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/ProjectileFlyBState.cpp#L1246) also inspired the single owner and shared contact processing in the [unified patch](UNIFIED.md).

Thanks to the **OpenXcom** and **OpenXcom Extended** teams for the engine, and to everyone who shared saves and tested shots. Independent pellet flight came to this project from [OpenXcom3D (Oxce3D)](https://github.com/b0realis/OpenXcom3D).

## Licence

[GPL v3 or later](LICENSE.txt), as OpenXcom.
