# New Battle calls a member on a null battle state

[Optional upstream patch](new-battle.patch) for OXCE 8.7.1. It applies
directly to stock OXCE and requires neither shotgun nor piercing changes.

We reproduced this in stock [OXCE 8.7.1, f0134ef](https://github.com/MeridianOXC/OpenXcom/commit/f0134ef8065799c7723953d64b565f7832bfd782)
while placing the X-COM squad, before any shot was fired. UBSan reported
the following call in [SavedBattleGame::getGeoscapeSave()](https://github.com/MeridianOXC/OpenXcom/blob/f0134ef8065799c7723953d64b565f7832bfd782/src/Savegame/SavedBattleGame.cpp#L3032).

```text
SavedBattleGame.cpp:3032:23: runtime error: member call on null pointer of type 'OpenXcom::BattlescapeState'
```

`NewBattleState::btnOkClick()` runs the map generator. During `deployXCOM()`,
`addXCOMUnit()` checks `hasCustomDeployment()`. When the craft rule has no
built-in deployment, this check looks for an override in the Geoscape save.
The lookup calls `_battleState->getGame()` while `_battleState` is still null.
[BriefingState attaches the battle state later](https://github.com/MeridianOXC/OpenXcom/blob/f0134ef8065799c7723953d64b565f7832bfd782/src/Battlescape/BriefingState.cpp#L278-L285).

The call can appear to work because the getter only reads the static
`State::_game` pointer. Calling a non-static member through a null pointer
is nevertheless undefined behaviour. The [proposed patch](new-battle.patch)
makes the getter static and calls `BattlescapeState::getGame()` directly.
This keeps the deployment lookup intact.

**Reproduction and verification.** We built with Clang on macOS arm64 using
`-fsanitize=address,undefined` and `UBSAN_OPTIONS=halt_on_error=1:print_stacktrace=1`.
A headless test opened New Battle with a fresh UFO profile, the default
Skyranger and seed 7782, then invoked OK. Stock OXCE stopped at the call
above. With only the standalone fix applied, the same test generated 15
units without sanitizer diagnostics.
Both runs used only the original UFO rules. Leak detection was disabled.

The fix leaves the deployment rules unchanged. We expect no measurable
frame-rate impact. The test covered squad generation and did not measure FPS.
