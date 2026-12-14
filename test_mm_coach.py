# mm_coach.py - CrouchCoach chat feed (ModManager module) - for your TEST server only
#
# crouchcoach.ahk runs on the same Windows PC as this server and appends its lines
# (per rep numbers, set summaries, tips) to coach_feed.txt. This module reads the
# new lines a few times a second and puts them in the game chat (game.sayAll),
# so you can see them in a fullscreen game.
#
# Install:
#   1. Copy mm_coach.py to <server>\admin\modules\
#   2. In <server>\mods\bf2\settings\modmanager.con add:
#        modmanager.loadModule "mm_coach"
#   3. Optional settings in the same file:
#        mm_coach.feedFile "coach_feed.txt"   (relative to the server folder, or a full path;
#                                              must be the FEED_FILE of crouchcoach.ahk)
#        mm_coach.interval 0.3                (seconds between reads)
#        mm_coach.maxLines 3                  (chat lines per read, the rest wait)
#        mm_coach.maxLen 120                  (longer lines are cut)
#
# Python 2.3 (the BF2 server's own): no os.path, no sets, no "with".

import sys
import host
import bf2

__version__ = 0.1

__required_modules__ = {
	'modmanager': 1.0
}

__supports_reload__ = True

__supported_games__ = {
	'bf2': True,
	'bf2142': False,
	'bfheroes': False,
	'bfp4f': False
}

__description__ = "CrouchCoach chat feed v%s" % __version__

configDefaults = {
	'feedFile': 'coach_feed.txt',
	'interval': 0.3,
	'maxLines': 3,
	'maxLen': 120,
}

QUEUE_MAX = 30


def cleanLine( s, maxLen ):
	"""Printable ASCII only, no double quotes (they would end the rcon string)."""
	if s[:3] == '\xef\xbb\xbf':
		s = s[3:]
	out = []
	for ch in s:
		o = ord( ch )
		if ch == '"':
			out.append( "'" )
		elif o >= 32 and o < 127:
			out.append( ch )
	s = ''.join( out ).strip()
	if len( s ) > maxLen:
		s = s[:maxLen - 3] + '...'
	return s


class CoachFeed( object ):

	def __init__( self, modManager ):
		self.mm = modManager
		self.__state = 0
		self.timer = None
		self.pos = -1          # -1: not looked yet (old lines are skipped once)
		self.part = ''
		self.queue = []
		self.sent = 0

	def init( self ):
		self.__config = self.mm.getModuleConfig( configDefaults )
		self.feedFile = str( self.__config['feedFile'] )
		try:
			self.interval = float( self.__config['interval'] )
		except:
			self.interval = 0.3
		if self.interval < 0.1:
			self.interval = 0.1
		try:
			self.maxLines = int( self.__config['maxLines'] )
		except:
			self.maxLines = 3
		if self.maxLines < 1:
			self.maxLines = 1
		try:
			self.maxLen = int( self.__config['maxLen'] )
		except:
			self.maxLen = 120
		if self.maxLen < 20:
			self.maxLen = 20
		self.pos = -1
		self.part = ''
		self.queue = []
		self.readNew()         # skip what is already in the file
		self.queue = []
		if self.timer:
			self.timer.destroy()
		self.timer = bf2.Timer( self.onTimer, self.interval, 1 )
		self.timer.setRecurring( self.interval )
		self.__state = 1
		self.mm.info( "CrouchCoach feed %s: reading %s every %s s" % ( __version__, self.feedFile, self.interval ) )

	def shutdown( self ):
		if self.timer:
			self.timer.destroy()
			self.timer = None
		self.__state = 2
		self.mm.info( "CrouchCoach feed: stopped (%d lines sent)" % self.sent )

	def readNew( self ):
		try:
			f = open( self.feedFile, 'rb' )
		except:
			if self.pos != 0:
				self.pos = 0       # no file yet: read the new one from its start
				self.part = ''
			return
		data = ''
		try:
			f.seek( 0, 2 )
			size = f.tell()
			if self.pos < 0:
				self.pos = size
			if size < self.pos:
				self.pos = 0       # the file was started anew
				self.part = ''
			if size > self.pos:
				f.seek( self.pos )
				data = f.read( size - self.pos )
				self.pos = size
		finally:
			f.close()
		if not data:
			return
		data = self.part + data
		lines = data.split( '\n' )
		self.part = lines[-1]
		for line in lines[:-1]:
			s = cleanLine( line, self.maxLen )
			if s:
				self.queue.append( s )
		if len( self.queue ) > QUEUE_MAX:
			self.queue = self.queue[-QUEUE_MAX:]

	def onTimer( self, data=None ):
		if self.__state != 1:
			return
		try:
			self.readNew()
			n = 0
			while self.queue and n < self.maxLines:
				s = self.queue.pop( 0 )
				host.rcon_invoke( 'game.sayAll "%s"' % s )
				self.sent = self.sent + 1
				n = n + 1
		except:
			e = sys.exc_info()
			self.mm.error( "CrouchCoach feed: %s %s" % ( e[0], e[1] ) )


def mm_load( modManager ):
	return CoachFeed( modManager )
