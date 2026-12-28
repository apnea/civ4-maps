#!/usr/bin/env python2
"""Preview civ4-maps map scripts without launching the game.

Runs a map script's generatePlotTypes() against a stub of the Civ4
Python interface, prints the result as ASCII, and (for the Isles
landmass) checks the capacity, size and separation invariants on the
OUTPUT map.

Usage, normally via preview.sh from the repo root:
  python tools/preview.py --script TectonicsIsles --landmass 4 \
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
	"BONUS_FUR": 207, "BONUS_IVORY": 208}
FEATURE_IDS = {"FEATURE_FOREST": 301, "FEATURE_JUNGLE": 302}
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
	def __init__(self, x, y, water, area):
		self.water = water
		self.area = area
		self.bonus = -1
		self.feature = -1
	def isWater(self):
		return self.water
	def getArea(self):
		return self.area
	def getBonusType(self, ignore):
		return self.bonus
	def getFeatureType(self):
		return self.feature
	def setFeatureType(self, ftype, variety):
		self.feature = ftype
	def canHaveBonus(self, btype, ignoreAreas):
		if self.bonus != -1:
			return False
		if self.water:
			return btype in SEAFOOD_IDS
		if btype == 201: # dye: feature-gated like the real XML
			return self.feature != -1
		return True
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
				self.plots[(x, y)] = PlotStub(x, y,
					plotTypes[i] == PLOT_OCEAN, label[i])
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
		return FEATURE_IDS.get(name, -1)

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
	p.add_option("--script", default="TectonicsIsles")
	p.add_option("--size", default="standard",
		help="duel|tiny|small|standard|large|huge (or --width/--height)")
	p.add_option("--width", type="int", default=None)
	p.add_option("--height", type="int", default=None)
	p.add_option("--players", type="int", default=6)
	p.add_option("--teams", type="int", default=None,
		help="defaults to --players (solo: one team per civ)")
	p.add_option("--landmass", type="int", default=8)
	p.add_option("--aridity", type="int", default=1)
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
	gc.map = MapStub(opts.width, opts.height, [opts.landmass, opts.aridity])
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
			else:
				out_sizes.append(sizes[key])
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
		if out_sizes and min(out_sizes) < 2:
			print "FAIL: outpost islet too small to settle: %s" % out_sizes
			fails += 1
		if opts.teams >= 2 and len(out_sizes) == 0:
			print "WARN: no outpost islands generated"
		# Bonus phase: run the script's seafood hook over the stub map
		# and require every outpost to end up with an adjacent bonus.
		for name, btype in sorted(BONUS_IDS.items(), key=lambda kv: kv[1]):
			g["addBonusType"]([btype])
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
		# Luxury balance: every happy type carried, none absent, no
		# untradeable lone copies on main isles, and how evenly the
		# types spread. Outpost singles only WARN: a 2-tile islet may
		# genuinely have nowhere legal for a second copy.
		lux = []
		for name, btype in BONUS_IDS.items():
			if btype >= 200:
				lux.append((btype, name[6:].lower()))
		lux.sort()
		areaTiles = {}
		perArea = {}
		totals = {}
		for p in gc.map.plots.values():
			if p.isWater():
				continue
			a = p.getArea()
			areaTiles[a] = areaTiles.get(a, 0) + 1
			b = p.getBonusType(-1)
			if b >= 200:
				totals[b] = totals.get(b, 0) + 1
				perArea[(b, a)] = perArea.get((b, a), 0) + 1
		loneFixable = []
		loneStuck = []
		for (b, a), c in perArea.items():
			if c != 1:
				continue
			name = dict(lux)[b]
			main = areaTiles.get(a, 0) >= minSize
			fixable = 0
			for p in gc.map.plots.values():
				if p.isWater() or p.getArea() != a:
					continue
				if p.getBonusType(-1) == -1 and p.canHaveBonus(b, False):
					fixable = 1
					break
			if fixable:
				if main:
					loneFixable.append(name + " on a main")
				else:
					loneFixable.append(name + " on an outpost")
			else:
				loneStuck.append(name + (" (main)" if main else " (outpost)"))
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
		print "luxuries: %d of %d types carried, %d main isle(s) with none" % (
			len(totals), len(lux), emptyMains)
		for b, name in lux:
			hosts = []
			for (bb, a) in perArea:
				if bb == b and a not in hosts:
					hosts.append(a)
			print "  %-8s %2d copies on %d isle(s)" % (
				name, totals.get(b, 0), len(hosts))
		# A luxury needs 2 hosts x 2 copies to trade; judge absence
		# against the map's luxury capacity (tiles/3 per isle, min 2),
		# so a duel map dropping 5 types is scarcity, not a bug.
		totalCap = 0
		for a, t in areaTiles.items():
			cap = t / 3
			if cap < 2:
				cap = 2
			totalCap += cap
		supportable = totalCap / 4
		absent = [name for b, name in lux if b not in totals]
		if absent:
			if len(totals) < min(len(lux), supportable):
				print "FAIL: absent luxuries: %s" % ", ".join(absent)
				fails += 1
			else:
				print "note: %d type(s) dropped, map luxury capacity spent: %s" % (
					len(absent), ", ".join(absent))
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
	else:
		print "no strict Isles checks for landmass option %d (use --landmass 8)" % opts.landmass
	sys.exit(1 if fails else 0)

main()
