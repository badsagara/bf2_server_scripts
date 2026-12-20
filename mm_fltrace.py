# mm_fltrace.py - FL Trace 0.2.1: a record of each round for catching cheaters - what the game's demo does not hold.
# A Multiplay ModManager module (ModManager 1.0 or later, Python 2.3 of BF2 1.5). Standalone (not on mm_flbus).
# It never asks the game for all objects of a type (getObjectsOfType).
#
# Sagara 19.12.2026: "a script that records the data more precisely ... to catch cheaters on the server, to have more
# information for analysis". The demo already holds the positions, where each soldier looks (heading and pitch, the
# heading in 0.18 deg steps), his stance, speed, trigger presses and magazine count, the kills, so this module records
# mostly what the demo lacks, to be put together with the demo on the site:
#   - every hit: each living soldier's health read every server frame (~30 a second); a change is written with the
#     time, the new health and (when it went down) where he stood. Who hit him: from the demo (who fired at him then).
#     The size of each loss tells the weapon and the body part (head x3) - for non-lethal hits too, which the demo
#     does not have;
#   - kills as the game tells them: weapon, killer, both places and the kill assists (not in the demo);
#   - revives (medic), deaths, spawns (soldier template, place, health), getting in / out of vehicles, side changes;
#   - heal / repair / ammo points (who gave to whom) and team damage (not in the demo);
#   - the game's score, kills, deaths and TKs (the demo has them only for one slot);
#   - each player's ping, read every PING_EVERY s, written when it changes by PING_STEP ms (lag switches; and lags
#     behind "teleports");
#   - the chat (not in the demo), with the channel;
#   - each player's BF2Hub profile id (PID): the account's number, the same under any clan tag;
#   - (0.2.0) the game's own shot and hit counters per weapon (bulletsFired / bulletsGivingDamage: shots fired, and
#     shots that damaged an ENEMY - a rocket or grenade once): read every COUNT_EVERY s for everybody, and in each
#     frame where somebody lost health, the hit counters of the other side - the one whose count went up in that
#     frame hit him. Another script may empty these counters (the game's stats use *AndClear): a count that goes back
#     down is taken as emptied (the shots and hits are emptied together, the accuracy stays right);
#   - (0.2.0) who spotted (SpottedMessageSent: the spotter; the target is in the demo), BF2Hub's nick / PID check
#     (ValidatePlayerNameResponse), squads, squad leaders and the commander for everybody (the demo: one slot only),
#     vehicles destroyed and by whom;
#   - (0.2.0) each player's CD-key hash (from admin.listPlayers) - into the private file only: a new BF2Hub account
#     of the same game copy has the same hash;
#   - (0.2.1) the server's own view of each soldier on foot, read every frame (in 0.05 deg steps): the soldier's
#     heading plus his camera's turn from it, and the camera's pitch. Kept for AIM_KEEP s and written only around
#     fights (M lines): the AIM_KEEP s before each hit he makes on an enemy, each hit on him and each kill (killer and
#     victim). The aim probe of 19.12 (test server) matched it to the demo's view: 0.09 deg / 0.03 deg apart when still.
# Sagara's answers 19.12: bullets later, after the load is known; the chat recorded; the PID and the IP address; the
# round files into a folder of their own, publishing them comes later. 08:20: "do everything" (the counters, the
# CD-key hash, the spotter, BF2Hub's check, squads, the commander, vehicles destroyed, an aim probe). 20.12: the
# server's view only in the 3 s before each hit and kill (his choice of three); the empty round at the start fixed.
# What the server's Python can and cannot read: claude/openbf2-python-api-2026-12-19.md (OpenBF2 code).
#
# Two kinds of files:
#   OUT_DIR/fltrace_YYYY_MM_DD_HH_MM_SS.txt - one per round (server time at the round's start; the demo of the same
#       round is auto_... a few seconds later). No IP addresses in it: it can be published with the demos.
#   PRIVATE_FILE (server folder, NOT in OUT_DIR): connects / disconnects with name, PID and IP address, CD-key hashes,
#       BF2Hub's checks - for the admins only, never publish it. Tab-separated: date time, kind (seen / connect /
#       disconnect / pid / key / check), idx, PID, IP, name[, the CD-key hash or the check's result].
#
# Round file: tab-separated lines, the first field t = seconds since the round started (3 decimals), then a code:
#   R  t  date time  map  wall      the round (first line after the '#' lines)
#   P  t  idx  pid  team  bot  name    a player in the round (at the start, on connect, when his PID / name changes)
#   Q  t  idx                       he left
#   T  t  idx  team                 he changed sides
#   S  t  idx  team  soldier  x  h  z  hp  vehicle      spawn (x east, h height, z north; vehicle: spawned into
#                                   it, '-' on foot)
#   H  t  idx  hp  [x  h  z]        his health changed (place when it went down: a hit)
#   K  t  victim  killer  weapon  vehicle  vx vh vz  kx kh kz  assists      a kill (killer -1: none; vehicle: the
#                                   killer's vehicle, '-' none; assists idx:type,...)
#   V  t  idx  medic                revived
#   D  t  idx                       dead (the body gone)
#   E  t  idx  vehicle  /  X  t  idx  vehicle      in / out of a vehicle
#   A  t  kind  giver  receiver     heal / repair / ammo / teamdamage (receiver: a player idx, or v:<vehicle>)
#   G  t  idx  score  kills  deaths  TKs     the game's score (read every SCORE_EVERY s, written when it changed)
#   L  t  idx  ping                 ping (ms)
#   C  t  idx  channel  text        chat (idx -1: the server)
#   B  t  idx  weapon  +shots  +hits  shots  hits      his shot / hit counters for that weapon went up (this
#                                   round's totals after); a B line with the same t as an H line = that hit
#   Y  t  idx                       he spotted something (the target and place: the demo's spot at that moment)
#   U  t  idx  old  new             his squad changed (0: none); at the round start  U t idx - squad
#   J  t  team  squad  old  new     a squad's leader changed (player idx, -1 none)
#   O  t  team  old  new            the commander changed (player idx, -1 none)
#   W  t  vehicle  attacker  x  h  z   a vehicle destroyed (attacker -1: none)
#   I  t  idx  pid  result  verified_nick  reported_nick      BF2Hub's check of his nick / PID (only when it ran)
#   M  t  idx  yaw  pitch           (0.2.1) his view as the server has it, degrees: yaw as the demo's heading, pitch
#                                   + up. Only around fights: the AIM_KEEP s before each hit he makes on an enemy (his
#                                   hit counter went up: a B line with +hits), each hit on him (H going down) and each
#                                   kill (killer and victim). Written in a block AFTER the line that called for it, so
#                                   these t are EARLIER than the lines around them - sort by t when reading. In a block
#                                   a sample only when the view moved (0.01 deg); a block's last sample always, and its
#                                   first when it does not go on from his block before (0.2 s). On foot only.
#   N  t  frames  avg_ms  max_ms  reads  step       the module's own load (every LOAD_EVERY s)
#   Z  t  ...                       the round's end
#
# The load: one getDamage per living soldier a frame (and isAlive first: the game is never asked about a soldier who
# is not alive - baseshield 2.0.1), the rest from the game's events. The module measures its own time in every frame;
# when it takes more than BUDGET_MS on average (10 s), it reads each soldier every 2nd frame (then 3rd ... STEP_MAX),
# and back when it is cheap again. The N lines and fltrace.log say how it went. (0.2.1) With AIM 1, two getRotation
# a soldier on foot in the same frames (his soldier and its camera), counted in the same budget.
#
# INSTALL
#   1. Copy this file to <server folder>/admin/modules/mm_fltrace.py
#   2. Make the folder <server folder>/fltrace (by hand: the server's Python cannot make folders). Without it the round
#      files go into the server folder itself (fltrace.log says so).
#   3. modmanager.con:  modmanager.loadModule "mm_fltrace"
#   4. Restart the server; fltrace.log (server folder) should say "fltrace 0.2.1 loaded".
#   Paths may be absolute (a Docker volume):  mm_fltrace.OUT_DIR "/volume/fltrace"  - the same for LOG_FILE and
#   PRIVATE_FILE (keep PRIVATE_FILE out of OUT_DIR: the round files may be published).
# Test server only - the aim probe: mm_fltrace.AIM_PROBE 1, then "!aimprobe" in the chat: for AIM_SECONDS s his
# soldier's child objects (camera, weapons, kit ...) and their rotations go into fltrace.log every 0.1 s - look slowly
# up, down, left and right meanwhile. It shows whether the server's aim (the camera's pitch) can be read.
# Settings (modmanager.con lines under the loadModule line, e.g.  mm_fltrace.BUDGET_MS 1.5): below.
#
# History
# 0.2.1 (2026-12-20) The server's view around fights (M lines; AIM, AIM_KEEP). A "round" in which no frame ran and
#                    that lasted under 5 s is not written: at the server's start the game goes Playing -> PreGame ->
#                    Playing within a second, and 0.2.0 wrote a 13-line round and then the real one into the same
#                    file. Two rounds in the same second get different file names (_2, _3 ...).
# 0.2.0 (2026-12-19) shot / hit counters per weapon (B), CD-key hash (private), spotter (Y), BF2Hub's check (I), squads
#                    (U, J), commander (O), vehicles destroyed (W), the aim probe (AIM_PROBE, test server).
# 0.1.1 (2026-12-19) The event arguments as the game's code has them (OpenBF2): PlayerKilled's fifth argument is the
#                    killer's vehicle, not the victim's body (0.1.0 read the wrong object's health and place);
#                    PlayerSpawn's second argument is the vehicle when he spawns into one (0.1.0 would have read
#                    the vehicle's health as his) - the soldier is now always player.getDefaultVehicle(); the
#                    game sends PlayerScore only when score events are switched on, so the score, kills, deaths and
#                    TKs are read every SCORE_EVERY s instead.
# 0.1.0 (2026-12-19) first version - for the test server first.

__version__ = 0.21

__required_modules__ = {
	'modmanager': 1.0
}

__supports_reload__ = False

__supported_games__ = {
	'bf2': True,
	'bf2142': False,
	'bfheroes': False,
	'bfp4f': False
}

__description__ = 'FL Trace v0.2.1 (ModManager module)'

import bf2
import host
import sys
import time

VERSION = '0.2.1'

# ------------------------------------------------------------------ settings
OUT_DIR = 'fltrace'       # folder for the round files, in the server folder (made by hand); '' - the server folder
PRIVATE_FILE = 'fltrace_private.log'   # names, PIDs, IP addresses (server folder) - never publish; '' - not written
LOG_FILE = 'fltrace.log'  # the module's own log (server folder); '' - none
HP_STEP = 0.01            # a health change this small (or smaller) is not written
BUDGET_MS = 1.0           # ms of a server frame the module may take on average (over 10 s) before it reads less often
STEP_MAX = 4              # read each soldier at least every STEP_MAX-th frame
LOAD_EVERY = 60.0         # s: an N line (the module's load) this often
PING_EVERY = 1.0          # s: the ping read this often
PING_STEP = 5             # ms: ... and written when it changed this much
PING_KEEP = 30.0          # s: ... and at least this often
FLUSH_EVERY = 2.0         # s: the lines are written to the file this often
SCORE_EVERY = 5.0         # s: the game's score, kills, deaths and TKs read this often
COUNT_EVERY = 1.0         # s: everybody's shot / hit counters read this often (0: never - and not at hits either)
COUNT_AT_HITS = 1         # 1: in a frame where somebody lost health, the other side's hit counters are read too
KEYS = 1                  # 1: the CD-key hashes (admin.listPlayers) into PRIVATE_FILE
KEY_DELAY = 10.0          # s after a connect: then the hash is asked for (the key check takes a moment)
AIM = 1                   # 1: the server's view of each soldier on foot read every frame, written around fights (M)
AIM_KEEP = 3.0            # s of it written before each hit and kill
AIM_PROBE = 0             # 1 (TEST server only): "!aimprobe" in the chat logs his soldier's child objects' rotations
AIM_SECONDS = 10.0        # s: how long the aim probe runs
CHAT = 1                  # 1: the chat is recorded
IP = 1                    # 1: IP addresses into PRIVATE_FILE
BOTS = 1                  # 1: bots recorded too (a test server with co-op bots)

# ------------------------------------------------------------------ state
S = {'on': 0,
     'round': 0,             # a round file is open
     'name': '',             # its file name
     'path': '',             # where it is written
     'bad_path': 0,          # the folder could not be written: the server folder instead
     'lost': 0,              # lines that could not be written anywhere
     't0': 0.0,              # wall time of the round's start
     'buf': [],              # lines not yet written
     'flush_t': 0.0,
     'pl': {},               # idx -> record (see rec_new)
     'frame': 0,
     'step': 1,              # read each soldier every step-th frame
     'win_t': 0.0, 'win_ms': 0.0, 'win_n': 0, 'cheap': 0,   # 10-s window of the load
     'load_t': 0.0, 'load_n': 0, 'load_ms': 0.0, 'load_max': 0.0, 'load_reads': 0,
     'all_n': 0, 'all_ms': 0.0, 'all_max': 0.0, 'all_reads': 0, 'hits': 0, 'lines': 0,
     'ping_t': 0.0,
     'score_t': 0.0,
     'count_t': 0.0,         # last read of everybody's shot / hit counters
     'count_bad': 0,         # the counters cannot be read on this server
     'creads': 0,            # counter reads this round
     'resets': 0,            # counters found emptied (by another script) this round
     'key_due': 0.0,         # wall time to ask for the CD-key hashes (0: not now)
     'aim': None,            # the aim probe running
     'aim_want': {},         # idx -> 1: his view to be written at the end of this frame
     'areads': 0,            # view reads (getRotation) this round
     'alines': 0,            # M lines this round
     'used': {},             # round file names written (two rounds in the same second: _2 ...)
     'mm': None}

# ------------------------------------------------------------------ log, time, text
def err_text():
    t, v = sys.exc_info()[:2]
    return '%s: %s' % (t, v)

def stamp():
    try:
        return time.strftime('%Y-%m-%d %H:%M:%S')
    except:
        return '?'

def append(path, text):
    # 1 if written
    try:
        f = open(path, 'a')
        try:
            f.write(text)
        finally:
            f.close()
        return 1
    except:
        return 0

def log(text):
    if LOG_FILE:
        append(LOG_FILE, '%s  %s\n' % (stamp(), text))

def private(kind, rec, extra=None):
    if not PRIVATE_FILE:
        return
    ip = '-'
    if IP:
        ip = rec.get('ip') or '-'
    line = '%s\t%s\t%s\t%s\t%s\t%s' % (stamp(), kind, rec['idx'], rec['pid'], ip, rec['name'])
    if extra is not None:
        line = line + '\t' + clean(extra)
    append(PRIVATE_FILE, line + '\n')

def now():
    try:
        return host.timer_getWallTime()
    except:
        return 0.0

def clock():
    try:
        return time.clock()
    except:
        return 0.0

def clean(text):
    return str(text).replace('\t', ' ').replace('\r', ' ').replace('\n', ' ')

def f2(v):
    try:
        return '%.2f' % float(v)
    except:
        return '-'

def xyz(q):
    if q is None:
        return '-\t-\t-'
    return '%.2f\t%.2f\t%.2f' % (q[0], q[1], q[2])

# ------------------------------------------------------------------ the game
def name_of(p):
    try:
        return p.getName().strip()
    except:
        return '?'

def idx_of(p):
    try:
        return int(p.index)
    except:
        try:
            return int(p.getIndex())
        except:
            return -1

def tpl(o):
    try:
        return str(o.templateName)
    except:
        return '-'

def pos(o):
    try:
        q = o.getPosition()
        return (float(q[0]), float(q[1]), float(q[2]))
    except:
        return None

def alive(p):
    try:
        return p.isAlive()
    except:
        return 0

def is_bot(p):
    try:
        return p.isAIPlayer()
    except:
        return 0

def team_of(p):
    try:
        return int(p.getTeam())
    except:
        return 0

def health(o):
    try:
        return float(o.getDamage())
    except:
        return None

def top_of(o):
    k = 0
    while o is not None and k < 10:
        try:
            par = o.getParent()
        except:
            par = None
        if par is None:
            return o
        o = par
        k = k + 1
    return o

def pid_of(p):
    try:
        return int(p.getProfileId())
    except:
        return 0

def ip_of(p):
    try:
        a = str(p.getAddress())
    except:
        return ''
    return a

def ping_of(p):
    try:
        return int(p.getPing())
    except:
        return None

def score_of(p):
    # (score, kills, deaths, TKs) - None where it cannot be read
    out = []
    for k in ('score', 'kills', 'deaths', 'TKs'):
        try:
            out.append(int(host.pmgr_getScore(idx_of(p), k)))
        except:
            try:
                out.append(int(getattr(p.score, k)))
            except:
                out.append(None)
    return tuple(out)

def map_name():
    try:
        return str(bf2.gameLogic.getMapName())
    except:
        return '?'

def players():
    try:
        return bf2.playerManager.getPlayers()
    except:
        return []

# ------------------------------------------------------------------ the round file
def t_now():
    return now() - S['t0']

def put(code, fields):
    # one line into the round file (buffered)
    put_at(now(), code, fields)

def put_at(t, code, fields):
    # ... with its own time (wall time t)
    if not S['round']:
        return
    S['buf'].append('%.3f\t%s\t%s\n' % (t - S['t0'], code, '\t'.join(fields)))
    S['lines'] = S['lines'] + 1

def flush():
    if not S['buf']:
        return
    text = ''.join(S['buf'])
    S['buf'] = []
    if append(S['path'], text):
        return
    if not S['bad_path']:
        S['bad_path'] = 1
        alt = S['name']
        log('cannot write %s (is there a folder "%s" in the server folder?) - writing %s in the server folder instead'
            % (S['path'], OUT_DIR, alt))
        S['path'] = alt
        if append(S['path'], text):
            return
    S['lost'] = S['lost'] + text.count('\n')
    if S['lost'] < 50 or S['lost'] % 1000 < 5:
        log('could not write %d line(s) to %s (lost so far: %d)' % (text.count('\n'), S['path'], S['lost']))

def round_start(why):
    if S['round']:
        round_end('a new round started')
    S['t0'] = now()
    try:
        S['name'] = time.strftime('fltrace_%Y_%m_%d_%H_%M_%S.txt')
        when = time.strftime('%Y-%m-%d %H:%M:%S')
    except:
        S['name'] = 'fltrace_%d.txt' % int(S['t0'])
        when = '?'
    base = S['name'][:-4]
    k = 2
    while S['name'] in S['used']:
        S['name'] = '%s_%d.txt' % (base, k)       # a round already written under this name (the same second)
        k = k + 1
    if OUT_DIR:
        S['path'] = str(OUT_DIR).rstrip('/\\') + '/' + S['name']
    else:
        S['path'] = S['name']
    S['bad_path'] = 0
    S['round'] = 1
    S['buf'] = ['#fltrace 1 %s\n' % VERSION,
                '#t\tcode\tfields - see the top of mm_fltrace.py\n']
    S['flush_t'] = now()
    S['frame'] = 0
    S['load_t'] = now()
    S['win_t'] = now()
    S['ping_t'] = 0.0
    S['score_t'] = 0.0
    S['count_t'] = 0.0
    S['creads'] = 0
    S['resets'] = 0
    S['key_due'] = now() + 2.0
    S['aim_want'] = {}
    for k in ('load_n', 'load_ms', 'load_max', 'load_reads', 'all_n', 'all_ms', 'all_max', 'all_reads', 'hits',
              'lines', 'win_ms', 'win_n', 'cheap', 'areads', 'alines'):
        S[k] = 0
    put('R', [when, map_name(), '%.3f' % S['t0'], why])
    # who is here already
    for p in players():
        r = rec_of(p, 1)
        if r is None:
            continue
        put_player(r)
        r['ping'] = None
        r['ping_t'] = -100.0
        r['cnt'] = {}
        squad_now(r)
        aim_reset(r)
        if alive(p):
            s = soldier_of(p)
            r['sol'] = s
            r['live'] = s is not None
            r['hp'] = health(s)
            r['veh'] = in_vehicle(p, s)
            put('S', [str(r['idx']), str(team_of(p)), tpl(s), xyz(pos(s)), f2(r['hp']), '-'])
        else:
            r['sol'] = None
            r['live'] = 0
    log('round on %s: %s (%s)' % (map_name(), S['path'], why))

def round_end(why):
    if not S['round']:
        return
    if S['all_n'] == 0 and now() - S['t0'] < 5.0:
        # (0.2.1) at the server's start the game goes Playing -> PreGame -> Playing within a second: no frame ran in
        # this "round" and nothing happened in it - no file for it (0.2.0 wrote 13 lines, then the real round into
        # the same file). Nothing of it was written yet: lines go out from frames or at the end only
        S['buf'] = []
        S['round'] = 0
        log('round dropped (%s): no frame ran in it - %s not written' % (why, S['path']))
        return
    avg = 0.0
    if S['all_n']:
        avg = S['all_ms'] / S['all_n']
    put('Z', [why, 'frames %d' % S['all_n'], 'avg_ms %.3f' % avg, 'max_ms %.2f' % S['all_max'],
              'reads %d' % S['all_reads'], 'hits %d' % S['hits'], 'counter_reads %d' % S['creads'],
              'counters_emptied %d' % S['resets'], 'aim_reads %d' % S['areads'], 'aim_lines %d' % S['alines']])
    flush()
    S['used'][S['name']] = 1
    log('round ended (%s): %s - %d lines, %d health changes down, %d frames, %.3f ms a frame on average, %.2f ms '
        'the longest, step %d, view: %d reads, %d M lines%s' % (why, S['path'], S['lines'], S['hits'], S['all_n'], avg,
        S['all_max'], S['step'], S['areads'], S['alines'], (S['lost'] and ', %d lines lost' % S['lost']) or ''))
    S['round'] = 0

# ------------------------------------------------------------------ players
def soldier_of(p):
    try:
        return p.getDefaultVehicle()
    except:
        return None

def rec_new(p):
    return {'p': p, 'idx': idx_of(p), 'name': name_of(p), 'pid': pid_of(p), 'ip': '', 'team': team_of(p),
            'bot': is_bot(p), 'sol': None, 'live': 0, 'hp': None, 'ping': None, 'ping_t': -100.0, 'score': None,
            'cnt': {}, 'key': '',
            'veh': 0,                 # in a vehicle (E / X, spawned into one): his view not read
            'cam': None, 'cam_next': 0.0,      # his soldier's camera; when to look for it again
            'aim': [],                # (wall time, yaw, pitch) of the last AIM_KEEP s
            'aim_done': -1.0e9,       # wall time of his last M line
            'aim_last': None}         # its (yaw, pitch) text

def rec_of(p, make=0):
    # this player's record (a new one when make and he is not known; None for a bot with BOTS 0)
    i = idx_of(p)
    r = S['pl'].get(i)
    if r is not None and r['p'] is not p and name_of(p) != r['name']:
        r = None                      # the slot was taken by another player
    if r is None:
        if not make:
            return None
        if is_bot(p) and not BOTS:
            return None
        r = rec_new(p)
        if IP and not r['bot']:
            r['ip'] = ip_of(p)
        S['pl'][i] = r
        private('seen', r)
    r['p'] = p
    return r

def put_player(r):
    put('P', [str(r['idx']), str(r['pid']), str(r['team']), str(int(r['bot'] and 1 or 0)), clean(r['name'])])

def check_id(r, p):
    # the PID can come after the connect (BF2Hub's answer); a name can change
    pid = pid_of(p)
    n = name_of(p)
    if pid != r['pid'] or n != r['name']:
        r['pid'] = pid
        r['name'] = n
        put_player(r)
        private('pid', r)

def idx_text(p):
    if p is None:
        return '-1'
    r = rec_of(p)
    if r is None:
        return str(idx_of(p))
    return str(r['idx'])

def receiver_text(o):
    # a soldier object -> his player's idx; a vehicle -> v:<template>
    for r in S['pl'].values():
        if r['sol'] is not None and r['sol'] is o:
            return str(r['idx'])
    try:
        for r in S['pl'].values():
            if r['sol'] is not None and r['sol'] == o:
                return str(r['idx'])
    except:
        pass
    t = tpl(top_of(o))
    return 'v:' + t

# ------------------------------------------------------------------ the server's view (0.2.1)
def in_vehicle(p, s):
    # on foot the game's vehicle of him is his own soldier
    try:
        v = p.getVehicle()
    except:
        return 0
    if v is None or s is None or v is s:
        return 0
    return tpl(v) != tpl(s)

def aim_reset(r):
    # a new life (or round): his camera looked for again, nothing kept from before
    r['cam'] = None
    r['cam_next'] = 0.0
    r['aim'] = []

def cam_of(r, t):
    # his soldier's camera: a child object (SoldierCamera); looked for at most once a second
    c = r['cam']
    if c is not None:
        return c
    if t < r['cam_next']:
        return None
    r['cam_next'] = t + 1.0
    for k in kids(r['sol']):
        if tpl(k).lower().find('camera') >= 0:
            r['cam'] = k
            return k
    return None

def aim_read(r, t):
    # his view now: the soldier's heading plus the camera's turn from it (the camera turns up to 40 deg before the
    # body follows), and the camera's pitch with its sign turned (+ up, as the demo). The aim probe of 19.12 matched
    # this to the demo: 0.09 deg / 0.03 deg apart when still (soldier alone 17 deg, camera alone 55 deg off)
    c = cam_of(r, t)
    if c is None:
        return
    try:
        a = r['sol'].getRotation()
        b = c.getRotation()
        yaw = float(a[0]) + float(b[0])
        pitch = -float(b[1])
    except:
        r['cam'] = None                   # gone (the object may have been deleted): looked for again in 1 s
        r['cam_next'] = t + 1.0
        return
    S['areads'] = S['areads'] + 2
    while yaw > 180.0:
        yaw = yaw - 360.0
    while yaw <= -180.0:
        yaw = yaw + 360.0
    buf = r['aim']
    buf.append((t, yaw, pitch))
    lim = t - float(AIM_KEEP) - 0.2
    while buf and buf[0][0] < lim:
        del buf[0]

def aim_want(r):
    # his view to be written at the end of this frame
    if AIM and r is not None:
        S['aim_want'][r['idx']] = 1

def aim_dump(r, t):
    # his view of the AIM_KEEP s before t that is not written yet: M lines
    if not AIM or r is None or not S['round']:
        return
    lim = t - float(AIM_KEEP)
    rows = []
    for q in r['aim']:
        if q[0] > r['aim_done'] and q[0] >= lim and q[0] <= t + 0.001:
            rows.append(q)
    if not rows:
        return
    last = None
    if rows[0][0] - r['aim_done'] < 0.2:
        last = r['aim_last']              # goes on from his block before
    n = len(rows)
    i = 0
    while i < n:
        q = rows[i]
        v = (f2(q[1]), f2(q[2]))
        if v != last or i == n - 1:
            put_at(q[0], 'M', [str(r['idx']), v[0], v[1]])
            S['alines'] = S['alines'] + 1
            last = v
        i = i + 1
    r['aim_done'] = rows[-1][0]
    r['aim_last'] = last

def aim_wanted(t):
    w = S['aim_want']
    if not w:
        return
    S['aim_want'] = {}
    for i in w.keys():
        aim_dump(S['pl'].get(i), t)

# ------------------------------------------------------------------ every frame
def frame():
    c0 = clock()
    S['frame'] = S['frame'] + 1
    k = S['step']
    reads = 0
    hit_teams = {}
    t = now()
    for r in S['pl'].values():
        if not r['live']:
            continue
        if k > 1 and (r['idx'] + S['frame']) % k:
            continue
        p = r['p']
        if not alive(p):
            r['live'] = 0                 # the death event will say more; never ask a dead player's soldier
            continue
        h = health(r['sol'])
        reads = reads + 1
        if AIM and not r['veh']:
            aim_read(r, t)
        if h is None:
            continue
        old = r['hp']
        if old is not None and abs(h - old) <= float(HP_STEP):
            continue
        r['hp'] = h
        if old is not None and h < old:
            S['hits'] = S['hits'] + 1
            hit_teams[r['team']] = 1
            put('H', [str(r['idx']), f2(h), xyz(pos(r['sol']))])
            aim_want(r)                   # hit: his view before it
        else:
            put('H', [str(r['idx']), f2(h)])
    if hit_teams and COUNT_AT_HITS and float(COUNT_EVERY) > 0 and not S['count_bad']:
        # who hit them: the hit counters of the other side, read in the same frame
        for r in S['pl'].values():
            if len(hit_teams) == 1 and r['team'] in hit_teams:
                continue
            counters(r, 0)
    if float(COUNT_EVERY) > 0 and t - S['count_t'] >= float(COUNT_EVERY) and not S['count_bad']:
        S['count_t'] = t
        for r in S['pl'].values():
            counters(r, 1)
    if S['aim_want']:
        aim_wanted(t)
    if S['key_due'] and t >= S['key_due']:
        S['key_due'] = 0.0
        keys_ask()
    if S['aim'] is not None:
        aim_tick(t)
    if t - S['ping_t'] >= float(PING_EVERY):
        S['ping_t'] = t
        pings(t)
    if t - S['score_t'] >= float(SCORE_EVERY):
        S['score_t'] = t
        scores()
    if t - S['flush_t'] >= float(FLUSH_EVERY):
        S['flush_t'] = t
        flush()
    ms = (clock() - c0) * 1000.0
    load(t, ms, reads)

def pings(t):
    for r in S['pl'].values():
        v = ping_of(r['p'])
        if v is None:
            continue
        old = r['ping']
        if old is None or abs(v - old) >= int(PING_STEP) or t - r['ping_t'] >= float(PING_KEEP):
            r['ping'] = v
            r['ping_t'] = t
            put('L', [str(r['idx']), str(v)])

def load(t, ms, reads):
    S['load_n'] = S['load_n'] + 1
    S['load_ms'] = S['load_ms'] + ms
    S['load_reads'] = S['load_reads'] + reads
    if ms > S['load_max']:
        S['load_max'] = ms
    S['all_n'] = S['all_n'] + 1
    S['all_ms'] = S['all_ms'] + ms
    S['all_reads'] = S['all_reads'] + reads
    if ms > S['all_max']:
        S['all_max'] = ms
    S['win_n'] = S['win_n'] + 1
    S['win_ms'] = S['win_ms'] + ms
    if t - S['win_t'] >= 10.0:
        avg = S['win_ms'] / max(1, S['win_n'])
        S['win_t'] = t
        S['win_ms'] = 0.0
        S['win_n'] = 0
        if avg > float(BUDGET_MS) and S['step'] < int(STEP_MAX):
            S['step'] = S['step'] + 1
            S['cheap'] = 0
            log('%.3f ms a frame on average over 10 s (budget %.2f): each soldier read every %d frames now' % (
                avg, float(BUDGET_MS), S['step']))
            put('N', ['step', str(S['step']), '%.3f' % avg])
        elif avg < float(BUDGET_MS) / 3.0 and S['step'] > 1:
            S['cheap'] = S['cheap'] + 1
            if S['cheap'] >= 6:
                S['step'] = S['step'] - 1
                S['cheap'] = 0
                log('%.3f ms a frame on average for 60 s: each soldier read every %d frame(s) now' % (avg, S['step']))
                put('N', ['step', str(S['step']), '%.3f' % avg])
        else:
            S['cheap'] = 0
    if t - S['load_t'] >= float(LOAD_EVERY):
        n = max(1, S['load_n'])
        put('N', [str(S['load_n']), '%.3f' % (S['load_ms'] / n), '%.2f' % S['load_max'], str(S['load_reads']),
                  str(S['step'])])
        S['load_t'] = t
        S['load_n'] = 0
        S['load_ms'] = 0.0
        S['load_max'] = 0.0
        S['load_reads'] = 0

# ------------------------------------------------------------------ shot / hit counters
def counter_read(idx, key):
    # {weapon template: count} as the game has it now; None when it cannot be read
    try:
        got = host.pmgr_getScore(idx, key)
    except:
        if not S['count_bad']:
            S['count_bad'] = 1
            log('the shot / hit counters cannot be read (%s): %s - no B lines' % (key, err_text()))
        return None
    out = {}
    try:
        for row in got:
            out[str(row[0]) or '?'] = int(row[1])
    except:
        return None
    return out

def counters(r, shots_too):
    # read his counters (hits; and shots); a B line for each weapon whose counts went up
    if S['count_bad'] or not S['round']:
        return
    S['creads'] = S['creads'] + 1
    hits = counter_read(r['idx'], 'bulletsGivingDamage')
    if hits is None:
        return
    shots = None
    if shots_too:
        shots = counter_read(r['idx'], 'bulletsFired')
    c = r['cnt']                         # weapon -> [shots this round, hits this round, game's shots, game's hits]
    ups = {}
    for kind, got in ((0, shots), (1, hits)):
        if got is None:
            continue
        for w, n in got.items():
            e = c.get(w)
            if e is None:
                e = [0, 0, 0, 0]
                c[w] = e
            last = e[2 + kind]
            if n < last:
                d = n                    # emptied by another script since the last read
                S['resets'] = S['resets'] + 1
            else:
                d = n - last
            e[2 + kind] = n
            if d > 0:
                e[kind] = e[kind] + d
                u = ups.get(w)
                if u is None:
                    u = [0, 0]
                    ups[w] = u
                u[kind] = u[kind] + d
        for w, e in c.items():
            if w not in got and e[2 + kind] > 0:
                e[2 + kind] = 0          # the game no longer lists it: emptied
                S['resets'] = S['resets'] + 1
    for w, u in ups.items():
        e = c[w]
        put('B', [str(r['idx']), w, str(u[0]), str(u[1]), str(e[0]), str(e[1])])
        if u[1] > 0:
            aim_want(r)                   # he hit an enemy: his view before it

def counters_of(p):
    r = rec_of(p)
    if r is not None:
        counters(r, 1)

# ------------------------------------------------------------------ CD-key hashes
def parse_keys(text):
    # admin.listPlayers: "Id:  3 - Name is remote ip: 1.2.3.4:16567 ->\n   CD-key hash: abc..." -> {3: 'abc...'}
    out = {}
    for part in str(text).split('Id:')[1:]:
        try:
            idx = int(part.split('-', 1)[0].strip())
        except:
            continue
        h = ''
        k = part.find('CD-key hash:')
        if k >= 0:
            w = part[k + len('CD-key hash:'):].split()
            if w:
                h = w[0]
        out[idx] = h
    return out

def keys_ask():
    if not KEYS or not PRIVATE_FILE:
        return
    try:
        a = host.rcon_invoke('admin.listPlayers')
    except:
        log('admin.listPlayers failed: ' + err_text())
        return
    found = parse_keys(a or '')
    n = 0
    for idx, h in found.items():
        r = S['pl'].get(idx)
        if r is None or not h or h == r['key']:
            continue
        r['key'] = h
        private('key', r, h)
        n = n + 1
    if n:
        log('CD-key hashes: %d new (of %d players listed)' % (n, len(found)))

# ------------------------------------------------------------------ squads
def pget(key, idx):
    try:
        return host.pmgr_p_get(key, idx)
    except:
        return None

def squad_now(r):
    # at the round start: his squad, leader of it?, commander?
    sq = pget('sqid', r['idx'])
    if sq is None:
        return
    put('U', [str(r['idx']), '-', str(sq)])
    if sq and pget('isql', r['idx']):
        put('J', [str(r['team']), str(sq), '-', str(r['idx'])])
    if pget('commander', r['idx']):
        put('O', [str(r['team']), '-', str(r['idx'])])

# ------------------------------------------------------------------ the aim probe (test server)
def say(text):
    try:
        host.rcon_invoke('game.sayAll "%s"' % str(text).replace('"', "'")[:170])
    except:
        pass

def rot_text(o):
    try:
        q = o.getRotation()
        return '%.2f/%.2f/%.2f' % (float(q[0]), float(q[1]), float(q[2]))
    except:
        return '?'

def kids(o):
    try:
        return o.getChildren() or ()
    except:
        return ()

def aim_start(p):
    if S['aim'] is not None:
        say('[Trace] the aim probe is running already')
        return
    if not alive(p):
        say('[Trace] %s: spawn first' % name_of(p))
        return
    S['aim'] = {'p': p, 'start': now(), 'end': now() + float(AIM_SECONDS), 'next': 0.0}
    s = soldier_of(p)
    names = []
    for c in kids(s):
        sub = []
        for c2 in kids(c):
            sub.append(tpl(c2))
        names.append('%s [%s]' % (tpl(c), ', '.join(sub)))
    log('aim probe for %s (%s): children: %s' % (name_of(p), tpl(s), '; '.join(names) or 'none'))
    say('[Trace] aim probe for %s: %d s - look slowly up, down, left, right' % (name_of(p), int(float(AIM_SECONDS))))

def aim_tick(t):
    a = S['aim']
    if t >= a['end']:
        S['aim'] = None
        log('aim probe done')
        say('[Trace] aim probe done - see %s' % LOG_FILE)
        return
    if t < a['next']:
        return
    a['next'] = t + 0.1
    p = a['p']
    if not alive(p):
        return
    s = soldier_of(p)
    rows = ['soldier %s' % rot_text(s)]
    for c in kids(s):
        rows.append('%s %s' % (tpl(c), rot_text(c)))
        for c2 in kids(c):
            rows.append('%s/%s %s' % (tpl(c), tpl(c2), rot_text(c2)))
    log('aim %5.1f s: %s' % (t - a['start'], '; '.join(rows)))

# ------------------------------------------------------------------ events
def guard(name, fn, args):
    if not S['on'] or not S['round']:
        return
    try:
        fn(*args)
    except:
        log('%s: %s' % (name, err_text()))

def ev_connect(player, *rest):
    guard('PlayerConnect', do_connect, (player,))

def do_connect(player):
    i = idx_of(player)
    if i in S['pl']:
        del S['pl'][i]
    r = rec_of(player, 1)
    if r is None:
        return
    private('connect', r)
    put_player(r)
    S['key_due'] = now() + float(KEY_DELAY)

def ev_disconnect(player, *rest):
    guard('PlayerDisconnect', do_disconnect, (player,))

def do_disconnect(player):
    r = rec_of(player)
    if r is None:
        return
    private('disconnect', r)
    put('Q', [str(r['idx'])])
    r['live'] = 0
    r['sol'] = None
    try:
        del S['pl'][r['idx']]
    except:
        pass

def ev_spawn(player, soldier=None, *rest):
    guard('PlayerSpawn', do_spawn, (player, soldier))

def do_spawn(player, vehicle):
    # the event gives the vehicle he spawned in: his soldier, or a vehicle seat (spawned into it)
    r = rec_of(player, 1)
    if r is None:
        return
    check_id(r, player)
    soldier = soldier_of(player)
    r['sol'] = soldier
    r['live'] = soldier is not None
    r['hp'] = health(soldier)
    r['team'] = team_of(player)
    inside = '-'
    if vehicle is not None and soldier is not None and vehicle is not soldier and tpl(vehicle) != tpl(soldier):
        inside = tpl(top_of(vehicle))
    aim_reset(r)
    r['veh'] = inside != '-'
    put('S', [str(r['idx']), str(r['team']), tpl(soldier), xyz(pos(soldier)), f2(r['hp']), inside])

def ev_killed(victim, attacker=None, weapon=None, assists=None, vehicle=None, *rest):
    guard('PlayerKilled', do_killed, (victim, attacker, weapon, assists, vehicle))

def do_killed(victim, attacker, weapon, assists, vehicle):
    # the game's arguments (OpenBF2 GameLogicDamage): victim, killer, weapon (None for a vehicle kill), assists,
    # the KILLER's vehicle (None on foot) - the victim's body is his own soldier
    r = rec_of(victim, 1)
    body = None
    if r is not None:
        body = r['sol']
    if body is None:
        body = soldier_of(victim)
    vq = pos(body)
    if r is not None and body is not None:
        h = health(body)                  # the killing hit: the soldier is still there at the event
        if h is not None and (r['hp'] is None or abs(h - r['hp']) > float(HP_STEP)):
            if r['hp'] is not None and h < r['hp']:
                S['hits'] = S['hits'] + 1
            r['hp'] = h
            put('H', [str(r['idx']), f2(h), xyz(vq)])
    kq = None
    if attacker is not None and attacker is not victim:
        try:
            if alive(attacker):
                kq = pos(attacker.getVehicle())
        except:
            kq = None
    alist = []
    try:
        for a in assists or []:
            try:
                alist.append('%s:%s' % (idx_text(a[0]), a[1]))
            except:
                pass
    except:
        pass
    wt = '-'
    if weapon is not None:
        wt = tpl(weapon)
    vt = '-'
    if vehicle is not None:
        vt = tpl(top_of(vehicle))
    put('K', [idx_text(victim), idx_text(attacker), wt, vt, xyz(vq), xyz(kq), ','.join(alist) or '-'])
    if attacker is not None and attacker is not victim and float(COUNT_EVERY) > 0:
        counters_of(attacker)           # before anything may empty them
    if AIM:
        t = now()
        aim_dump(r, t)                  # the victim's view, and the killer's, before the kill
        if attacker is not None and attacker is not victim:
            aim_dump(rec_of(attacker), t)
    if r is not None and not alive(victim):
        r['live'] = 0

def ev_death(player, soldier=None, *rest):
    guard('PlayerDeath', do_death, (player,))

def do_death(player):
    r = rec_of(player)
    if r is None:
        return
    if float(COUNT_EVERY) > 0:
        counters(r, 1)
    r['live'] = 0
    r['sol'] = None
    r['hp'] = None
    r['cam'] = None
    put('D', [str(r['idx'])])

def ev_revived(revivee, medic=None, *rest):
    guard('PlayerRevived', do_revived, (revivee, medic))

def do_revived(revivee, medic):
    r = rec_of(revivee, 1)
    if r is None:
        return
    put('V', [str(r['idx']), idx_text(medic)])
    aim_reset(r)
    r['veh'] = 0
    if alive(revivee):
        s = soldier_of(revivee)
        r['sol'] = s
        r['live'] = s is not None
        h = health(s)
        if h is not None:
            r['hp'] = h
            put('H', [str(r['idx']), f2(h)])

def ev_enter(player, vehicle=None, *rest):
    guard('EnterVehicle', do_vehicle, ('E', player, vehicle))

def ev_exit(player, vehicle=None, *rest):
    guard('ExitVehicle', do_vehicle, ('X', player, vehicle))

def do_vehicle(code, player, vehicle):
    r = rec_of(player)
    if r is None:
        return
    put(code, [str(r['idx']), tpl(top_of(vehicle))])
    r['veh'] = code == 'E'               # his view is read on foot only
    r['cam'] = None

def ev_teams(player, *rest):
    guard('PlayerChangeTeams', do_teams, (player,))

def do_teams(player):
    r = rec_of(player, 1)
    if r is None:
        return
    r['team'] = team_of(player)
    put('T', [str(r['idx']), str(r['team'])])

def ev_chat(playerid, text, channel=None, flags=None, *rest):
    if not CHAT and not AIM_PROBE:
        return
    guard('ChatMessage', do_chat, (playerid, text, channel))

def do_chat(playerid, text, channel):
    try:
        i = int(playerid)
    except:
        i = -1
    if not CHAT:
        if AIM_PROBE and i >= 0 and str(text).lower().find('!aimprobe') >= 0 and S['pl'].get(i) is not None:
            aim_start(S['pl'][i]['p'])
        return
    if i >= 0:
        r = S['pl'].get(i)
        if r is None:
            try:
                p = bf2.playerManager.getPlayerByIndex(i)
            except:
                p = None
            if p is not None:
                r = rec_of(p, 1)
        if r is None and not BOTS:
            return
    put('C', [str(i), clean(channel), clean(text)])
    if AIM_PROBE and i >= 0 and str(text).lower().find('!aimprobe') >= 0:
        r = S['pl'].get(i)
        if r is not None:
            aim_start(r['p'])

def ev_score(player, diff=None, *rest):
    guard('PlayerScore', do_score, (player, diff))

def do_score(player, diff):
    r = rec_of(player)
    if r is not None:
        score_one(r)

def score_one(r):
    s = score_of(r['p'])
    if s == r.get('score'):
        return
    r['score'] = s
    out = [str(r['idx'])]
    for v in s:
        if v is None:
            out.append('-')
        else:
            out.append(str(v))
    put('G', out)

def scores():
    for r in S['pl'].values():
        score_one(r)

def point(kind):
    def ev(giver, obj=None, *rest):
        guard('Player %s point' % kind, do_point, (kind, giver, obj))
    return ev

def do_point(kind, giver, obj):
    r = rec_of(giver)
    if r is None:
        return
    put('A', [kind, str(r['idx']), receiver_text(obj)])

def ev_weapon(player, old=None, new=None, *rest):
    if float(COUNT_EVERY) > 0:
        guard('PlayerChangeWeapon', counters_of, (player,))

def ev_spotted(cid, *rest):
    guard('SpottedMessageSent', do_spotted, (cid,))

def do_spotted(cid):
    try:
        i = int(cid)
    except:
        i = -1
    put('Y', [str(i)])

def ev_validate(verified=None, reported=None, pid=None, result=None, player=None, *rest):
    guard('ValidatePlayerNameResponse', do_validate, (verified, reported, pid, result, player))

def do_validate(verified, reported, pid, result, player):
    r = None
    if player is not None:
        r = rec_of(player, 1)
    idx = '-1'
    if r is not None:
        idx = str(r['idx'])
        check_id(r, player)
        private('check', r, 'result %s: reported %s, BF2Hub %s (PID %s)' % (result, reported, verified, pid))
    put('I', [idx, str(pid), str(result), clean(verified), clean(reported)])

def ev_squad(player, old=None, new=None, *rest):
    guard('PlayerChangedSquad', do_squad, (player, old, new))

def do_squad(player, old, new):
    r = rec_of(player, 1)
    if r is None:
        return
    put('U', [str(r['idx']), str(old), str(new)])

def team_text(*ps):
    for p in ps:
        if p is not None:
            return str(team_of(p))
    return '0'

def ev_leader(squad, old=None, new=None, *rest):
    guard('ChangedSquadLeader', do_leader, (squad, old, new))

def do_leader(squad, old, new):
    put('J', [team_text(new, old), str(squad), idx_text(old), idx_text(new)])

def ev_commander(team, old=None, new=None, *rest):
    guard('ChangedCommander', do_commander, (team, old, new))

def do_commander(team, old, new):
    put('O', [str(team), idx_text(old), idx_text(new)])

def ev_vdestroyed(vehicle, attacker=None, *rest):
    guard('VehicleDestroyed', do_vdestroyed, (vehicle, attacker))

def do_vdestroyed(vehicle, attacker):
    put('W', [tpl(top_of(vehicle)), idx_text(attacker), xyz(pos(vehicle))])

def ev_status(status):
    if not S['on']:
        return
    try:
        if status == bf2.GameStatus.Playing:
            if not S['round']:
                round_start('round start')
        elif S['round']:
            round_end('status %s' % status)
    except:
        log('status: ' + err_text())

# ------------------------------------------------------------------ start
HANDLERS = [('PlayerConnect', ev_connect), ('PlayerDisconnect', ev_disconnect), ('PlayerSpawn', ev_spawn),
            ('PlayerKilled', ev_killed), ('PlayerDeath', ev_death), ('PlayerRevived', ev_revived),
            ('EnterVehicle', ev_enter), ('ExitVehicle', ev_exit), ('PlayerChangeTeams', ev_teams),
            ('ChatMessage', ev_chat), ('PlayerScore', ev_score),
            ('PlayerHealPoint', point('heal')), ('PlayerRepairPoint', point('repair')),
            ('PlayerGiveAmmoPoint', point('ammo')), ('PlayerTeamDamagePoint', point('teamdamage')),
            ('PlayerChangeWeapon', ev_weapon), ('SpottedMessageSent', ev_spotted),
            ('ValidatePlayerNameResponse', ev_validate), ('PlayerChangedSquad', ev_squad),
            ('ChangedSquadLeader', ev_leader), ('ChangedCommander', ev_commander),
            ('VehicleDestroyed', ev_vdestroyed)]

def fltrace_init(mm):
    S['on'] = 1
    S['mm'] = mm
    log('fltrace %s loaded: round files in %s, private file %s (IP %d, CD-key hashes %d), chat %d, bots %d, budget '
        '%.2f ms a frame, shot / hit counters every %.1f s (at hits %d), server view %d (%.1f s before hits and kills)%s'
        % (VERSION, OUT_DIR or 'the server folder', PRIVATE_FILE or '(none)', int(IP), int(KEYS), int(CHAT), int(BOTS),
        float(BUDGET_MS), float(COUNT_EVERY), int(COUNT_AT_HITS), int(AIM), float(AIM_KEEP),
        (AIM_PROBE and ', AIM PROBE ON (!aimprobe - test server only)') or ''))
    for ev, fn in HANDLERS:
        try:
            host.registerHandler(ev, fn, 1)
        except:
            log('could not register %s: %s' % (ev, err_text()))
    try:
        host.registerGameStatusHandler(ev_status)
    except:
        log('could not register the status handler: ' + err_text())
    try:
        if mm.currentGameStatus == bf2.GameStatus.Playing:
            round_start('loaded during a round')
    except:
        pass

# ------------------------------------------------------------------ ModManager interface
configDefaults = {}
for _k in ['OUT_DIR', 'PRIVATE_FILE', 'LOG_FILE', 'HP_STEP', 'BUDGET_MS', 'STEP_MAX', 'LOAD_EVERY', 'PING_EVERY',
           'PING_STEP', 'PING_KEEP', 'FLUSH_EVERY', 'SCORE_EVERY', 'COUNT_EVERY', 'COUNT_AT_HITS', 'KEYS', 'KEY_DELAY',
           'AIM', 'AIM_KEEP', 'AIM_PROBE', 'AIM_SECONDS', 'CHAT', 'IP', 'BOTS']:
    configDefaults[_k] = globals()[_k]

class FLTrace( object ):

    def __init__( self, modManager ):
        self.mm = modManager
        self.__state = 0

    def init( self ):
        if 0 != self.__state:
            return
        cfg = self.mm.getModuleConfig( configDefaults )
        g = globals()
        for k in configDefaults:
            try:
                g[k] = cfg[k]
            except:
                pass
        for k in ('HP_STEP', 'BUDGET_MS', 'LOAD_EVERY', 'PING_EVERY', 'PING_KEEP', 'FLUSH_EVERY', 'SCORE_EVERY',
                  'COUNT_EVERY', 'KEY_DELAY', 'AIM_SECONDS', 'AIM_KEEP'):
            try:
                g[k] = float(g[k])
            except:
                g[k] = configDefaults[k]
        for k in ('STEP_MAX', 'PING_STEP', 'CHAT', 'IP', 'BOTS', 'COUNT_AT_HITS', 'KEYS', 'AIM', 'AIM_PROBE'):
            try:
                g[k] = int(g[k])
            except:
                g[k] = configDefaults[k]
        if STEP_MAX < 1:
            g['STEP_MAX'] = 1
        if AIM_KEEP <= 0:
            g['AIM'] = 0
        fltrace_init(self.mm)
        try:
            self.mm.registerUpdates(self.update)
        except:
            log('could not register for the frames: ' + err_text())
        self.__state = 1
        try:
            self.mm.info( 'fltrace %s is running (see %s)' % ( VERSION, LOG_FILE ) )
        except:
            pass

    def shutdown( self ):
        try:
            self.mm.unregisterUpdates(self.update)
        except:
            pass
        try:
            round_end('the module stops')
        except:
            pass
        S['on'] = 0
        self.__state = 2

    def update( self ):
        if 1 != self.__state or not S['on'] or not S['round']:
            return
        try:
            frame()
        except:
            log('frame: ' + err_text())

def mm_load( modManager ):
    return FLTrace( modManager )
