# OXCEjuice

**Independent shotgun pellets and optional projectile piercing for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom).**

[**Download Linux Test 5**](https://github.com/b0realis/OXCEjuice/releases/tag/v8.7.1-juice-test.5) · [Try the examples](#try-it) · [Build guide](INSTALL.md) · [Shotguns](#shotgun-rules-for-modders) · [Piercing](PIERCING.md) · [Tests](#checked-against-oxce) · [Upstream review](UPSTREAM.md) · [Credits](#with-thanks)

## Four shots with the UFO rifle

Each slow-motion replay shows **one round** fired from the same rifle. The first pair demonstrates [shotgun.patch](shotgun.patch) and the second shows [piercing.patch](piercing.patch). [Linux Test 5](#try-it) includes both. The wall replays show the newer flashes on `main`. Test 5 has the earlier, smaller sparks.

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

One armour-piercing (AP) round knocks chips from both walls and costs the Sectoid **19 HP**. The next shot has a clear path. With `pierceKeepWalls: false`, the usual terrain damage rules decide which panels break.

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

Watch for a **gold flash** where the round enters each wall, then a smaller spray on the far side. Same shot, same **19 HP** lost. Only `pierceKeepWalls` changed. The marks stay on the brickwork, but both panels still block sight and movement. The next round has to pierce them again.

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

## Try it

[Linux Test 5](https://github.com/b0realis/OXCEjuice/releases/tag/v8.7.1-juice-test.5) is the full **OXCE 8.7.1** game for Linux x86-64 with both patches built in. It uses a separate test profile. You need your own original game data. The rifle demos use **UFO**.

1. Make the [AppImage](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.1-juice-test.5/OXCEjuice-8.7.1-test5-linux-x86_64.AppImage) executable and launch it, or unpack the [Linux archive](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.1-juice-test.5/OXCEjuice-8.7.1-test5-linux-x86_64.tar.gz) and run `play.sh`.
2. In **UFO → Mods**, enable **Shotgun test** only, apply and quit. The three bundled demos all change the same clip.
3. Find `ShotgunTest/Ruleset/shotgun_test.rul` in your [test profile](#test-profile). Back it up outside the mod folder, then replace its entire contents with **one** block above. Use the same file for the single AP rounds.
4. Restart and take a standard rifle into **New Battle**. For the wall comparison, save before firing. Hold **Ctrl** and aim beyond two thin walls. Have a spotter watch the far side. Change only `pierceKeepWalls`, restart and reload the save.

### Test profile

The launcher keeps your edits in `~/.local/share/oxcejuice/8.7.1-test5/mods/`. If you set `XDG_DATA_HOME`, use it in place of `~/.local/share`. Restore your backup to return to the original demo. Disable the demos before returning to regular play.

### Bundled demos

| Demo | Try this |
| --- | --- |
| **[Combined test](test-mod/CombinedTest)** | Fire [three AP pellets and seven stun pellets](#what-gets-through-a-wall) through the same firing lane. |
| **[Shotgun test](test-mod/ShotgunTest)** | Fire seven pellets at a target near the map edge. Watch where the rest go if the aimed pellet misses. |
| **[Piercing test](PIERCING.md#try-it-in-ufo)** | Line up two targets. Fire a single round through the nearer one. Keep friendlies clear of the far side. |

**Building on Windows, macOS or Linux?** Follow the [installation guide](INSTALL.md). These are C++ patches. The demo rules need a patched executable. No OpenXcom3D installation is required.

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

> **Check existing explosive and spawning ammo before starting a campaign.** Unless a parent rule sets a count, **every pellet is special by default**. A ten-pellet HE shell can produce ten explosions.
>
> The [40K Arbites incendiary test](tests/README.md#40k-incendiary-ammunition) shows why the two counts matter. With six pellets, setting `shotgunSpecialPellets: 1` leaves five direct hits possible. For the stock single blast with no extras, set `shotgunPellets: 1`.

| `shotgunSpecialPellets` | On a ten-pellet shell |
| --- | --- |
| `0` | Ten direct hits at most. No piercing, blasts, spawns or follow-through. |
| `1` | Only the aimed pellet carries the payload. The other nine still fly. |
| `3` | The aimed pellet and two others carry the payload. Seven deal direct damage. |
| `-1` | All ten are special. Use this to reset an inherited count. |

The game assigns roles **at launch**. If the aimed pellet flies off the map, its payload goes with it. Another pellet cannot take its place.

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

The clip gives each HE charge its own blast. Each blast damages a standing unit once using the strongest exposure that reaches it, even for a four-tile Reaper. Terrain and loose items still take damage per tile.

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

These patches target **OpenXcom Extended 8.7.1**, [`oxce-plus` at `f0134ef`](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782). Check the patches first on any other revision.

| Source | What it adds |
| --- | --- |
| [`shotgun.patch`](shotgun.patch) | Independent pellet flight, mixed payloads, follow-through and presentation controls. |
| [`piercing.patch`](piercing.patch) | Optional piercing through units and terrain, power costs, entry and exit sparks, and wall marks. |
| [Both patches](COMBINED.md) | Special pellets can pierce independently. Either patch can be applied or removed first. |

From the clean **OXCE** checkout, with `OXCEjuice` alongside it, check and apply the patches you want. Omit the corresponding pair of commands for any patch you don't need.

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

The aimed pellet's first hit keeps the normal OXCE experience, including credit for several victims of a blast. Extra pellets and piercing continuations share at most one more XP per stat. A piercing round fired on its own has one shared cap for all its hits.

On the tested stock revision only direct-damage shells trace extra pellets, and only after an aimed hit on the map. For **one explosion and no extra hits**, use `shotgunPellets: 1` on explosive ammo. For direct buckshot, one special pellet approximates the old division of roles while retaining independent paths. A one-pellet shell without an override still uses OXCE's instant path.

</details>

## Checked against OXCE

The [regression suite](tests/README.md) covers stock OXCE, each patch alone and both together. It checks 3,178 firing actions across 728 launches, including Ctrl fire, impact visibility, guided shots and skipped playback. A separate [mod check](tests/README.md#mod-checks) compares scripted and unscripted damage in X-Piratez, The X-Com Files, 40K and Final Mod Pack. See the [timings](tests/README.md#performance) for drawing and simulation costs.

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

**Mumbles** ([mumble on the forum](https://openxcom.org/forum/index.php?topic=13299.0) · [mumblezmumblez on GitHub](https://github.com/mumblezmumblez)), thank you for starting the discussion, testing the builds and pushing for individual pellet effects. The sounds, trails and impact flashes owe a great deal to your feedback.

**[pWWWa](https://github.com/pwwwa)**, thank you for sharing your [original piercing implementation and rules](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/713bef7e3b98613d768293508ffd81d0ceebbc60/README.md#L48-L70). Your work on carrying a projectile through a hit with power to spare is the basis for this patch. OXCEjuice extends that approach to individual shotgun pellets.

Thanks to the **OpenXcom** and **OpenXcom Extended** teams for the engine, and to everyone who shared saves and tested shots. Independent pellet flight came to this project from [OpenXcom3D (Oxce3D)](https://github.com/b0realis/OpenXcom3D).

## Licence

[GPL v3 or later](LICENSE.txt), as OpenXcom.
