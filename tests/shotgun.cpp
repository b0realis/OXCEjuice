// Headless integration test. Install as main.cpp in a disposable OXCE copy.
// Keep the upstream exception handlers, but bypass its window and main loop.
#include "Engine/Game.h"
#include "Engine/RNG.h"
#include "Engine/Sound.h"
#include "Engine/State.h"
#include "Menu/NewBattleState.h"
#include "Mod/Armor.h"
#include "Mod/MapData.h"
#include "Mod/Mod.h"
#include "Mod/RuleItem.h"
#include "Savegame/BattleItem.h"
#include "Savegame/BattleUnit.h"
#include "Savegame/BattleUnitStatistics.h"
#include "Savegame/SavedBattleGame.h"
#include "Savegame/SavedGame.h"
#include "Savegame/Tile.h"
#include "Battlescape/BattlescapeState.h"
#include "Battlescape/Camera.h"
#include "Battlescape/Explosion.h"
#include "Battlescape/Map.h"
#include "Battlescape/Projectile.h"
#include "Battlescape/ProjectileFlyBState.h"
#include "Battlescape/TileEngine.h"
#include <iostream>
#include <stdexcept>

#undef main
#define main unused_oxce_main
#include "oxce-main.inc"
#undef main

using namespace OpenXcom;

static void require(bool ok, const char *reason)
{
	if (!ok)
		throw std::runtime_error(reason);
}

static int setting(const char *name)
{
	const char *value = std::getenv(name);
	return value ? std::atoi(value) : 0;
}

// With dummy audio paused the samples stay in their channels until we count them.
// Compare the actual SDL chunks, so this also tests OXCE's resource lookup.
static int playing(Mod *mod, int id)
{
	mod->getSoundByDepth(0, id)->play(0);
	const auto *sample = Mix_GetChunk(0);
	require(sample && Mix_Playing(0), "missing test sound");
	Mix_HaltChannel(0);
	int count = 0;
	for (int i = 1; i < Mix_AllocateChannels(-1); ++i)
		if (Mix_Playing(i) && Mix_GetChunk(i) == sample)
			++count;
	return count;
}

int main(int argc, char **argv) try
{
	CrossPlatform::processArgs(argc, argv);
	require(Options::init(), "options");
	Options::useOpenGL = Options::fullscreen = false;
	Options::baseXGeoscape = Options::baseXBattlescape = Options::displayWidth = Options::baseXResolution = 640;
	Options::baseYGeoscape = Options::baseYBattlescape = Options::displayHeight = Options::baseYResolution = 400;
	Game game("Shotgun test");
	State::setGamePtr(&game);
	Options::updateMods();
	game.loadMods();
	game.loadLanguages();
	auto *mod = game.getMod();
	const auto *clip = mod->getItem("STR_RIFLE_CLIP", true);
	require(clip->getShotgunPellets() == setting("TEST_COUNT"), "wrong clip rules");

	// Use OXCE's New Battle generator, including the actual rules and map.
	RNG::setSeed(7782);
	game.setSavedGame(mod->newSave(DIFF_BEGINNER));
	game.setState(new State);
	auto *setup = new NewBattleState;
	game.pushState(setup);
	setup->init();
	setup->btnOkClick(nullptr);
	auto *battle = game.getSavedGame()->getSavedBattle();
	require(battle, "battle generation");
	auto *state = new BattlescapeState;
	game.setState(state);
	battle->setBattleState(state);
	battle->startFirstTurn();
	state->init();
	auto *queue = state->getBattleGame();
	auto *map = queue->getMap();

	// Clear a firing lane. No unit has spare TU for reaction fire.
	BattleUnit *actor = nullptr, *target = nullptr;
	for (auto *unit : *battle->getUnits())
	{
		unit->setTimeUnits(0);
		if (unit->getArmor()->getSize() != 1)
			continue;
		if (unit->getFaction() == FACTION_PLAYER)
			actor = unit;
		if (unit->getFaction() == FACTION_HOSTILE)
			target = unit;
	}
	require(actor && target, "missing shooter or target");
	const int edge = battle->getMapSizeX() - 1;
	const int y = battle->getMapSizeY() / 2;
	const Position start(edge - 11, y, 0), end(edge - (setting("TEST_NEAR") ? 8 : 0), y, 0);
	for (int x = start.x - 1; x <= edge; ++x)
	{
		for (int j = y - 2; j <= y + 2; ++j)
		{
			auto *tile = battle->getTile(Position(x, j, 0));
			require(tile && tile->getMapData(O_FLOOR) && !tile->getUnit(), "unexpected firing lane");
			tile->setDiscovered(true, O_FLOOR);
			for (auto part : {O_WESTWALL, O_NORTHWALL, O_OBJECT})
				tile->setMapData(nullptr, -1, -1, part);
		}
	}
	require(battle->setUnitPosition(actor, start) && battle->setUnitPosition(target, end), "unit placement");
	actor->setDirection(2);
	actor->getBaseStats()->firing = 60;
	actor->resetTimeUnitsAndEnergy();
	target->setVisible(true);
	battle->setSelectedUnit(actor);
	battle->getTileEngine()->calculateLighting(LL_AMBIENT, Position(-1,-1,-1), 0, true);
	battle->getTileEngine()->calculateFOV(actor);
	map->getCamera()->centerOnPosition(Position(edge - 6, y, 0));

	int id = 100000;
	BattleItem rifle(mod->getItem("STR_RIFLE", true), &id), ammo(clip, &id);
	rifle.setSlot(mod->getInventoryRightHand());
	rifle.moveToOwner(actor);
	rifle.setAmmoForSlot(0, &ammo);
	require(rifle.getAmmoForAction(BA_SNAPSHOT) == &ammo, "loading clip");

	const bool burst = setting("TEST_BURST"), skip = setting("TEST_SKIP");
	const char *trail = std::getenv("TEST_TRAIL");
	const bool checkSounds = std::getenv("TEST_SOUND_22") && setting("TEST_SOUND_22") >= 0;
	for (int n = 0; n < setting("TEST_SHOTS"); ++n)
	{
		// Keep the target conscious across trials except in the lethal test.
		if (!setting("TEST_LETHAL"))
		{
			target->getBaseStats()->health = 5000;
			target->setFatalWound(1, BODYPART_HEAD);
			target->heal(BODYPART_HEAD, 1, 5000);
			target->healStun(5000);
		}
		actor->resetTimeUnitsAndEnergy();
		actor->setDirection(2);
		ammo.setAmmoQuantity(20);
		BattleAction action;
		action.actor = actor;
		action.weapon = &rifle;
		action.type = burst ? BA_AUTOSHOT : BA_SNAPSHOT;
		action.target = end;
		action.updateTU();
		const int hp = target->getHealth(), hits = target->getStatistics()->hitCounter;
		const int xp = actor->getExpStats()->firing, tu = actor->getTimeUnits();
		if (checkSounds)
		{
			require(!Options::mute, "dummy audio unavailable");
			Options::StereoSound = setting("TEST_STEREO") != 0;
			SDL_PauseAudio(1);
			Mix_HaltChannel(-1);
		}
		RNG::setSeed(10001 + n);
		queue->statePushFront(new ProjectileFlyBState(queue, action));
		require(map->getProjectile(), "rifle did not fire");
		if (trail && *trail)
			require(map->getProjectile()->getParticle(0) == mod->getItem(trail, true)->getBulletSprite(),
			        "wrong trail on the finishing pellet");
		// On unpatched OXCE the map always follows the lead pellet.
		const Position last = map->getProjectile()->getPosition(100000).toTile();
		const bool missed = !battle->getTile(last);
		int ticks = 0, frames = 0;
		while (!queue->getStates().empty())
		{
			require(++ticks < 500, "state queue stalled");
			const bool flying = map->getProjectile() != nullptr;
			if (flying)
			{
				++frames;
				if (n == 0)
					map->draw();
				if (skip)
					queue->getStates().front()->cancel();
			}
			queue->handleState();
			// In the tight test group all paths end on the same tick. The last
			// sprite belongs to ExplosionBState, even with custom early art.
			if (checkSounds && flying && !map->getProjectile())
			{
				const auto &hits = *map->getExplosions();
				const int early = setting("TEST_HIT_FRAME");
				const size_t expected = early < 0 ? 1 : clip->getShotgunPellets();
				require(hits.size() == expected, "wrong impact animation count");
				for (const auto *hit : hits)
					require(hit->getCurrentFrame() == (hit == hits.back() ? clip->getHitAnimation() : early),
					        "wrong impact animation");
				map->draw();
			}
		}
		require(!map->getProjectile() && map->getExplosions()->empty(), "orphaned shot");
		if (checkSounds)
		{
			require(playing(mod, 22) == setting("TEST_SOUND_22"), "wrong rifle impact count");
			require(playing(mod, 13) == setting("TEST_SOUND_13"), "wrong cannon impact count");
			SDL_PauseAudio(0);
		}
		require(20 - ammo.getAmmoQuantity() == (burst ? 3 : 1), "wrong ammo cost");
		const int strikes = target->getStatistics()->hitCounter - hits;
		const int gained = actor->getExpStats()->firing - xp;
		require(gained <= (burst ? 6 : 2), "pellet XP cap exceeded");
		require(strikes <= std::max(1, clip->getShotgunPellets()) * (burst ? 3 : 1), "duplicate hits");
		std::cout << strikes << ' ' << hp - target->getHealth() << ' ' << gained << ' '
			<< tu - actor->getTimeUnits() << ' ' << frames << ' ' << missed << ' '
			<< (target->isOut() && target->getHealth() <= 0) << '\n';
	}
	rifle.moveToOwner(nullptr);
	rifle.setAmmoForSlot(0, nullptr);
	return 0;
}
catch (const std::exception &error)
{
	std::cerr << error.what() << '\n';
	return 1;
}
