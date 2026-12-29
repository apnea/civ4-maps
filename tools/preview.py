#!/usr/bin/env python2
"""Preview civ4-maps map scripts without launching the game.

Runs a map script's generatePlotTypes() against a stub of the Civ4
Python interface, prints the result as ASCII, and (for the Isles
landmass) checks the capacity, size and separation invariants on the
OUTPUT map.

Usage, normally via preview.sh from the repo root:
  python tools/preview.py --script TectonicsPlus --landmass 4 \
      --width 84 --height 52 --teams 6 --seed 7 --check
"""

import optparse
import random
import sys
import types

PLOT_OCEAN, PLOT_LAND, PLOT_HILLS, PLOT_PEAK = 0, 1, 2, 3

# Beyond the Sword's standard map grids.
MAP_SIZES = {"duel": (56, 36), "tiny": (66, 42), "small": (80, 50),
	"standard": (84, 52), "large": (92, 58), "huge": (128, 80)}

# Bonus ids handed out by the stub's getInfoTypeForString. Ids 101-103
# are seafood, 201+ the happy luxuries (200+ marks a luxury for the
# checker); FEATURE_IDS are feature ids, never passed to addBonusType.
BONUS_IDS = {"BONUS_FISH": 101, "BONUS_CLAM": 102, "BONUS_CRAB": 103,
	"BONUS_DYE": 201, "BONUS_INCENSE": 202, "BONUS_SILK": 203,
	"BONUS_SPICES": 204, "BONUS_WINE": 205, "BONUS_SUGAR": 206,
	"BONUS_FUR": 207, "BONUS_IVORY": 208, "BONUS_DEER": 209,
	"BONUS_GOLD": 210, "BONUS_SILVER": 211, "BONUS_GEMS": 212,
	"BONUS_STONE": 213, "BONUS_MARBLE": 214,
	"BONUS_HORSE": 215, "BONUS_IRON": 216}
FEATURE_IDS = {"FEATURE_FOREST": 301, "FEATURE_JUNGLE": 302}
TERRAIN_IDS = {"TERRAIN_GRASS": 400, "TERRAIN_PLAINS": 403,
	"TERRAIN_TUNDRA": 401, "TERRAIN_SNOW": 402, "TERRAIN_DESERT": 404}
IMPROVEMENT_IDS = {"IMPROVEMENT_GOODY_HUT": 501}
SEAFOOD_IDS = (101, 102, 103)

# ---------------------------------------------------------------- stubs

class Rand(object):
	def __init__(self, seed):
		random.seed(seed)
	def get(self, n, msg=None):
		if n <= 0:
			return 0
		return random.randrange(n)

class PlotType(object):
	pass

class PlayerStub(object):
	def __init__(self, game, i):
		self.game = game
		self.i = i
	def isEverAlive(self):
		return self.i < self.game.players
	def isBarbarian(self):
		return False
	def getTeam(self):
		return self.i * self.game.teams // self.game.players

class PlotStub(object):
	def __init__(self, x, y, water, area, terrain, hill, peak):
		self.x = x
		self.y = y
		self.water = water
		self.area = area
		self.terrain = terrain
		self.hill = hill
		self.peak = peak
		self.bonus = -1
		self.improvement = -1
		self.feature = -1
	def isWater(self):
		return self.water
	def getArea(self):
		return self.area
	def getX(self):
		return self.x
	def getY(self):
		return self.y
	def getTerrainType(self):
		return self.terrain
	def getPlotType(self):
		if self.water:
			return PLOT_OCEAN
		if self.peak:
			return PLOT_PEAK
		if self.hill:
			return PLOT_HILLS
		return PLOT_LAND
	def isHills(self):
		return self.hill
	def isPeak(self):
		return self.peak
	def getBonusType(self, ignore):
		return self.bonus
	def getFeatureType(self):
		return self.feature
	def setFeatureType(self, ftype, variety):
		self.feature = ftype
	def getImprovementType(self):
		return self.improvement
	def setImprovementType(self, itype):
		self.improvement = itype
	def canHaveFeature(self, ftype):
		return (not self.water) and (not self.peak) and self.feature == -1
	def canHaveBonus(self, btype, ignoreAreas):
		if self.bonus != -1:
			return False
		if self.water:
			return btype in SEAFOOD_IDS
		if self.peak:
			return False # nothing on peaks, like the exe
		# Terrain/feature/hill gates mirror the stock CIV4BonusInfos.xml:
		if btype == 201: # dye: jungle on grass, flat
			return self.terrain == 400 and self.feature == 302
		if btype == 202: # incense: desert only; the stub has no desert
			return False
		if btype == 203: # silk: forest on grass or plains, flat
			return self.terrain in (400, 403) and self.feature == 301
		if btype == 204: # spices: forest or jungle on grass or plains
			return self.terrain in (400, 403) and self.feature in (301, 302)
		if btype == 205: # wine: plains
			return self.terrain == 403
		if btype == 206: # sugar: jungle on grass, flat
			return self.terrain == 400 and self.feature == 302
		if btype == 207: # fur: tundra or snow forest
			return self.terrain in (401, 402) and self.feature == 301
		if btype == 208: # ivory: jungle on plains, flat
			return self.terrain == 403 and self.feature == 302
		if btype == 209: # deer: tundra forest
			return self.terrain == 401 and self.feature == 301
		if btype == 210: # gold: plains or desert hills
			return self.terrain in (403, 404) and self.hill
		if btype == 211: # silver: tundra or snow hills
			return self.terrain in (401, 402) and self.hill
		if btype == 212: # gems: jungle on grass hills
			return self.terrain == 400 and self.feature == 302 and self.hill
		if btype == 213: # stone: plains or desert, hill or flat
			return self.terrain in (403, 404)
		if btype == 214: # marble: plains, tundra or snow, hill or flat
			return self.terrain in (403, 401, 402)
		if btype == 215: # horse: grass, plains or tundra, flat only
			return self.terrain in (400, 403, 401) and not self.hill
		if btype == 216: # iron: all terrains, hill or flat
			return self.terrain in (400, 403, 404, 401, 402)
		# Anything unmodelled (seafood on land, ...) never passes in
		# the stub: only the script's own placement paths use these
		# gates.
		return False
	def setBonusType(self, btype):
		self.bonus = btype

class GameStub(object):
	def __init__(self, players, teams, seed):
		self.players = players
		self.teams = teams
		self.rand = Rand(seed)
	def countCivPlayersEverAlive(self):
		return self.players
	def countCivTeamsAlive(self):
		return self.teams
	def getMapRand(self):
		return self.rand

class MapStub(object):
	def __init__(self, w, h, options):
		self.w = w
		self.h = h
		self.options = options
		self.plots = {}
	def getGridWidth(self):
		return self.w
	def getGridHeight(self):
		return self.h
	def getCustomMapOption(self, i):
		return self.options[i]
	def buildPlots(self, plotTypes):
		# Flood-fill land components into area ids (0 = water), like
		# the exe's areas, so bonus passes can reason per island.
		label = [0] * (self.w * self.h)
		area = 0
		for start in range(self.w * self.h):
			if plotTypes[start] == PLOT_OCEAN or label[start] != 0:
				continue
			area += 1
			queue = [start]
			label[start] = area
			while len(queue) > 0:
				i = queue.pop()
				x = i % self.w
				y = i // self.w
				for nx, ny in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)):
					nx %= self.w
					if ny < 0 or ny >= self.h:
						continue
					j = ny * self.w + nx
					if plotTypes[j] != PLOT_OCEAN and label[j] == 0:
						label[j] = area
						queue.append(j)
		self.plots = {}
		for y in range(self.h):
			for x in range(self.w):
				i = y * self.w + x
				# Terrain by latitude band, rough but enough to model
				# the terrain-gated resources: rim rows tundra,
				# extreme rows snow, warm middle grass with plains
				# sprinkles. No desert: incense stays absent in
				# previews, like dry archipelago maps in game.
				if y <= self.h / 16 or y >= self.h * 15 / 16:
					terrain = 402
				elif y <= self.h / 8 or y >= self.h * 7 / 8:
					terrain = 401
				elif (x + y) % 4 == 0:
					terrain = 403
				else:
					terrain = 400
				kind = plotTypes[i]
				self.plots[(x, y)] = PlotStub(x, y,
					kind == PLOT_OCEAN, label[i], terrain,
					kind == PLOT_HILLS, kind == PLOT_PEAK)
	def recalculateAreas(self):
		pass # areas are fixed when plots are built
	def plot(self, x, y):
		return self.plots.get((x % self.w, y))

class GlobalContextStub(object):
	"""One instance, so game/map state is shared like the real gc."""
	game = None
	map = None
	def getGame(self):
		return self.game
	def getMap(self):
		return self.map
	def getMAX_PLAYERS(self):
		return 19
	def getPlayer(self, i):
		return PlayerStub(self.game, i)
	def getInfoTypeForString(self, name):
		if name in BONUS_IDS:
			return BONUS_IDS[name]
		if name in TERRAIN_IDS:
			return TERRAIN_IDS[name]
		return IMPROVEMENT_IDS.get(name, FEATURE_IDS.get(name, -1))

class PlotTypesStub:
	PLOT_OCEAN = PLOT_OCEAN
	PLOT_LAND = PLOT_LAND
	PLOT_HILLS = PLOT_HILLS
	PLOT_PEAK = PLOT_PEAK

class Dummy(object):
	def __call__(self, *a, **k):
		return self
	def __getattr__(self, name):
		return self

def installStubs(gc):
	ext = types.ModuleType("CvPythonExtensions")
	ext.PlotTypes = PlotTypesStub
	ext.TerrainTypes = PlotType()
	ext.FeatureTypes = PlotType()
	ext.FeatureTypes.NO_FEATURE = -1
	ext.CyMap = lambda: gc.map
	ext.CyGlobalContext = lambda: gc
	ext.CyTranslator = Dummy()
	ext.CyPythonMgr = Dummy()
	sys.modules["CvPythonExtensions"] = ext
	for name in ("CvUtil", "CvUtilError"):
		sys.modules[name] = types.ModuleType(name)
	mgu = types.ModuleType("CvMapGeneratorUtil")
	mgu.TerrainGenerator = Dummy
	mgu.FeatureGenerator = Dummy
	mgu.NoIceFeatureGenerator = Dummy
	def getAreas():
		raise NotImplementedError("preview does not run findStartingPlot")
	mgu.getAreas = getAreas
	mgu.findStartingPlot = getAreas
	sys.modules["CvMapGeneratorUtil"] = mgu
	sys.modules["Popup"] = types.ModuleType("Popup")
	return ext

# ---------------------------------------------------------------- analysis

def landComponents(plotTypes, w, h):
	island = [0] * (w * h)
	count = 0
	for start in range(w * h):
		if plotTypes[start] == PLOT_OCEAN or island[start] != 0:
			continue
		count += 1
		queue = [start]
		island[start] = count
		while len(queue) > 0:
			i = queue.pop()
			x = i % w
			y = i // w
			for nx, ny in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)):
				nx %= w
				if ny < 0 or ny >= h:
					continue
				j = ny * w + nx
				if plotTypes[j] != PLOT_OCEAN and island[j] == 0:
					island[j] = count
					queue.append(j)
	return island, count

def minSeparation(plotTypes, island, nIslands, w, h, separation):
	"""Worst-case (smallest) shore-to-shore water gap over all island pairs."""
	worst = None
	for a in range(1, nIslands + 1):
		dist = {}
		frontier = []
		for i in range(w * h):
			if island[i] == a:
				dist[i] = 0
				frontier.append(i)
		steps = 0
		while steps < separation and len(frontier) > 0:
			nxt = []
			for i in frontier:
				x = i % w
				y = i // w
				for nx, ny in ((x + 1, y), (x - 1, y), (x, y - 1), (x, y + 1)):
					nx %= w
					if ny < 0 or ny >= h:
						continue
					j = ny * w + nx
					if j in dist:
						continue
					dist[j] = steps + 1
					other = island[j]
					if other != 0 and other != a:
						gap = steps + 1
						if worst is None or gap < worst:
							worst = gap
					elif other == 0:
						nxt.append(j)
			frontier = nxt
			steps += 1
	return worst

def render(plotTypes, w, h):
	chars = {PLOT_OCEAN: ".", PLOT_LAND: "#", PLOT_HILLS: "h", PLOT_PEAK: "^"}
	lines = []
	for y in range(h):
		lines.append("".join(chars[plotTypes[y * w + x]] for x in range(w)))
	return "\n".join(lines)

# ---------------------------------------------------------------- main

def centroidSpread(island, nIslands, w, h):
	"""Centroid nearest-neighbour distances between islands, sorted."""
	centroids = []
	for a in range(1, nIslands + 1):
		xs = []
		sy = count = 0
		for i in range(w * h):
			if island[i] == a:
				xs.append(i % w)
				sy += i // w
				count += 1
		xs.sort()
		shift = 0
		if xs[-1] - xs[0] > w / 2:
			# Island straddles the wrap seam: re-centre before averaging
			# so the mean is not dragged into the middle of the map.
			shift = w / 2
			xs = [(x + shift) % w for x in xs]
		cx = (sum(xs) / count + shift) % w
		centroids.append((float(cx), float(sy) / count))
	dists = []
	for i in range(nIslands):
		for j in range(i + 1, nIslands):
			dx = abs(centroids[i][0] - centroids[j][0])
			if dx > w - dx:
				dx = w - dx
			dy = centroids[i][1] - centroids[j][1]
			dists.append((dx * dx + dy * dy) ** 0.5)
	dists.sort()
	return dists

def main():
	p = optparse.OptionParser()
	p.add_option("--script", default="TectonicsPlus")
	p.add_option("--size", default="standard",
		help="duel|tiny|small|standard|large|huge (or --width/--height)")
	p.add_option("--width", type="int", default=None)
	p.add_option("--height", type="int", default=None)
	p.add_option("--players", type="int", default=6)
	p.add_option("--teams", type="int", default=None,
		help="defaults to --players (solo: one team per civ)")
	p.add_option("--landmass", type="int", default=8)
	p.add_option("--aridity", type="int", default=2,
		help="0 arid, 1 normal, 2 wet, 3 no-ice (script default)")
	p.add_option("--constraint", type="int", default=1,
		help="Corridors constraint: 0 low, 1 medium, 2 high")
	p.add_option("--water", type="int", default=1,
		help="Corridors water: 0 low, 1 medium (30%), 2 high")
	p.add_option("--seed", type="int", default=1)
	p.add_option("--check", action="store_true", default=False)
	p.add_option("--quiet", action="store_true", default=False)
	opts, _ = p.parse_args()
	if (opts.width is None) != (opts.height is None):
		p.error("--width and --height go together, or use --size")
	if (opts.width is not None) and "--size" in sys.argv:
		p.error("use --size or --width/--height, not both")
	if opts.width is None:
		size = opts.size.lower()
		if size not in MAP_SIZES:
			p.error("unknown --size '%s' (known: %s)"
				% (opts.size, ", ".join(sorted(MAP_SIZES))))
		opts.width, opts.height = MAP_SIZES[size]
	if opts.teams is None:
		opts.teams = opts.players
	if opts.players < opts.teams:
		p.error("--players (%d) must be >= --teams (%d): every team needs at least one player"
			% (opts.players, opts.teams))

	gc = GlobalContextStub()
	gc.game = GameStub(opts.players, opts.teams, opts.seed)
	gc.map = MapStub(opts.width, opts.height,
		[opts.landmass, opts.aridity, opts.constraint, opts.water])
	installStubs(gc)

	path = "maps/%s.py" % opts.script
	# The game exe defines these names in the map script namespace
	# (proven by stock scripts like Boreal.py and Terra.py using them
	# in top-level code), so the stub must too.
	g = {"__name__": "mapscript", "NiTextOut": lambda s: sys.stdout.write(s + "\n"),
		"true": True, "false": False}
	execfile(path, g)

	plotTypes = g["generatePlotTypes"]()
	gc.map.buildPlots(plotTypes)
	if not opts.quiet:
		print render(plotTypes, opts.width, opts.height)
	print "plots: %d x %d, seed %d, %d players -> %d teams" % (
		opts.width, opts.height, opts.seed, opts.players, opts.teams)

	fails = 0
	# This block is long: size/capacity/floor checks first, then the
	# bonus and goodie phases, then cold-resource, luxury, separation
	# (minSeparation) and spread (centroidSpread) audits at the very
	# bottom. Read the whole block before extending it - an audit for
	# a property may already exist further down.
	if opts.landmass == 8:
		island, n = landComponents(plotTypes, opts.width, opts.height)
		minSize = g.get("ISLES_MIN_SIZE")
		sizes = {}
		for i in range(opts.width * opts.height):
			if island[i] != 0:
				sizes[island[i]] = sizes.get(island[i], 0) + 1
		main_sizes = []
		out_sizes = []
		for key in sorted(sizes.keys()):
			if minSize is not None and sizes[key] >= minSize:
				main_sizes.append(sizes[key])
			elif sizes[key] >= 2:
				out_sizes.append(sizes[key])
			# 1-tile components are volcanic arc islets: scenic rocks,
			# never settlements, so no settle-size rule applies.
		print "islands: %d main (expected %d) + %d outposts, min target %s" % (
			len(main_sizes), opts.teams, len(out_sizes), minSize)
		print "main sizes: %s" % main_sizes
		print "outpost sizes: %s" % out_sizes
		poleDeg = 0.0
		for i in range(opts.width * opts.height):
			if island[i] != 0:
				deg = abs(opts.height / 2.0 - (i // opts.width)) * 180.0 / opts.height
				if deg > poleDeg:
					poleDeg = deg
		print "land latitude span: poleward-most land ~%d deg from the equator" % int(poleDeg + 0.5)
		# Capacity: one team slot per full minimum-island size of land,
		# capped at two teams per island, matching placement.
		capacity = 0
		shared_capable = 0
		if minSize is not None:
			for s in main_sizes:
				cap = s / minSize
				if cap > 2:
					cap = 2
				capacity += cap
				if s >= 2 * minSize:
					shared_capable += 1
		print "capacity: %d team slots for %d teams (%d islands shared-capable)" % (
			capacity, opts.teams, shared_capable)
		if len(main_sizes) != opts.teams:
			print "FAIL: island count %d != team count %d" % (
				len(main_sizes), opts.teams)
			fails += 1
		if capacity < opts.teams:
			print "FAIL: island capacity %d below team count %d (would stack teams)" % (
				capacity, opts.teams)
			fails += 1
		if minSize is not None:
			short = [s for s in main_sizes if s < minSize]
			if short:
				print "FAIL: islands below minimum size %d: %s" % (minSize, short)
				fails += 1
			intended = opts.width * opts.height / 200
			if minSize < intended:
				print "WARN: island minimum relaxed from %d to %d (crowded map, or a growth bug shrinking islands)" % (
					intended, minSize)
		print "outposts: %d (2+ tiles), plus %d single-tile arc islets" % (
			len(out_sizes), len(sizes) - len(out_sizes) - len(main_sizes))
		if opts.teams >= 2 and len(out_sizes) == 0:
			print "WARN: no outpost islands generated"
		# Bonus phase: run the script's seafood hook over the stub map
		# and require every outpost to end up with an adjacent bonus.
		for name, btype in sorted(BONUS_IDS.items(), key=lambda kv: kv[1]):
			g["addBonusType"]([btype])
		# Goodies phase: the game calls addGoodies after bonuses.
		g["addGoodies"]()
		seeds = g.get("ISLES_OUTPOST_SEEDS") or []
		unserved = 0
		for seed in seeds:
			served = 0
			for dx in range(-2, 3):
				for dy in range(-2, 3):
					p = gc.map.plot(seed[0] + dx, seed[1] + dy)
					if p is not None and p.getBonusType(-1) != -1:
						served = 1
			if not served:
				unserved += 1
		print "outpost seafood: %d/%d served" % (
			len(seeds) - unserved, len(seeds))
		if unserved:
			print "FAIL: %d outpost(s) without an adjacent seafood bonus" % unserved
			fails += 1
		# Goody huts: every outpost rewards the explorer with one.
		huts = 0
		for seed in seeds:
			served = 0
			for dx in range(-2, 3):
				for dy in range(-2, 3):
					p = gc.map.plot(seed[0] + dx, seed[1] + dy)
					if p is not None and p.getImprovementType() == 501:
						served = 1
			huts = huts + served
		print "outpost goody huts: %d/%d placed" % (huts, len(seeds))
		if huts < len(seeds):
			print "FAIL: %d outpost(s) without a goody hut" % (len(seeds) - huts)
			fails += 1
		# Luxury and cold-resource balance: every happy type carried,
		# none absent, no untradeable lone copies on main isles, and
		# how evenly the types spread. Outpost singles only WARN: a
		# 2-tile islet may genuinely have nowhere legal for a second
		# copy. Deer/fur are cold-gated: they are required only where
		# isles have tundra/snow ground.
		coldNames = {207: "fur (cold)", 209: "deer (cold)"}
		mineralNames = {210: "gold", 211: "silver", 212: "gems",
			213: "stone", 214: "marble"}
		strategicNames = {215: "horse", 216: "iron"}
		lux = []
		names = {}
		for name, btype in BONUS_IDS.items():
			if 200 <= btype < 300 and btype not in coldNames and btype not in mineralNames and btype not in strategicNames:
				lux.append((btype, name[6:].lower()))
			if btype >= 200:
				names[btype] = name[6:].lower()
		names.update(coldNames)
		names.update(mineralNames)
		lux.sort()
		areaTiles = {}
		coldTiles = {}
		tundraTiles = {}
		hillTiles = {}
		perArea = {}
		totals = {}
		for p in gc.map.plots.values():
			if p.isWater():
				continue
			a = p.getArea()
			areaTiles[a] = areaTiles.get(a, 0) + 1
			if p.hill:
				hillTiles[a] = hillTiles.get(a, 0) + 1
			if p.terrain == 401:
				tundraTiles[a] = tundraTiles.get(a, 0) + 1
			if p.terrain in (401, 402):
				coldTiles[a] = coldTiles.get(a, 0) + 1
			b = p.getBonusType(-1)
			if b >= 200:
				totals[b] = totals.get(b, 0) + 1
				perArea[(b, a)] = perArea.get((b, a), 0) + 1
		coldIsles = [a for a, t in coldTiles.items() if t >= 2]
		# Deer fits beside the fur pair only with enough FREE tundra:
		# fur prefers snow, and thin cold bands may be fully occupied
		# by default-placed bonuses. Probe legality like the passes do
		# instead of counting raw tiles - capacity models that count
		# tiles false-FAIL on crowded ground.
		deerFits = []
		for a in coldIsles:
			freeTundra = 0
			for p in gc.map.plots.values():
				if p.isWater() or p.getArea() != a:
					continue
				if p.terrain != 401 or p.getBonusType(-1) != -1:
					continue
				if p.canHaveBonus(209, False):
					freeTundra += 1
				else:
					orig = p.feature
					p.setFeatureType(301, -1)
					ok = p.canHaveBonus(209, False)
					p.setFeatureType(orig, -1)
					if ok:
						freeTundra += 1
			if freeTundra >= 2:
				deerFits.append(a)
		terrainCount = {}
		for p in gc.map.plots.values():
			if not p.isWater():
				terrainCount[p.terrain] = terrainCount.get(p.terrain, 0) + 1
		loneFixable = []
		loneStuck = []
		for (b, a), c in perArea.items():
			if c != 1:
				continue
			if b >= 210:
				continue # mineral singles are intended, not trade goods
			name = names[b]
			main = areaTiles.get(a, 0) >= minSize
			fixable = 0
			for p in gc.map.plots.values():
				if p.isWater() or p.getArea() != a:
					continue
				if p.getBonusType(-1) != -1:
					continue
				if p.canHaveBonus(b, False):
					fixable = 1
					break
				# Legal after feature planting? Probe like the pass.
				orig = p.feature
				p.setFeatureType(301, -1)
				ok = p.canHaveBonus(b, False)
				p.setFeatureType(orig, -1)
				if ok:
					fixable = 1
					break
			if fixable:
				if main:
					loneFixable.append(name + " (main isle " + str(a) + ")")
				else:
					loneFixable.append(name + " (outpost isle " + str(a) + ")")
			else:
				loneStuck.append(name + (" (main isle %d)" % a if main else " (outpost isle %d)" % a))
		emptyMains = 0
		for a, t in areaTiles.items():
			if t >= minSize:
				hosted = 0
				for (b, aa) in perArea:
					if aa == a:
						hosted = 1
						break
				if not hosted:
					emptyMains += 1
		carriedLux = len([b for b, _ in lux if b in totals])
		print "luxuries: %d of %d types carried, %d main isle(s) with none" % (
			carriedLux, len(lux), emptyMains)
		report = lux + sorted(coldNames.items()) + sorted(mineralNames.items())
		for b, name in report:
			hosts = []
			for (bb, a) in perArea:
				if bb == b and a not in hosts:
					hosts.append(a)
			print "  %-12s %2d copies on %d isle(s)" % (
				name, totals.get(b, 0), len(hosts))
		# Per-isle endowment: every main isle carries forge metals,
		# wonder production and at least one luxury pair.
		luxIds = [b for b, _ in lux] + coldNames.keys()
		bareMain = 0
		noMetal = 0
		noConstr = 0
		for a, t in areaTiles.items():
			if t < minSize:
				continue
			luxCopies = 0
			for b in luxIds:
				luxCopies = luxCopies + perArea.get((b, a), 0)
			if luxCopies < 2:
				bareMain = bareMain + 1
			met = 0
			for b in mineralNames:
				if b <= 212:
					met = met + perArea.get((b, a), 0)
			if met == 0 and hillTiles.get(a, 0) >= 2:
				noMetal = noMetal + 1
			con = perArea.get((213, a), 0) + perArea.get((214, a), 0)
			if con == 0:
				hostable = 0
				for p in gc.map.plots.values():
					if p.isWater() or p.getArea() != a:
						continue
					if p.getBonusType(-1) == -1 and (p.canHaveBonus(213, False) or p.canHaveBonus(214, False)):
						hostable = 1
						break
				if hostable:
					noConstr = noConstr + 1
		if bareMain:
			print "FAIL: %d main isle(s) without a luxury pair" % bareMain
			fails += 1
		if noMetal:
			print "FAIL: %d main isle(s) without forge metals on their hills" % noMetal
			fails += 1
		if noConstr:
			print "FAIL: %d main isle(s) without stone or marble despite valid ground" % noConstr
			fails += 1
		print "cold isles: %d" % len(coldIsles)
		for a in sorted(coldIsles):
			print "  cold isle area %d: %d cold (%d tundra, %d hills), fur %d, deer %d" % (
				a, coldTiles[a], tundraTiles.get(a, 0), hillTiles.get(a, 0),
				perArea.get((207, a), 0), perArea.get((209, a), 0))
		if coldIsles:
			# Cold isles earn their compensation pairs; both pairs only
			# where the ground mix fits fur and deer side by side.
			for a in coldIsles:
				if perArea.get((207, a), 0) == 0:
					print "FAIL: cold isle without fur (cold)"
					fails += 1
				if a in deerFits and perArea.get((209, a), 0) == 0:
					print "FAIL: cold isle without deer (cold)"
					fails += 1
			smallBare = [a for a in coldIsles
				if coldTiles[a] < 4 and perArea.get((207, a), 0) + perArea.get((209, a), 0) == 0]
			if smallBare:
				print "FAIL: small cold isle with no cold-resource pair"
				fails += 1
		# A luxury needs 2 hosts x 2 copies to trade, so a fully seeded
		# type costs ~6 capacity units (tiles/3 per isle, min 2); a map
		# whose capacity cannot cover every type is scarcity, not a
		# bug. Types whose ground terrain the map lacks (fewer than 4
		# tiles, enough for two pairs) are exempt.
		luxGround = {202: (404,), 205: (403,)}
		# Outpost capacity is optional (rule 4 is probabilistic), so
		# the spendable base counts main isles only.
		totalCap = 0
		for a, t in areaTiles.items():
			if t < minSize:
				continue
			cap = t / 3
			if cap < 2:
				cap = 2
			totalCap = totalCap + cap
		placeable = 0
		bare = []
		for b, name in lux:
			grounds = luxGround.get(b, (400, 403))
			have = 0
			for g in grounds:
				have = have + terrainCount.get(g, 0)
			if have < 4:
				bare.append(name)
			else:
				placeable = placeable + 1
		spendable = min(placeable, totalCap / 6)
		absent = [name for b, name in lux if b not in totals]
		failing = [name for name in absent if name not in bare]
		if bare:
			print "note: %s absent, map has too little ground for them" % (
				", ".join(bare))
		if failing:
			if carriedLux < spendable:
				print "FAIL: absent luxuries: %s" % ", ".join(failing)
				fails += 1
			else:
				print "note: %d type(s) dropped, map luxury capacity spent: %s" % (
					len(failing), ", ".join(failing))
		# Deer needs a fitting isle (enough tundra beside the fur pair);
		# on maps whose cold isles are tiny or snow-bound, fur (the
		# tradeable luxury) takes the ground first and deer's absence
		# is natural.
		absentCold = [(b, name) for b, name in sorted(coldNames.items()) if b not in totals]
		absentColdExpected = [name for b, name in absentCold
			if not (b == 209 and not deerFits)]
		if absentColdExpected and coldIsles:
			print "FAIL: cold isles present but absent cold resources: %s" % (
				", ".join(absentColdExpected))
			fails += 1
		if absentCold and not deerFits:
			print "note: no cold isle with room for deer, fur took the ground"
		if not coldIsles:
			print "note: no cold isles, deer/fur naturally absent"
		if loneFixable:
			print "FAIL: lone luxury copies with a legal second plot still free: %s" % (
				", ".join(loneFixable))
			fails += 1
		if loneStuck:
			print "WARN: lone luxury copies with no legal second plot: %s" % (
				", ".join(loneStuck))
		gap = minSeparation(plotTypes, island, n, opts.width, opts.height,
			3)
		if gap is None:
			print "smallest shore-to-shore water gap: >= 4 (search limit reached)"
			gap = 4
		else:
			print "smallest shore-to-shore water gap: %s (need >= 3)" % gap
		if gap < 3:
			print "FAIL: separation below 3 ocean tiles"
			fails += 1
		if n >= 2:
			spread = centroidSpread(island, n, opts.width, opts.height)
			print "centroid nearest-neighbour: closest %.1f, mean %.1f" % (
				spread[0], sum(spread) / len(spread))
		else:
			print "spread: n/a (single island)"
		if fails == 0:
			print "check: PASS"
	elif opts.landmass == 9:
		# Corridors invariants: the walkable graph must have one
		# component per landmass (no sealed regions), enough seating
		# capacity in plate regions at or above the floor, every pass
		# walkable and served (strategic bonus or goody hut), and the
		# constraint numbers (detour ratio) for tuning.
		w, h = opts.width, opts.height
		total = w * h
		def nbrs8(i):
			x = i % w
			y = i // w
			out = []
			for dy in (-1, 0, 1):
				ny = y + dy
				if ny < 0 or ny >= h:
					continue
				for dx in (-1, 0, 1):
					if dx == 0 and dy == 0:
						continue
					out.append((x + dx) % w + ny * w)
			return out
		def bfsHops(start):
			dist = [None] * total
			dist[start] = 0
			queue = [start]
			while queue:
				nxt = []
				for i in queue:
					for k in nbrs8(i):
						if walk[k] and dist[k] is None:
							dist[k] = dist[i] + 1
							nxt.append(k)
				queue = nxt
			return dist
		walk = [0] * total
		land = [0] * total
		for i in range(total):
			pt = plotTypes[i]
			if pt != 0:
				land[i] = 1
			if pt != 0 and pt != 3:
				walk[i] = 1
		# Landmasses: components of land ignoring peaks.
		lm = [0] * total
		nlm = 0
		for start in range(total):
			if lm[start] or land[start] == 0:
				continue
			nlm += 1
			queue = [start]
			lm[start] = nlm
			while queue:
				i = queue.pop()
				for k in nbrs8(i):
					if lm[k] or land[k] == 0:
						continue
					lm[k] = nlm
					queue.append(k)
		# Walkable components.
		comp = [0] * total
		nc = 0
		for start in range(total):
			if comp[start] or walk[start] == 0:
				continue
			nc += 1
			queue = [start]
			comp[start] = nc
			while queue:
				i = queue.pop()
				for k in nbrs8(i):
					if comp[k] or walk[k] == 0:
						continue
					comp[k] = nc
					queue.append(k)
		# Sealed regions: a landmass holding more than one walkable
		# component means a walled-off region with no pass.
		compPerLm = {}
		for i in range(total):
			if comp[i] and lm[i]:
				compPerLm.setdefault(lm[i], set()).add(comp[i])
		multi = [(m, len(cs)) for m, cs in compPerLm.items() if len(cs) > 1]
		if multi:
			print "FAIL: %d landmass(es) with sealed regions %s" % (
				len(multi), sorted(multi))
			fails += 1
		else:
			print "reachability: every landmass is one walkable component"
		water = 100 * sum(1 for i in range(total) if plotTypes[i] == 0) / total
		print "water coverage: %d%% (dial %d)" % (water, opts.water)
		# Regions and seating capacity from the published region map.
		regionOf = g.get("CORRIDOR_REGION_OF")
		floor = g.get("CORRIDOR_FLOOR")
		if regionOf is None or len(regionOf) != total:
			print "FAIL: corridor region map missing or wrong size"
			fails += 1
		else:
			regionWalk = {}
			for i in range(total):
				r = regionOf[i]
				if r and walk[i]:
					regionWalk[r] = regionWalk.get(r, 0) + 1
			mains = [r for r, t in regionWalk.items() if t >= floor]
			seats = 0
			for r in mains:
				cap = regionWalk[r] / floor
				if cap > 2:
					cap = 2
				seats += cap
			print "regions: %d at/above floor %d (%d total), seats: %d for %d teams" % (
				len(mains), floor, len(regionWalk), seats, opts.teams)
			if seats < opts.teams:
				print "FAIL: corridor seating %d below team count %d" % (
					seats, opts.teams)
				fails += 1
			# Detour ratio: graph hops vs straight-line distance
			# between region representatives (largest walkable tile
			# per region, lowest index for determinism).
			reps = []
			seen_r = set()
			for i in range(total):
				r = regionOf[i]
				if r and walk[i] and r not in seen_r:
					seen_r.add(r)
					reps.append((r, i))
			pairs = 0
			detour = 0.0
			for a in range(len(reps)):
				dist = bfsHops(reps[a][1])
				for b in range(len(reps)):
					if a == b:
						continue
					j = reps[b][1]
					if dist[j] is None:
						continue
					dx = abs((reps[a][1] % w) - (j % w))
					if dx > w / 2:
						dx = w - dx
					dy = abs((reps[a][1] // w) - (j // w))
					euclid = (dx * dx + dy * dy) ** 0.5
					if euclid < 1:
						continue
					detour += dist[j] / euclid
					pairs += 1
			if pairs:
				print "mean detour (graph hops / straight line): %.2f over %d reachable region pairs" % (
					detour / pairs, pairs)
		# Passes: run the script's bonus and goodie hooks over the stub
		# map first, then require every published pass walkable and
		# served (strategic bonus or goody hut).
		for name, btype in sorted(BONUS_IDS.items(), key=lambda kv: kv[1]):
			g["addBonusType"]([btype])
		g["addGoodies"]()
		passes = g.get("CORRIDOR_PASSES") or []
		bad = 0
		unserved = []
		for seed in passes:
			i = (seed[0] % w) + seed[1] * w
			if not walk[i]:
				bad += 1
				continue
			p = gc.map.plots.get((seed[0] % w, seed[1]))
			if p is not None and p.getBonusType(-1) == -1 and p.getImprovementType() == -1:
				unserved.append(seed)
		print "passes: %d published, %d unwalkable, %d unserved" % (
			len(passes), bad, len(unserved))
		if bad:
			print "FAIL: %d pass tile(s) not walkable" % bad
			fails += 1
		if unserved:
			print "FAIL: %d pass tile(s) without bonus or hut: %s" % (
				len(unserved), unserved[:5])
			fails += 1
		if fails == 0:
			print "check: PASS"
	else:
		print "no strict Isles checks for landmass option %d (use --landmass 8)" % opts.landmass
	sys.exit(1 if fails else 0)

if __name__ == "__main__":
	main()
