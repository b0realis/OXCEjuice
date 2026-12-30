# OXCE review notes for Yankes and Meridian

Experimental 9 builds [OXCE 8.7.2 at `b98e252`](https://github.com/MeridianOXC/OpenXcom/commit/b98e252dac417ffed339aa76c0c2211a26bfe962) with one standalone patch.

**For a single integrated diff**, start with [unified-projectiles.patch](unified-projectiles.patch)
on clean OXCE. The [review guide](UNIFIED.md) follows one shot from launch
through cover, impact and XP. This preserves the classic renderer and gives
a lone bullet and every shotgun pellet the same contact resolver.

For Mumble’s two blast proposals, [explosions.patch](explosions.patch) contains just the OXCE settings, mod rules and damage changes. [Review the behaviour and tests](EXPLOSIONS.md). Apply it to stock OXCE alone. The unified patch already includes it.

**For separate proposals, please review the shotgun change first.** It fixes a lost-hit case and a
cover exploit on [OXCE 8.7.1, f0134ef](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782).
[Piercing](piercing.patch) is an independent proposal inspired by pWWWa.
Either patch can be applied or removed first.

## What changes in a battle

On the last column of a UFO map, the aimed pellet left the map in 25 of
48 seeded shots per spread mode. Stock lost all 25 shells in each series.
[The shotgun patch](shotgun.patch) recovered hits from other pellets in
11 cases with standard spread and 10 with grouped spread. Against one
destructible wall, six simultaneous extras hit a unit behind it in stock.
The patch broke the wall with zero rear hits. The next shell can use the gap.

- Paths and payloads are assigned at discharge. Equal-distance contacts check
  cover together and resolve in launch order. New obstacles can shorten the
  remaining path. Skipping flight preserves results and the final combat RNG
  state. Changed shots can consume different randomness from stock.
- Each special pellet can explode and attempt each configured spawn once.
  A pellet leaving the map loses its payload. Spawns wait until the shell
  finishes. Each pellet blast uses the strongest exposure of a body, including
  a large unit spanning levels. Ordinary explosions keep their existing rules.
- TU and ammunition costs stay with the firing action. The aimed pellet's
  initial hit keeps normal OXCE training. Extras and continuations share up
  to one additional point per stat. A standalone piercing round can
  earn at most one point per stat across all contacts.

## Compatibility decisions

| Existing rules | Behaviour and migration |
| --- | --- |
| Direct buckshot | Both spread modes remain available. Set `shotgunSpecialPellets: 1` for the aimed pellet alone to carry a payload. |
| HE or spawning shotgun | **Review these first.** Following Yankes's suggestion, all pellets are special by default. Zero disables payloads. A positive count selects the aimed pellet first. For stock's single HE hit with no extra impacts, set `shotgunPellets: 1`. |
| Cover | `shotgunFollowThrough` defaults off. Enabling it lets a later straight special pellet use a real opening made earlier in the shell. |
| Piercing | `pierceType` defaults off. On its own this patch retains stock shotgun behaviour. Together, only special pellets can pay to cross a barrier or unit. A body can be crossed once per projectile. |
| Kept walls | `pierceWallBreakChance` defaults to 0. With preservation enabled, eligible contacts can opt into ordinary terrain damage. No armour tracking or extra RNG draw at 0 or 100. |
| Saves | The optional `pierceKeepWalls` setting adds cosmetic marks to battle saves. A mark grants no passage to later shots. The binary tile layout stays unchanged. |

## Review with mod authors

[Meridian](https://openxcom.org/forum/index.php?msg=179627) leaves the
technical choice to Yankes and asks for feedback from X-Piratez, The
X-Com Files and 40K before major balance changes. The clearest case to
show them is the [40K Arbites incendiary round](tests/README.md#40k-incendiary-ammunition).
With its original rules, one seeded shot produced one blast in stock and
six in Juice. Setting only one special pellet still leaves five direct
impacts. Setting the total to one matched stock in this test.

[Yankes's Ctrl report](https://openxcom.org/forum/index.php?msg=179608)
also has a regression test. Normal aim and forced aim each produced
100 impacts against a solid wall. The wall broke and the unit behind it
was safe in both cases. This tests the same obstacle at both aim points.

[pWWWa’s observation](https://openxcom.org/forum/index.php?msg=179619)
about impact timing also held in a [three-drum test](tests/README.md#terrain-chain-timing).
Skipping projectile flight still left 39 terrain animation ticks.
I would review any change to cascading explosions separately.

**Two questions for review**

1. Is the all-special default acceptable for existing explosive mod ammo?
2. Should the optional piercing work wait until the shotgun change settles?

[Build and reverse the patches](INSTALL.md) · [Five replays and rules](README.md#five-replays-with-the-ufo-rifle) · [Combined examples](COMBINED.md) · [Reproduction and results](tests/README.md)

The four-build suite covers 796 OXCE launches. Separate tests with controlled
ammo overrides in X-Piratez, The X-Com Files, 40K and Final Mod Pack exercise
damage scripts and playback parity. Very large explosive volleys can still
stall a frame. The [timings](tests/README.md#performance) measure simulation
work on one machine. Campaign balance remains open for playtesting.

## Separate upstream suggestion

[New Battle squad deployment](fixes/new-battle.md) can call a member
through a null battle state in stock OXCE. The [small fix](fixes/new-battle.patch)
can be reviewed and applied independently of both projectile patches.
