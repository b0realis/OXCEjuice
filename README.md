# OXCEjuice

**Shotguns, piercing and blast damage for [OpenXcom Extended](https://github.com/MeridianOXC/OpenXcom) 8.7.2** · Experimental 9

[**Play**](#try-it) · [Five replays with configs](#five-replays-with-the-ufo-rifle) · [**Modding guide**](MODDING.md) · [**Developer walkthrough**](UNIFIED.md) · [Tests](#checked-against-oxce) · [For upstream review](UPSTREAM.md) · [Credits](#with-thanks)

**Ten pellets leave the muzzle. Seven stop at the wall. Three keep going.** You decide which pellets carry a payload, whether the wall survives and which armour plate takes an explosive hit.

<picture>
  <source media="(prefers-reduced-motion: reduce)" srcset="pictures/through-cover.png">
  <img src="pictures/through-cover.gif" alt="The first panel takes several hits. Three pellets travel on through a second panel. Both walls remain standing.">
</picture>

*One shell, two walls, three hits.* The seven stun pellets stop at the first panel. Three armour-piercing pellets cross both and hit the Sectoid. [Watch the mixed shot](pictures/through-cover.gif) · [Exact rifle settings](test-mod/CombinedTest/Ruleset/combined_test.rul)

| Choose your build | Downloads | Views |
| --- | --- | --- |
| [**OXCEjuice Experimental 9**](https://github.com/b0realis/OXCEjuice/releases/tag/v8.7.2-juice-test.9) · this project | Linux x86-64 [AppImage](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.2-juice-test.9/OXCEjuice-8.7.2-test9-linux-x86_64.AppImage) or [archive](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.2-juice-test.9/OXCEjuice-8.7.2-test9-linux-x86_64.tar.gz) · [Checksums](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.2-juice-test.9/SHA256SUMS) | Classic ISO |
| [**OXCE3D 1.21 · Juice Experimental 2**](https://github.com/b0realis/OXCE3D/releases/tag/v1.21-juice-experimental.2) · separate fork | Windows, macOS, Linux and Steam Deck · [3D notes](OXCE3D-COMPATIBILITY.md) | Classic ISO, 3DIso and first person |

Both builds need your own UFO or TFTD data. Test with **New Battle** or a copy of your campaign. The classic Linux launcher creates a [separate profile](#test-profile). On macOS, the 3D app shares `~/Library/Application Support/OpenXcom3D` by default. Back it up first.

## New in Experimental 9

**Fire a rocket into a tank’s front plate. Then roll a grenade underneath it.** Mumble asked [how often a large target should take damage](https://github.com/b0realis/OXCEjuice/issues/3) and [which side should absorb a direct hit](https://github.com/b0realis/OXCEjuice/issues/4). You can now choose independently.

Open **Options → Advanced → OXCE**, scroll down to **Battlescape** and try **Unit** with **Yes**.

| Setting | What to try | Default |
| --- | --- | --- |
| **Blast hits** | **Unit** uses the strongest exposure after cover and distance once per body per explosion, even across floors. **Tile** checks every occupied tile. | **Auto** uses Unit for grouped pellet blasts and Tile for ordinary and secondary blasts. |
| **Directional explosive hits** | **Yes** uses the incoming direction when a projectile stops on a unit and explodes. Rotate the tank and try again. A grenade on the ground, a wall hit and splash keep their usual rules. | **No** keeps the previous armour calculation. |

Three explosive pellets can still produce three blasts. If one sets off a fuel drum, the drum gets its own blast too.

**For modders**, `blastDamageModifier` on a large unit and `blastVsLargeModifier` on the incoming item scale HP loss after armour under per-unit resolution. Both default to 1. In Mumble’s Reaper example, 50 damage minus 30 armour leaves 20. A ×2 vulnerability and a ×2 grenade bring that to **80 HP**. A fully stopped hit stays at zero. [See the calculation](EXPLOSIONS.md) · [Tune a tank and a Reaper](MODDING.md#balance-a-blast)

## Try it

The four rifle demos ship with both **classic Linux** packages. They use **UFO** data.

1. Make the AppImage executable and launch it, or unpack the archive and run `play.sh`. The launcher looks for the original game in common OpenXcom and Steam locations.
2. In **UFO → Mods**, enable **one** demo and apply. They all change `STR_RIFLE_CLIP` and start disabled.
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

<a name="optional-damage-for-ordinary-pellets"></a>
<a name="sound-and-graphics"></a>
<a name="other-oxce-controls"></a>

[**Build your first clip**](MODDING.md#build-your-first-clip) · [Pellet rules](MODDING.md#choose-the-payload) · [Damage](MODDING.md#optional-damage-for-ordinary-pellets) · [Spread](MODDING.md#other-oxce-controls) · [Piercing](MODDING.md#shoot-through-cover) · [Blast options](MODDING.md#balance-a-blast) · [Sound and graphics](MODDING.md#sound-and-graphics) · [Port a mod](MODDING.md#port-an-existing-mod)

Start with one of these six UFO rulesets. They also ship in `usr/share/doc/oxcejuice/examples/` in the Linux archive. The [modding guide](MODDING.md) shows how to load a copy without editing the original game or the bundled demos.

| I want to make… | Start with | First change to try |
| --- | --- | --- |
| Ordinary buckshot | [Seven pellets](examples/classic-buckshot.rul) | Keep `shotgunSpecialPellets: 0` and tune the power **per pellet**. |
| A shell with one HE charge | [Five HE pellets](examples/explosive-shot.rul) | Set `shotgunSpecialPellets: 1`. The other four deal direct damage. |
| A round that opens cover | [AP breach](examples/ap-breach.rul) | Let normal terrain damage decide what breaks. |
| A beam that leaves scorch marks | [Intact walls](examples/ap-puncture.rul) | Switch `pierceType` to `2`. Keep `pierceKeepWalls: true`. |
| A rifle that sometimes breaches | [Wall break rifle](examples/ap-break-chance.rul) | Compare `pierceWallBreakChance` at `0`, `20` and `100` on the same panel. |
| A rocket for hunting tanks | [Blast armour](examples/blast-armour.rul) | Compare the large rocket’s ×2 with the grenade’s ×0.5 against the same target. |

## Shotgun rules for modders

**How many fly?** `shotgunPellets` counts every pellet, including the aimed one. **How many carry the full effect?** `shotgunSpecialPellets` selects the first N at launch. A missed payload stays with the missed pellet. Ordinary pellets still fly and can damage a target or destroy cover.

> [!IMPORTANT]
> **Check older explosive and spawning shells.** If the special count is neither set nor inherited, **all pellets are special**. The [40K Arbites incendiary clip](MODDING.md#port-an-existing-mod) fired six blasts unchanged. Setting one **special** pellet gave one blast plus five direct pellets. Setting one **total** pellet gave one blast with no extras.

### Mixed shell example

| In flight | At impact |
| :---: | :---: |
| ![A spread of red projectiles closing on a Reaper in the desert](pictures/mixed-flight.png) | ![Overlapping high-explosive blasts and small direct-hit flashes around the Reaper](pictures/mixed-impact.png) |

*Three HE charges and seven AP pellets.* The large flashes come from the explosive pellets. The smaller flashes are direct hits. [Watch the slowed replay](pictures/mixed-shell.gif)

```yaml
items:
  - type: STR_RIFLE_CLIP
    shotgunPellets: 10
    shotgunSpecialPellets: 3      # Aimed pellet and two others
    damageType: 3                 # HE for those three
    power: 18
    blastRadius: 2
    hitAnimation: 0               # Large blast in X1.PCK
    shotgunNormalDamageType: 1    # AP for the remaining seven
    shotgunNormalPower: 12        # Per ordinary pellet
    shotgunPelletHitAnimation: 26 # Small direct hit in SMOKE.PCK
```

Try `shotgunSpecialPellets: 0` to keep all ten paths and remove every explosive payload. Change it to `-1` to restore all ten. [Inheritance, spawning and more recipes](MODDING.md#choose-the-payload)

### Which pellets can pierce?

Only **special pellets** with `pierceType: 1` (kinetic) or `2` (beam) can continue through their own hits. Each pays its own cost. AP damage alone grants no piercing. For a conventional bullet, use `shotgunPellets: 0` and set `pierceType` directly. [Compare crossing a wall with using an opening](#what-gets-through-a-wall)

## What the shotgun patch changes in play

![A seven-pellet spread crossing a jungle clearing toward a Sectoid. Several trails pass above the target.](pictures/seven-pellets.png)

*Seven pellets in flight.* Watch the red trails spread apart. The dark dots underneath are their shadows. [Watch the shot in slow motion](pictures/seven-pellets.gif)

All pellets leave the muzzle together. Each follows its own path. A nearby pellet can hit cover while the others are still flying. Even if the aimed pellet leaves the map, the rest can hit. Skipping the flight or changing playback speed preserves the order of impacts.

The weapon spends one round per shell and the usual time units for the action. Each shell in a burst sees what the previous one did to the map.

## What gets through a wall?

**Piercing** lets a projectile carry on after its own hit if it has enough power left. **Follow-through** lets a later special pellet use a real opening made earlier in the same shell. Both features are off by default. [Replay the three penetrators and seven stun pellets](pictures/through-cover.gif).

| Kinetic | Beam | Breach |
| :---: | :---: | :---: |
| [![Chipped edge of a kinetic impact on brick](pictures/kinetic.png)](pictures/kinetic.png) | [![A beam leaves a darker rim on the same panel](pictures/beam.png)](pictures/beam.png) | [![A gap where the struck panel was destroyed](pictures/breach.png)](pictures/breach.png) |

*The first wall after the shot, magnified.* With `pierceKeepWalls: true`, a kinetic hit chips the brick and a beam scorches it. Switching wall preservation off lets this round break the panel. [Compare the rules](COMBINED.md#one-wall-two-ways-through)

- **A mark leaves the wall solid.** It still blocks movement and sight. Each subsequent projectile has to pay its own way through. Chips and scorches survive saving and loading.
- **A breach leaves a gap.** With `shotgunFollowThrough: true`, a later special pellet on a straight path can use it. Pellets arriving together see the same wall. Ordinary pellets stop at their original obstruction or sooner.
- **New cover matters.** A door closing ahead of a round can stop it. A door closing behind it cannot.

Wall preservation applies to [ordinary wall panels](PIERCING.md#keep-the-wall-standing). Doors, floors, mission objectives and explosive scenery keep their regular behaviour. A separate blast or an ordinary pellet can still bring the wall down.

For **units**, a round must cause HP loss and have enough power to cross the body and armour. A survivor can still be pierced. [How OXCEjuice calculates the cost](PIERCING.md#rules)

## Quick start for OXCE developers

For the full Experimental 9 engine, [download the prepatched OXCE source](https://github.com/b0realis/OXCEjuice/releases/download/v8.7.2-juice-test.9/OXCEjuice-8.7.2-test9-source.tar.gz) and follow `SOURCE.txt` to build the included `upstream/` directory. GitHub’s automatic source archives contain this patch repository.

To inspect the changes against upstream, start in a clean [OXCE 8.7.2 checkout at `b98e252`](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962) with `OXCEjuice` beside it. Apply **only the unified patch** for the released feature set.

```sh
git apply --check --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git apply --whitespace=error-all ../OXCEjuice/unified-projectiles.patch
git status --short
```

| Review goal | Apply to a clean checkout |
| --- | --- |
| Reproduce Experimental 9 | [`unified-projectiles.patch`](unified-projectiles.patch) alone |
| Review Mumble’s blast proposals in isolation | [`explosions.patch`](explosions.patch) alone |
| Review the earlier independent proposals | [`shotgun.patch`](shotgun.patch), [`piercing.patch`](piercing.patch) or [both together](COMBINED.md). These omit the new blast controls. |

### How a shell works

`ProjectileFlyBState` owns each path. The map borrows the trails to draw them. `advanceVolley` checks cover for every pellet arriving at the same distance before the first one can break it. Single shots and groups meet in `resolveContact`. `TileEngine::explode` selects the exposure for each body. `BattleUnit::damage` determines how much gets through its armour.

[**Trace a shot in C++**](UNIFIED.md#where-to-start-the-review) · [Build and reverse patches](INSTALL.md) · [Run the harness](tests/README.md#build-the-test-configurations) · [Upstream review notes](UPSTREAM.md)

The [airburst and ammunition range design](AIRBURST.md) is deferred. Experimental 9 does not include these options.

<a name="four-shots-with-the-ufo-rifle"></a>

## Five replays with the UFO rifle

The first two cases show [shotgun pellets](MODDING.md#choose-the-payload) in flight. The last three show [piercing](MODDING.md#shoot-through-cover) through brickwork. Compare a clean breach, an intact wall and a burst that does both.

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

**Mumble** ([mumble on the forum](https://openxcom.org/forum/index.php?topic=13299.0) · [mumblezmumblez on GitHub](https://github.com/mumblezmumblez)), thank you for starting the discussion, testing the builds and pushing for individual pellet effects. Your idea that repeated hits could bring down a pierced wall led to `pierceWallBreakChance`. Your Reaper and tank examples led to [per-unit blast damage](https://github.com/b0realis/OXCEjuice/issues/3) and [directional explosive hits](https://github.com/b0realis/OXCEjuice/issues/4). The sounds, trails and impact flashes owe a great deal to your feedback.

**[pWWWa](https://github.com/pwwwa)**, thank you for sharing your [original piercing implementation and rules](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/713bef7e3b98613d768293508ffd81d0ceebbc60/README.md#L48-L70). Your work on carrying a projectile through a hit with power to spare is the basis for this patch. OXCEjuice extends that approach to individual shotgun pellets. Your [grouped flight loop](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/ProjectileFlyBState.cpp#L1246) also inspired the single owner and shared contact processing in the [unified patch](UNIFIED.md).

Thanks to **Meridian** for maintaining OXCE, to the **OpenXcom** and **OpenXcom Extended** teams for the engine, and to everyone who shared saves and tested shots. Independent pellet flight came to this project from [OpenXcom3D (Oxce3D)](https://github.com/b0realis/OpenXcom3D).

## Licence

[GPL v3 or later](LICENSE.txt), as OpenXcom.
