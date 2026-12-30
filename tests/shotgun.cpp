// Headless integration test. Install as main.cpp in a disposable OXCE copy.
// Keep the upstream exception handlers, but bypass its window and main loop.
#include "Engine/Game.h"
#include "Engine/RNG.h"
#include "Engine/Sound.h"
#include "Engine/State.h"
#include "Menu/NewBattleState.h"
#include "Mod/Armor.h"
#include "Mod/MapData.h"
#include "Mod/MapDataSet.h"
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
#include "Engine/Palette.h"
#include "Battlescape/Explosion.h"
#include "Battlescape/ExplosionBState.h"
#include "Battlescape/Map.h"
#include "Battlescape/Pathfinding.h"
#include "Battlescape/Projectile.h"
#include "Battlescape/ProjectileFlyBState.h"
#include "Battlescape/TileEngine.h"
#include "Battlescape/UnitFallBState.h"
#include <algorithm>
#include <chrono>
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
static MapData *placeWall(SavedBattleGame *battle, Position start, Position end, Tile *wall, bool painted)
{
	auto *engine = battle->getTileEngine();
	for (int i = 0; i < battle->getMapSizeXYZ(); ++i)
	{
		auto *sample = battle->getTile(i);
		auto *part = sample->getMapData(O_WESTWALL);
		if (!part || part->isDoor() || part->isUFODoor() || part->getArmor() >= 100 || !part->getLoftID(6))
			continue;
		// The firing lane uses a full-height loft. Pick artwork with a solid
		// face at the projected impact, not a fence or a window opening.
		if (painted)
		{
			const auto sprite = sample->getSprite(O_WESTWALL);
			if (!sprite || !sprite.getBuffer()[8 * sprite.getPitch() + 8]
				|| !sprite.getBuffer()[8 * sprite.getPitch() + 7])
				continue;
		}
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

// Only the first drum is on the firing line. Keep the actual UFO object,
// including its destruction replacement, armour and explosive charge.
static MapData *placeDrums(SavedBattleGame *battle, Mod *mod, Position start, int count,
                            std::vector<Tile*> &drums)
{
	auto *data = mod->getMapDataSet("XBASE2");
	data->loadData(mod->getMCDPatch(data->getName()));
	const int set = battle->getMapDataSets()->size();
	battle->getMapDataSets()->push_back(data);
	auto *drum = data->getObject(25);
	require(drum && drum->getExplosive() == 60 && drum->getArmor() == 12, "wrong fuel drum");
	for (int i = 0; i < count; ++i)
	{
		auto *tile = battle->getTile(start + Position(5 + 2 * i, i, 0));
		tile->setMapData(drum, 25, set, O_OBJECT);
		drums.push_back(tile);
	}
	battle->getTileEngine()->voxelCheckFlush();
	return drum;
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
	Game testGame("Shotgun test");
	State::setGamePtr(&testGame);
	Options::updateMods();
	testGame.loadMods();
	testGame.loadLanguages();
	auto *mod = testGame.getMod();
	const char *ammoName = std::getenv("TEST_AMMO");
	const char *weaponName = std::getenv("TEST_WEAPON");
	const auto *clip = mod->getItem(ammoName ? ammoName : "STR_RIFLE_CLIP", true);
	require(clip->getShotgunPellets() == setting("TEST_COUNT"), "wrong clip rules");

	// Use OXCE's New Battle generator, including the actual rules and map.
	RNG::setSeed(7782);
	testGame.setSavedGame(mod->newSave(DIFF_BEGINNER));
	testGame.setState(new State);
	auto *setup = new NewBattleState;
	testGame.pushState(setup);
	setup->init();
	setup->btnOkClick(nullptr);
	auto *battle = testGame.getSavedGame()->getSavedBattle();
	require(battle, "battle generation");
	auto *state = new BattlescapeState;
	testGame.setState(state);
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
	auto addUnit = [&](const char *name, UnitFaction faction = FACTION_HOSTILE)
	{
		auto *unit = battle->createTempUnit(mod->getUnit(name, true), faction);
		unit->setTimeUnits(0);
		battle->getUnits()->push_back(unit);
		return unit;
	};
	const bool retained = scene == "chance" || scene == "exit" || scene == "fractional" || scene == "kept" || scene == "stopped" || scene == "keptOnce";
	const bool feedback = scene == "sparks" || scene == "hidden";
	const bool aimAtWall = scene == "aimWall" || scene == "forceWall";
	const bool replace = scene == "replace";
	const bool twoWalls = scene == "bothSides" || scene == "breach";
	const bool grenade = scene == "groundGrenade";
	const bool hull = grenade || scene == "blastHull";
	const bool facing = scene == "blastFacing";
	const bool blastWall = scene == "blastWall";
	const bool insert = scene == "insert" || scene == "insertArc" || scene == "behind" || twoWalls;
	const bool line = scene == "line" || scene == "wideLine" || scene == "arc"
		|| scene == "rear" || scene == "armour" || scene == "ally" || scene == "allyKill";
	if (hull || scene == "large" || scene == "raisedReaper" || scene == "wideLine")
		target = addUnit("STR_REAPER_TERRORIST");
	else if (line || facing || blastWall)
		target = addUnit("STR_SECTOID_SOLDIER");
	const bool mixedKill = scene == "apKill" || scene == "heKill";
	const bool twoEnemies = scene == "pair" || scene == "flank";
	if (scene == "friendly")
		target = addUnit("STR_SECTOID_SOLDIER", FACTION_PLAYER);
	else if (scene == "stairs" || scene == "training" || twoEnemies || mixedKill)
		target = addUnit("STR_SECTOID_SOLDIER");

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
			if (scene == "lob" || scene == "insertArc")
			{
				for (int z = 1; z < battle->getMapSizeZ(); ++z)
					for (auto part : {O_FLOOR, O_WESTWALL, O_NORTHWALL, O_OBJECT})
						battle->getTile(Position(x, j, z))->setMapData(nullptr, -1, -1, part);
			}
			for (auto part : {O_WESTWALL, O_NORTHWALL, O_OBJECT})
				tile->setMapData(nullptr, -1, -1, part);
		}
	}
	// Raise the whole footprint. Each occupied tile must also expose the
	// same body on the upper floor, even at the far corner of a 2x2 unit.
	const int raised = scene == "stairs" ? 1 : scene == "raisedReaper" ? 2 : 0;
	for (int i = 0; i < raised * raised; ++i)
	{
		Options::battleExplosionHeight = 3;
		auto *floor = battle->getTile(end + Position(i % raised, i / raised, 0));
		int id, set;
		floor->getMapData(&id, &set, O_FLOOR);
		if (!i)
		{
			stair = *floor->getMapData(O_FLOOR);
			stair.setTerrainLevel(-10);
		}
		floor->setMapData(&stair, id, set, O_FLOOR);
		auto *above = battle->getTile(floor->getPosition() + Position(0, 0, 1));
		for (auto part : {O_FLOOR, O_OBJECT, O_NORTHWALL, O_WESTWALL})
			above->setMapData(nullptr, -1, -1, part);
	}
	require(battle->setUnitPosition(actor, start) && battle->setUnitPosition(target, end), "unit placement");
	actor->setDirection(2);
	for (int i = 0; i < raised * raised; ++i)
		for (int z : {0, 1})
			require(battle->getTile(end + Position(i % raised, i / raised, z))->getOverlappingUnit(battle)
			        == target, "missing overlap");
	actor->getBaseStats()->firing = 60;
	actor->resetTimeUnitsAndEnergy();
	target->setVisible(true);
	battle->setSelectedUnit(actor);
	battle->getTileEngine()->calculateLighting(LL_AMBIENT, Position(-1,-1,-1), 0, true);
	battle->getTileEngine()->calculateFOV(actor);
	map->getCamera()->centerOnPosition(Position(edge - 6, y, 0));

	int itemId = 100000;
	BattleItem rifle(mod->getItem(weaponName ? weaponName : "STR_RIFLE", true), &itemId), ammo(clip, &itemId);
	rifle.setSlot(mod->getInventoryRightHand());
	rifle.moveToOwner(actor);
	rifle.setAmmoForSlot(0, &ammo);
	require(rifle.getAmmoForAction(BA_SNAPSHOT) == &ammo, "loading clip");

	Tile *wall = battle->getTile(start + Position(5, 0, 0));
	MapData *barrier = nullptr;
	int wallId = -1, wallSet = -1;
	Tile *secondary = battle->getTile(start + Position(7, 0, 0));
	std::vector<Tile*> drums;
	const int drumCount = setting("TEST_DRUMS");
	if (drumCount)
	{
		require(drumCount > 0 && drumCount <= 3, "unexpected drum count");
		barrier = placeDrums(battle, mod, start, drumCount, drums);
	}
	else if (setting("TEST_WALL") || scene == "chain")
	{
		barrier = placeWall(battle, start, end, wall, retained);
		const bool solid = replace || insert || blastWall || scene == "solid" || scene == "lob";
		if (scene == "plates" || retained || scene == "objective" || feedback || solid || aimAtWall || scene == "guided")
		{
			int id, set;
			wall->getMapData(&id, &set, O_WESTWALL);
			fuel = *barrier;
			if (retained || scene == "objective")
			{
				fuel.setFlags(false, true, false, 0, false, false, false, false, false);
				fuel.setSpecialType(scene == "objective" ? MUST_DESTROY : TILE, O_WESTWALL);
				fuel.setExplosive(0);
				fuel.setBlockValue(0, 1, 10, 0, 0, 0);
				fuel.setTUCosts(255, 255, 255);
			}
			fuel.setArmor(solid && scene != "breach" ? 255 : (scene == "fractional" ? 7 : 10));
			for (int height = 0; height < 12; ++height)
				fuel.setLoftID(barrier->getLoftID(7), height);
			fuel.setDieMCD(0);
			barrier = &fuel;
			wall->setMapData(barrier, id, set, O_WESTWALL);
			if (replace)
			{
				// Initially a thin panel. It will be replaced by solid terrain
				// at the very same voxel after the trajectory has been rolled.
				stair = fuel;
				stair.setArmor(5);
				wall->setMapData(&stair, id, set, O_WESTWALL);
				wallId = id;
				wallSet = set;
			}
			if (!solid && !aimAtWall)
				secondary->setMapData(barrier, id, set, O_WESTWALL);
		}
		if (insert)
		{
			wall->getMapData(&wallId, &wallSet, O_WESTWALL);
			wall->setMapData(nullptr, -1, -1, O_WESTWALL);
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
		// Put the bystander beside the last clear tile before the wall.
		// The rocket still flies straight down the original shooting lane.
		if (blastWall)
			require(battle->setUnitPosition(target, start + Position(4, 1, 0)), "splash placement");
		Options::forceFire = true;
		testGame.setCtrlPressedFlag(scene != "aimWall");
	}

	// A neighbour outside the tight line of fire distinguishes actual splash
	// damage from a big impact sprite with no area effect.
	BattleUnit *neighbour = nullptr;
	if (line)
	{
		// Put a second target directly behind a 1x1 unit or a 2x2 Reaper.
		// A converted enemy still has a hostile original faction. Use a
		// genuine friendly as a separate test of the XP and casualty rules.
		neighbour = addUnit("STR_SECTOID_SOLDIER", scene == "allyKill" ? FACTION_PLAYER : FACTION_HOSTILE);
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
		if (scene != "allyKill")
		{
			neighbour->getBaseStats()->health = 5000;
			neighbour->setFatalWound(1, BODYPART_HEAD);
			neighbour->heal(BODYPART_HEAD, 1, 5000);
		}
	}
	else if (scene == "fall")
	{
		// Put a soldier on a disposable floor above a clear shot.
		auto *above = battle->getTile(start + Position(6, 0, 1));
		for (auto part : {O_OBJECT, O_NORTHWALL, O_WESTWALL})
			above->setMapData(nullptr, -1, -1, part);
		int id, set;
		actor->getTile()->getMapData(&id, &set, O_FLOOR);
		stair = *actor->getTile()->getMapData(O_FLOOR);
		stair.setDieMCD(0);
		stair.setExplosive(0);
		above->setMapData(&stair, id, set, O_FLOOR);
		neighbour = addUnit("STR_SECTOID_SOLDIER");
		require(battle->setUnitPosition(neighbour, above->getPosition()), "place falling soldier");
	}
	else if (twoEnemies)
	{
		// At radius four, the blast visits the Reaper's far corner before its near side.
		const bool flank = scene == "flank";
		neighbour = addUnit(flank ? "STR_REAPER_TERRORIST" : "STR_SECTOID_SOLDIER");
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
	const auto *spawnItem = mod->getItem("STR_SMOKE_GRENADE", false);
	const auto countItems = [&]()
	{
		auto &items = *battle->getItems();
		return std::count_if(items.begin(), items.end(), [&](const BattleItem *item)
		{
			return spawnItem && item->getRules() == spawnItem;
		});
	};
	const bool timed = setting("TEST_TIMING");
	const bool countBlasts = scene == "blasts" || setting("TEST_PAYLOAD");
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
		// Shoot east. Turn the same target to present front, left, rear, right.
		if (facing || hull)
			target->setDirection((6 + n * 2) % 8);
		ammo.setAmmoQuantity(20);
		BattleAction action;
		action.actor = actor;
		action.weapon = &rifle;
		action.type = burst ? BA_AUTOSHOT : BA_SNAPSHOT;
		action.target = drums.empty() ? end : drums.front()->getPosition();
		if (aimAtWall)
			action.target = wall->getPosition();
		if (line && scene != "arc")
		{
			Options::forceFire = true;
			testGame.setCtrlPressedFlag(true);
			action.target = neighbour->getPosition();
		}
		if (scene == "guided")
		{
			action.type = BA_LAUNCH;
			action.target = start + Position(6, 0, 0);
			action.waypoints = {action.target, end};
		}
		action.updateTU();
		const int hp = target->getHealth(), priorHits = target->getStatistics()->hitCounter;
		const auto xp = *actor->getExpStats();
		const int tu = actor->getTimeUnits();
		if (checkSounds || feedback)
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
		// Include construction, simulation, animations and cleanup, excluding
		// New Battle setup, rendering and deliberate frame delays.
		using Clock = std::chrono::steady_clock;
		const auto begin = timed ? Clock::now() : Clock::time_point();
		if (facing)
			actor->setTurnsSinceSpottedByFaction(target->getFaction(), 255);
		Position entry;
		if (grenade)
		{
			// A real grenade in the occupied tile has no projectile contact.
			auto *bomb = battle->createItemForTile("STR_GRENADE", target->getTile());
			entry = end.toVoxel() + Position(8, 8, 2);
			queue->statePushFront(new ExplosionBState(queue, entry, BattleActionAttack{BA_NONE, actor, bomb, bomb}));
		}
		else
		{
			queue->statePushFront(new ProjectileFlyBState(queue, action));
			require(map->getProjectile(), "weapon did not fire");
			if (trail && *trail)
				require(map->getProjectile()->getParticle(0) == mod->getItem(trail, true)->getBulletSprite(),
				        "wrong trail on the camera pellet");
			// On unpatched OXCE the map always follows the lead pellet.
			entry = map->getProjectile()->getPosition(100000);
		}
		const Position last = entry.toTile();
		if (blastWall)
			require(last == wall->getPosition(), "rocket missed the wall");
		if (!drums.empty())
			require(last == drums.front()->getPosition(), "missed fuel drum");
		bool checked = false;
		// Leave an empty lane after the last wall, with the original aim fixed.
		if (scene == "exit")
			require(battle->setUnitPosition(target, end + Position(0, 2, 0)), "cannot clear lane");
		if (feedback)
		{
			for (auto *tile : {wall, secondary})
				tile->setVisible((scene == "sparks" ? 1 : 0) - tile->getVisible());
		}
		const bool missed = !battle->getTile(last);
		int ticks = 0, frames = 0, blasts = 0;
		int impactTicks = 0;
		bool placed = false;
		if (insert || scene == "fall")
			require(last == end, "expected a clear shot before adding cover");
		if (replace)
		{
			require(last == wall->getPosition(), "expected initial panel");
			wall->setMapData(barrier, wallId, wallSet, O_WESTWALL);
		}
		if (scene == "fall")
		{
			// Pause flight after launch, resolve gravity through OXCE's state
			// queue, then resume the same shot with a new body in the lane.
			auto *floor = neighbour->getTile();
			floor->destroy(O_FLOOR, TILE);
			battle->getTileEngine()->applyGravity(floor);
			require(battle->getUnitsFalling(), "no fall after collapse");
			battle->setUnitsFalling(false);
			queue->statePushFront(new UnitFallBState(queue));
			while (!battle->getFallingUnits()->empty())
			{
				require(++ticks < 100, "fall stalled");
				queue->handleState();
			}
			require(neighbour->getPosition() == start + Position(6, 0, 0), "failed to land in lane");
		}
		bool collapsed = false;
		while (!queue->getStates().empty())
		{
			require(++ticks < 500, "state queue stalled");
			const bool flying = map->getProjectile() != nullptr;
			if (flying)
			{
				++frames;
				if (scene == "exit" && map->getProjectile()->getPosition().x > secondary->getPosition().toVoxel().x + 2)
					checked = true;
				// The shot already has its path. Test new cover in front, behind,
				// and on both sides of the same in-flight projectile.
				const bool wait = scene == "behind" || twoWalls;
				if (insert && !placed && (!wait || map->getProjectile()->getPosition().toTile().x > start.x + 5))
				{
					placed = true;
					wall->setMapData(barrier, wallId, wallSet, O_WESTWALL);
					if (twoWalls)
						secondary->setMapData(barrier, wallId, wallSet, O_WESTWALL);
					if (scene == "insertArc")
						for (int z = 1; z < battle->getMapSizeZ(); ++z)
							battle->getTile(start + Position(5, 0, z))->setMapData(barrier, wallId, wallSet, O_WESTWALL);
				}
				if (!timed && n == 0)
					map->draw();
				// Mode 2 sends one click, even when a shot crosses several barriers.
				if ((!insert || placed) && (skip == 1 || (skip == 2 && frames == 1)))
					queue->getStates().front()->cancel();
			}
			queue->handleState();
			if (scene == "impactClock" && map->getProjectile() && !map->getExplosions()->empty())
			{
				// The rifle hit advances every 50 ms. At 16 ms per flight tick
				// the first three transitions are on ticks 4, 7 and 10 after contact.
				const auto *hit = map->getExplosions()->front();
				if (impactTicks <= 10)
					require(hit->getCurrentFrame() == clip->getHitAnimation() + impactTicks * 16 / 50,
					        "wrong in-flight impact cadence");
				++impactTicks;
			}
#ifdef OXCE_PROJECTILE_PIERCING
			if (feedback && !checked && wall->getMapData(O_WESTWALL) != barrier)
			{
				checked = true;
				auto *shot = map->getProjectile();
				require(shot && shot->piercing, "expected continuing projectile");
				const auto exit = shot->piercing->exitPoint();
				require(exit.x > entry.x, "missing exit voxel");
				map->invalidate();
				map->draw();
				for (auto point : {entry, exit})
				{
					Position pixel;
					map->getCamera()->convertVoxelToScreen(point, &pixel);
					require((map->getPixel(pixel.x, pixel.y) == Palette::blockOffset(1) + 1)
					        == (scene == "sparks"), "incorrect piercing flash visibility");
					if (point == entry)
						require((map->getPixel(pixel.x - 2, pixel.y - 2) == Palette::blockOffset(1) + 1)
						        == (scene == "sparks"), "incorrect breach debris visibility");
				}
			}
#endif
			collapsed |= target->getStatus() == STATUS_COLLAPSING;
			if (aimAtWall && flying && !map->getProjectile())
				require(map->getExplosions()->size() == size_t(clip->getShotgunPellets()),
				        "lost pellets on a wall shot");
			// Fast-forwarded shells expose all impact sprites before their first animation tick.
			if (flying && !map->getProjectile() && countBlasts)
			{
				for (const auto *effect : *map->getExplosions())
					blasts += effect->isBig();
				if (!timed)
					map->draw();
			}
			// The final direct hit keeps the normal ammo art.
			if (checkSounds && !feedback && flying && !map->getProjectile())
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
		if (timed)
			std::cout << "shot_ns " << std::chrono::duration_cast<std::chrono::nanoseconds>(Clock::now() - begin).count() << '\n';
		require(!map->getProjectile() && map->getExplosions()->empty(), "orphaned shot");
		if (facing)
			require(actor->getTurnsSinceSpottedByFaction(target->getFaction()) == 0,
			        "direct explosive hit failed to reveal the shooter");
		if (scene == "impactClock")
			require(impactTicks > 10, "missing in-flight animation");
		if (scene == "exit" && !skip)
			require(checked, "pellet disappeared before emerging from the second wall");
		if (feedback)
		{
			require(checked, "did not cross wall");
			require(playing(mod, 13) == setting("TEST_SOUND_13"), "wrong piercing sound count");
			SDL_PauseAudio(0);
		}
		// OXCE animates an AP death but immediately drops an HE casualty.
		if (scene == "allyKill")
			require(neighbour->isOut() && neighbour->getHealth() <= 0, "friendly survived lethal round");
		if (mixedKill)
			require(target->getHealth() <= 0 && collapsed == (scene == "apKill"), "wrong killing pellet");
		for (auto *tile : drums)
			require(tile->getMapData(O_OBJECT) != barrier, "fuel drum survived");
		if (scene == "chain")
			require(secondary->getMapData(O_WESTWALL) != barrier, "secondary panel survived");
		if (scene == "chain" || !drums.empty())
			require(!battle->getTileEngine()->checkForTerrainExplosions(), "unresolved chain reaction");
		if (checkSounds && !feedback)
		{
			require(playing(mod, 22) == setting("TEST_SOUND_22"), "wrong rifle impact count");
			require(playing(mod, 13) == setting("TEST_SOUND_13"), "wrong cannon impact count");
			SDL_PauseAudio(0);
		}
#ifdef OXCE_PROJECTILE_PIERCING
		if (retained)
		{
			for (auto *panel : {wall, secondary})
			{
				auto pos = panel->getPosition();
				auto *before = battle->getTile(pos - Position(1, 0, 0));
				const auto *marks = battle->getWallMarks(pos, O_WESTWALL);
				if (scene == "chance" && panel->getMapData(O_WESTWALL) != barrier)
				{
					require(!marks, "mark survived a random breach");
					continue;
				}
				require(panel->getMapData(O_WESTWALL) == barrier, "piercing destroyed cover");
				require(battle->getPathfinding()->isBlockedDirection(actor, before, 2), "puncture opened movement");
				require(battle->getTileEngine()->horizontalBlockage(before, panel, DT_NONE) > 0, "puncture opened sight");
				const bool paid = scene == "chance" || scene == "exit" || scene == "fractional" || scene == "kept" || (scene == "keptOnce" && panel == wall);
				require(bool(marks) == paid, "wrong pierced wall count");
				if (marks)
				{
					require(marks->front().second == (clip->getPierceType() == 2), "wrong mark style");
					require(battle->getTileEngine()->voxelCheck(marks->front().first, actor) == V_WESTWALL,
					        "an unrelated shot can use the hole");
				}
			}
		}
#endif
		require(20 - ammo.getAmmoQuantity() == (grenade ? 0 : burst ? 3 : 1), "wrong ammo cost");
		const int strikes = target->getStatistics()->hitCounter - priorHits;
		const auto gained = *actor->getExpStats() - xp;
		// An aimed blast can train on two hostiles. Extras share one further point.
		require(!insert || placed, "missed wall insertion");
		// Legacy blasts can award XP per occupied tile on a 2x2 hull.
		const int cap = hull ? 5 : (twoEnemies || scene == "training") ? 3 : 2;
		require(gained.firing <= cap * (burst ? 3 : 1), "pellet XP cap exceeded");
		require(strikes <= std::max(1, clip->getShotgunPellets()) * (burst ? 3 : 1), "duplicate hits");
		for (size_t i = oldUnits; i < battle->getUnits()->size(); ++i)
		{
			auto *spawn = battle->getUnits()->at(i);
			require(spawn->getHealth() == spawn->getBaseStats()->health && !spawn->getStunlevel(),
				"spawn was hurt by its own shell");
		}
		std::cout << strikes << ' ' << hp - target->getHealth() << ' ' << gained.firing << ' '
			<< tu - actor->getTimeUnits() << ' ' << frames << ' ' << missed << ' '
			<< (target->isOut() && target->getHealth() <= 0) << ' '
			<< (barrier && wall->getMapData(drums.empty() ? O_WESTWALL : O_OBJECT) != barrier) << ' '
			<< blasts << ' ' << battle->getUnits()->size() - oldUnits << ' '
			<< countItems() - oldItems << ' '
			<< (neighbour ? neighbourHP - neighbour->getHealth() : 0) << ' '
			<< target->getStunlevel() << ' ' << RNG::getSeed() << ' ' << gained.throwing << '\n';
	}
	rifle.moveToOwner(nullptr);
	rifle.setAmmoForSlot(0, nullptr);
#ifdef OXCE_PROJECTILE_PIERCING
	if (scene == "kept" && !timed)
	{
		// Let the last 192 ms flash expire before sampling the permanent mark.
		SDL_Delay(220);
		map->think();
		const Position pos = wall->getPosition();
		const auto marks = *battle->getWallMarks(pos, O_WESTWALL);
		const Position voxel = marks.front().first;
		wall->setVisible(1 - wall->getVisible());
		map->getCamera()->centerOnPosition(pos);
		auto sample = [&]()
		{
			map->invalidate();
			map->draw();
			Position at;
			map->getCamera()->convertVoxelToScreen(voxel, &at);
			return std::make_pair(map->getPixel(at.x, at.y), map->getPixel(at.x - 1, at.y));
		};
		const auto marked = sample();
		wall->setVisible(-1);
		const auto hidden = sample();
		wall->setVisible(1);
		require(sample() == marked, "mark changed on redraw");
		battle->clearWallMarks(pos, O_WESTWALL);
		const auto clean = sample();
		require(marked != clean && hidden == clean, "mark missing or drawn in fog");
		require(marked.first > clean.first, "missing dark centre");
		require(marks.front().second ? marked.second > clean.second : marked.second < clean.second,
			"expected a singed beam rim or a bright chip");
		for (const auto &mark : marks)
			battle->markWall(mark.first, O_WESTWALL, mark.second);

		// Only the latest strike at a voxel should colour its rim.
		battle->markWall(voxel, O_WESTWALL, !marks.front().second);
		const auto *changed = battle->getWallMarks(pos, O_WESTWALL);
		require(changed->size() == marks.size() && changed->back().second != marks.front().second,
			"beam and bullet marks stacked at one voxel");
		for (const auto &mark : marks)
			battle->markWall(mark.first, O_WESTWALL, mark.second);

		// A puncture lights the wall immediately, then visibility changes
		// must hide even an active flash without waiting for its next tick.
		require(map->addPiercingSpark(voxel, Map::SparkType::Puncture), "missing visible puncture");
		// A second pellet two voxels away would paint over the first
		// core with its darker rim if the contacts were not clustered.
		const Position nearby = voxel + Position(0, 0, voxel.z % Position::TileZ < 12 ? 2 : -2);
		require(map->addPiercingSpark(nearby, Map::SparkType::Puncture), "lost clustered hit");
		const auto flash = sample();
		const auto gold = Palette::blockOffset(1);
		require(flash.first == gold && flash.second == gold, "missing or doubled puncture flash");

		// A shot travelling west and south projects straight left. The
		// leading spark must brighten that side alone, even at the same hit.
		require(map->addPiercingSpark(voxel, Map::SparkType::Exit, Position(-1, 1, 0)), "missing exit");
		map->draw();
		Position pixel;
		map->getCamera()->convertVoxelToScreen(voxel, &pixel);
		require(map->getPixel(pixel.x - 2, pixel.y) == gold && map->getPixel(pixel.x + 2, pixel.y) != gold,
			"exit spray did not follow the shot");
		wall->setVisible(-1);
		require(!map->addPiercingSpark(voxel, Map::SparkType::Puncture) && sample() == hidden,
			"puncture visible through fog");

		// Stale save entries must not attach to a future wall or to the floor.
		require(!wall->getMapData(O_NORTHWALL), "unexpected north wall");
		battle->markWall(voxel, O_NORTHWALL, false);
		battle->markWall(voxel, O_FLOOR, false);
		YAML::YamlRootNodeWriter writer(1000000);
		writer.setAsMap();
		battle->save(writer["battleGame"]);
		YAML::YamlRootNodeReader reader(writer.emit(), "piercing round trip");
		SavedBattleGame restored(mod, testGame.getLanguage());
		restored.load(reader["battleGame"], mod, testGame.getSavedGame());
		restored.loadMapResources(mod);
		const auto *saved = restored.getWallMarks(pos, O_WESTWALL);
		require(saved && *saved == marks, "marks lost in save/load");
		require(!restored.getWallMarks(pos, O_NORTHWALL) && !restored.getWallMarks(pos, O_FLOOR),
			"loaded marks for absent or invalid wall faces");
		// Repeated bursts must not grow the save without bound. North and
		// west marks belong to separate faces of the same tile.
		for (int z = 0; z < 20; ++z)
			restored.markWall(pos.toVoxel() + Position(8, 0, z), O_NORTHWALL, false);
		restored.markWall(pos.toVoxel() + Position(8, 0, 19), O_NORTHWALL, false);
		const auto *north = restored.getWallMarks(pos, O_NORTHWALL);
		require(north && north->size() == 16 && north->front().first.z == pos.z * 24 + 4,
			"marks are unbounded or duplicate");
		restored.markWall(pos.toVoxel() + Position(8, 0, 4), O_NORTHWALL, false);
		restored.markWall(pos.toVoxel() + Position(8, 0, 20), O_NORTHWALL, false);
		require(north->size() == 16 && (*north)[14].first.z == pos.z * 24 + 4,
			"a recent strike was evicted before an older mark");
		restored.getTile(pos)->destroy(O_WESTWALL, TILE);
		require(restored.getWallMarks(pos, O_NORTHWALL), "other face lost its marks");
		require(!restored.getWallMarks(pos, O_WESTWALL), "mark survived demolition");
		require(restored.getWallMarks(secondary->getPosition(), O_WESTWALL), "other wall lost its marks");
	}
#endif
	if (scene == "impactVisibility")
	{
		// Isolate two simultaneous hit sprites from the pellet spread. A visible
		// hit must not reveal the other one, even on previously explored ground.
		auto *seen = battle->getTile(start + Position(4, 0, 0));
		auto *other = battle->getTile(start + Position(7, 0, 0));
		seen->setVisible(1 - seen->getVisible());
		other->setVisible(-other->getVisible());
		const Position center(8, 8, 10);
		Explosion first(seen->getPosition().toVoxel() + center, 26);
		Explosion second(other->getPosition().toVoxel() + center, 26);
		auto *hits = map->getExplosions();
		map->getCamera()->centerOnPosition(other->getPosition());
		auto sample = [&]()
		{
			map->invalidate();
			map->draw();
			Position at;
			map->getCamera()->convertVoxelToScreen(second.getPosition(), &at);
			std::vector<Uint8> pixels;
			for (int y = at.y - 15; y < at.y + 17; ++y)
				for (int x = at.x - 15; x < at.x + 17; ++x)
					pixels.push_back(map->getPixel(x, y));
			return pixels;
		};
		hits->push_back(&first);
		const auto fog = sample();
		hits->push_back(&second);
		const auto hidden = sample();
		other->setVisible(1);
		const auto visible = sample();
		hits->pop_back();
		const auto clear = sample();
		hits->pop_back();
		require(visible != clear, "visible impact missing");
		require(hidden == fog, "another impact revealed a hit in fog");
	}
	return 0;
}
catch (const std::exception &error)
{
	std::cerr << error.what() << '\n';
	return 1;
}
