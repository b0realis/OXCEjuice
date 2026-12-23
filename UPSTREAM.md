# OXCE review notes for Yankes and Meridian

**Please review the shotgun change first.** It fixes a lost-hit case and a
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
| Saves | The optional `pierceKeepWalls` setting adds cosmetic marks to battle saves. A mark grants no passage to later shots. The binary tile layout stays unchanged. |

**Two questions for review**

1. Is the all-special default acceptable for existing explosive mod ammo?
2. Should the optional piercing work wait until the shotgun change settles?

[Build and reverse the patches](INSTALL.md) · [Four replays and rules](README.md#four-shots-with-the-ufo-rifle) · [Combined examples](COMBINED.md) · [Reproduction and results](tests/README.md)

The four-build suite covers 718 OXCE launches. Separate tests with controlled
ammo overrides in X-Piratez, The X-Com Files and Final Mod Pack exercise
damage scripts and playback parity. Very large explosive volleys can still
stall a frame. The [timings](tests/README.md#performance) measure simulation
work on one machine. Campaign balance remains open for playtesting.

The [optional New Battle fix](fixes/new-battle.patch) addresses a null
member call in stock OXCE during squad generation. It can be reviewed and
applied independently of either projectile patch. See the
[sanitizer instructions](tests/README.md#sanitizers) to reproduce the check.
