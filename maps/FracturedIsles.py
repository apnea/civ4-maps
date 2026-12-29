#-----------------------------------------------------------------------------
#	Copyright (c) 2008 Firaxis Games, Inc. All rights reserved.
#-----------------------------------------------------------------------------
#
# FILE: Tectonics.py
# AUTHOR: Laurent Di Cesare (LDiCesare)
# PURPOSE: Provide a map with mountain ranges, preferably near the coasts.
# DESCRIPTION:
# Provide a map with several continents, possibly some big islands,
# and simulates some very rough plate tectonics to generate mountain ranges.
# The map is tuned to generate about 40% land and 60% water but only the
# number of plates is fixed, not the actual size of the plates, so landmasses
# sizes may vary quite a bit.
# It is an adaptation to CivIV of an algorithm originally developped for
# the Clash of Civilizations (http://clash.apolyton.net)
# VERSION 1.0 Initial version
# VERSION 1.1 Changed the moveplates and blur routines to avoid having 
#                           big lumps of peaks propagating everywhere.
#             Added subduction
#             Hinted continents seeds to avoid the poles
# VERSION 2.0 Added climate management.
# VERSION 2.1 Made desert edges rougher. 
#             Added first try at rivers. 
#             Increased subduction
# VERSION 3.0 Added various landmasses (Pangaeas, Lakes, Islands).
#             Modified rivers
# VERSION 3.1 Lost when reinstalling windows and not backing it up. 
#             It was great, though.
# VERSION 3.2 Provided new option for Earthlike, and grouped land masses
#             so 2/3rds are on the same hemisphere. Less ice.
# VERSION 3.3 Systematic use of climate map because I had bugged it away for
#             the main map type instead of pangaea. Tried to prevent players
#             from starting in the ice. Added hotspots.
# VERSION 3.4 Minor rewritings. 
#             Added fault lines: Some hills and lakes will pop up inside 
#             vast flat areas, forming a ridge line, but with lots of flat
#             lands inside. Not always noticeable but has a definite effect.
#             Corrected climate generation which didn't blow enough moisture.
# VERSION 3.5 Added several climate options. Tuned the starting locations.
# VERSION 3.6 Roughed the edges of the various climate zones to avoid excess
#             of straight limits.
#             Added Mediterranean land type (inner sea).
#             Added No Ice option that replaces ice with tundra and tundra 
#             with grass, otherwise behaves as normal humidity level.
# VERSION 3.7 Mediterranean map rewrite: East is always land, more and bigger 
#             islands, correct latitude used for feature generation.
# VERSION 3.8 Fixed WrapY error.
# VERSION 3.9 Fixed subduction error.
# VERSION 3.10 Shapes of plates are somewhat less square, and rivers in desert
#             are always floodplains even after the default algorithm adds
#             them near players' starting location
# VERSION 3.11 Climate generation rewritten, rivers less likely to start
#             in desert and more often from hills.
# VERSION 3.12 Broke east-west climate lines, smoothed desert-grass 
#             transitions always through plains.
# VERSION 3.13 More mountains (second pass of movePlates). Terra option.
# VERSION 3.14 Fixed starting plot generation errors.
# VERSION 3.15 Added an option not to group civs on Terra option,
#							 Tuned Terra landmasses (mostly Africa, Greenland), removed
#							 Antarctic landmass (too many barbs spawning there).
# TODO The shape of the plates should be less polygonal and more random 
#      (more round than rectangular)
#      The number of plates could be more tunable.
#      I could also rewrite the whole rivers thing...

#-----------------------------------------------------------------------------
# FRACTURED ISLES
# A tenth landmass option, "Fractured Isles": the plate simulation of
# the stock tectonics builds the world - organic plate silhouettes and
# Gemini-tuned collision mountains - and then Isles fairness techniques
# repair the outcome. The plate sim alone cannot guarantee anything:
# plates merge, landmasses touch, sizes vary wildly. The repair passes
# fix that post-hoc: connected components are labelled, channels are
# carved or shores trimmed until every island pair keeps
# ISLES_SEPARATION ocean tiles apart, islands are grown (separation
# checked) until enough capacity exists to seat every team at
# min(2, size/floor) teams per island, and if growth stalls a fresh
# island is sown in open ocean or the floor relaxes in 20% steps like
# Isles. Outposts, seafood guarantees and the whole endowment stack
# (luxuries, minerals, cold resources, goody huts) are shared with the
# Isles option. The other options, stock and Isles, keep their
# behaviour.
#-----------------------------------------------------------------------------

#-----------------------------------------------------------------------------
# ISLES REWORK
# A ninth landmass option, "Isles": a varied archipelago with hard
# balance guarantees. Every team lands on an island holding at least
# islesMinIslandSize() tiles per team (scales with map size), and all
# islands are separated by at least ISLES_SEPARATION ocean tiles, so
# teams cannot make contact before Astronomy. Above that floor the
# generator deliberately varies: island sizes roll between 1x and 2.2x
# the floor, shapes stretch, sprout peninsular spurs and get nibbled
# into bays, and an island big enough for twice the floor may host a
# second team at placement time (starts inside a shared island are
# spaced by the exe's startingPlotRange, so they are never adjacent).
# Small outpost islands (one city at most) are scattered between them,
# each guaranteed a seafood bonus so its city can grow. The stock
# "Islands" option (and all other options) keep their original
# behaviour.
# NOTE: The stock Islands option only PREFERRED empty islands when
#       placing starts: plate counts approximate the civ count, plates
#       merge during the simulation, there is no minimum island size and
#       no separation rule. The Isles option keeps the guarantees but
#       drops one-island-per-team uniformity: island capacity, not team
#       count, decides who shares. The stock use of the exe's injected
#       `true`/`false` names is rewritten as Python's True/False in
#       this file (identical semantics).
#-----------------------------------------------------------------------------

from CvPythonExtensions import *
import CvUtil
import CvMapGeneratorUtil
import Popup as PyPopup
from CvMapGeneratorUtil import TerrainGenerator
from CvMapGeneratorUtil import FeatureGenerator

# Minimum ocean tiles between the shores of any two islands. One tile
# already blocks pre-Astronomy galleys; three keeps early culture
# borders from touching.
ISLES_SEPARATION = 3

# Set by voronoiIslesMap/voronoiFracturedMap during generation (they may
# relax the target on crowded maps); findStartingPlot reads it back. None
# means "not running an Isles-family generator".
ISLES_MIN_SIZE = None

# Team id -> island area id, built on the first findStartingPlot call.
ISLES_AREA_OF = None

# Seed coordinates of the outpost islands, published by the generator
# and consumed by addBonusType to give each outpost seafood.
ISLES_OUTPOST_SEEDS = []

# Happy-resource bonus types the Isles luxury balance pass spreads
# across the islands. Types a mod has dropped resolve to -1 and are
# skipped. Fur is not here: it is terrain-gated to tundra/snow and
# belongs to the cold-isle pass below, like deer. Gems/Gold/Silver are
# monetary, not luxuries, and stay with the default placer.
ISLES_LUXURIES = [
	"BONUS_DYE","BONUS_INCENSE","BONUS_SILK","BONUS_SPICES",
	"BONUS_WINE","BONUS_SUGAR","BONUS_IVORY",
]
ISLES_LUXURY_IDS = None
ISLES_LUX_PENDING = None

# Cold-climate resources. Both are tundra/snow-gated in the XML (and
# forest-gated), so only isles with cold ground can host them; the
# balance pass seeds them there as the harsh climate's compensation.
ISLES_COLD = ["BONUS_DEER","BONUS_FUR"]
ISLES_COLD_IDS = None

# Mineral endowment: forge metals and wonder production. Gold wants
# plains/desert hills, silver tundra/snow hills, gems jungle-on-grass
# hills; stone wants plains/desert, marble plains/tundra/snow (hills
# or flat). The default placer shares by area size, so small isles
# routinely ended up with none of these.
ISLES_MINERALS = ["BONUS_GOLD","BONUS_SILVER","BONUS_GEMS"]
ISLES_CONSTRUCTION = ["BONUS_STONE","BONUS_MARBLE"]
ISLES_MINERAL_IDS = None
ISLES_MINERAL_PENDING = None

def islesColdTypes():
	'Resolve the cold-resource bonus list to ids; unknown ids dropped.'
	global ISLES_COLD_IDS
	if (ISLES_COLD_IDS is None):
		gc = CyGlobalContext()
		ISLES_COLD_IDS = []
		for name in ISLES_COLD:
			i = gc.getInfoTypeForString(name)
			if (i != -1):
				ISLES_COLD_IDS.append(i)
	return ISLES_COLD_IDS

def islesMineralTypes():
	'Resolve the mineral bonus list to ids; unknown ids dropped.'
	global ISLES_MINERAL_IDS, ISLES_MINERAL_PENDING
	if (ISLES_MINERAL_IDS is None):
		gc = CyGlobalContext()
		ISLES_MINERAL_IDS = []
		for name in ISLES_MINERALS + ISLES_CONSTRUCTION:
			i = gc.getInfoTypeForString(name)
			if (i != -1):
				ISLES_MINERAL_IDS.append(i)
		ISLES_MINERAL_PENDING = list(ISLES_MINERAL_IDS)
	return ISLES_MINERAL_IDS

def islesForceFeature(iBonusType,p):
	'Make iBonusType legal on p by planting a forest or jungle; the'
	'original feature is restored if neither works. False when even a'
	'planted feature cannot make the plot legal (wrong terrain etc.).'
	gc = CyGlobalContext()
	if (p.getBonusType(-1) != -1):
		return False
	if (p.canHaveBonus(iBonusType,False)):
		return True
	eForest = gc.getInfoTypeForString("FEATURE_FOREST")
	eJungle = gc.getInfoTypeForString("FEATURE_JUNGLE")
	orig = p.getFeatureType()
	for e in (eForest,eJungle):
		if (e == -1):
			continue
		p.setFeatureType(e,-1)
		if (p.canHaveBonus(iBonusType,False)):
			return True
		p.setFeatureType(orig,-1)
	return False

def islesMinIslandSize():
	"Minimum island size: surface/200 (about 10 tiny, 22 standard, 51 huge)."
	map = CyMap()
	return map.getGridWidth() * map.getGridHeight() / 200

def getDescription():
	return "Fractured Isles: plate-tectonic archipelago, fair for teams"

def isAdvancedMap():
	"This map should show up in simple mode"
	return 0

def isSeaLevelMap():
	return 0

def getNumCustomMapOptions():
	return 2

def getCustomMapOptionName(argsList):
	index = argsList[0]
	if (index == 0):
		translated_text = unicode(CyTranslator().getText("TXT_KEY_MAP_SCRIPT_LANDMASS_TYPE", ()))
	else:
		translated_text = unicode(CyTranslator().getText("TXT_KEY_MAP_SCRIPT_ARITITY", ()))
	return translated_text

def getNumCustomMapOptionValues(argsList):
	index = argsList[0]
	if (index == 0):
		return 10
	else:
		return 4

def getWrapX():
	if (5 == CyMap().getCustomMapOption(0)):
		return False
	return True

def getWrapY():
	return False

def getTopLatitude():
	if (5 == CyMap().getCustomMapOption(0)):
		return 65
	return 90
def getBottomLatitude():
	if (5 == CyMap().getCustomMapOption(0)):
		return 25
	return -90
	
def getCustomMapOptionDescAt(argsList):
	iOption = argsList[0]
	iSelection = argsList[1]
	selection_names = ["TXT_KEY_MAP_SCRIPT_EARTH_70",
	                   "TXT_KEY_MAP_SCRIPT_EARTH_60",
	                   "TXT_KEY_MAP_SCRIPT_PANGAEA",
	                   "TXT_KEY_MAP_SCRIPT_LAKES",
	                   "TXT_KEY_MAP_SCRIPT_ISLANDS",
	                   "TXT_KEY_MAP_SCRIPT_MEDITERRANEAN",
	                   "TXT_KEY_MAP_SCRIPT_TERRA",
	                   "TXT_KEY_MAP_SCRIPT_TERRA_OLD_WORLD_START",
	                   "TXT_KEY_MAP_SCRIPT_ISLES"]
	                   
	aridity_names = ["TXT_KEY_CLIMATE_ARID",
	                 "TXT_KEY_GAMESPEED_NORMAL",
	                 "TXT_KEY_MAP_SCRIPT_WET",
	                 "TXT_KEY_MAP_SCRIPT_NO_ICE"]
	                 
	if (iOption == 0):
		if (iSelection == 8):
			# TXT_KEY_MAP_SCRIPT_ISLES has no game text entry; an
			# untranslated key would display as its raw string.
			return "Isles"
		if (iSelection == 9):
			return "Fractured Isles"
		return unicode(CyTranslator().getText(selection_names[iSelection], ()))
	else:
		return unicode(CyTranslator().getText(aridity_names[iSelection], ()))

def getCustomMapOptionDefault(argsList):
	iOption = argsList[0]
	if (iOption == 0):
		return 9 # Fractured Isles: the variant this script exists for
	else:
		return 2 # wet

def isClimateMap():
	return 0

def generateTerrainTypes():
	NiTextOut("Generating Terrain ...")
	terraingen = ClimateGenerator()
	terrainTypes = terraingen.generateTerrain()
	return terrainTypes

def addFeatures():
	NiTextOut("Adding Features (from Python Continents) ...")
	if (CyMap().getCustomMapOption(0) == 5):         #  "Mediterranean"
		featuregen = NoIceFeatureGenerator()
	else:
		featuregen = FeatureGenerator()
	featuregen.addFeatures()
	return 0

def islesOutpostSeafood(iBonusType):
	'Give every outpost island without one a seafood bonus in its shallows.'
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	for seed in ISLES_OUTPOST_SEEDS:
		cx, cy = seed[0], seed[1]
		candidates = []
		served = 0
		for x in range(cx-2, cx+3):
			xx = x % iW
			for y in range(cy-2, cy+3):
				if (y < 0 or y >= iH):
					continue
				p = map.plot(xx, y)
				if (p.getBonusType(-1) != -1):
					served = 1
				elif (p.isWater() and p.canHaveBonus(iBonusType, False)):
					candidates.append(p)
		if (served or len(candidates) == 0):
			continue
		pick = dice.get(len(candidates),"isles outpost seafood")
		candidates[pick].setBonusType(iBonusType)

def islesLuxuryTypes():
	'Resolve the luxury bonus list to ids; unknown types are dropped.'
	global ISLES_LUXURY_IDS, ISLES_LUX_PENDING
	if (ISLES_LUXURY_IDS is None):
		gc = CyGlobalContext()
		ISLES_LUXURY_IDS = []
		for name in ISLES_LUXURIES:
			i = gc.getInfoTypeForString(name)
			if (i != -1):
				ISLES_LUXURY_IDS.append(i)
		ISLES_LUX_PENDING = list(ISLES_LUXURY_IDS)
	return ISLES_LUXURY_IDS

def islesBalanceLuxury(iBonusType):
	'Even out one luxury type over an Isles map. The default placer'
	'shares by area size, so small islands get nothing, and the random'
	'extras above scatter untradeable single copies. After this pass:'
	'no isle holds a lone copy (one cannot be traded away without'
	'losing the happiness), every luxury lives on at least two main'
	'islands, and types the default placer missed entirely (Dye needs'
	'a forest or jungle to exist anywhere) are seeded onto three.'
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	if (ISLES_MIN_SIZE is None):
		return

	def scan():
		tiles = {}
		counts = {}
		eligible = {}
		openPlots = {}
		luxAny = {}
		luxIds = islesLuxuryTypes()
		for x in range(map.getGridWidth()):
			for y in range(map.getGridHeight()):
				p = map.plot(x,y)
				if (p.isWater()):
					continue
				a = p.getArea()
				tiles[a] = tiles.get(a,0) + 1
				b = p.getBonusType(-1)
				if (b in luxIds):
					luxAny[a] = luxAny.get(a,0) + 1
				if (b == iBonusType):
					counts[a] = counts.get(a,0) + 1
				elif (b == -1):
					if (p.canHaveBonus(iBonusType,False)):
						eligible.setdefault(a, []).append(p)
					else:
						openPlots.setdefault(a, []).append(p)
		mains = []
		for a in tiles.keys():
			if (tiles[a] >= ISLES_MIN_SIZE):
				mains.append(a)
		# Flat tiles first: wine is the only luxury that can sit on
		# hills, and the hill-gated forge metals need them more.
		for lst in (eligible, openPlots):
			for a in lst.keys():
				ranked = []
				for i,p in enumerate(lst[a]):
					rank = 0
					if (p.isHills()):
						rank = 1
					ranked.append((rank, i, p))
				ranked.sort()
				lst[a] = [p for rank,i,p in ranked]
		return tiles, counts, eligible, openPlots, mains, luxAny

	def placeOn(a,wanted):
		'Place up to wanted copies in area a, planting features if no'
		'plot is legal yet. Pops candidates so no plot is used twice.'
		placed = 0
		while (placed < wanted and len(eligible.get(a,[])) > 0):
			p = eligible[a].pop(0)
			p.setBonusType(iBonusType)
			placed += 1
		while (placed < wanted and len(openPlots.get(a,[])) > 0):
			p = openPlots[a].pop(0)
			if (p.getBonusType(-1) != -1):
				continue
			if (p.canHaveBonus(iBonusType,False) == False and forceEligible(p) == False):
				continue
			p.setBonusType(iBonusType)
			placed += 1
		counts[a] = counts.get(a,0) + placed
		return placed

	added = {}
	def placeOn(a,wanted,force):
		'Place up to wanted copies in area a, planting features if no'
		'plot is legal yet. Pops candidates so no plot is used twice.'
		'An isle holds at most tiles/3 luxury copies (minimum one pair)'
		'so seeding cannot flood a small island; rule 1 outranks the'
		'cap. A seeding that only got one of two copies is taken back,'
		'because a lone luxury cannot be traded.'
		placed = 0
		placedPlots = []
		cap = tiles.get(a,0) / 3
		if (cap < 2):
			cap = 2
		while (placed < wanted and len(eligible.get(a,[])) > 0):
			if (force == False and luxAny.get(a,0) + added.get(a,0) >= cap):
				break
			p = eligible[a].pop(0)
			p.setBonusType(iBonusType)
			placedPlots.append(p)
			placed += 1
			added[a] = added.get(a,0) + 1
		while (placed < wanted and len(openPlots.get(a,[])) > 0):
			if (force == False and luxAny.get(a,0) + added.get(a,0) >= cap):
				break
			p = openPlots[a].pop(0)
			if (p.getBonusType(-1) != -1):
				continue
			if (islesForceFeature(iBonusType,p) == False):
				continue
			p.setBonusType(iBonusType)
			placedPlots.append(p)
			placed += 1
			added[a] = added.get(a,0) + 1
		if (wanted >= 2 and placed == 1 and counts.get(a,0) - placed == 0):
			for q in placedPlots:
				q.setBonusType(-1)
			placed = 0
		counts[a] = counts.get(a,0) + placed
		return placed

	tiles, counts, eligible, openPlots, mains, luxAny = scan()
	added = {}
	# Rule 1: a lone copy cannot be traded away, so double every one.
	for a in counts.keys():
		if (counts[a] == 1):
			placeOn(a,1,True)
	# Rule 2: a luxury on fewer than two main islands cannot be traded
	# between civilizations; absent types get three hosts.
	total = 0
	mainHosts = 0
	for a in counts.keys():
		total += counts[a]
		if (counts[a] > 0 and a in mains):
			mainHosts += 1
	if (mainHosts < 2):
		order = mains[:]
		for i in range(len(order)):
			j = dice.get(len(order),"isles luxury shuffle")
			order[i], order[j] = order[j], order[i]
		if (total == 0):
			wanted = 3
			if (wanted > len(order)):
				wanted = len(order)
		else:
			wanted = 2 - mainHosts
		seeded = 0
		for a in order:
			if (wanted <= 0):
				break
			if (counts.get(a,0) > 0):
				continue
			placed = placeOn(a,2,False)
			if (placed > 0):
				wanted -= 1
				seeded = seeded + placed
		if (total == 0 and seeded > 0):
			NiTextOut("FracturedIsles: an absent luxury was seeded onto islands")
	# Rule 3: even the spread. A main island with none of this type
	# earns a tradeable pair with a 1-in-4 chance per type.
	for a in mains:
		if (counts.get(a,0) == 0 and dice.get(4,"isles luxury spread") == 0):
			placeOn(a,2,False)
	# Rule 4: outposts make trade stations. An outpost carrying no
	# luxury at all earns one pair with a 1-in-10 chance per type,
	# only where two bonus-free plots leave room for a full pair.
	luxIds = islesLuxuryTypes()
	for a in tiles.keys():
		if (a in mains):
			continue
		if (luxAny.get(a,0) > 0):
			continue
		if (dice.get(10,"isles outpost luxury") != 0):
			continue
		free = len(eligible.get(a,[])) + len(openPlots.get(a,[]))
		if (free < 2):
			continue
		placeOn(a,2,False)
	# Rules 2-4 seed pairs, but a stinting island can leave a new
	# single behind; re-scan and double any it created.
	tiles, counts, eligible, openPlots, mains, luxAny = scan()
	added = {}
	for a in counts.keys():
		if (counts[a] == 1):
			placeOn(a,1,True)

def islesBalanceCold(iBonusType):
	'Cold-climate resources (deer, fur) belong to the cold isles. An'
	'isle holding tundra or snow earns a pair of this resource on its'
	'cold ground - forest planted when the resource requires one - as'
	'the harsh climate\'s compensation. Isles without cold ground get'
	'none: absence there is natural, not a bug.'
	gc = CyGlobalContext()
	map = CyMap()
	eTundra = gc.getInfoTypeForString("TERRAIN_TUNDRA")
	eSnow = gc.getInfoTypeForString("TERRAIN_SNOW")
	eFur = gc.getInfoTypeForString("BONUS_FUR")

	def coldScan():
		coldTiles = {}
		counts = {}
		legal = {}
		openPlots = {}
		for x in range(map.getGridWidth()):
			for y in range(map.getGridHeight()):
				p = map.plot(x,y)
				if (p.isWater()):
					continue
				t = p.getTerrainType()
				if (t != eTundra and t != eSnow):
					continue
				# Deer is tundra-only in the XML; snow is useless to it.
				if (iBonusType != eFur and t == eSnow):
					continue
				a = p.getArea()
				coldTiles[a] = coldTiles.get(a,0) + 1
				b = p.getBonusType(-1)
				if (b == iBonusType):
					counts[a] = counts.get(a,0) + 1
				elif (b == -1):
					if (p.canHaveBonus(iBonusType,False)):
						legal.setdefault(a, []).append(p)
					else:
						openPlots.setdefault(a, []).append(p)
		# Fur takes snow ground first, leaving tundra to deer; both
		# leave hill tiles for last - silver is hill-locked and deer
		# and fur can sit on any cold tile.
		for lst in (legal, openPlots):
			for a in lst.keys():
				ranked = []
				for i,p in enumerate(lst[a]):
					rank = 1
					snow = 1
					if (iBonusType == eFur and p.getTerrainType() == eSnow):
						snow = 0
					if (p.isHills()):
						rank = 2
					ranked.append((rank, snow, i, p))
				ranked.sort()
				lst[a] = [p for rank,snow,i,p in ranked]
		return coldTiles, counts, legal, openPlots

	coldTiles, counts, legal, openPlots = coldScan()
	for a in coldTiles.keys():
		have = counts.get(a,0)
		if (have >= 2):
			continue
		free = len(legal.get(a,[])) + len(openPlots.get(a,[]))
		if (free < 2 - have):
			continue # no room for a full pair; leave the isle natural
		while (have < 2):
			p = None
			if (len(legal.get(a,[])) > 0):
				p = legal[a].pop(0)
			else:
				for q in openPlots.get(a,[]):
					if (islesForceFeature(iBonusType,q)):
						p = q
						break
			if (p is None):
				break
			p.setBonusType(iBonusType)
			have += 1

def islesBalanceMinerals(iBonusType):
	'Mineral endowment for main isles: a forge metal pair (gold,'
	'silver or gems - whichever ground the isle fits) and a'
	'construction pair (stone or marble). The default placer shares'
	'by area size, so small isles routinely ended up with neither,'
	'leaving them without forge-boosted tiles or wonder production.'
	gc = CyGlobalContext()
	map = CyMap()
	if (ISLES_MIN_SIZE is None):
		return
	metals = []
	construction = []
	for name in ISLES_MINERALS:
		i = gc.getInfoTypeForString(name)
		if (i != -1):
			metals.append(i)
	for name in ISLES_CONSTRUCTION:
		i = gc.getInfoTypeForString(name)
		if (i != -1):
			construction.append(i)
	if (iBonusType in metals):
		group = metals
	elif (iBonusType in construction):
		group = construction
	else:
		return

	def scan():
		tiles = {}
		groupCounts = {}
		counts = {}
		legal = {}
		openPlots = {}
		mains = []
		for x in range(map.getGridWidth()):
			for y in range(map.getGridHeight()):
				p = map.plot(x,y)
				if (p.isWater()):
					continue
				a = p.getArea()
				tiles[a] = tiles.get(a,0) + 1
				b = p.getBonusType(-1)
				if (b in group):
					groupCounts[a] = groupCounts.get(a,0) + 1
				if (b == iBonusType):
					counts[a] = counts.get(a,0) + 1
				elif (b == -1):
					if (p.canHaveBonus(iBonusType,False)):
						legal.setdefault(a, []).append(p)
					else:
						openPlots.setdefault(a, []).append(p)
		for a in tiles.keys():
			if (tiles[a] >= ISLES_MIN_SIZE):
				mains.append(a)
		return tiles, groupCounts, counts, legal, openPlots, mains

	tiles, groupCounts, counts, legal, openPlots, mains = scan()
	for a in mains:
		have = counts.get(a,0)
		if (have >= 2):
			continue
		# Forge metals are interchangeable, so one endowed pair is
		# enough; stone and marble serve different buildings and are
		# each seeded on their own ground.
		if (have == 0 and groupCounts.get(a,0) > 0 and group is metals):
			continue
		free = len(legal.get(a,[])) + len(openPlots.get(a,[]))
		if (free < 1):
			continue
		# Best effort: place up to two, keep whatever ground allows -
		# a single gold still carries the forge boost, so unlike the
		# tradeable luxuries there is no pair-or-nothing rule here.
		while (have < 2):
			p = None
			if (len(legal.get(a,[])) > 0):
				p = legal[a].pop(0)
			else:
				for q in openPlots.get(a,[]):
					if (islesForceFeature(iBonusType,q)):
						p = q
						break
			if (p is None):
				break
			p.setBonusType(iBonusType)
			have += 1

def islesLuxuryCoordination():
	'Final luxury pass: every main isle should hold at least four'
	'copies - two tradeable pairs - of the happy luxuries. Isles that'
	'ended up with a single type by dice get their endowment topped'
	'up here, within the per-isle luxury capacity.'
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()
	if (ISLES_MIN_SIZE is None):
		return
	ids = islesLuxuryTypes()
	if (len(ids) == 0):
		return

	def scan():
		tiles = {}
		luxTotal = {}
		perType = {}
		legal = {}
		openPlots = {}
		mains = []
		for x in range(map.getGridWidth()):
			for y in range(map.getGridHeight()):
				p = map.plot(x,y)
				if (p.isWater()):
					continue
				a = p.getArea()
				tiles[a] = tiles.get(a,0) + 1
				b = p.getBonusType(-1)
				if (b in ids):
					luxTotal[a] = luxTotal.get(a,0) + 1
					perType[(b,a)] = perType.get((b,a),0) + 1
				elif (b == -1):
					for t in ids:
						if (p.canHaveBonus(t,False)):
							legal.setdefault((t,a), []).append(p)
						else:
							openPlots.setdefault((t,a), []).append(p)
		for a in tiles.keys():
			if (tiles[a] >= ISLES_MIN_SIZE):
				mains.append(a)
		# Flat tiles first, as in the luxury pass: hills belong to the
		# hill-gated forge metals when a type can use either.
		for lst in (legal, openPlots):
			for key in lst.keys():
				ranked = []
				for i,p in enumerate(lst[key]):
					rank = 0
					if (p.isHills()):
						rank = 1
					ranked.append((rank, i, p))
				ranked.sort()
				lst[key] = [p for rank,i,p in ranked]
		return tiles, luxTotal, perType, legal, openPlots, mains

	tiles, luxTotal, perType, legal, openPlots, mains = scan()
	for a in mains:
		total = luxTotal.get(a,0)
		cap = tiles.get(a,0) / 3
		if (cap < 2):
			cap = 2
		if (total >= 4 or total >= cap):
			continue
		order = ids[:]
		for i in range(len(order)):
			j = dice.get(len(order),"isles luxury fill order")
			order[i], order[j] = order[j], order[i]
		for t in order:
			if (total >= 4 or total >= cap):
				break
			have = perType.get((t,a),0)
			if (have >= 2):
				continue
			before = have
			placedPlots = []
			while (have < 2 and total < 4 and total < cap):
				p = None
				# Candidate lists were built before earlier types in this
				# same pass seeded; skip tiles they have since taken.
				while (len(legal.get((t,a),[])) > 0):
					cand = legal[(t,a)].pop(0)
					if (cand.getBonusType(-1) == -1):
						p = cand
						break
				if (p is None):
					for q in openPlots.get((t,a),[]):
						if (islesForceFeature(t,q)):
							p = q
							break
				if (p is None):
					break
				p.setBonusType(t)
				placedPlots.append(p)
				have += 1
				total += 1
			# Leave pairs or nothing behind, never a lone copy.
			if (before == 0 and have == 1):
				for q in placedPlots:
					q.setBonusType(-1)
				total = total - 1

def addBonusType(argsList):
	'This function is called by the game for each bonus type and places it.'
	'We will let the default placer run, then add a few extras of our own.'
	global ISLES_LUX_PENDING
	[iBonusType] = argsList
	gc = CyGlobalContext()
	map = CyMap()
	dice = gc.getGame().getMapRand()

	landmass = CyMap().getCustomMapOption(0)
	# Isles: outposts need a sea resource to be worth settling. The
	# first seafood type processed claims the shallows of any outpost
	# that has no bonus yet; later types skip outposts already served.
	if (landmass == 8 or landmass == 9):
		seafood = [
			gc.getInfoTypeForString("BONUS_FISH"),
			gc.getInfoTypeForString("BONUS_CLAM"),
			gc.getInfoTypeForString("BONUS_CRAB"),
		]
		if (iBonusType in seafood):
			islesOutpostSeafood(iBonusType)

	# Let the game place its default bonuses for this type first.
	CyPythonMgr().allowDefaultImpl()

	# Isles balanced types skip the random extras below: scattering
	# lone copies map-wide is what made distribution uneven, and the
	# deliberate passes place instead.
	islesBalanced = False
	if (landmass == 8 or landmass == 9):
		islesBalanced = ((iBonusType in islesLuxuryTypes())
			or (iBonusType in islesColdTypes())
			or (iBonusType in islesMineralTypes()))

	# Now, let's add some more to increase the density!
	# The number of extra bonuses will be proportional to map size.
	iMapW = map.getGridWidth()
	iMapH = map.getGridHeight()
	numPlots = iMapW * iMapH

	# Calculate how many extra to add.
	# Let's add 1 extra resource for every 300 plots, plus a random amount.
	# This provides a solid boost that scales with map size.
	baseNum = numPlots / 300
	randNum = dice.get(baseNum + 1, "Extra Bonus Tectonics")
	numExtraToAdd = baseNum + randNum

	# Now, place the extra bonuses
	if (islesBalanced == False):
		for i in range(numExtraToAdd):
			# To prevent an infinite loop on a map with no valid plots,
			# we will only try a certain number of times to find a spot.
			for j in range(200):
				x = dice.get(iMapW, "Bonus Placement X")
				y = dice.get(iMapH, "Bonus Placement Y")
				pPlot = map.plot(x, y)

				# Check if plot can have this bonus and doesn't already have one.
				# The 'False' in canHaveBonus tells it to ignore area requirements.
				if pPlot.canHaveBonus(iBonusType, False) and pPlot.getBonusType(-1) == -1:
					pPlot.setBonusType(iBonusType)
					# Found a spot, break the inner loop to place the next extra bonus.
					break

	# Isles: even out the happy luxuries. Runs after the default placer
	# (extras are skipped for these types), so it sees this type's
	# final placement and fixes absence, lone copies and lopsided
	# island coverage.
	# Isles balanced types: deliberate placement. The luxury branch
	# also tracks progress; once every luxury type has run, the
	# coordination pass tops up isles left with too little.
	if (islesBalanced):
		if (iBonusType in islesLuxuryTypes()):
			islesBalanceLuxury(iBonusType)
			if (iBonusType in ISLES_LUX_PENDING):
				ISLES_LUX_PENDING.remove(iBonusType)
			if (len(ISLES_LUX_PENDING) == 0):
				islesLuxuryCoordination()
				ISLES_LUX_PENDING = [-2] # fires once per generation
		elif (iBonusType in islesMineralTypes()):
			if (iBonusType in ISLES_MINERAL_PENDING):
				ISLES_MINERAL_PENDING.remove(iBonusType)
			islesBalanceMinerals(iBonusType)
		elif (iBonusType in islesColdTypes()):
			islesBalanceCold(iBonusType)

	return None # We've handled this bonus type.

def addGoodies():
	'Stock goodies first, then every outpost isle gets a goody hut -'
	'the explorer\'s reward for reaching the little ones. Huts go on'
	'flat, bonus-free ground (grass, plains, desert or tundra), which'
	'is the stock BTS placement rule; BTS carries huts as improvements.'
	gc = CyGlobalContext()
	map = CyMap()
	CyPythonMgr().allowDefaultImpl()
	landmass = CyMap().getCustomMapOption(0)
	if (landmass != 8 and landmass != 9):
		return
	eHut = gc.getInfoTypeForString("IMPROVEMENT_GOODY_HUT")
	if (eHut == -1):
		return
	dice = gc.getGame().getMapRand()
	iW = map.getGridWidth()
	iH = map.getGridHeight()
	ground = [
		gc.getInfoTypeForString("TERRAIN_GRASS"),
		gc.getInfoTypeForString("TERRAIN_PLAINS"),
		gc.getInfoTypeForString("TERRAIN_DESERT"),
		gc.getInfoTypeForString("TERRAIN_TUNDRA"),
	]
	for seed in ISLES_OUTPOST_SEEDS:
		cx = seed[0]
		cy = seed[1]
		served = False
		best = []
		fallback = []
		for x in range(cx-2, cx+3):
			xx = x % iW
			for y in range(cy-2, cy+3):
				if (y < 0 or y >= iH):
					continue
				p = map.plot(xx, y)
				if (p.getImprovementType() == eHut):
					served = True
				elif (p.isWater() == False
						and p.getPlotType() == PlotTypes.PLOT_LAND
						and p.getImprovementType() == -1
						and p.getTerrainType() in ground):
					# Bonuses and improvements coexist, so a fully
					# bonused islet still hosts its hut; a bonus-free
					# tile is preferred so the pop yields cleanly.
					if (p.getBonusType(-1) == -1):
						best.append(p)
					else:
						fallback.append(p)
		if (served or (len(best) == 0 and len(fallback) == 0)):
			continue
		source = best
		if (len(source) == 0):
			source = fallback
		pick = dice.get(len(source),"isles outpost goody hut")
		source[pick].setImprovementType(eHut)
	return None

class NoIceFeatureGenerator(FeatureGenerator):
	def addIceAtPlot(self, pPlot, iX, iY, lat):
		return

class voronoiMap:
	def __init__(self,landPlates,seaPlates,hotspotsF):
		map = CyMap()
		gc = CyGlobalContext()
		self.dice = gc.getGame().getMapRand()
		self.mapWidth = map.getGridWidth()
		self.mapHeight = map.getGridHeight()
		self.plotTypes = [PlotTypes.PLOT_OCEAN] * (self.mapWidth*self.mapHeight)
		self.heightMap = [0] * (self.mapWidth*self.mapHeight)
		self.plateMap = [0] * (self.mapWidth*self.mapHeight)
		self.numContinents = landPlates
		self.hotSpotFrequency = hotspotsF
		self.numSeaPlates = seaPlates + 1 # plate 0 is for initialisation
		self.plate = [0] * (self.numContinents + self.numSeaPlates)
		# plateSize is a random number which gives the probability of growing a plate
		self.plateSize = [0] * (self.numContinents + self.numSeaPlates)
		self.altitudeVariation = 2
		self.peakAltitude = 12
		self.hillAltitude = 9
		self.landAltitude = 6
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				i = y*self.mapWidth + x
				self.plotTypes[i] = PlotTypes.PLOT_OCEAN

	def generate(self):
		self.sowSeeds()
		self.fillPlates()
		self.movePlates(true)
		self.erode()
		self.movePlates(false)
		self.blur()
		self.addFaults()
		self.hotspots()
		self.createMap()
		self.finalizeMap()
		return self.plotTypes

	def sowSeeds(self):
		self.mostLands = self.dice.get(2,"mostland hemisphere")
		for i in range(self.numSeaPlates):
			self.plate[i] = self.dice.get(3,"Sea altitude")
		for i in range(self.numContinents):
			self.plate[self.numSeaPlates + i] = self.landAltitude + self.dice.get(3,"Land altitude")
		for i in range(self.numContinents + self.numSeaPlates):
			x, y = self.getCoord(i)
			while self.plateMap[y*self.mapWidth + x] != 0:
				x, y = self.getCoord(i)
			self.plateMap[y*self.mapWidth + x] = i
			self.plateSize[i] = 2 + self.dice.get(6,"Some randomness in plate sizes")

	def getCoord(self,i):
		x = self.dice.get(self.mapWidth,"x seed for plate")
		if (i >= self.numSeaPlates + (self.numContinents/3)):
			y = 2 + self.dice.get(2*self.mapHeight/3,"y seed for plate")
			if (i >= self.numSeaPlates + 1 + (self.numContinents/3)):
				if (self.mostLands == 0):
					y = self.mapHeight - y - 1
			elif (self.mostLands == 1):
				y = self.mapHeight - y - 1
		else:
			y = self.dice.get(self.mapHeight,"y seed for plate")
		return x, y

	def fillPlates(self):
		filled = False
		bufferPlateMap = [0] * (self.mapWidth*self.mapHeight)
		while filled == False:
			filled = True
			for x in range(self.mapWidth):
				for y in range(self.mapHeight):
					i = y*self.mapWidth + x
					bufferPlateMap[i] = self.plateMap[i]
					if (self.plateMap[i] == 0):
						bufferPlateMap[i] = self.neighbour(x,y)
			for x in range(self.mapWidth):
				for y in range(self.mapHeight):
					i = y*self.mapWidth + x
					self.plateMap[i] = bufferPlateMap[i]
					if self.plateMap[i] == 0:
						filled = False
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				i = y*self.mapWidth + x
				self.heightMap[i] = self.plate[self.plateMap[i]] + self.dice.get(self.altitudeVariation,"Random variation of altitude")

	def movePlates(self,dontMoveSeaPlates):
		plates = self.numContinents + self.numSeaPlates
		xMoves = [0] * plates
		yMoves = [0] * plates
		subduction = [0] * plates
		min = 0
		if dontMoveSeaPlates:
			min = self.numSeaPlates
		for i in range(min,plates):
			xMoves[i] = self.dice.get(3,"moves") - 2
			yMoves[i] = self.dice.get(3,"moves") - 2
			subduction[i] = self.dice.get(10,"subduction")
		self.doMovePlates(xMoves,yMoves,subduction)

	def doMovePlates(self,xMoves,yMoves,subduction):
		mapSize = self.mapWidth*self.mapHeight
		#FIXME There must be a clone method somewhere?
		oldHeightMap = [0] * mapSize
		for i in range(mapSize):
			oldHeightMap[i] = self.heightMap[i]
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				currentCoord = y*self.mapWidth + x
				currentPlate = self.plateMap[currentCoord]
				if (xMoves[currentPlate] != 0 or yMoves[currentPlate] != 0):
					movedX = x + xMoves[currentPlate]
					movedY = y + yMoves[currentPlate]
					if (movedX >= 0 and movedX < self.mapWidth):
						if (movedY >= 0 and movedY < self.mapHeight):
							movedCoord = movedY*self.mapWidth + movedX
							targetPlate = self.plateMap[movedCoord]
							if (targetPlate != currentPlate):
								# Suggestion: Lower subduction threshold and increase uplift
								if (subduction[currentPlate] >= 4): # Was >= 6
									uplift_bonus = 4 # Was 2
									if subduction[currentPlate] >= 8: # Extra bonus for very high subduction
										uplift_bonus += 1
									sum = oldHeightMap[movedCoord] + oldHeightMap[currentCoord] + uplift_bonus
									if (self.heightMap[movedCoord] < sum ):
										self.heightMap[movedCoord] = sum 
									self.heightMap[currentCoord] = self.heightMap[currentCoord] -1
								else:
									sum = oldHeightMap[movedCoord] + oldHeightMap[currentCoord] - 2 # Keep this or slightly reduce the penalty
									if (self.heightMap[movedCoord] < sum and self.heightMap[movedCoord] >= self.landAltitude):
										self.heightMap[movedCoord] = sum
									if (self.heightMap[currentCoord] < sum and self.heightMap[currentCoord] >= self.landAltitude):
										self.heightMap[currentCoord] = sum

	def addFaults(self):
		"Adds faultlines to break up big flat land masses. Think Rift Valley."
		plates = self.numContinents + self.numSeaPlates
		width = [0] * plates
		height = [0] * plates
		sum = [0] * plates
		lastPlate = 0
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				currentCoord = y*self.mapWidth + x
				lastPlate = self.checkFault(currentCoord,sum,height,lastPlate)
		for y in range(self.mapHeight):
			for x in range(self.mapWidth):
				currentCoord = y*self.mapWidth + x
				lastPlate = self.checkFault(currentCoord,sum,width,lastPlate)
		for i in range(plates):
			if (width[i] != 0): self.verticalFault(i,width[i])
			elif (height[i] != 0): self.horizontalFault(i,height[i])

	def checkFault(self,currentCoord,sum,table,lastPlate):
		plates = self.numContinents + self.numSeaPlates
		faultLimit = 3 # Suggestion: Slightly lower limit for more faults (optional)
		if (self.heightMap[currentCoord] <= self.landAltitude):
			return 0
		if (self.heightMap[currentCoord] > self.hillAltitude):
			return 0
		currentPlate = self.plateMap[currentCoord]
		if (lastPlate != currentPlate):
			if (sum[lastPlate] >= 0):
				sum[lastPlate] = 0
			lastPlate = currentPlate
		elif (sum[lastPlate] >= 0):
			sum[lastPlate] = 1 + sum[lastPlate]
		if (sum[lastPlate] > faultLimit):
			table[lastPlate] = currentCoord
			sum[lastPlate] = -1
		return lastPlate

	def verticalFault(self,plateNumber,coord):
		nextCoord = coord - 3 + self.dice.get(6,"Fault position")
		mapSize = self.mapWidth*self.mapHeight
		while (nextCoord >= 0 and nextCoord < mapSize):
			if (self.plateMap[nextCoord] != plateNumber):
				break
			self.fault(nextCoord)
			nextCoord = nextCoord + self.mapWidth + self.dice.get(3,"Fault tilt") - 1

	def horizontalFault(self,plateNumber,coord):
		nextCoord = coord + (self.dice.get(6,"Fault position") - 3) * self.mapWidth 
		mapSize = self.mapWidth*self.mapHeight
		max = coord + self.mapWidth
		if (max > mapSize):
			max = mapSize
		while (nextCoord >= 0 and nextCoord < max):
			if (self.plateMap[nextCoord] != plateNumber):
				break
			self.fault(nextCoord)
			nextCoord = nextCoord + 1 + (self.dice.get(3,"Fault tilt") - 1)*self.mapWidth

	def fault(self,coord):
		dieRoll = self.dice.get(20,"Fault line effect")
		# Suggestion: Increase chance and magnitude of uplift along faults
		if (dieRoll > 8): # more than 50% chance of becoming a peak
			self.heightMap[coord] = self.peakAltitude + self.dice.get(2, "Fault Peak variation")
		elif (dieRoll > 5): # 20% chance of becoming a hill (was 40% for hill, 10% for ocean)
			self.heightMap[coord] = self.hillAltitude + 1 
		elif (dieRoll > 3): # 10% chance of becoming ocean/lake
			self.heightMap[coord] = 0
		# Remaining 20% chance of no change

	def erode(self):
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				i = y*self.mapWidth + x
				if self.heightMap[i] > self.peakAltitude:
					self.heightMap[i] -= 1 # Suggestion: Reduce erosion for peaks
				if self.heightMap[i] > self.hillAltitude:
					self.heightMap[i] -= 1
				hasSeaNeighbour = False
				hasHillNeighbour = False
				leftX = x-1
				if (leftX < 0):
					leftX = self.mapWidth - 1
				left = self.heightMap[leftX + y*self.mapWidth] 
				if (left < self.landAltitude):
					hasSeaNeighbour = True
				elif (left > self.hillAltitude):
					hasHillNeighbour = True
				rightX = x+1
				if (rightX >= self.mapWidth):
					rightX = 0
				right = self.heightMap[rightX + y*self.mapWidth] 
				if (right < self.landAltitude):
					hasSeaNeighbour = True
				elif (right > self.hillAltitude):
					hasHillNeighbour = True
				if (y>0):
					top = self.heightMap[x + (y-1)*self.mapWidth] 
					if (top < self.landAltitude):
						hasSeaNeighbour = True
					elif (top > self.hillAltitude):
						hasHillNeighbour = True
				if (y<self.mapHeight - 2):
					bottom = self.heightMap[x + (y+1)*self.mapWidth] 
					if (bottom < self.landAltitude):
						hasSeaNeighbour = True
					elif (bottom > self.hillAltitude):
						hasHillNeighbour = True
				if (hasSeaNeighbour):
					self.heightMap[i] = self.heightMap[i] - 1
				if (hasHillNeighbour):
					self.heightMap[i] = self.heightMap[i] - 1


	def min( height, left, right, top, bottom ):
		minHeight = height
		if ( minHeight > left ):
			minHeight = left
		if ( minHeight > right ):
			minHeight = right
		if ( minHeight > top ):
			minHeight = top
		if ( minHeight > bottom ):
			minHeight = bottom
		return minHeight

	def blur(self):
		#FIXME There must be a clone method somewhere?
		mapSize = self.mapWidth*self.mapHeight
		oldHeightMap = [0] * (mapSize)
		for i in range(mapSize):
			oldHeightMap[i] = self.heightMap[i]
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				i = y*self.mapWidth + x
				height = self.heightMap[i]
				leftX = x-1
				if (leftX < 0):
					leftX = self.mapWidth - 1
				left = oldHeightMap[leftX + y*self.mapWidth]
				rightX = x+1
				if (rightX >= self.mapWidth):
					rightX = 0
				right = oldHeightMap[rightX + y*self.mapWidth]
				top = height
				if (y>0):
					top = oldHeightMap[x + (y-1)*self.mapWidth]
				bottom = height
				if (y<self.mapHeight - 2):
					bottom = oldHeightMap[x + (y+1)*self.mapWidth]
				self.heightMap[i] = (height * 4 + left + right + top + bottom) / 8
				minHeight = min(height,left,right,top,bottom)
				if (minHeight >= self.peakAltitude):
					oldHeightMap[leftX + y*self.mapWidth] = self.hillAltitude + 1 
					self.heightMap[leftX + y*self.mapWidth] = self.hillAltitude  + 1
					oldHeightMap[rightX + y*self.mapWidth] = self.hillAltitude  + 1
					self.heightMap[rightX + y*self.mapWidth] = self.hillAltitude  + 1
					if (y>0):
						oldHeightMap[x + (y-1)*self.mapWidth] = self.hillAltitude  + 1
						self.heightMap[x + (y-1)*self.mapWidth] = self.hillAltitude  + 1
					if (y<self.mapHeight - 2):
						oldHeightMap[x + (y+1)*self.mapWidth] = self.hillAltitude + 1
						self.heightMap[x + (y+1)*self.mapWidth] = self.hillAltitude + 1

	def hotspots(self):
		mapSize = self.mapWidth * self.mapHeight
		hotSpotsNumber = mapSize/self.hotSpotFrequency
		for hotspot in range(hotSpotsNumber):
			i = self.dice.get(mapSize,"Hotspot location")
			self.heightMap[i] = self.heightMap[i] + self.dice.get(self.peakAltitude,"Hotspot altitude")

	def createMap(self):
		for y in range(self.mapHeight):
			for x in range(self.mapWidth):
				i = y*self.mapWidth + x
				height = self.heightMap[i]
				if (height > self.peakAltitude):
					if (self.dice.get(10,"Random pass") == 9): # Suggestion: Less chance to downgrade peak
						self.plotTypes[i] = PlotTypes.PLOT_HILLS
					else:
						self.plotTypes[i] = PlotTypes.PLOT_PEAK
				elif (height > self.hillAltitude):
					if (self.dice.get(10,"Random peak") >= 8): # Suggestion: More chance to upgrade high hill
						self.plotTypes[i] = PlotTypes.PLOT_PEAK
					else:
						self.plotTypes[i] = PlotTypes.PLOT_HILLS
				elif (height > self.landAltitude):
					self.plotTypes[i] = PlotTypes.PLOT_LAND
				else:
					self.plotTypes[i] = PlotTypes.PLOT_OCEAN

	def finalizeMap(self):
		return

	def neighbour(self,x,y):
		roll = self.dice.get(10,"Some randomness in plate shapes")
		leftX = x-1
		if (leftX < 0):
			leftX = self.mapWidth - 1
		left = self.plateMap[leftX + y*self.mapWidth]
		if (left != 0):
			if (roll <= self.plateSize[left]):
				return left
		rightX = x+1
		if (rightX >= self.mapWidth):
			rightX = 0
		right = self.plateMap[rightX + y*self.mapWidth]
		if (right != 0):
			if (roll <= self.plateSize[right]):
				return right
		if (y>0):
			top = self.plateMap[x + (y-1)*self.mapWidth]
			if (top != 0):
				if (roll <= self.plateSize[top]):
					return top
		if (y<self.mapHeight - 2):
			bottom = self.plateMap[x + (y+1)*self.mapWidth]
			if (bottom != 0):
				if (roll <= self.plateSize[bottom]):
					return bottom
		return 0

class voronoiIslesMap(voronoiMap):
	"Grows exactly numIslands islands for numIslands teams; placement may"
	" seat a second team on any island big enough for two. No merging."
	def __init__(self,numIslands):
		# A hotspot frequency larger than the map disables hotspots().
		voronoiMap.__init__(self,numIslands,0,
			CyMap().getGridWidth()*CyMap().getGridHeight()+1)
		self.numIslands = numIslands
		self.separation = ISLES_SEPARATION
		self.minSize = islesMinIslandSize()
		global ISLES_MIN_SIZE
		ISLES_MIN_SIZE = self.minSize
		self.relaxes = 0
		self.seeds = []
		# Seed coordinate per outpost id; seeds[] itself holds every
		# lobe, so it cannot be indexed by outpost id.
		self.outpostSeed = {}
		# Sub-polar rim: ~1 in 3 maps lets one main island seed near a
		# pole (tundra-edged isle); the rim otherwise stays empty ocean.
		self.polarRim = (self.dice.get(3,"isles polar rim") == 0)
		self.polarIsland = 0
		# Island targets sit above the guaranteed floor, with wide dice
		# per island: 1.0x-2.2x the floor, so some islands are barely
		# minimum while others are real continents relative to the rest,
		# and every island above 2x can seat a second team at placement.
		self.targetFactor = [0] * (numIslands+1)
		for n in range(1, numIslands+1):
			self.targetFactor[n] = 10 + self.dice.get(12,"isles island size")
		# Shape character, per lobe: each lobe grows along its own
		# random axis, some roundish (low elongation), some stretched
		# into peninsulas (high). Axes are one of the 8 compass
		# directions. Each island is recorded as 1-4 lobes; the lobes
		# grow and merge, giving the multi-armed, merged-plate
		# silhouettes of the stock tectonic Islands instead of single
		# roundish blobs.
		self.lobeSeeds = {}
		# The most stretched islands grow a peninsular spur past their
		# target, giving them a tail the others lack.
		self.spurExtra = [0] * (numIslands*3 + 1)
		self.axes = [(2,0),(2,2),(0,2),(-2,2),(-2,0),(-2,-2),(0,-2),(2,-2)]
		for n in range(1, numIslands+1):
			if (self.targetFactor[n] >= 17):
				lobes = 2 + self.dice.get(3,"isles lobe count") # big: 2-4
			else:
				lobes = 1 + self.dice.get(3,"isles lobe count") # rest: 1-3
			stretched = False
			for l in range(lobes):
				elong = 0.5 + self.dice.get(8,"isles elongation") * 0.6
				ax, ay = self.axes[self.dice.get(8,"isles axis")]
				self.lobeSeeds.setdefault(n, []).append([0, 0, ax, ay, elong])
				if (elong >= 3.0):
					stretched = True
			if (stretched):
				self.spurExtra[n] = self.minSize * self.dice.get(4,"isles spur") / 10
		# island[ i ] is the 1-based island id owning tile i, 0 for water.
		# Ids above numIslands are outposts.
		self.island = [0] * (self.mapWidth*self.mapHeight)
		self.sizes = [0] * (self.numIslands*3 + 1)
		self.frontier = {}

	def target(self,n):
		return self.minSize * self.targetFactor[n] / 10

	def generate(self):
		self.sowIslands()
		self.growIslands()
		self.connectLobes()
		self.nibbleCoasts()
		self.sowOutposts()
		self.growOutposts()
		self.sowArcs()
		self.shapeIslands()
		return self.plotTypes

	def sowIslands(self):
		# Best-candidate seeding: each island is placed where it is
		# farthest from every seed already placed, so islands spread
		# evenly instead of clumping where rejection sampling got lucky.
		preferred = self.spreadSpacing()
		for n in range(1, self.numIslands+1):
			if (len(self.seeds) == 0):
				# First island: no other seeds to be far from, so stay
				# clear of edges and poles rather than hugging the frame.
				x = self.mapWidth/4 + self.dice.get(self.mapWidth/2,"isles x seed")
				y = self.mapHeight/4 + self.dice.get(self.mapHeight/2,"isles y seed")
				self.startLobes(n,x,y,preferred)
				continue
			best = None
			bestDist = -1
			for tries in range(25):
				x = self.dice.get(self.mapWidth,"isles x seed")
				y = self.dice.get(self.mapHeight,"isles y seed")
				if (self.seedYAllowed(y) == False):
					continue
				d = self.seedDist(x,y)
				if (d > bestDist):
					bestDist = d
					best = [x,y]
				if (d * 5 >= preferred * 4):
					break # comfortably far: keep some randomness
			if (best is None):
				# Every draw landed in a pole band; take a middle row.
				x = self.dice.get(self.mapWidth,"isles x seed")
				y = self.mapHeight/2 + self.dice.get(self.mapHeight/4,"isles y seed")
				best = [x,y]
			if (self.yInPolarRim(best[1])):
				self.polarIsland = n
			self.startLobes(n,best[0],best[1],preferred)

	def yInPolarRim(self,y):
		"The sub-polar rim just inside the excluded pole bands (~67-79 lat)."
		return ((y > self.mapHeight/16 and y <= self.mapHeight/8)
			or (y >= self.mapHeight*7/8 and y < self.mapHeight*15/16))

	def seedYAllowed(self,y):
		if (y > self.mapHeight/8 and y < self.mapHeight*7/8):
			return True
		# Sub-polar rim: on some maps one island may seed closer to a
		# pole, giving the map a tundra-edged isle and real polar
		# terrain. The extreme rows stay forbidden.
		if (self.polarRim and self.polarIsland == 0 and self.yInPolarRim(y)):
			return True
		return False

	def startLobes(self,n,x,y,preferred):
		"Claim the first lobe at (x,y) and any extra lobes near it."
		self.seeds.append([x,y])
		self.claimLobe(n,x,y)
		lobes = len(self.lobeSeeds[n]) - 1 # extra lobes to place
		off = 2 + self.dice.get(2 + preferred/4,"isles lobe offset")
		for l in range(lobes):
			for tries in range(12):
				lx = (x + self.dice.get(2*off+1,"isles lobe x") - off) % self.mapWidth
				ly = y + self.dice.get(2*off+1,"isles lobe y") - off
				if (ly > self.mapHeight/16 and ly < self.mapHeight*15/16):
					if (ly <= self.mapHeight/8 or ly >= self.mapHeight*7/8):
						if (n != self.polarIsland):
							continue # polar rim is the polar isle's alone
				else:
					continue # extreme rows stay clear of the poles
				i = lx + ly*self.mapWidth
				if (self.island[i] != 0):
					continue
				if (self.claimable(i,n) == False):
					continue
				self.seeds.append([lx,ly])
				self.claimLobe(n,lx,ly)
				break
			# A lobe with no claimable spot nearby is simply skipped;
			# the island sprouts fewer arms but keeps its target.

	def claimLobe(self,n,x,y):
		i = x + y*self.mapWidth
		self.island[i] = n
		self.sizes[n] += 1
		if (self.frontier.has_key(n) == False):
			self.frontier[n] = []
		for k in self.neighbours(i):
			self.frontier[n].append(k)

	def spreadSpacing(self):
		# The seed spacing of an even grid with one island per cell.
		spacing = int((self.mapWidth*self.mapHeight/self.numIslands) ** 0.5)
		if (spacing > self.mapHeight/2):
			spacing = self.mapHeight/2
		if (spacing > self.mapWidth/2):
			spacing = self.mapWidth/2
		return spacing

	def seedDist(self,x,y):
		"Wrap-x Manhattan distance from (x,y) to the nearest seed."
		best = self.mapWidth + self.mapHeight
		for seed in self.seeds:
			dx = abs(x - seed[0])
			if (dx > self.mapWidth - dx):
				dx = self.mapWidth - dx
			dy = abs(y - seed[1])
			if (dx + dy < best):
				best = dx + dy
		return best

	def neighbours(self,i):
		x = i % self.mapWidth
		y = i / self.mapWidth
		out = []
		out.append((x+1) % self.mapWidth + y*self.mapWidth)
		out.append((x+self.mapWidth-1) % self.mapWidth + y*self.mapWidth)
		if (y > 0):
			out.append(x + (y-1)*self.mapWidth)
		if (y < self.mapHeight-1):
			out.append(x + (y+1)*self.mapWidth)
		return out

	def growIslands(self):
		global ISLES_MIN_SIZE
		while (True):
			short = 0
			for n in range(1,self.numIslands+1):
				if (self.sizes[n] < self.target(n) + self.spurExtra[n]):
					short += 1
			if (short == 0):
				break
			order = []
			for n in range(1,self.numIslands+1):
				order.append(n)
			grown = 0
			for loop in range(self.numIslands):
				pick = self.dice.get(len(order),"isles grow order")
				n = order[pick]
				del order[pick]
				grown += self.growOne(n,self.target(n) + self.spurExtra[n])
			if (grown == 0):
				# Either the size target shrank the map's budget or the
				# geometry is saturated. Relax the target in 20% steps;
				# separation is never relaxed.
				self.minSize = self.minSize * 4 / 5
				if (self.minSize < 8):
					self.minSize = 8
				ISLES_MIN_SIZE = self.minSize
				self.relaxes += 1
				if (self.relaxes >= 8):
					break # separation-locked; placement will cope

	def growOne(self,n,target):
		# Claims are checked against the map as it stands, so islands
		# that grow later in a round never violate separation. Claims
		# are weighted along the island's own growth axis, which is
		# what gives the islands different silhouettes.
		grown = 0
		fresh = []
		frontier = self.frontier[n]
		while (len(frontier) > 0 and self.sizes[n] < target):
			total = 0
			weights = []
			for idx in range(len(frontier)):
				w = 0
				if (self.island[frontier[idx]] == 0):
					w = self.growthWeight(frontier[idx],n)
				weights.append(w)
				total += w
			if (total == 0):
				# Every queued tile is stale: clear the shared list in
				# place (a rebinding here would orphan queued tiles).
				del frontier[:]
				break
			roll = self.dice.get(total,"isles growth")
			chosen = 0
			for idx in range(len(frontier)):
				roll = roll - weights[idx]
				if (roll < 0):
					chosen = idx
					break
			i = frontier[chosen]
			del frontier[chosen]
			# The extreme rows stay empty: on wrap-x maps they are
			# wall-to-wall ice, so land there would be ice-locked.
			if (i / self.mapWidth <= self.mapHeight/16 or i / self.mapWidth >= self.mapHeight*15/16):
				continue
			# Occasionally postpone a shoreline claim for a ragged coast.
			if (self.dice.get(9,"isles wobble") == 0):
				fresh.append(i)
				continue
			if (self.claimable(i,n) == False):
				continue
			self.island[i] = n
			self.sizes[n] += 1
			grown += 1
			for k in self.neighbours(i):
				fresh.append(k)
		for k in fresh:
			frontier.append(k)
		return grown

	def growthWeight(self,i,n):
		# Distance from the nearest lobe seed projected onto that
		# lobe's own growth axis: tiles out along an axis are claimed
		# with the highest weight, tiles behind it with the lowest.
		x = i % self.mapWidth
		y = i / self.mapWidth
		best = 0.0
		for lobe in self.lobeSeeds[n]:
			dx = x - lobe[0]
			if (dx > self.mapWidth/2):
				dx = dx - self.mapWidth
			if (dx < -self.mapWidth/2):
				dx = dx + self.mapWidth
			dy = y - lobe[1]
			dist = (dx*dx + dy*dy) ** 0.5 + 2.0
			w = 1.0 + lobe[4] * (lobe[2]*dx + lobe[3]*dy) / (2.0*dist)
			if (w < 0.25):
				w = 0.25
			if (w > best):
				best = w
		return int(best * 10)

	def connectLobes(self):
		# Lobes that stayed separate after growth are joined by a
		# natural isthmus: the smallest component walks a claimable
		# water path to the largest, like plates fusing. Keeps every
		# island one connected landmass with a dumbbell silhouette.
		for n in range(1, self.numIslands+1):
			while (True):
				comps = self.componentsOf(n)
				if (len(comps) < 2):
					break
				order = [[len(c), i, c] for i,c in enumerate(comps)]
				order.sort()
				if (self.bridgeComponents(n,order[0][2],order[-1][2]) == False):
					break # no claimable route; leave as is

	def componentsOf(self,n):
		"The 4-connected components of island n's tiles, as lists."
		seen = {}
		comps = []
		for start in range(self.mapWidth*self.mapHeight):
			if (self.island[start] != n or seen.has_key(start)):
				continue
			comp = []
			queue = [start]
			seen[start] = True
			while (len(queue) > 0):
				i = queue.pop()
				comp.append(i)
				for k in self.neighbours(i):
					if (seen.has_key(k)):
						continue
					if (self.island[k] == n):
						seen[k] = True
						queue.append(k)
			comps.append(comp)
		return comps

	def bridgeComponents(self,n,small,big):
		"Claim a claimable water path from component small to big."
		bigSet = {}
		for i in big:
			bigSet[i] = True
		seen = {}
		parent = {}
		queue = []
		for i in small:
			seen[i] = True
			queue.append(i)
		found = -1
		while (len(queue) > 0 and found < 0):
			nxt = []
			for i in queue:
				for k in self.neighbours(i):
					if (seen.has_key(k)):
						continue
					if (self.island[k] == n):
						if (bigSet.has_key(k)):
							parent[k] = i
							found = k
							break
						continue
					if (self.island[k] != 0):
						continue
					# Keep bridges inside the band (extreme rows are ice).
					if (k / self.mapWidth <= self.mapHeight/16 or k / self.mapWidth >= self.mapHeight*15/16):
						continue
					if (self.claimable(k,n) == False):
						continue
					seen[k] = True
					parent[k] = i
					nxt.append(k)
				if (found >= 0):
					break
			queue = nxt
		if (found < 0):
			return False
		k = found
		while (parent.has_key(k)):
			if (self.island[k] == 0):
				self.island[k] = n
				self.sizes[n] += 1
			k = parent[k]
		return True

	def claimable(self,i,n):
		# Bounded water BFS from i: false if another island's shore is
		# within self.separation steps.
		depth = [i]
		seen = {i: True}
		steps = 0
		while (steps < self.separation and len(depth) > 0):
			nextDepth = []
			for j in depth:
				for k in self.neighbours(j):
					if (seen.has_key(k)):
						continue
					seen[k] = True
					v = self.island[k]
					if (v != 0 and v != n):
						return False
					if (v == 0):
						nextDepth.append(k)
			depth = nextDepth
			steps += 1
		return True

	def nibbleCoasts(self):
		# Eat scattered shore tiles into bays and inlets. Never below
		# the island's target, and only when the remainder stays in one
		# piece, so the size floor and connectivity survive erosion.
		for n in range(1, self.numIslands+1):
			tries = self.sizes[n] / 3
			for t in range(tries):
				if (self.sizes[n] <= self.target(n)):
					break
				tiles = []
				for i in range(self.mapWidth*self.mapHeight):
					if (self.island[i] != n):
						continue
					for k in self.neighbours(i):
						if (self.island[k] == 0):
							tiles.append(i)
							break
				if (len(tiles) == 0):
					break
				tile = tiles[self.dice.get(len(tiles),"isles nibble pick")]
				if (self.staysConnected(tile,n)):
					self.island[tile] = 0
					self.sizes[n] -= 1

	def staysConnected(self,tile,n):
		# With tile removed, the rest of island n must still be one
		# connected piece (wrap-x aware, 4-neighbours).
		start = -1
		for k in self.neighbours(tile):
			if (self.island[k] == n):
				start = k
				break
		if (start == -1):
			# A lone tile: impossible for a multi-tile island, refused
			# for safety rather than deleting a component.
			return False
		seen = {tile: True, start: True}
		queue = [start]
		count = 1
		while (len(queue) > 0):
			i = queue.pop()
			for k in self.neighbours(i):
				if (seen.has_key(k)):
					continue
				if (self.island[k] == n):
					seen[k] = True
					count += 1
					queue.append(k)
		return count == self.sizes[n] - 1

	def sowArcs(self):
		# Volcanic hotspot arcs: short chains of tiny rocky islets in
		# open ocean, every islet separation-checked like any other
		# land. Scenery and exploration targets - no seafood, huts or
		# endowment; they are not outposts.
		arcs = self.dice.get(3,"isles arc count")
		for a in range(arcs):
			x = self.dice.get(self.mapWidth,"isles arc x")
			y = self.mapHeight/8 + self.dice.get(self.mapHeight*3/4,"isles arc y")
			dx, dy = self.axes[self.dice.get(8,"isles arc dir")]
			steps = 2 + self.dice.get(4,"isles arc length")
			for s in range(steps):
				x = (x + dx*(2 + self.dice.get(3,"isles arc step"))) % self.mapWidth
				y = y + dy*(2 + self.dice.get(3,"isles arc step"))
				if (y <= self.mapHeight/16 or y >= self.mapHeight*15/16):
					break
				nid = self.numIslands + self.numOutposts + a*10 + s + 1
				while (len(self.sizes) <= nid):
					self.sizes.append(0)
				i = x + y*self.mapWidth
				if (self.island[i] != 0):
					continue
				if (self.claimable(i,nid) == False):
					continue
				self.island[i] = nid
				self.sizes[nid] = 1
				self.lobeSeeds[nid] = [[x, y, 0, 0, 0.5]]
				self.frontier[nid] = self.neighbours(i)

	def sowOutposts(self):
		# Small outpost islands between the mains: room for at most one
		# city, kept as far from every existing island as possible.
		# Three outposts are attempted per two mains, plus a random few.
		self.numOutposts = self.numIslands + self.numIslands/2 + self.dice.get(1 + self.numIslands/3,"isles outpost count")
		numOutposts = self.numOutposts
		for n in range(1, numOutposts+1):
			best = None
			bestDist = -1
			# ~1 in 6 outpost attempts may use the sub-polar rim, adding
			# rare poor trade-station islets near the poles.
			polar = (self.dice.get(6,"isles polar outpost") == 0)
			for tries in range(40):
				x = self.dice.get(self.mapWidth,"isles outpost x")
				y = self.dice.get(self.mapHeight,"isles outpost y")
				if (y <= self.mapHeight/16 or y >= self.mapHeight*15/16):
					continue # the extreme rows stay empty
				if (polar == False and (y <= self.mapHeight/8 or y >= self.mapHeight*7/8)):
					continue
				d = self.seedDist(x,y)
				if (d > bestDist):
					bestDist = d
					best = [x,y]
			if (best is None):
				continue
			nid = self.numIslands + n
			self.seeds.append(best)
			self.outpostSeed[nid] = best
			# One lobe, no axis: outposts grow uniformly outward.
			self.lobeSeeds[nid] = [[best[0], best[1], 0, 0, 0.5]]
			i = best[0] + best[1]*self.mapWidth
			self.island[i] = nid
			self.sizes[nid] = 1
			self.frontier[nid] = self.neighbours(i)

	def growOutposts(self):
		# Grow each outpost to a small random target (2-6 tiles: a city
		# plus a little land, or barely a city at all). Prune islets too
		# small to settle.
		global ISLES_OUTPOST_SEEDS
		numOutposts = self.numOutposts
		for n in range(1, numOutposts+1):
			nid = self.numIslands + n
			outpostTarget = 2 + self.dice.get(5,"isles outpost size")
			self.growOne(nid,outpostTarget)
			if (self.sizes[nid] < 2):
				for i in range(self.mapWidth*self.mapHeight):
					if (self.island[i] == nid):
						self.island[i] = 0
				self.sizes[nid] = 0
			else:
				ISLES_OUTPOST_SEEDS.append(self.outpostSeed[nid])

	def coastDistance(self,n):
		"BFS depth from the shore for every tile of island n (0 = coast)."
		dist = {}
		frontier = []
		for i in range(self.mapWidth*self.mapHeight):
			if (self.island[i] != n):
				continue
			for k in self.neighbours(i):
				if (self.island[k] == 0):
					dist[i] = 0
					frontier.append(i)
					break
		depth = 0
		while (len(frontier) > 0):
			depth += 1
			nxt = []
			for i in frontier:
				for k in self.neighbours(i):
					if (dist.has_key(k)):
						continue
					if (self.island[k] == n):
						dist[k] = depth
						nxt.append(k)
			frontier = nxt
		return dist

	def islesSutures(self):
		# Where lobes fused, the seam is a plate boundary: a ridge of
		# hills and peaks runs along it, strongest mid-seam, ending at
		# the coast. This is the collision-mountain look the stock
		# tectonics produce and pure coast-distance relief cannot.
		for n in range(1, self.numIslands+1):
			lobes = self.lobeSeeds.get(n, [])
			if (len(lobes) < 2):
				continue
			for l in range(len(lobes)-1):
				x0 = lobes[l][0]
				y0 = lobes[l][1]
				x1 = lobes[l+1][0]
				y1 = lobes[l+1][1]
				steps = max(abs(x1-x0), abs(y1-y0))
				if (steps == 0):
					continue
				for s in range(steps+1):
					x = x0 + (x1-x0)*s/steps
					y = y0 + (y1-y0)*s/steps
					i = x + y*self.mapWidth
					if (self.island[i] != n):
						continue
					half = steps/2.0
					frac = 0
					if (half > 0):
						frac = abs(s - half)/half
					if (frac <= 0.34):
						h = self.peakAltitude + self.dice.get(3,"isles suture peak")
					elif (frac <= 0.67):
						h = self.hillAltitude + 1 + self.dice.get(3,"isles suture hill")
					else:
						h = self.hillAltitude + 1
					if (h > self.heightMap[i]):
						self.heightMap[i] = h
					for k in self.neighbours(i):
						if (self.island[k] == n and self.dice.get(3,"isles suture flank") == 0):
							f = self.hillAltitude + 1 + self.dice.get(2,"isles suture flank hill")
							if (f > self.heightMap[k]):
								self.heightMap[k] = f

	def islesFaults(self):
		# Fault lines across main isles, stock-tectonics style: ridges
		# rise along the line, and the occasional interior lake drops
		# in where ground subsides.
		dirs = [(0,-1),(0,1),(-1,0),(1,0)]
		for n in range(1, self.numIslands+1):
			if (self.sizes[n] < self.minSize):
				continue
			for f in range(1 + self.dice.get(2,"isles fault count")):
				x = self.dice.get(self.mapWidth,"isles fault x")
				y = self.dice.get(self.mapHeight,"isles fault y")
				ci = x + y*self.mapWidth
				if (self.island[ci] != n):
					continue
				dx, dy = dirs[self.dice.get(4,"isles fault dir")]
				steps = 4 + self.dice.get(6,"isles fault length")
				for s in range(steps):
					cx = ci % self.mapWidth + dx
					cy = ci / self.mapWidth + dy
					if (cx < 0 or cx >= self.mapWidth or cy < 0 or cy >= self.mapHeight):
						break
					ci = cx + cy*self.mapWidth
					if (self.island[ci] != n):
						break
					roll = self.dice.get(10,"isles fault effect")
					if (roll == 0):
						if (self.heightMap[ci] > self.landAltitude and self.staysConnected(ci,n)):
							self.heightMap[ci] = 0
					elif (roll <= 3):
						self.heightMap[ci] = self.peakAltitude + self.dice.get(2,"isles fault peak")
					elif (roll <= 6):
						self.heightMap[ci] = self.hillAltitude + 1 + self.dice.get(2,"isles fault hill")

	def shapeIslands(self):
		# A real height field instead of sprinkles: coastal rings stay
		# low, height climbs with distance from the shore, scaled by a
		# per-island ruggedness roll, so some islands come out alpine,
		# others atoll-flat. Rare interior lakes puncture the biggest
		# islands. Outposts stay flat.
		for n in range(1, self.numIslands+1):
			rugged = self.dice.get(4,"isles ruggedness")
			dist = self.coastDistance(n)
			for i in dist.keys():
				d = dist[i]
				h = self.landAltitude + 1
				h = h + d * rugged / 2
				h = h + self.dice.get(3,"isles relief noise")
				if (rugged >= 2 and d >= 2 and self.dice.get(14 - d,"isles core peak") == 0):
					h = self.peakAltitude + 1 + self.dice.get(2,"isles core variation")
				self.heightMap[i] = h
			if (self.sizes[n] >= self.minSize * 3 / 2 and self.dice.get(4,"isles lake") == 0):
				for tries in range(6):
					i = self.dice.get(self.mapWidth*self.mapHeight,"isles lake spot")
					if (self.island[i] != n):
						continue
					if (dist.get(i,0) < 2):
						continue
					if (self.staysConnected(i,n)):
						self.heightMap[i] = 0
						break
		self.islesSutures()
		self.islesFaults()
		for i in range(self.mapWidth*self.mapHeight):
			if (self.island[i] > self.numIslands):
				self.heightMap[i] = self.landAltitude + 1
		self.createMap()
		# Every main isle keeps at least two hill tiles: metals are
		# hill-gated (gold/silver/gems), and a flat isle otherwise has
		# no forge ground at all. Done on plot types after createMap,
		# so the peak roll cannot eat the guaranteed hills.
		for n in range(1, self.numIslands+1):
			hills = 0
			flat = []
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] != n):
					continue
				if (self.plotTypes[i] == PlotTypes.PLOT_HILLS):
					hills += 1
				elif (self.plotTypes[i] == PlotTypes.PLOT_LAND):
					flat.append(i)
			need = 2 - hills
			for h in range(need):
				if (len(flat) == 0):
					break
				i = flat[self.dice.get(len(flat),"isles rocky ground")]
				flat.remove(i)
				self.plotTypes[i] = PlotTypes.PLOT_HILLS

class voronoiFracturedMap(voronoiMap):
	"The stock plate simulation builds the land - organic silhouettes"
	"and Gemini collision mountains - then fairness passes label the"
	"connected components and enforce separation and team capacity."
	def __init__(self,numIslands):
		# Stock Islands plate counts: one land plate per team, a crowd
		# of sea plates around them, frequent hotspots.
		voronoiMap.__init__(self,numIslands,numIslands*6-1,300)
		# Gemini peak threshold: collisions classify as peaks more
		# easily, giving the corridor-walled terrain.
		self.peakAltitude = 11
		self.numIslands = numIslands
		self.separation = ISLES_SEPARATION
		self.minSize = islesMinIslandSize()
		global ISLES_MIN_SIZE
		ISLES_MIN_SIZE = self.minSize
		self.relaxes = 0
		# island[ i ] is the 1-based island id owning tile i, 0 for
		# water. Assigned from land components after the simulation.
		self.island = [0] * (self.mapWidth*self.mapHeight)
		self.sizes = {}
		# Outpost candidate records: p -> (nid, seed), published to
		# ISLES_OUTPOST_SEEDS only if the outpost survives growth.
		self.outpostNid = {}
		self.outpostSeed = {}
		self.numOutposts = 0

	def generate(self):
		# The stock pipeline (Gemini-tuned terrain), then repair.
		# Order matters: separation first (it may shrink or split
		# islands), floors second (growth is separation checked),
		# scenery last (it must respect the final shores).
		self.sowSeeds()
		self.fillPlates()
		self.movePlates(true)
		self.erode()
		self.movePlates(false)
		self.blur()
		self.addFaults()
		self.hotspots()
		self.createMap()
		self.clearPolarRows()
		self.finalizeMap()
		self.labelIslands()
		for sweep in range(6):
			self.enforceSeparation()
			# A cut can split an island; relabel and re-trim the
			# pieces, which may now violate separation themselves.
			self.labelIslands()
			if (self.separationClean()):
				break
		self.pruneScenery()
		self.repairFloors()
		self.sowOutposts()
		self.growOutposts()
		self.capPeaks()
		self.guaranteeHills()
		self.auditSeparation()
		return self.plotTypes

	def separationClean(self):
		"True when no island holds a separation-violating shore tile."
		for n in self.sizes.keys():
			if (self.sizes.get(n,0) == 0):
				continue
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] == n and self.separationOk(i,n) == False):
					return False
		return True

	def clearPolarRows(self):
		# The plate simulation can raise land into the extreme rows,
		# where it would be wall-to-wall ice on wrap-x maps. Isles never
		# seeds there; the sim's land there is stripped before the
		# repair passes label the components.
		for y in range(self.mapHeight):
			if (y > self.mapHeight/16 and y < self.mapHeight*15/16):
				continue
			for x in range(self.mapWidth):
				self.plotTypes[x + y*self.mapWidth] = PlotTypes.PLOT_OCEAN

	def labelIslands(self):
		"Flood-fill land components into island ids, 4-connected."
		self.island = [0] * (self.mapWidth*self.mapHeight)
		self.sizes = {}
		n = 0
		for start in range(self.mapWidth*self.mapHeight):
			if (self.island[start] != 0):
				continue
			if (self.plotTypes[start] == PlotTypes.PLOT_OCEAN):
				continue
			n += 1
			self.sizes[n] = 0
			queue = [start]
			self.island[start] = n
			while (len(queue) > 0):
				i = queue.pop()
				self.sizes[n] += 1
				for k in self.neighbours(i):
					if (self.island[k] != 0):
						continue
					if (self.plotTypes[k] == PlotTypes.PLOT_OCEAN):
						continue
					self.island[k] = n
					queue.append(k)
		self.numComponents = n

	def neighbours(self,i):
		x = i % self.mapWidth
		y = i / self.mapWidth
		out = []
		out.append((x+1) % self.mapWidth + y*self.mapWidth)
		out.append((x+self.mapWidth-1) % self.mapWidth + y*self.mapWidth)
		if (y > 0):
			out.append(x + (y-1)*self.mapWidth)
		if (y < self.mapHeight-1):
			out.append(x + (y+1)*self.mapWidth)
		return out

	def separationOk(self,i,n):
		# Bounded water BFS from tile i: false if another island's
		# shore lies within self.separation water steps. Pass n=0 to
		# test open water for a fresh claim.
		depth = [i]
		seen = {i: True}
		steps = 0
		while (steps < self.separation and len(depth) > 0):
			nextDepth = []
			for j in depth:
				for k in self.neighbours(j):
					if (seen.has_key(k)):
						continue
					seen[k] = True
					v = self.island[k]
					if (v != 0 and v != n):
						return False
					if (v == 0):
						nextDepth.append(k)
			depth = nextDepth
			steps += 1
		return True

	def openWater(self,i):
		return self.separationOk(i,0)

	def landDist(self,i):
		"4-neighbour water steps from i to the nearest land."
		depth = [i]
		seen = {i: True}
		steps = 0
		while (len(depth) > 0 and steps < self.mapWidth):
			nextDepth = []
			for j in depth:
				for k in self.neighbours(j):
					if (seen.has_key(k)):
						continue
					seen[k] = True
					if (self.island[k] != 0):
						return steps
					nextDepth.append(k)
			depth = nextDepth
			steps += 1
		return steps

	def claimTile(self,i,n):
		self.island[i] = n
		self.sizes[n] = self.sizes.get(n,0) + 1
		self.plotTypes[i] = PlotTypes.PLOT_LAND

	def dropTile(self,i,n):
		self.island[i] = 0
		self.sizes[n] -= 1
		self.plotTypes[i] = PlotTypes.PLOT_OCEAN

	def staysConnected(self,tile,n):
		# With tile removed, the rest of island n must still be one
		# connected piece (wrap-x aware, 4-neighbours).
		start = -1
		for k in self.neighbours(tile):
			if (self.island[k] == n):
				start = k
				break
		if (start == -1):
			return False
		seen = {tile: True, start: True}
		queue = [start]
		count = 1
		while (len(queue) > 0):
			i = queue.pop()
			for k in self.neighbours(i):
				if (seen.has_key(k)):
					continue
				if (self.island[k] == n):
					seen[k] = True
					count += 1
					queue.append(k)
		return count == self.sizes[n] - 1

	def enforceSeparation(self):
		# Trim violating shores until every pair keeps the separation
		# gap. Early rounds remove only tiles whose removal keeps
		# their island in one piece; later rounds cut through stuck
		# pairs regardless - a cut can split an island, and the relabel
		# after this pass turns the pieces into islands of their own,
		# which the next rounds then trim to the gap like any pair.
		# Land tiles strictly decrease, so the loop converges.
		for round in range(10):
			trimmed = 0
			# Smallest islands trim first: scenery yields to mains.
			order = []
			for n in self.sizes.keys():
				order.append([self.sizes[n], n])
			order.sort()
			for entry in order:
				n = entry[1]
				if (self.sizes.get(n,0) == 0):
					continue
				deferred = []
				for i in range(self.mapWidth*self.mapHeight):
					if (self.island[i] != n):
						continue
					if (self.separationOk(i,n)):
						continue
					if (self.sizes[n] <= 1):
						deferred.append(i)
						continue
					if (self.staysConnected(i,n)):
						self.dropTile(i,n)
						trimmed += 1
					else:
						deferred.append(i)
				if (round >= 3):
					# Stuck pair: cut through; splitting is fine.
					for i in deferred:
						if (self.island[i] != n):
							continue
						if (self.sizes[n] <= 1):
							continue
						if (self.separationOk(i,n)):
							continue
						self.dropTile(i,n)
						trimmed += 1
			if (trimmed == 0):
				break

	def auditSeparation(self):
		# Report any island still violating the separation rule, with
		# the number of its offending shore tiles. The repair passes
		# aim for zero; the audit makes a miss visible in the logs.
		for n in self.sizes.keys():
			if (self.sizes.get(n,0) == 0):
				continue
			bad = 0
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] == n and self.separationOk(i,n) == False):
					bad += 1
			if (bad > 0):
				NiTextOut("FracturedIsles: island %d (%d tiles) violates separation on %d shore tiles" % (n, self.sizes[n], bad))

	def capacity(self):
		"Team slots: one per full floor of land, at most two per island."
		cap = 0
		for n in self.sizes.keys():
			s = self.sizes[n]
			if (s >= self.minSize):
				c = s / self.minSize
				if (c > 2):
					c = 2
				cap += c
		return cap

	def repairFloors(self):
		# Grow islands toward their next team slot until the map can
		# seat every team. Every below-threshold island grows each
		# round; when none can, sow a fresh one in the deepest open
		# water; if even that fails, relax the floor in 20% steps like
		# Isles (separation is never relaxed).
		global ISLES_MIN_SIZE
		guard = 0
		while (self.capacity() < self.numIslands and guard < 24):
			guard += 1
			grown = 0
			for n in self.sizes.keys():
				s = self.sizes.get(n,0)
				if (s == 0 or s >= self.minSize*2):
					continue # already at the two-team cap
				target = (s / self.minSize + 1) * self.minSize
				grown += self.growOne(n,target)
			if (grown == 0):
				if (self.sowFreshIsland()):
					continue
				self.minSize = self.minSize * 4 / 5
				if (self.minSize < 8):
					self.minSize = 8
				ISLES_MIN_SIZE = self.minSize
				self.relaxes += 1

	def growOne(self,n,target):
		# Claim adjacent water for island n up to target tiles. Every
		# claim is separation checked, so growth never closes a gap.
		grown = 0
		fresh = []
		frontier = []
		for i in range(self.mapWidth*self.mapHeight):
			if (self.island[i] == n):
				for k in self.neighbours(i):
					if (self.island[k] == 0):
						frontier.append(k)
		while (len(frontier) > 0 and self.sizes[n] < target):
			idx = self.dice.get(len(frontier),"fractured grow pick")
			i = frontier[idx]
			del frontier[idx]
			if (self.island[i] != 0):
				continue
			# Extreme rows stay empty: wall-to-wall ice on wrap-x maps.
			if (i / self.mapWidth <= self.mapHeight/16 or i / self.mapWidth >= self.mapHeight*15/16):
				continue
			# Occasionally postpone a shoreline claim: ragged coasts.
			if (self.dice.get(9,"fractured wobble") == 0):
				fresh.append(i)
				continue
			if (self.separationOk(i,n) == False):
				continue
			self.claimTile(i,n)
			grown += 1
			for k in self.neighbours(i):
				if (self.island[k] == 0):
					fresh.append(k)
		for k in fresh:
			if (self.island[k] == 0):
				frontier.append(k)
		return grown

	def sowFreshIsland(self):
		# A brand-new island, grown to the floor. The spot is found by
		# a single multi-source BFS from every shore: the deepest
		# water tile with no land within separation steps wins. False
		# when no legal spot exists or the floor was not met.
		nid = 0
		for n in self.sizes.keys():
			if (n >= nid):
				nid = n + 1
		dist = {}
		frontier = []
		for i in range(self.mapWidth*self.mapHeight):
			if (self.island[i] != 0):
				for k in self.neighbours(i):
					if (self.island[k] == 0 and dist.has_key(k) == False):
						dist[k] = 1
						frontier.append(k)
		steps = 1
		while (len(frontier) > 0):
			nextDepth = []
			for j in frontier:
				for k in self.neighbours(j):
					if (dist.has_key(k)):
						continue
					if (self.island[k] != 0):
						continue
					dist[k] = steps + 1
					nextDepth.append(k)
			frontier = nextDepth
			steps += 1
		best = None
		for i in dist.keys():
			if (dist[i] <= self.separation):
				continue
			y = i / self.mapWidth
			if (y <= self.mapHeight/8 or y >= self.mapHeight*7/8):
				continue
			if (best is None or dist[i] > dist[best]):
				best = i
		if (best is None):
			return False
		self.sizes[nid] = 0
		self.claimTile(best,nid)
		self.growOne(nid,self.minSize)
		if (self.sizes[nid] < self.minSize*3/4):
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] == nid):
					self.dropTile(i,nid)
			del self.sizes[nid]
			return False
		return True

	def pruneScenery(self):
		# Islands that still violate separation after the enforcement
		# sweeps are removed outright, whatever their size: the gap
		# guarantee outranks any landmass. The enforcement consumes
		# most stubborn shores itself, so this rarely fires.
		order = []
		for n in self.sizes.keys():
			order.append([self.sizes[n], n])
		order.sort()
		for entry in order:
			n = entry[1]
			if (self.sizes.get(n,0) == 0):
				continue
			bad = False
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] == n and self.separationOk(i,n) == False):
					bad = True
					break
			if (bad):
				for i in range(self.mapWidth*self.mapHeight):
					if (self.island[i] == n):
						self.dropTile(i,n)

	def sowOutposts(self):
		# One-city outposts between the mains, seeded in the emptiest
		# open water. Three attempted per two mains, plus a few random.
		self.numOutposts = self.numIslands + self.numIslands/2 + self.dice.get(1 + self.numIslands/3,"fractured outpost count")
		for p in range(1, self.numOutposts+1):
			polar = (self.dice.get(6,"fractured polar outpost") == 0)
			best = None
			bestDist = -1
			for tries in range(40):
				x = self.dice.get(self.mapWidth,"fractured outpost x")
				y = self.mapHeight/8 + self.dice.get(self.mapHeight*3/4,"fractured outpost y")
				if (polar == False and (y <= self.mapHeight/8 or y >= self.mapHeight*7/8)):
					continue
				i = x + y*self.mapWidth
				if (self.island[i] != 0):
					continue
				if (self.openWater(i) == False):
					continue
				d = self.landDist(i)
				if (d > bestDist):
					bestDist = d
					best = i
			if (best is None):
				continue
			nid = 0
			for n in self.sizes.keys():
				if (n >= nid):
					nid = n + 1
			self.sizes[nid] = 0
			self.outpostNid[p] = nid
			self.outpostSeed[p] = [best % self.mapWidth, best / self.mapWidth]
			self.claimTile(best,nid)

	def growOutposts(self):
		# Grow each outpost to a 2-6 tile target; revert islets too
		# small to settle. Survivors publish their seed for the
		# seafood and goody-hut passes.
		global ISLES_OUTPOST_SEEDS
		for p in range(1, self.numOutposts+1):
			if (self.outpostNid.has_key(p) == False):
				continue
			nid = self.outpostNid[p]
			self.growOne(nid,2 + self.dice.get(5,"fractured outpost size"))
			if (self.sizes[nid] < 2):
				for i in range(self.mapWidth*self.mapHeight):
					if (self.island[i] == nid):
						self.dropTile(i,nid)
			else:
				ISLES_OUTPOST_SEEDS.append(self.outpostSeed[p])

	def capPeaks(self):
		# Gemini's collision tuning classifies far more tiles as peaks
		# than an archipelago can carry: an isle that is mostly rock
		# has no room for a city. Demote surplus peaks to hills, main
		# isles to a quarter of their tiles, small isles to none.
		for n in self.sizes.keys():
			if (self.sizes.get(n,0) == 0):
				continue
			peaks = []
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] == n):
					if (self.plotTypes[i] == PlotTypes.PLOT_PEAK):
						peaks.append(i)
			allow = self.sizes[n] / 4
			while (len(peaks) > allow):
				i = peaks[self.dice.get(len(peaks),"fractured peak cap")]
				peaks.remove(i)
				self.plotTypes[i] = PlotTypes.PLOT_HILLS

	def guaranteeHills(self):
		# Every main isle keeps two hill tiles: the forge-metal
		# endowment is hill-gated, and a flat isle has no forge ground.
		# Runs on plot types after the simulation, so the plate peaks
		# stay untouched and only starved isles are topped up.
		for n in self.sizes.keys():
			if (self.sizes[n] < self.minSize):
				continue
			hills = []
			flat = []
			for i in range(self.mapWidth*self.mapHeight):
				if (self.island[i] != n):
					continue
				if (self.plotTypes[i] == PlotTypes.PLOT_HILLS):
					hills.append(i)
				elif (self.plotTypes[i] == PlotTypes.PLOT_LAND):
					flat.append(i)
			for h in range(2 - len(hills)):
				if (len(flat) == 0):
					break
				i = flat[self.dice.get(len(flat),"fractured rocky ground")]
				flat.remove(i)
				self.plotTypes[i] = PlotTypes.PLOT_HILLS

class voronoiMediterraneanMap(voronoiMap):
	def __init__(self,numPlayers):
		voronoiMap.__init__(self,numPlayers*5/2, numPlayers,150)
		self.peakAltitude = 11 # Was 13. Lowering this makes it easier for plots to be classified as peaks.

	def movePlates(self,dontMoveSeaPlates):
		if dontMoveSeaPlates:
			return
		voronoiMap.movePlates(self,true)

	def getCoord(self,i):
		mapWidthFraction = self.mapWidth/self.numSeaPlates
			# Sea plates
		if (i < self.numSeaPlates): 
			x = mapWidthFraction*i + self.dice.get(mapWidthFraction,"x seed for sea plate")
			y = self.mapHeight/3 + self.dice.get(self.mapHeight/3,"y seed for plate")
		else:
			# One land plate to the east to link north and south
			if (i == self.numSeaPlates + self.numContinents - 1):
				x = self.dice.get(self.mapWidth - 2,"x seed for link land plate")
				y = self.mapHeight/3 + self.dice.get(self.mapHeight/3,"y seed for land plate")
			# Other land plates half north half south
			elif (i < self.numSeaPlates * 2):
				x = mapWidthFraction * (i - self.numSeaPlates) + self.dice.get(mapWidthFraction,"x seed for land plate")
				y = self.getLandY(0)
			elif (i >= self.numSeaPlates * 3):
				x = mapWidthFraction * (i - 2*self.numSeaPlates) + self.dice.get(mapWidthFraction,"x seed for land plate")
				y = self.getLandY(1)
			else:
				x = self.dice.get(self.mapWidth,"x seed for land plate")
				y = self.getLandY(i)
		return x, y

	def getLandY(self,i):
		y = 1 + self.dice.get(self.mapHeight/4,"y seed for land plate")
		if (i == 2*(i/2)):
			y = y + self.mapHeight*3/4 -1
		return y

	def hotspots(self):
		mapSize = self.mapWidth * self.mapHeight
		hotSpotsNumber = mapSize/self.hotSpotFrequency
		minX = 2
		maxX = self.mapWidth*9/10
		minY = self.mapHeight/10
		yRange = self.mapHeight*8/10
		for hotspot in range(hotSpotsNumber):
			x = minX + self.dice.get(maxX,"Hotspot X")
			y = minY + self.dice.get(yRange,"Hotspot Y")
			i = y*self.mapWidth + x
			while (self.plotTypes[i] != PlotTypes.PLOT_OCEAN):
				x = minX + self.dice.get(maxX,"Hotspot X")
				y = minY + self.dice.get(yRange,"Hotspot Y")
				i = y*self.mapWidth + x
			self.heightMap[i] = self.heightMap[i] + self.dice.get(self.peakAltitude,"Hotspot altitude")
			self.spreadHotSpot(i)

	def spreadHotSpot(self,i):
		self.spreadIsland(i+1)
		self.spreadIsland(i-1)
		self.spreadIsland(i+self.mapWidth)
		self.spreadIsland(i-self.mapWidth)

	def spreadIsland(self,i):
		self.heightMap[i] = self.heightMap[i] + self.dice.get(self.peakAltitude,"Hotspot altitude")
		if (self.heightMap[i] > self.landAltitude):
			self.spreadBigIsland(i+1)
			self.spreadBigIsland(i-1)
			self.spreadBigIsland(i+self.mapWidth)
			self.spreadBigIsland(i-self.mapWidth)

	def spreadBigIsland(self,i):
		if (self.heightMap[i] <= self.landAltitude):
			self.heightMap[i] = self.dice.get(self.peakAltitude,"Island altitude")

	def finalizeMap(self):
		# Make sure that the north and south borders are made of land.
		for y in range(self.mapHeight):
			for x in range(self.mapWidth):
				if self.checkY(y):
					i = y*self.mapWidth + x
					if (self.plotTypes[i] == PlotTypes.PLOT_OCEAN):
						self.plotTypes[i] = PlotTypes.PLOT_LAND
		# Make sure that there's a way north/south by foot or galley
		minEastWidth = self.mapWidth * 9 /10
		margin = self.mapWidth/10
		for y in range(self.mapHeight-1):
			for x in range(minEastWidth,self.mapWidth):
				if (x + 3 + self.dice.get(margin,"Border")) > self.mapWidth:
					i = y*self.mapWidth + x
					if (self.plotTypes[i] == PlotTypes.PLOT_OCEAN):
						self.plotTypes[i] = PlotTypes.PLOT_LAND

	def checkY(self,y):
		if (y > 9*self.mapHeight/10):
			y = self.mapHeight - y
		if (y < self.mapHeight/10):
			if (2 + self.dice.get(self.mapHeight/10,"Border")) > y:
				return True
		return False

class voronoiTerraMap(voronoiMap):
	def __init__(self):
		voronoiMap.__init__(self,12,8,800)
		self.altitudeVariation = 3

	def sowSeeds(self):
		for i in range(0,8):
			self.plate[i] = 2
		for i in range(8,20):
			self.plate[i] = self.landAltitude + 3
		#Pacific Ocean
		for i in range(self.mapHeight):
			self.plateMap[i*self.mapWidth] = 1
		for i in range(self.mapWidth/10):
			self.plateMap[self.mapHeight*self.mapWidth/2 -self.mapWidth/20 + i] = 1
		x = self.mapWidth/10
		y = self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 1
		self.plateSize[1] = 7
		#North Atlantic
		x = self.mapWidth/3
		ymin = 2*self.mapHeight/3
		ymax = 7*self.mapHeight/8
		for y in range(ymin,ymax):
			self.plateMap[x + y*self.mapWidth] = 2
		x = 3*self.mapWidth/10
		y = 3*self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 2
		self.plateSize[2] = 7
		#South Atlantic
		x = self.mapWidth/3
		yMin = self.mapHeight/5
		yMax = self.mapHeight/3
		for y in range(yMin,yMax):
			self.plateMap[x + y*self.mapWidth] = 3
		for x in range(self.mapWidth/4,self.mapWidth/2):
			self.plateMap[self.mapWidth/3 + self.mapHeight/5*self.mapWidth] = 3
		x = self.mapWidth/3
		y= 5*self.mapHeight/12
		self.plateMap[x + y*self.mapWidth] = 3
		x = self.mapWidth/4 +1
		y = self.mapHeight/4
		self.plateMap[x + y*self.mapWidth] = 3
		self.plateSize[3] = 7
		#Arctic Ocean
		for i in range(self.mapWidth):
			self.plateMap[self.mapWidth*(self.mapHeight-2) + i] = 4
		self.plateSize[4] = 3
		#Mediterranean
		x = 4*self.mapWidth/9
		y = 3*self.mapHeight/4
		self.plateMap[x + y*self.mapWidth] = 5
		self.plateSize[5] = 4
		#Indian Ocean
		x = 3*self.mapWidth/4
		y = self.mapHeight/3
		self.plateMap[x + y*self.mapWidth] = 6
		x = 3*self.mapWidth/5
		y = self.mapHeight/3
		self.plateMap[x + y*self.mapWidth] = 6
		x = 2*self.mapWidth/3
		y = 9*self.mapHeight/20
		self.plateMap[x + y*self.mapWidth] = 6
		self.plateSize[6] = 7
		#Antarctic Ocean
		y = self.mapHeight/8
		for i in range(self.mapWidth):
			self.plateMap[i+y*self.mapWidth] = 7
		self.plateSize[7] = 4
		#North America
		x = self.mapWidth/5
		yMin = 4*self.mapHeight/5
		yMax = 6*self.mapHeight/7
		for y in range(yMin,yMax):
			self.plateMap[x + y*self.mapWidth] = 8
		self.plateMap[self.mapWidth/20 + yMax*self.mapWidth] = 8
		self.plateSize[8] = 8
		#South America
		x = self.mapWidth/5
		y = self.mapHeight/4
		self.plateMap[x + y*self.mapWidth] = 9
		y = self.mapHeight/3
		self.plateMap[x + y*self.mapWidth] = 9
		x = self.mapWidth/4 +1
		y = 2*self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 9
		self.plateSize[9] = 5
		#Europe
		x = self.mapWidth/2
		y = 6*self.mapHeight/7
		self.plateMap[x + y*self.mapWidth] = 10
		x = 3*self.mapWidth/7
		y = 4*self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 10
		self.plateSize[10] = 6
		#Asia
		x = 3*self.mapWidth/4
		y = 7*self.mapHeight/10
		self.plateMap[x + y*self.mapWidth] = 11
		x = 4*self.mapWidth/5
		y = 4*self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 11
		x = 2*self.mapWidth/3
		y = 4*self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 11
		self.plateSize[11] = 9
		#Africa
		x = 7*self.mapWidth/20
		y = 2*self.mapHeight/3 -1
		for i in range(self.mapWidth/12):
			self.plateMap[x  + i + y*self.mapWidth] = 12
		x = self.mapWidth/2
		y = 2*self.mapHeight/5
		self.plateMap[x + y*self.mapWidth] = 12
		self.plateSize[12] = 6
		#India
		x = 3*self.mapWidth/4
		y = 5*self.mapHeight/9
		self.plateMap[x + y*self.mapWidth] = 13
		self.plateSize[13] = 3
		#Oceania
		x = 4*self.mapWidth/5
		y = self.mapHeight/4 +1
		self.plateMap[x + y*self.mapWidth] = 14
		self.plateSize[14] = 4
		#Middle East
		x = 3*self.mapWidth/5
		y = 4*self.mapHeight/7
		self.plateMap[x + y*self.mapWidth] = 15
		self.plateSize[15] = 2
		self.plate[15] = self.landAltitude -1
		#South East Asia
		x = 17*self.mapWidth/20
		y = 4*self.mapHeight/7
		self.plateMap[x + y*self.mapWidth] = 16
		self.plateSize[16] = 3
		self.plate[16] = self.landAltitude
		#Greenland
		x = 3*self.mapWidth/10
		y = 7*self.mapHeight/8
		self.plateMap[x + y*self.mapWidth] = 17
		self.plateSize[17] = 4
		#Scandinavia
		x = 3*self.mapWidth/7 -1
		y = 7*self.mapHeight/8
		self.plateMap[x + y*self.mapWidth] = 18
		self.plateSize[18] = 3
		self.plate[18] = self.landAltitude
		#Bering
		x = 9*self.mapWidth/10
		y = 5*self.mapHeight/6
		self.plateMap[x + y*self.mapWidth] = 19
		self.plateSize[19] = 5

	def finalizeMap(self):
		#Force Gibraltar straits
		x = 4*self.mapWidth/9
		y = 3*self.mapHeight/4
		for i in range(self.mapWidth/5):
			self.plotTypes[x + y*self.mapWidth - i] = PlotTypes.PLOT_OCEAN
		#Force cut between India and Oceania
		x = 7*self.mapWidth/10
		y = 4*self.mapHeight/9 -1
		for i in range(self.mapWidth/5):
			self.plotTypes[x + y*self.mapWidth + i] = PlotTypes.PLOT_OCEAN
		#Force Greenland to be an island
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				if (self.plateMap[x + y*self.mapWidth] == 17):
					if (self.plateMap[x-1 + y*self.mapWidth] != 17):
						self.plotTypes[x + y*self.mapWidth] = PlotTypes.PLOT_OCEAN
						self.plotTypes[x + (y-1)*self.mapWidth] = PlotTypes.PLOT_OCEAN
		#Force Central America
		baseX = self.mapWidth/6
		x = baseX
		width = 2
		if (width < 4 and self.dice.get(10,"Width variation") > 8):
			width += 1
		if (width > 1 and self.dice.get(10,"Width variation") > 8):
			width -= 1
		for y in range(self.mapHeight/5,self.mapHeight*3/4):
			x = x + self.dice.get(3,"Not too straight") - 1
			if ( x - baseX > 4):
				x = baseX + 4
			if ( x - baseX < -4):
				x = baseX - 4
			if (self.plotTypes[x + y*self.mapWidth ] == PlotTypes.PLOT_OCEAN):
				for plot in range( width ):
					self.plotTypes[x + y*self.mapWidth + plot ] = PlotTypes.PLOT_LAND
					if (self.dice.get(10,"Some hills") > 5):
						self.plotTypes[x + y*self.mapWidth + plot ] = PlotTypes.PLOT_HILLS

	def movePlates(self,dontMoveSeaPlates):
		plates = self.numContinents + self.numSeaPlates
		if dontMoveSeaPlates:
			xMoves =     [0, 1, 0, 0, 0, 0, 0, 0,  -1,-1, 0,-1, 0, 0,-1, 0,-1, 1, 1, 0, 0]
			yMoves =     [0, 0, 0, 0,-1, 1, 1, 0,   0, 1,-1,-1, 0, 1, 0, 0, 0, 1, 0, 0, 0]
			subduction = [0, 9, 9, 0, 9, 0, 0, 0,   9, 9, 9, 0, 0, 9, 9, 9, 0, 9, 9, 0, 0]
		else:
			xMoves =     [0, 1, 0, 0, 0, 1,-1, 0,  -1,-1, 0, 1, 1,-1, 1, 0, 0,-1,-1, 1,-1]
			yMoves =     [0, 0, 0, 0, 1,-1, 0, 0,  -1, 1,-1,-1, 1,-1,-1,-1,-1,-1, 0, 1, 1]
			subduction = [0, 9, 9, 0, 9, 9, 9, 0,   9, 9, 9, 9, 0, 9, 9, 9, 0, 0, 9, 0, 0]
		self.doMovePlates(xMoves,yMoves,subduction)

class voronoiPangaeaMap(voronoiMap):
	def __init__(self,numPlayers):
		voronoiMap.__init__(self,numPlayers,1,1600)
		self.peakAltitude = 11
		self.hillAltitude = 7
		self.landAltitude = 3
		self.altitudeVariation = 3

	def sowSeeds(self):
		self.yTilt = self.dice.get(4,"YTilt")
		self.plate[0] = 0
		self.plate[1] = 0
		for x in range(self.mapWidth):
			self.plateMap[x] = 1
			self.plateMap[self.mapWidth + x] = 1
			self.plateMap[(self.mapHeight - 2)*self.mapWidth + x] = 1
			self.plateMap[(self.mapHeight - 1)*self.mapWidth + x] = 1
		for y in range(self.mapHeight):
			self.plateMap[y*self.mapWidth] = 1
			self.plateMap[y*self.mapWidth + 1] = 1
			self.plateMap[y*self.mapWidth + self.mapWidth - 2] = 1
			self.plateMap[y*self.mapWidth + self.mapWidth - 1] = 1
		for i in range(self.numContinents):
			self.plate[i + self.numSeaPlates] = 4 + self.dice.get(3,"Land altitude")
			x, y = self.getCoord(i)
			while self.plateMap[y*self.mapWidth + x] != 0:
				x, y = self.getCoord(i)
			self.plateMap[y*self.mapWidth + x] = i + 2

	def getCoord(self,i):
		step = self.mapWidth/(2*self.numContinents)
		x = self.mapWidth/4 + i*step + self.dice.get(step,"x seed for plate")
		quarterHeight = self.mapHeight/4 
		eigthHeight = self.mapHeight/8 
		y = quarterHeight + self.dice.get(self.mapHeight/2,"y seed for plate")
		if (self.yTilt == 0):
			y += i*(self.mapHeight/(self.numContinents*4)) - eigthHeight
		elif (self.yTilt == 1):
			y += eigthHeight - i*quarterHeight/self.numContinents
		elif (self.yTilt == 2):
			if (i%2 == 0):
				y += eigthHeight
			else:
				y -= eigthHeight
		# else: Let it be the way it was generated
		return x, y

class ClimateGenerator:
	def __init__(self):
		self.climate = CyMap().getCustomMapOption(1)
		gc = CyGlobalContext()
		self.map = gc.getMap()
		self.mapWidth = self.map.getGridWidth()
		if (self.climate == 0):                          # Arid
			self.maxWindForce = self.mapWidth / 12
		elif (self.climate == 1):                        # Normal
			self.maxWindForce = self.mapWidth / 8
		elif (self.climate == 2):                        # Wet
			self.maxWindForce = self.mapWidth / 6
		elif (self.climate == 3):                        # No ice
			self.maxWindForce = self.mapWidth / 8
		self.mapHeight = self.map.getGridHeight()
		self.terrainDesert = gc.getInfoTypeForString("TERRAIN_DESERT")
		self.terrainPlains = gc.getInfoTypeForString("TERRAIN_PLAINS")
		self.terrainIce = gc.getInfoTypeForString("TERRAIN_SNOW")
		self.terrainTundra = gc.getInfoTypeForString("TERRAIN_TUNDRA")
		self.terrainGrass = gc.getInfoTypeForString("TERRAIN_GRASS")
		if (self.climate == 3):                        # No ice
			self.terrainIce = gc.getInfoTypeForString("TERRAIN_TUNDRA")
			self.terrainTundra = gc.getInfoTypeForString("TERRAIN_GRASS")
		self.terrain = [0] * (self.mapWidth*self.mapHeight)
		self.moisture = [0] * (self.mapWidth*self.mapHeight)
		self.dice = gc.getGame().getMapRand()

	def getLatitudeAtPlot(self, iX, iY):
		"returns a value in the range of 0-90 degrees"
		if (CyMap().getCustomMapOption(0) == 5):         #  "Mediterranean"
			return 65 - (40 * (self.mapHeight - iY) / self.mapHeight)
		lat = self.map.plot(iX,iY).getLatitude()
		if (CyMap().getCustomMapOption(0) == 8
				or CyMap().getCustomMapOption(0) == 9): # Isles/Fractured
			# Polar push: the stock bands paint rim-latitude isles
			# temperate (plains next to pack ice), so Isles amplifies
			# latitude by a fifth - rim isles come out tundra and
			# snow, with the cold-resource ground that belongs there.
			lat = lat + lat / 5
			if (lat > 90):
				lat = 90
		return lat

	def generateTerrain(self):
		self.blowWinds()
		self.blur()
		self.computeTerrain()
		return self.terrain

	def computeTerrain(self):
		terrain = [0] * (self.mapWidth*self.mapHeight)
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				if (self.map.plot(x,y).isWater()):
					self.terrain[y*self.mapWidth+x] = self.map.plot(x,y).getTerrainType()
				else:
					terrain[y*self.mapWidth+x] = self.getTerrain(self.getLatitudeAtPlot(x,y),self.moisture[y*self.mapWidth + x])
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				if (not self.map.plot(x,y).isWater()):
					i = y*self.mapWidth+x
					self.terrain[i] = terrain[i]
					bias = self.dice.get(3,"Random terrain")
					if bias == 0 and y > 1:
						self.terrain[i] = terrain[i-self.mapWidth]
					if bias == 2 and y < self.mapHeight - 1:
						self.terrain[i] = terrain[i+self.mapWidth]
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				if (not self.map.plot(x,y).isWater()):
					i = y*self.mapWidth+x
					if self.terrain[i] == self.terrainDesert:
						if y > 1 and y < self.mapHeight - 1:
							if self.terrain[i-self.mapWidth] == self.terrainGrass:
								self.terrain[i-self.mapWidth] = self.terrainPlains
							if self.terrain[i+self.mapWidth] == self.terrainGrass:
								self.terrain[i+self.mapWidth] = self.terrainPlains
							if self.terrain[i-1] == self.terrainGrass:
								self.terrain[i-1] = self.terrainPlains
							if self.terrain[i+1] == self.terrainGrass:
								self.terrain[i+1] = self.terrainPlains
					
	def getArcticTerrain(self, climate, latitude, moisture):
		polar = 0
		if (latitude > 70):
			polar = latitude - 70
			climate.ice += polar * polar * 3
			climate.tundra += polar * (2 + moisture)

	def getColdTerrain(self, climate, latitude, moisture):
		if (latitude > 60):
			polar = latitude - 60
			climate.tundra += polar * (5 + moisture) + self.dice.get(polar*3,"more tundra")
			if (moisture > 10):
				climate.plains += polar * (moisture - 10)

	def getTemperateTerrain(self, climate, latitude, moisture):
		temperate = 45 - abs(45 - latitude)
		climate.plains += temperate * (3 + moisture/2)
		climate.grass += temperate * (1 + moisture) + self.dice.get(temperate,"more grass")

	def getTropicalTerrain(self, climate, latitude, moisture):
		tropical = 0
		if (latitude < 40):
			tropical = 20 - abs(20 - latitude)
		climate.plains += tropical * (12 - self.climate + moisture/2) + self.dice.get(tropical,"more plains")
		climate.grass += tropical * (moisture + self.climate)
		climate.desert += tropical * (4 - self.climate) * 6

	def getEquatorialTerrain(self, climate, latitude, moisture):
		equator = 0
		if (latitude < 25):
			equator = 25 - latitude
		climate.plains += equator * 7
		climate.grass += equator * (3 + moisture) + self.dice.get(equator,"more grass")

	#I compute latitude as in the maputil but wtf is there a plot.latitude then?
	def getTerrain(self, latitude, moisture):
		class climates:
			def __init__(self):
				self.ice = 0
				self.tundra = 0
				self.plains = 0
				self.grass = 0
				self.desert = 0

		climate = climates()
		self.getArcticTerrain(climate, latitude, moisture)
		self.getColdTerrain(climate, latitude, moisture)
		self.getTemperateTerrain(climate, latitude, moisture)
		self.getTropicalTerrain(climate, latitude, moisture)
		self.getEquatorialTerrain(climate, latitude, moisture)

		if (climate.ice >= climate.tundra) and (climate.ice >= climate.plains) and (climate.ice >= climate.grass) and (climate.ice >= climate.desert):
			return self.terrainIce
		if (climate.tundra >= climate.plains) and (climate.tundra >= climate.grass) and (climate.tundra >= climate.desert):
			return self.terrainTundra
		if (climate.plains >= climate.grass) and (climate.plains >= climate.desert):
			return self.terrainPlains
		if (climate.grass >= climate.desert):
			return self.terrainGrass
		return self.terrainDesert

	def blowWinds(self):
	#Must find where the wind blows from and add moisture from there.
	#If there is a mountain in between, then terrain must become more arid:
	# Tundra -> ice (mmmh?), and grass -> plain -> desert.
		for x in range(self.mapWidth):
			for y in range(self.mapHeight):
				if (self.map.plot(x,y).isWater()):
					self.windBlowsFrom(x,y)

	def windBlowsFrom(self,x,y):
		latitude = self.getLatitudeAtPlot(x,y)
		horizontal = 0
		if (latitude > 80):
			horizontal = 1
		elif (latitude > 45):
			horizontal = -1
		elif (latitude > 30):
			horizontal = 1
		elif (latitude > 10):
			horizontal = -1
		else:
			horizontal = 1
		vertical = self.getVerticalWind(latitude,y)
		windForce = 1 + self.dice.get(self.maxWindForce,"Wind force")
		localMoisture = 5 + self.maxWindForce
		self.blow(localMoisture,windForce,horizontal,vertical,x,y)

	def getVerticalWind(self,latitude,y):
		if (latitude>70):
			vertical = -1
		elif (latitude>30):
			vertical = 1
		else:
			vertical = -1
		if (2*y < self.mapHeight):
			vertical *= -1
		return vertical

	def blow(self,localMoisture,maxHorizontal,horizontal,vertical,x,y):
		plotType = self.map.plot(x,y).getPlotType()
		if (y+vertical > 0 and y+vertical < self.mapHeight):
			if (plotType != PlotTypes.PLOT_PEAK):
				if (plotType == PlotTypes.PLOT_HILLS):
					self.blow(localMoisture - 7,maxHorizontal-2,horizontal,vertical,x,y+vertical)
				else:
					self.blow(localMoisture - 1,maxHorizontal-2,horizontal,vertical,x,y+vertical)
		for i in range(-1,maxHorizontal):
			adjustedX = x + i*horizontal
			if (adjustedX < 0):
				adjustedX += self.mapWidth
			elif (adjustedX >= self.mapWidth):
				adjustedX -= self.mapWidth
			self.moisture[y*self.mapWidth + adjustedX] = self.moisture[y*self.mapWidth + adjustedX] + localMoisture
			plotType = self.map.plot(adjustedX,y).getPlotType()
			if (plotType == PlotTypes.PLOT_PEAK):
				return
			elif (plotType == PlotTypes.PLOT_HILLS):
				localMoisture -= 7
			else:
				localMoisture -= 1
			if (localMoisture <= 0):
				return

	def blur(self):
		max = 1
		for y in range(self.mapHeight):
			for x in range(self.mapWidth):
				i = y*self.mapWidth + x
				if (max < self.moisture[i]):
					max = self.moisture[i]
		for y in range(1,self.mapHeight-2):
			for x in range(self.mapWidth):
				i = y*self.mapWidth + x
				self.moisture[i] = self.moisture[i]*100/max

#
# Main terrain generation fonction
#
def fracturedTeamCount():
	"Number of distinct non-barbarian teams in the game."
	gc = CyGlobalContext()
	teams = []
	for i in range(gc.getMAX_PLAYERS()):
		player = gc.getPlayer(i)
		if (player.isEverAlive() and player.isBarbarian() == False):
			team = player.getTeam()
			if (team not in teams):
				teams.append(team)
	return len(teams)

def generatePlotTypes():
	"Generates a map with several continents and a few islands."
	userInputLandmass = CyMap().getCustomMapOption(0)
	gc = CyGlobalContext()
	numPlayers = gc.getGame().countCivPlayersEverAlive()
	surface = gc.getMap().getGridWidth() * gc.getMap().getGridHeight()
	numPlayers = (numPlayers + surface / 400) / 2
	numContinents = 1
	numSeaPlates = 1
	hotspotsFrequency = 900
	if (userInputLandmass == 0):       #                 "Earthlike (70% water)"
		numContinents = 1 + numPlayers
		numSeaPlates = numPlayers*3
	elif (userInputLandmass == 1):       #               "Earthlike (60% water)"
		numContinents = 1 + numPlayers*2
		numSeaPlates = numPlayers*3 - 1
	elif (userInputLandmass == 2):     #                 "Pangaea"
		generator = voronoiPangaeaMap(numPlayers)
		return generator.generate()
	elif (userInputLandmass == 3):     #                 "Lakes (30% water")
		numContinents = 1 + numPlayers*3
		numSeaPlates = numPlayers - 1
		hotspotsFrequency = 1600
	elif (userInputLandmass == 4):     #                 "Islands"
		# Stock Islands behaviour, untouched by the Isles rework.
		numContinents = numPlayers
		numSeaPlates = numPlayers*6 - 1
		hotspotsFrequency = 300
	elif (userInputLandmass == 5):     #                 "Mediterranean"
		generator = voronoiMediterraneanMap(numPlayers)
		return generator.generate()
	elif (userInputLandmass == 6 or userInputLandmass == 7): # "Terra"
		generator = voronoiTerraMap()
		return generator.generate()
	elif (userInputLandmass == 8):     #                 "Isles"
		# ISLES: one island per team, strictly.
		generator = voronoiIslesMap(fracturedTeamCount())
		return generator.generate()
	elif (userInputLandmass == 9):     #                 "Fractured Isles"
		# FRACTURED ISLES: the plate simulation lays the world down,
		# then fairness passes enforce separation and team capacity.
		generator = voronoiFracturedMap(fracturedTeamCount())
		return generator.generate()
	width = gc.getMap().getGridWidth()
	generator = voronoiMap(numContinents,numSeaPlates,hotspotsFrequency)
	return generator.generate()

# This whole class is needlessly complex. It would be better to rewrite it by first defining
# a new map, which is the map of the places between squares, giving them an altitude which would be the max
# of the surrounding squares. This would simplify this a lot but I'm too lazy for now to rewrite all.
class riversFromSea:
	def __init__(self):
		self.gc = CyGlobalContext()
		self.dice = self.gc.getGame().getMapRand()
		self.map = CyMap()
		self.width = self.map.getGridWidth()
		self.height = self.map.getGridHeight()
		self.straightThreshold = 3
		if (self.width * self.height > 400):
			self.straightThreshold = 2

	def seedRivers(self):
		climate = CyMap().getCustomMapOption(1)
		if (climate == 0):                 # Arid
			divider = 6
		elif (climate == 1):               # Normal
			divider = 3
		elif (climate == 2):               # Wet
			divider = 2
		elif (climate == 3):               # No ice
			divider = 3
		maxNumber = (self.width + self.height) / divider
		userInputLandmass = self.map.getCustomMapOption(0)
		riversNumber = 1 + maxNumber
		if (userInputLandmass == 1):       # Pangaea
			riversNumber = maxNumber/2
		self.coasts = self.collateCoasts()
		coastsNumber = len(self.coasts)
		if (coastsNumber == 0):
			return
		coastShare = coastsNumber/riversNumber
		for i in range(riversNumber):
			(x,y,flow) = self.generateRiver(i,coastShare)
			if (flow != CardinalDirectionTypes.NO_CARDINALDIRECTION):
				riverID = self.gc.getMap().getNextRiverID()
				self.addRiverFrom(x,y,flow,riverID)

	def collateCoasts(self):
		result = []
		for x in range(self.width):
			for y in range(self.height):
				plot = self.map.plot(x,y)
				if (plot.isCoastalLand()):
					result.append(plot)
		return result

	def generateRiver(self,i,coastShare):
		choiceCoast = coastShare * i + self.dice.get(coastShare,"Pick a coast for the river")
		plot = self.coasts[choiceCoast]
		FlowDirection = CardinalDirectionTypes.NO_CARDINALDIRECTION
		x = plot.getX()
		y = plot.getY()
		if ((y < 1 or y >= self.height - 1) or plot.isNOfRiver() or plot.isWOfRiver()):
			return (x,y,FlowDirection)
		eastX = self.eastX(x)
		westX = self.westX(x)
		otherPlot = True
		eastPlot = self.map.plot(eastX,y)
		if (eastPlot.isCoastalLand()):
			seaPlot = self.map.plot(x,y+1)
			if ((self.map.plot(x,y+1).isWater()) or (self.map.plot(eastX,y+1).isWater())):
				landPlot1 = self.map.plot(x,y-1)
				landPlot2 = self.map.plot(eastX,y-1)
				if (landPlot1.isWater() or landPlot2.isWater()):
					otherPlot = True
				else:
					FlowDirection = CardinalDirectionTypes.CARDINALDIRECTION_NORTH
					otherPlot = False
			if (otherPlot == True):
				if ((self.map.plot(x,y-1).isWater()) or (self.map.plot(eastX,y-1).isWater())):
					landPlot1 = self.map.plot(x,y+1)
					landPlot2 = self.map.plot(eastX,y+1)
					if (landPlot1.isWater() or landPlot2.isWater()):
						otherPlot = True
					else:
						FlowDirection = CardinalDirectionTypes.CARDINALDIRECTION_SOUTH
						otherPlot = False
		if (otherPlot == True):
			southPlot = self.map.plot(x,y-1)
			if (southPlot.isCoastalLand()):
				if ((self.map.plot(eastX,y).isWater()) or (self.map.plot(eastX,y-1).isWater())):
					landPlot1 = self.map.plot(westX,y)
					landPlot2 = self.map.plot(westX,y-1)
					if (landPlot1.isWater() or landPlot2.isWater()):
						otherPlot = True
					else:
						FlowDirection = CardinalDirectionTypes.CARDINALDIRECTION_EAST
						otherPlot = False
				if (otherPlot == True):
					if ((self.map.plot(westX,y).isWater()) or (self.map.plot(westX,y-1).isWater())):
						landPlot1 = self.map.plot(eastX,y)
						landPlot2 = self.map.plot(eastX,y-1)
						if (landPlot1.isWater() or landPlot2.isWater()):
							otherPlot = True
						else:
							FlowDirection = CardinalDirectionTypes.CARDINALDIRECTION_WEST
		return (x,y,FlowDirection)

	# prevent rivers from crossing each other
	def preventRiversFromCrossing(self,x,y,flow,riverID):
		plot = self.map.plot(x,y)
		eastX = self.eastX(x)
		westX = self.westX(x)
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST):
			if (plot.isNOfRiver()):
				return true
			if (self.map.plot(eastX,y).isNOfRiver()):
				return true
			southPlot = self.map.plot(x,y-1)
			if (southPlot.isWOfRiver() and southPlot.getRiverNSDirection() == CardinalDirectionTypes.CARDINALDIRECTION_SOUTH):
				return true
			if (plot.isWOfRiver() and plot.getRiverNSDirection() == CardinalDirectionTypes.CARDINALDIRECTION_NORTH):
				return true
			if (self.map.plot(eastX,y).isWater()):
				return true
			if (self.map.plot(x,y-1).isWater()):
				return true
			if (self.map.plot(eastX,y-1).isWater()):
				return true
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_EAST):
			if (plot.isNOfRiver()):
				return true
			if (self.map.plot(westX,y).isNOfRiver()):
				return true
			southPlot = self.map.plot(westX,y-1)
			if (southPlot.isWOfRiver() and southPlot.getRiverNSDirection() == CardinalDirectionTypes.CARDINALDIRECTION_SOUTH):
				return true
			westPlot = self.map.plot(westX,y)
			if (westPlot.isWOfRiver() and westPlot.getRiverNSDirection() == CardinalDirectionTypes.CARDINALDIRECTION_NORTH):
				return true
			if (self.map.plot(westX,y).isWater()):
				return true
			if (self.map.plot(x,y-1).isWater()):
				return true
			if (self.map.plot(westX,y-1).isWater()):
				return true
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_NORTH):
			if (plot.isWOfRiver()):
				return true
			eastPlot = self.map.plot(eastX,y)
			if (eastPlot.isNOfRiver() and eastPlot.getRiverWEDirection() == CardinalDirectionTypes.CARDINALDIRECTION_EAST):
				return true
			if (plot.isNOfRiver() and plot.getRiverWEDirection() == CardinalDirectionTypes.CARDINALDIRECTION_WEST):
				return true
			if (self.map.plot(x,y-1).isWOfRiver()):
				return true
			if (self.map.plot(x,y-1).isWater()):
				return true
			if (self.map.plot(x+1,y).isWater()):
				return true
			if (self.map.plot(x+1,y-1).isWater()):
				return true
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_SOUTH):
			if (plot.isWOfRiver()):
				return true
			eastPlot = self.map.plot(eastX,y+1)
			if (eastPlot.isNOfRiver() and eastPlot.getRiverWEDirection() == CardinalDirectionTypes.CARDINALDIRECTION_EAST):
				return true
			northPlot = self.map.plot(x,y+1)
			if (northPlot.isNOfRiver() and northPlot.getRiverWEDirection() == CardinalDirectionTypes.CARDINALDIRECTION_WEST):
				return true
			if (self.map.plot(x,y+1).isWOfRiver()):
				return true
			if (self.map.plot(x,y+1).isWater()):
				return true
			if (self.map.plot(x+1,y).isWater()):
				return true
			if (self.map.plot(x+1,y+1).isWater()):
				return true
		return false


	def addRiverFrom(self,x,y,flow,riverID):
		plot = self.map.plot(x,y)
		if (plot.isWater()):
			return
		eastX = self.eastX(x)
		westX = self.westX(x)
		if (self.preventRiversFromCrossing(x,y,flow,riverID)):
			return
		plot.setRiverID(riverID)
		if ((flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST) or (flow == CardinalDirectionTypes.CARDINALDIRECTION_EAST)):
			plot.setNOfRiver(True,flow)
		else:
			plot.setWOfRiver(True,flow)
		xShift = 0
		yShift = 0
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST):
			xShift = 1
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_EAST):
			xShift = -1
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_NORTH):
			yShift = -1
		if (flow == CardinalDirectionTypes.CARDINALDIRECTION_SOUTH):
			yShift = 1
		nextX = x + xShift
		nextY = y + yShift
		if (nextX >= self.width):
			nextX = 0
		if (nextY >= self.height):
			return
		nextI = nextY*self.width + nextX
		if (self.canFlowFrom(plot,self.map.plot(nextX,nextY)) == False):
			return
		if (plot.getTerrainType() == CyGlobalContext().getInfoTypeForString("TERRAIN_SNOW") and self.dice.get(10,"Stop on ice") > 3):
			return
		flatDesert = (plot.getPlotType() == PlotTypes.PLOT_LAND) and (plot.getTerrainType() == CyGlobalContext().getInfoTypeForString("TERRAIN_DESERT"))
		#Prevent Uturns in rivers
		turnThreshold = 16
		if flatDesert:
			turnThreshold = 18
		turned = False
		northY = y + 1
		southY = y - 1
		if ((flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST) or (flow == CardinalDirectionTypes.CARDINALDIRECTION_EAST)):
			if ((northY < self.height) and (self.dice.get(20,"branch from north") > turnThreshold)):
				nextI = northY*self.width + x
				if (self.canFlowFrom(plot,self.map.plot(x,northY)) and self.canFlowFrom(self.map.plot(self.eastX(x),y),self.map.plot(self.eastX(x),northY))):
					turned = True
					if (flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST):
						self.addRiverFrom(x,y,CardinalDirectionTypes.CARDINALDIRECTION_SOUTH,riverID)
					else:
						westPlot = self.map.plot(westX,y)
						westPlot.setRiverID(riverID)
						self.addRiverFrom(westX,y,CardinalDirectionTypes.CARDINALDIRECTION_SOUTH,riverID)
			if ((not turned) and (southY >= 0) and (self.dice.get(20,"branch from south") > turnThreshold)):
				nextI = southY*self.width + x
				if (self.canFlowFrom(plot,self.map.plot(x,southY)) and self.canFlowFrom(self.map.plot(self.eastX(x),y),self.map.plot(self.eastX(x),southY))):
					turned = True
					if (flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST):
						southPlot = self.map.plot(x,y-1)
						southPlot.setRiverID(riverID)
						self.addRiverFrom(x,southY,CardinalDirectionTypes.CARDINALDIRECTION_NORTH,riverID)
					else:
						westPlot = self.map.plot(westX,southY)
						westPlot.setRiverID(riverID)
						self.addRiverFrom(westX,southY,CardinalDirectionTypes.CARDINALDIRECTION_NORTH,riverID)
		else:
			nextI = y*self.width + eastX
			if (self.canFlowFrom(plot,self.map.plot(eastX,y)) and self.canFlowFrom(self.map.plot(x,southY),self.map.plot(eastX,y)) and (self.dice.get(20,"branch from east") > turnThreshold)):
				turned = True
				if (flow == CardinalDirectionTypes.CARDINALDIRECTION_NORTH):
					eastPlot = self.map.plot(eastX,y)
					eastPlot.setRiverID(riverID)
					self.addRiverFrom(eastX,y,CardinalDirectionTypes.CARDINALDIRECTION_WEST,riverID)
				else:
					northEastPlot = self.map.plot(eastX,y+1)
					northEastPlot.setRiverID(riverID)
					self.addRiverFrom(eastX,y+1,CardinalDirectionTypes.CARDINALDIRECTION_WEST,riverID)
			nextI = y*self.width + westX
			if ((not turned) and self.canFlowFrom(plot,self.map.plot(westX,y)) and self.canFlowFrom(self.map.plot(x,southY),self.map.plot(westX,southY)) and (self.dice.get(20,"branch from west") > turnThreshold)):
				turned = True
				if (flow == CardinalDirectionTypes.CARDINALDIRECTION_NORTH):
					self.addRiverFrom(x,y,CardinalDirectionTypes.CARDINALDIRECTION_EAST,riverID)
				else:
					northPlot = self.map.plot(x,y+1)
					northPlot.setRiverID(riverID)
					self.addRiverFrom(x,y+1,CardinalDirectionTypes.CARDINALDIRECTION_EAST,riverID)
		spawnInDesert = (not turned) and flatDesert
		if ((self.dice.get(10,"straight river") > self.straightThreshold) or spawnInDesert):
			self.addRiverFrom(nextX,nextY,flow,riverID)
		else:
			if (not turned):
				plot = self.map.plot(nextX,nextY)
				if ((plot.getPlotType() == PlotTypes.PLOT_LAND) and (self.dice.get(10,"Rivers start in hills") > 3)):
					plot.setPlotType(PlotTypes.PLOT_HILLS,true,true)
					if ((flow == CardinalDirectionTypes.CARDINALDIRECTION_WEST) or (flow == CardinalDirectionTypes.CARDINALDIRECTION_EAST)):
						if southY > 0:
							self.map.plot(nextX,southY).setPlotType(PlotTypes.PLOT_HILLS,true,true)
					else:
						self.map.plot(eastX,nextY).setPlotType(PlotTypes.PLOT_HILLS,true,true)

	def canFlowFrom(self,plot,upperPlot):
		if (plot.isWater()):
			return False
		if (plot.getPlotType() == PlotTypes.PLOT_PEAK):
			return False
		if (plot.getPlotType() == PlotTypes.PLOT_HILLS):
			if ((upperPlot.getPlotType() == PlotTypes.PLOT_HILLS) or (upperPlot.getPlotType() == PlotTypes.PLOT_PEAK)):
				return True
			else:
				return False
		if (plot.getPlotType() == PlotTypes.PLOT_LAND):
			if (upperPlot.isWater()):
				return False
		return True
	
	def westX(self,x):
		westX = x - 1
		if (westX < 0):
			westX = self.width
		return westX

	def eastX(self,x):
		eastX = x + 1
		if (eastX >= self.width):
			eastX = 0
		return eastX

def addRivers():
	riverGenerator = riversFromSea()
	riverGenerator.seedRivers()

#
# Starting position generation.
#
def islesStartingPlot(playerID):
	gc = CyGlobalContext()
	map = CyMap()
	player = gc.getPlayer(playerID)
	teamID = player.getTeam()
	dice = gc.getGame().getMapRand()

	# Plan once per generation: shuffled teams -> island areas. Capacity
	# decides sharing: an island seats one team per full minimum-island
	# size of land, at most two, so only genuinely big islands are
	# shared and every team keeps its guaranteed floor of land.
	global ISLES_AREA_OF
	if (ISLES_AREA_OF is None):
		islands = []
		for area in CvMapGeneratorUtil.getAreas():
			if (area.isWater()):
				continue
			if (area.getNumTiles() < ISLES_MIN_SIZE):
				continue
			islands.append(area)
		teams = []
		for i in range(gc.getMAX_PLAYERS()):
			other = gc.getPlayer(i)
			if (other.isEverAlive() and other.isBarbarian() == False):
				team = other.getTeam()
				if (team not in teams):
					teams.append(team)
		# Largest islands first (used only by the stacking fallback).
		ranked = []
		for i in range(len(islands)):
			ranked.append([0 - islands[i].getNumTiles(), i, islands[i]])
		ranked.sort()
		sortedIslands = []
		for entry in ranked:
			sortedIslands.append(entry[2])
		# Team slots: one per team's worth of land, capped at two per
		# island so sharing stays a neighbour, never a crowd.
		slots = []
		for area in islands:
			cap = area.getNumTiles() / ISLES_MIN_SIZE
			if (cap > 2):
				cap = 2
			for s in range(cap):
				slots.append(area)
		# Random teams, random slots: nobody can riggedraw picks.
		for i in range(len(slots)):
			j = dice.get(len(slots),"isles shuffle slots")
			slots[i], slots[j] = slots[j], slots[i]
		for i in range(len(teams)):
			j = dice.get(len(teams),"isles shuffle teams")
			teams[i], teams[j] = teams[j], teams[i]
		ISLES_AREA_OF = {}
		if (len(slots) >= len(teams)):
			for i in range(len(teams)):
				ISLES_AREA_OF[teams[i]] = slots[i].getID()
		else:
			# The generator could not make room for every team
			# (saturated map); stack surplus teams onto the largest
			# islands.
			NiTextOut("FracturedIsles: not enough island capacity, stacking teams")
			for i in range(len(teams)):
				ISLES_AREA_OF[teams[i]] = sortedIslands[i % len(sortedIslands)].getID()

	areaID = ISLES_AREA_OF[teamID]

	def isValid(playerID, x, y):
		plot = CyMap().plot(x,y)
		if (plot.getArea() != areaID):
			return False
		if (plot.getLatitude() >= 75):
			return False
		return True

	findstart = CvMapGeneratorUtil.findStartingPlot(playerID,isValid)
	if (findstart == -1):
		# Arctic island with no valid spot: drop the latitude rule.
		def isValid2(playerID, x, y):
			return CyMap().plot(x,y).getArea() == areaID
		findstart = CvMapGeneratorUtil.findStartingPlot(playerID,isValid2)
	if (findstart == -1):
		return None
	sPlot = map.plotByIndex(findstart)
	player.setStartingPlot(sPlot,True)
	return findstart

def findStartingPlot(argsList):
	[playerID] = argsList
	gc = CyGlobalContext()
	map = CyMap()
	map.recalculateAreas()
	dice = gc.getGame().getMapRand()
	iPlayers = gc.getGame().countCivPlayersEverAlive()

	landmass = CyMap().getCustomMapOption(0)
	if (landmass == 8 or landmass == 9):     #  "Isles" / "Fractured Isles"
		return islesStartingPlot(playerID)

	if iPlayers < 2 or iPlayers > 18:
		bSuccessFlag = False
		CyPythonMgr().allowDefaultImpl()
		return

	allOnBest = False
	isolatedStarts = False
	userInputLandmass = CyMap().getCustomMapOption(0)
	if (userInputLandmass == 4):     #                 "Islands" (stock)
		isolatedStarts = True
	if (userInputLandmass == 7):     #                 "Terra"
		allOnBest = True

	for area in areas:
		if area.isWater(): continue 
		areaValue[area.getID()] = area.calculateTotalBestNatureYield() + area.getNumRiverEdges() + 2 * area.countCoastalLand() + 3 * area.countNumUniqueBonusTypes()

	# Shuffle players so the same player doesn't always get the first pick.
	player_list = []
	for plrCheckLoop in range(18):
		if CyGlobalContext().getPlayer(plrCheckLoop).isEverAlive():
			player_list.append(plrCheckLoop)
	shuffledPlayers = []
	for playerLoop in range(iPlayers):
		iChoosePlayer = dice.get(len(player_list), "Shuffling Players - Highlands PYTHON")
		shuffledPlayers.append(player_list[iChoosePlayer])
		del player_list[iChoosePlayer]

	# Loop through players, assigning starts for each.
	for assign_loop in range(iPlayers):
		playerID = shuffledPlayers[assign_loop]
		player = gc.getPlayer(playerID)
		if (allOnBest):
			def isValid(playerID, x, y):
				map = CyMap()
				pPlot = map.plot(x, y)
				if (pPlot.getArea() != map.findBiggestArea(False).getID()):
					return False
				return True
		else:
			bestAreaValue = 0
			global bestArea
			bestArea = -1
			for area in areas:
				if area.isWater(): continue 
				players = 2*area.getNumStartingPlots()
				#Avoid single players on landmasses:
				if (False == isolatedStarts and players == 0):
					if (assign_loop == iPlayers - 1):
						players = 4
					else:
						players = 2
				value = areaValue[area.getID()] / (1 + 2*players )
				if (value > bestAreaValue):
					bestAreaValue = value;
					bestArea = area.getID()
			def isValid(playerID, x, y):
				global bestArea
				plot = CyMap().plot(x,y)
				if (plot.getArea() != bestArea):
					return False
				if (plot.getLatitude() >= 75):
					return False
				return True
		findstart = CvMapGeneratorUtil.findStartingPlot(playerID,isValid)
		sPlot = map.plotByIndex(findstart)
		player.setStartingPlot(sPlot,true)

	return None

class MediterraneanFeatureGenerator(CvMapGeneratorUtil.FeatureGenerator):
	def getLatitudeAtPlot(self, iX, iY):
		"returns 0.0 for tropical, up to 1.0 for polar"
		# 25/90 to 65/90:
		lat = 5/float(18) + 4*(self.iGridH - iY)/float(9*self.iGridH)
		return lat
	
def addFeatures():
	if (5 == CyMap().getCustomMapOption(0)):
		featuregen = MediterraneanFeatureGenerator()
		featuregen.addFeatures()
		return 0
	else:
		featuregen = CvMapGeneratorUtil.FeatureGenerator()
		featuregen.addFeatures()
		return 0

def addFloodPlains(plot):
	gc = CyGlobalContext()
	if plot.isRiverSide() and plot.isFlatlands():
		if (plot.getFeatureType() == FeatureTypes.NO_FEATURE):
			for iI in range(gc.getNumFeatureInfos()):
				if plot.canHaveFeature(iI):
					if 10000 == gc.getFeatureInfo(iI).getAppearanceProbability():
						plot.setFeatureType(iI, -1)

def normalizeRemovePeaks():
	"A hack. I remove the peaks and I use this as it is the first method called after normalizeAddRiver, which needs a post treatment, so it comes here."
	# Force flood plains
	map = CyMap()
	mapWidth = map.getGridWidth()
	mapHeight = map.getGridHeight()
	width = map.getGridWidth()
	height = map.getGridHeight()
	for x in range(width):
		for y in range(height):
			addFloodPlains(map.plot(x,y))
	# And now the peaks.
	CyPythonMgr().allowDefaultImpl()
