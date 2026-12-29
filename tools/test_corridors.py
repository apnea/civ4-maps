"""Synthetic-grid unit tests for the Corridors generator helpers.

End-to-end trials catch most bugs, but logic bugs like the BFS that
"found" its own pocket need deterministic canned maps. Each test builds
a small grid by hand, runs the method under test, and asserts the
property it guarantees. Runs in the python:2.7 container like the
battery; wired as the first step of tools/battery.sh.

	docker run --rm -i -v "$PWD/maps:/maps:ro,z" \
		-v "$PWD/tools:/tools:ro,z" python:2.7 python2 \
		/tools/test_corridors.py
"""
import sys

sys.path.insert(0, "/tools")
import preview

W, H = 20, 20

gc = preview.GlobalContextStub()
gc.game = preview.GameStub(2, 2, 1)
gc.map = preview.MapStub(W, H, [9, 2, 1, 1])
preview.installStubs(gc)

g = {"__name__": "mapscript",
	"NiTextOut": lambda s: sys.stdout.write(s + "\n"),
	"true": True, "false": False}
execfile("/maps/TectonicsPlus.py", g)

OCEAN = g["PlotTypes"].PLOT_OCEAN
LAND = g["PlotTypes"].PLOT_LAND
HILLS = g["PlotTypes"].PLOT_HILLS
PEAK = g["PlotTypes"].PLOT_PEAK

def gen():
	# floor would be W*H/200 = 2; irrelevant to the methods under test.
	genr = g["voronoiCorridorsMap"](2)
	genr.mapWidth = W
	genr.mapHeight = H
	genr.plotTypes = [LAND] * (W * H)
	genr.plateMap = [2] * (W * H)
	return genr

def grid_set(genr, fn, kind):
	for y in range(H):
		for x in range(W):
			if fn(x, y):
				genr.plotTypes[y * W + x] = kind

def ncomps(genr):
	return len(genr.labelWalk())

failed = 0

# A: a sealed pocket (peak ring around one tile) must be breached:
# connectRegions opens gates until one walkable component remains.
a = gen()
def ring(x, y):
	if 3 <= x <= 7 and 3 <= y <= 7:
		return x in (3, 7) or y in (3, 7)
	return False
grid_set(a, ring, PEAK)
a.connectRegions()
c = ncomps(a)
if c != 1:
	print "FAIL A: sealed pocket not breached, %d components left" % c
	failed += 1
else:
	print "ok   A: sealed pocket breached (gates: %d)" % len(a.passSeeds)
if len(a.passSeeds) == 0:
	print "FAIL A: breach recorded no pass seeds"
	failed += 1

# B: an already-connected map must be left untouched.
b = gen()
b.connectRegions()
if len(b.passSeeds) != 0 or ncomps(b) != 1:
	print "FAIL B: connected map was modified (%d passes, %d comps)" % (
		len(b.passSeeds), ncomps(b))
	failed += 1
else:
	print "ok   B: connected map untouched"

# C: ocean-separated islands must not be bridged - the sea is a real
# blocker, and a land gate across the channel would be a bug. Ocean
# bands at x=0-1 and x=10 (the wrap seam sits in the x=0 band) leave
# two disjoint islands; the right island's inner wall (x=15) gets
# bridged, the channel must stay clean.
c1 = gen()
def west_sea(x, y):
	return x <= 1 or x == 10
grid_set(c1, west_sea, OCEAN)
def inner_wall(x, y):
	return x == 15
grid_set(c1, inner_wall, PEAK)
c1.connectRegions()
comps = c1.labelWalk()
crossed = [s for s in c1.passSeeds if s[0] < 10]
if len(comps) != 2:
	print "FAIL C: expected one component per island, got %d" % len(comps)
	failed += 1
elif crossed:
	print "FAIL C: %d pass seed(s) placed across the sea channel" % len(crossed)
	failed += 1
else:
	print "ok   C: sea channel clean, inner wall bridged (%d gates)" % len(c1.passSeeds)

# D: drawWalls on a straight seam (plates 2|3 at x=14/15) raises both
# boundary rows to peaks except the punched passes, and every gate
# tile pair is flat.
d = gen()
d.numSeaPlates = 2
def plates(x, y):
	if x < 10:
		return 1 # sea plate
	return 2 if x < 15 else 3
for i in range(W * H):
	d.plateMap[i] = plates(i % W, i / W)
d.drawWalls()
seam = [i for i in range(W * H) if 14 <= (i % W) <= 15]
peaks = sum(1 for i in seam if d.plotTypes[i] == PEAK)
open_ = sum(1 for i in seam if d.plotTypes[i] != PEAK)
npasses = len(d.passSeeds)
if peaks == 0:
	print "FAIL D: no seam wall raised"
	failed += 1
elif npasses < 1 or npasses > 2:
	print "FAIL D: %d passes on a long seam (want 1-2)" % npasses
	failed += 1
elif open_ != 2 * npasses:
	print "FAIL D: %d open seam tiles for %d passes (want 2 per pass)" % (
		open_, npasses)
	failed += 1
else:
	print "ok   D: seam walled (%d peaks) with %d passes" % (
		peaks, npasses)

print "test_corridors: %s (4 cases)" % ("FAIL" if failed else "PASS")
sys.exit(1 if failed else 0)
