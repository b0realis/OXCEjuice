# Airbursts and ammunition range limits

**Design for later · Deferred.** [Mumble’s suggestion #7](https://github.com/b0realis/OXCEjuice/issues/7)
builds on [pWWWa’s ammunition range rules](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/README_AKIMBO.md#L152-L164).
Experimental 9 does not implement these options. The names below are provisional.

## What a modder could choose

Keep weapon `maxRange` as the limit on where the shooter can aim. Let the
ammunition control what happens in flight. Existing items keep their current
behaviour when the options are omitted.

| Proposed ammo rule | Behaviour |
| --- | --- |
| `maxRangeEvent: 0` (default) | Continue normal flight until impact or map exit. |
| `maxRangeEvent: 1` | Resolve a hit at the ammo’s `maxRange`. HE detonates there. |
| `maxRangeEvent: 2` | Remove the projectile at the ammo limit without an impact effect. |
| `airburst: off` (default) | Keep ordinary targeting and guided floor dives. |
| `airburst: aimedRange` | Burst a rocket or launched grenade at the range selected by the player. |
| `airburst: doubleWaypoint` | Burst a guided round when it reaches the final tile the player deliberately placed twice. |

For example, aim an HE rocket at 8 tiles with an ammo limit of 12. With
`aimedRange`, it bursts at 8 in clear air. A solid wall at 5 intercepts a
non-piercing rocket first. With airburst off and `maxRangeEvent: 1`, a miss
can continue to 12. Hand-thrown grenade timers stay unchanged.

## Preserve guided flight

[Juice currently aims down](unified-projectiles.patch#L2296-L2310) when two
waypoints coincide. [Xilmi’s AI](https://github.com/Xilmi/OpenXcom/blob/386ff188f788d3455659cb1a85150850044d7fbe/src/Battlescape/AIModule.cpp#L5682-L5734)
can already append the target twice. Record the player’s intent when confirming
an opted-in route. Preserve AI routes, intermediate repeats and ordinary dives.

Resolve the burst at the end of the incoming leg, before starting the dive.
Consider a missile that travels 12 tiles east and turns back to a waypoint
8 tiles east. A [distance check from the shooter](https://github.com/pwwwa/oxce-brutal-ai-akimbo-test/blob/6426db4df266c9f80f169156441215dbf3ae2181/src/Battlescape/Projectile.cpp#L1095-L1129)
can fire at the turn, four tiles early.

## Implementation and regression checks

1. Give the [shared flight resolver](UNIFIED.md) distinct outcomes for a burst,
   disappearance and waypoint arrival. An ammo limit reached before a turn must
   end the shot. Preserve the limit across piercing and terrain rechecks.
   Define the exact boundary and check short diagonals and targets just beyond it.
2. Save the selected range before applying spread. Follow the actual trajectory.
   For an arc, use horizontal progress so climbing does not shorten the shot.
   Check burst height and clearance under low ceilings. Use the actual burst
   position without a terrain offset or direct-hit armour bonus.
3. Extend the [guided fixture](tests/shotgun.cpp#L440-L455) with the returning
   missile, an earlier collision, a repeated AI waypoint and a cap before a turn.
   Compare normal and skipped flight for blast position, damage, ammo, time
   units, XP and gameplay RNG. A vanished round still costs ammo and time once.
4. Try the TWoTS microtorpedo launcher (`STR_MICROTORP_LAUNCHER`, range 20)
   and its two-waypoint HE clip (`STR_MICROTORP_CLIP_HE`). Compare the original
   floor dive with a copy of the clip that opts into the repeated-waypoint burst.
