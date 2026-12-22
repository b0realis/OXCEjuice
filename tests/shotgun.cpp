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
#include <algorithm>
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

// Use a destructible west wall from this battle's terrain. A replacement
// rubble tile may remain after the shot, so compare against the original.
static MapData *placeWall(SavedBattleGame *battle, Position start, Position end, Tile *wall)
{
	auto *engine = battle->getTileEngine();
	for (int i = 0; i < battle->getMapSizeXYZ(); ++i)
	{
		auto *sample = battle->getTile(i);
		auto *part = sample->getMapData(O_WESTWALL);
		if (!part || part->isDoor() || part->isUFODoor() || part->getArmor() >= 100 || !part->getLoftID(6))
			continue;
		int id, set;
		sample->getMapData(&id, &set, O_WESTWALL);
		wall->setMapData(part, id, set, O_WESTWALL);
		engine->voxelCheckFlush();
		std::vector<Position> path;
		if (engine->calculateLineVoxel(start.toVoxel() + Position(8,8,15), end.toVoxel() + Position(8,8,12),
				true, &path, battle->getSelectedUnit()) == V_WESTWALL)
			return part;
	}
	throw std::runtime_error("missing test wall");
}

int main(int argc, char **argv) try
{
	CrossPlatform::processArgs(argc, argv);
	require(Options::init(), "options");
	if (setting("TEST_SPEED"))
		Options::battleFireSpeed = setting("TEST_SPEED");
	Options::useOpenGL = Options::fullscreen = false;
	Options::baseXGeoscape = Options::baseXBattlescape = Options::displayWidth = Options::baseXResolution = 640;
	Options::baseYGeoscape = Options::baseYBattlescape = Options::displayHeight = Options::baseYResolution = 400;
	// Private terrain copies must outlive the battle. Do not edit the shared dataset.
	MapData stair(nullptr), fuel(nullptr);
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
	const std::string scene = std::getenv("TEST_SCENE") ? std::getenv("TEST_SCENE") : "";
	auto hostile = [&](const char *name)
	{
		auto *unit = battle->createTempUnit(mod->getUnit(name, true), FACTION_HOSTILE);
		unit->setTimeUnits(0);
		battle->getUnits()->push_back(unit);
		return unit;
	};
	const bool line = scene == "line" || scene == "wideLine" || scene == "arc"
		|| scene == "rear" || scene == "armour" || scene == "ally";
	if (scene == "large" || scene == "wideLine")
		target = hostile("STR_REAPER_TERRORIST");
	else if (line)
		target = hostile("STR_SECTOID_SOLDIER");
	const bool mixedKill = scene == "apKill" || scene == "heKill";
	const bool twoEnemies = scene == "pair" || scene == "flank";
	if (scene == "stairs" || twoEnemies || mixedKill)
		target = hostile("STR_SECTOID_SOLDIER");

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
			// Give the lob test an open sky, independent of the generated roof.
			if (scene == "lob")
			{
				for (int z = 1; z < battle->getMapSizeZ(); ++z)
					for (auto part : {O_FLOOR, O_WESTWALL, O_NORTHWALL, O_OBJECT})
						battle->getTile(Position(x, j, z))->setMapData(nullptr, -1, -1, part);
			}
			for (auto part : {O_WESTWALL, O_NORTHWALL, O_OBJECT})
				tile->setMapData(nullptr, -1, -1, part);
		}
	}
	if (scene == "stairs")
	{
		// Raise a floor so the soldier also occupies the level above it.
		Options::battleExplosionHeight = 3;
		auto *floor = battle->getTile(end);
		int id, set;
		floor->getMapData(&id, &set, O_FLOOR);
		stair = *floor->getMapData(O_FLOOR);
		stair.setTerrainLevel(-10);
		floor->setMapData(&stair, id, set, O_FLOOR);
		auto *above = battle->getTile(end + Position(0, 0, 1));
		for (auto part : {O_FLOOR, O_OBJECT, O_NORTHWALL, O_WESTWALL})
			above->setMapData(nullptr, -1, -1, part);
	}
	require(battle->setUnitPosition(actor, start) && battle->setUnitPosition(target, end), "unit placement");
	actor->setDirection(2);
	if (scene == "stairs")
		require(battle->getTile(end + Position(0, 0, 1))->getOverlappingUnit(battle) == target, "missing overlap");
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

	Tile *wall = battle->getTile(start + Position(5, 0, 0));
	MapData *barrier = nullptr;
	Tile *secondary = battle->getTile(start + Position(7, 0, 0));
	if (setting("TEST_WALL") || scene == "chain")
	{
		barrier = placeWall(battle, start, end, wall);
		const bool solid = scene == "solid" || scene == "lob";
		if (scene == "plates" || solid || scene == "guided")
		{
			int id, set;
			wall->getMapData(&id, &set, O_WESTWALL);
			fuel = *barrier;
			fuel.setArmor(solid ? 255 : 10);
			for (int height = 0; height < 12; ++height)
				fuel.setLoftID(barrier->getLoftID(7), height);
			fuel.setDieMCD(0);
			barrier = &fuel;
			wall->setMapData(barrier, id, set, O_WESTWALL);
			if (!solid)
				secondary->setMapData(barrier, id, set, O_WESTWALL);
		}
		if (scene == "chain")
		{
			// A direct shot breaks only the first panel. Its blast must break
			// the second and the queue must drain both terrain explosions.
			int id, set;
			wall->getMapData(&id, &set, O_WESTWALL);
			fuel = *barrier;
			fuel.setExplosive(60);
			fuel.setExplosiveType(0);
			fuel.setArmor(5);
			fuel.setDieMCD(0);
			barrier = &fuel;
			wall->setMapData(barrier, id, set, O_WESTWALL);
			secondary->setMapData(barrier, id, set, O_WESTWALL);
		}
		Options::forceFire = true;
		game.setCtrlPressedFlag(true);
	}

	// A neighbour outside the tight line of fire distinguishes actual splash
	// damage from a big impact sprite with no area effect.
	BattleUnit *neighbour = nullptr;
	if (line)
	{
		// Put a second target directly behind a 1x1 unit or a 2x2 Reaper.
		neighbour = hostile("STR_SECTOID_SOLDIER");
		if (scene == "ally")
			neighbour->convertToFaction(FACTION_PLAYER);
		if (scene == "armour" || scene == "rear")
		{
			// Shoot the same armour from opposite sides, strong front and weak rear.
			target->setMaxArmor(90, SIDE_FRONT);
			target->setArmor(90, SIDE_FRONT);
			target->setMaxArmor(1, SIDE_REAR);
			target->setArmor(1, SIDE_REAR);
			target->setDirection(scene == "armour" ? 6 : 2);
		}
		require(battle->setUnitPosition(neighbour, end + Position(3, 0, 0)), "rear unit placement");
		neighbour->getBaseStats()->health = 5000;
		neighbour->setFatalWound(1, BODYPART_HEAD);
		neighbour->heal(BODYPART_HEAD, 1, 5000);
	}
	else if (twoEnemies)
	{
		// At radius four, the blast visits the Reaper's far corner before its near side.
		const bool flank = scene == "flank";
		neighbour = hostile(flank ? "STR_REAPER_TERRORIST" : "STR_SECTOID_SOLDIER");
		const Position offset = flank ? Position(3, -2, 0) : Position(0, 1, 0);
		require(battle->setUnitPosition(neighbour, end + offset), "second hostile placement");
	}
	else if (setting("TEST_PAYLOAD"))
	{
		for (auto *unit : *battle->getUnits())
		{
			if (unit != actor && unit != target && !unit->isOut() && unit->getArmor()->getSize() == 1)
			{
				neighbour = unit;
				break;
			}
		}
		require(neighbour && battle->setUnitPosition(neighbour, end + Position(0, 1, 0)), "splash placement");
	}
	// A casualty can add unrelated items, including a body, to the battle.
	const auto *spawnItem = mod->getItem("STR_SMOKE_GRENADE", true);
	const auto countItems = [&]()
	{
		auto &items = *battle->getItems();
		return std::count_if(items.begin(), items.end(), [&](const BattleItem *item)
		{
			return item->getRules() == spawnItem;
		});
	};
	const bool burst = setting("TEST_BURST");
	const int skip = setting("TEST_SKIP");
	const char *trail = std::getenv("TEST_TRAIL");
	const bool checkSounds = std::getenv("TEST_SOUND_22") && setting("TEST_SOUND_22") >= 0;
	for (int n = 0; n < setting("TEST_SHOTS"); ++n)
	{
		// Keep the target conscious across trials except in the lethal test.
		if (!setting("TEST_LETHAL") && !mixedKill)
		{
			target->getBaseStats()->health = line ? 100 : 5000;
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
		if (line && scene != "arc")
		{
			Options::forceFire = true;
			game.setCtrlPressedFlag(true);
			action.target = neighbour->getPosition();
		}
		if (scene == "guided")
		{
			action.type = BA_LAUNCH;
			action.target = start + Position(6, 0, 0);
			action.waypoints = {action.target, end};
		}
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
		const int neighbourHP = neighbour ? neighbour->getHealth() : 0;
		const auto oldUnits = battle->getUnits()->size();
		const auto oldItems = countItems();
		RNG::setSeed(10001 + setting("TEST_OFFSET") + n);
		queue->statePushFront(new ProjectileFlyBState(queue, action));
		require(map->getProjectile(), "rifle did not fire");
		if (trail && *trail)
			require(map->getProjectile()->getParticle(0) == mod->getItem(trail, true)->getBulletSprite(),
			        "wrong trail on the camera pellet");
		// On unpatched OXCE the map always follows the lead pellet.
		const Position last = map->getProjectile()->getPosition(100000).toTile();
		const bool missed = !battle->getTile(last);
		int ticks = 0, frames = 0, blasts = 0;
		bool collapsed = false;
		while (!queue->getStates().empty())
		{
			require(++ticks < 500, "state queue stalled");
			const bool flying = map->getProjectile() != nullptr;
			if (flying)
			{
				++frames;
				if (n == 0)
					map->draw();
				// Mode 2 sends one click, even when a shot crosses several barriers.
				if (skip == 1 || (skip == 2 && frames == 1))
					queue->getStates().front()->cancel();
			}
			queue->handleState();
			collapsed |= target->getStatus() == STATUS_COLLAPSING;
			// Fast-forwarded shells expose all impact sprites before their first animation tick.
			if (flying && !map->getProjectile() && setting("TEST_PAYLOAD"))
			{
				for (const auto *effect : *map->getExplosions())
					blasts += effect->isBig();
				map->draw();
			}
			// The final direct hit keeps the normal ammo art.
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
		// OXCE animates an AP death but immediately drops an HE casualty.
		if (mixedKill)
			require(target->getHealth() <= 0 && collapsed == (scene == "apKill"), "wrong killing pellet");
		if (scene == "chain")
		{
			require(secondary->getMapData(O_WESTWALL) != barrier, "secondary panel survived");
			require(!battle->getTileEngine()->checkForTerrainExplosions(), "unresolved chain reaction");
		}
		if (checkSounds)
		{
			require(playing(mod, 22) == setting("TEST_SOUND_22"), "wrong rifle impact count");
			require(playing(mod, 13) == setting("TEST_SOUND_13"), "wrong cannon impact count");
			SDL_PauseAudio(0);
		}
		require(20 - ammo.getAmmoQuantity() == (burst ? 3 : 1), "wrong ammo cost");
		const int strikes = target->getStatistics()->hitCounter - hits;
		const int gained = actor->getExpStats()->firing - xp;
		// An aimed blast can train on two hostiles. Extras share one further point.
		const int cap = twoEnemies ? 3 : 2;
		require(gained <= cap * (burst ? 3 : 1), "pellet XP cap exceeded");
		require(strikes <= std::max(1, clip->getShotgunPellets()) * (burst ? 3 : 1), "duplicate hits");
		for (size_t i = oldUnits; i < battle->getUnits()->size(); ++i)
		{
			auto *spawn = battle->getUnits()->at(i);
			require(spawn->getHealth() == spawn->getBaseStats()->health && !spawn->getStunlevel(),
				"spawn was hurt by its own shell");
		}
		std::cout << strikes << ' ' << hp - target->getHealth() << ' ' << gained << ' '
			<< tu - actor->getTimeUnits() << ' ' << frames << ' ' << missed << ' '
			<< (target->isOut() && target->getHealth() <= 0) << ' '
			<< (barrier && wall->getMapData(O_WESTWALL) != barrier) << ' '
			<< blasts << ' ' << battle->getUnits()->size() - oldUnits << ' '
			<< countItems() - oldItems << ' '
			<< (neighbour ? neighbourHP - neighbour->getHealth() : 0) << ' '
			<< target->getStunlevel() << ' ' << RNG::getSeed() << '\n';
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
