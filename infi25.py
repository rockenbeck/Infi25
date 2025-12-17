# Sorry for the weird mix of Dutch (which I only poorly comprehend) and English!
#  It's kind of fun, here, but I'd have to figure out a better standard were I to do this for real.

import re
from collections import defaultdict

def Neighbors(x,y): 
	# Did you know that the "bor" in English "neighbor" is a cognate with Dutch "boor"?
	# But here it's the vlaks adjacent to the given vlak

	# Hex grid is numbered as a checkerboard, with even columns having 0,2,4,... and
	#  odd columns 1,3,5,...  Would be wasteful if stored as array, but here I'm
	#  using a dictionary of trees so it doesn't matter. This is an efficient structure
	#  if the trees are relatively sparse, which might not really be the case in general.
	# I didn't realize at first that trees weren't allowed to grow outside initial boundary,
	#  and wrote code to support the forest growing in all directions without limit.
	#  Knowing that, I think that maybe just a 2D array would be more appropriate. 

	return [(x-1,y-1), (x-1,y+1), (x,y-2), (x,y+2), (x+1,y-1), (x+1,y+1)]

class Bos:
	def __init__(self, xMax = -1, yMax = -1):
		self.xMax = xMax
		self.yMax = yMax
		self.bomen = {}
		self.shadows = None
		self.fluor = None

	def Parse(self, lines):
		# Read bos from text format

		for yT,line in enumerate(lines):
			# check each hex for integer
			# (doesn't handle first column "odd" correctly)

			for x,match in enumerate(re.finditer(r"([\/\\])([0-9]*).", line)):
				y = yT - 1

				# Keep track of bounds. Seems kind of ugly.
				if match.groups()[0] == '/':
					self.xMax = max(self.xMax, x+1)
				if match.groups()[0] == '\\':
					self.yMax = max(self.yMax, y)

				hoogte = match.groups()[1]
				if len(hoogte) > 0:
					self.bomen[(x,y)] = int(hoogte)

	def IsInRect(self, x, y):
		# Return whether vlak x,y is within bounds
		return x >= 0 and x < self.xMax and y >= 0 and y < self.yMax
	
	def BuildShadowMap(self, dir, gemodificeerde):
		# This version is "efficient", but overkill for given problem size, even the "big" one

		self.dir = dir

		# maps xS to first yS lit at each height 0..4
		# default is larger than any expected yS -- should assert

		self.shadows = defaultdict(lambda : [1e6] * 5)

		for (x,y),hoogte in self.bomen.items():
			if hoogte > 0: # Zaadjes don't cast shadows
				xS,yS = self.ShadowCoords(x, y)
				shadow = self.shadows[xS]
				for h in range(0,hoogte + 1):
					if yS < shadow[h]:
						shadow[h] = yS

		if gemodificeerde:
			self.fluor = [] # trees which are directly lit by light

			for (x,y),hoogte in self.bomen.items():
				if hoogte > 0 and self.IsLitDirectly(x,y,hoogte):
					self.fluor.append((x,y))
				
	def ShadowCoords(self,x,y):
		# Rotate coordinates so that shadows always fall "down" y axis

		if self.dir in 'ow':
			xS,yS = y,x
		else:
			xS,yS = x,y
		if self.dir in 'oz':
			yS = -yS
		return xS,yS

	def IsLitDirectly(self,x,y,hoogte):
		if self.shadows == None:
			return True

		# Returns true if tree at x,y can't see direct light
		xS,yS = self.ShadowCoords(x,y)
		return yS <= self.shadows[xS][hoogte]
	
	def IsLit(self,x,y,hoogte):
		if self.IsLitDirectly(x,y,hoogte):
			return True
		
		return self.IsLitByFluorescence(x,y,hoogte)
		
	def IsLitByFluorescence(self,x,y,hoogte):
		if self.fluor == None:
			return False
		
		# trees are modified, and self.fluor contains list of ones which are directly lit
		# check whether this space can see any fluorescing trees

		# Trace ray backwards along each diagonal.
		# This is sort of slow; might be faster to instead trace rays out
		#  from directly-lit trees, keeping track of min/max hoogte lit at each vlak

		if self.dir == 'n':
			adxy = ((+1,-1),(-1,-1))
		elif self.dir == 'o':
			adxy = ((+1,+1), (+1,-1))
		elif self.dir == 'z':
			adxy = ((-1,+1),(+1,+1))
		else:
			adxy = ((-1,-1),(-1,+1))

		for dx,dy in adxy:
			xT,yT = x+dx, y+dy
			hMin = 0 # how far up is blocked
			while self.IsInRect(xT, yT):
				if (xT,yT) in self.bomen:
					h = self.bomen[(xT,yT)]
					if h > hMin and (xT,yT) in self.fluor:
						return True
					hMin = max(hMin, h)
					if hMin > 0 and hMin >= hoogte: # seeds don't block seeds
						break
				xT,yT = xT+dx, yT+dy

		return False

	def __repr__(self):
		# Debug representation (same as input)
		s = ""
		for y in range(-1, self.yMax + 1):
			for x in range(0, self.xMax + 1):
				if (x % 2) == (y % 2):
					# draw top half of hex
					s += '/' if self.IsInRect(x, y) or self.IsInRect(x-1, y-1) else ' '

					if (x,y) in self.bomen:
						hoogte = self.bomen[(x,y)]
						s += "01234"[hoogte]
					else:
						hoogte = 0
						s += ' '

					s += ' ' if not self.IsInRect(x,y) else \
						'*' if self.IsLitByFluorescence(x,y,hoogte) else \
						' ' if self.IsLitDirectly(x,y,hoogte) else 'x'
				else:
					# draw bottom half of hex
					s += '\\' if self.IsInRect(x, y-1) or self.IsInRect(x-1, y) else ' '

					s += '__' if x < self.xMax else '  '
			s += "\n"
		return s

def DorDeBomen(filename, gemodificeerde, dagen):

	bos = Bos()
	bos.Parse(open(filename, 'r').readlines())
	# print(bos)

	gekapt = 0

	for dag in range(dagen):
		dir = "nozw"[dag % 4] # light coming from this direction

		bos.BuildShadowMap(dir, gemodificeerde)

		bosNew = Bos(bos.xMax, bos.yMax) # same size, no trees

		# zaadjes ontstaan

		neighbors = defaultdict(lambda : 0) # map (x,y) to count of >=2 neighbors

		for (x,y),hoogte in bos.bomen.items():
			if hoogte >= 2:
				for xN,yN in Neighbors(x,y):
					if bos.IsInRect(xN, yN) and (xN,yN) not in bos.bomen:
						neighbors[(xN, yN)] = neighbors[(xN, yN)] + 1

		for (x,y),c in neighbors.items():
			if c >= 2 and bos.IsLit(x,y,0):
				bosNew.bomen[(x,y)] = 0 # ontstaat zaadje

		# bomen groeien/kappen

		for (x,y),hoogte in bos.bomen.items():
			if bos.IsLit(x,y,hoogte):
				if hoogte == 4:
					gekapt += 1 # hak de bom
				else:
					bosNew.bomen[(x,y)] = hoogte + 1 # groeit met een hoogte van 1
			else:
				bosNew.bomen[(x,y)] = hoogte # in de schaduw

		# print(bos)

		bos = bosNew # update forest

		print(f"Na {dag+1} dagen zijn er {gekapt} bomen gekapt.")

# DorDeBomen("testBos.txt", False, 8)
# DorDeBomen("testBos.txt", False, 256)
# DorDeBomen("bos.txt", False, 256) # 4793

# DorDeBomen("testBos.txt", True, 8)
# DorDeBomen("testBos.txt", True, 256)
DorDeBomen("bos.txt", True, 256)
