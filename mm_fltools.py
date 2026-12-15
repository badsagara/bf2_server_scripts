# mm_fltools.py - FL Tools 0.1.2: FOR A TEST SERVER ONLY - test helpers in the chat: a commander's supply crate,
# the respawn time, a vehicle of the map in front of you, a move to a flag, everybody brought to you, immortal
# players, flags nobody can take.
# A Multiplay ModManager module (ModManager 1.0 or later, Python 2.3 of BF2 1.5). Standalone (not on mm_flbus).
# It never asks the game for all vehicles (getObjectsOfType of PlayerControlObject) nor for the objects of a vehicle
# template: that broke mm_noarmor_v2 (baseshield 2.0.14).
#
# Sagara 14.12.2026 13:29 / 13:37: "one command throws the commander's supplies; another changes the respawn speed;
# a third spawns any vehicle from a list in front of you; and a move to a flag by its full name" - test server only;
# the crate as in fldm; the respawn time; only the vehicles of the map being played; !sup; flags: gas = gas station,
# train = train accident.
#
# Commands (chat; ADMINS says who may: '*' - anybody):
#   !sup               a supply crate (the commander's) 3 m in front of you, made 10 m up: it comes down on its own
#                      parachute (as fldm's '!dm crates here'). The game takes it away by itself after ~5 minutes.
#   !respawn           the respawn time now (sv.spawnTime, for everybody)
#   !respawn <s>       set it (0 to RESPAWN_MAX s) - until the next '!respawn' or a server restart
#   !respawn default   back to what the server had before the first change
#   !veh               the vehicles you can spawn on this map
#   !veh <name>        that vehicle in front of you, facing the way you face (for your side). Names: m1a2, t90,
#                      lav25, btr90, humvee, vodnik, tow, hj8, mgus, mgmec, lw155, d30 ... (only those the map has)
#   !tp                the flags of this map
#   !tp <flag>         you go to that flag (up 60 m, across, down - walls do not stop the move): gas, hotel, square,
#                      suburb, train, gatehouse, cement factory, warehouse, factory (on Karkand); the full name
#                      works too ('gas station', 'train accident'); capitals and spaces do not matter
#   !bring             everybody alive (bots and people, both sides) to you: soldiers in a rank in front of you
#                      (BRING_AHEAD 4 m, BRING_GAP 1.5 m apart, BRING_ROW in a rank, more ranks behind it), facing
#                      you, by the move over the roofs; a vehicle is moved with its crew into a rank of its own
#                      farther out (VEH_BRING_AHEAD 14 m, 9 m apart), facing you; somebody on a fixed gun (TOW, MG,
#                      artillery) stays where he is
#   !bring bots | people | team | enemy     only the bots / the people / your side / the other side
#   !bring <nick>      one player: the first letters of his nick (at least 3, capitals do not matter; a clan tag
#                      before the nick may be left out). Several match - the chat lists them.
#   !god               you are immortal (GOD_HP health, put back every GOD_EVERY s and right after a spawn)
#   !god <nick>        that player is immortal (a nick as for '!bring'; bots too)
#   !god off [<nick>|all]   mortal again (no word: yourself)
#   !god list          who is immortal
#                      Immortal until '!god off' or a server restart: through deaths, round ends and reconnects (by
#                      name). In a vehicle his health is not touched (setting a seated soldier froze him - baseshield
#                      04.11): what he had when he got in stays with him; if the vehicle is destroyed he may die.
#   !flags             the flags: side, locked or not
#   !flags lock [<flag>|all]     nobody can take or neutralise the flag(s) (no word: all) - until '!flags unlock'
#                      or a server restart, also in the next rounds
#   !flags unlock [<flag>|all]   they can be taken again
#   !flags us|mec|neutral <flag>|all   the flag(s) to that side now (this round; the next round starts as the map
#                      says). 'all' leaves the main bases alone (a main base can be named).
#   !tools             this list
#
# How (what earlier tests proved):
#   - Objects a script makes with Object.create stay on the server: the players never get them (fldm 1.4.3 demo;
#     jumptest's Vodnik). What an ObjectSpawner makes does reach the players - if the spawner has a team
#     (Object.team): fldm 1.4.4's crates were seen, came down on parachutes and gave ammo. So '!sup' and '!veh' put
#     a spawner of their own (a new spawner template each time, delay 0, one object) where the thing must appear;
#     3 s later that template's delay is set to SPAWNER_LOCK s, so that it never makes a second one when the first is
#     used up or destroyed. A crate's spawner also goes 1000 m under the map after SUP_SINK_AFTER s.
#   - Crates by a spawner: proven (fldm 1.4.4). VEHICLES BY A SPAWNER: NOT TRIED YET - the first test tells.
#   - The vehicles of the map: a template the server has answers 'ObjectTemplate.activeSafe' with nothing, one it
#     has not loaded with "Unknown object or method!" (fldm's chhgr_type82 on Karkand). Checked once a round.
#   - sv.spawnTime: fldm set it while deathmatch was on, and it worked.
#   - A soldier's setPosition is a swept move: the game stops him at the first wall - hence the move over the roofs
#     (fldm, jumptest).
#   - Health over the maximum (immortality): jumptest 0.1.0 (15.11) raised the soldiers' maximum (armor.maxHitPoints
#     10000) and kept 10000 - it worked (a 4.7 m fall took 26 of 10000), but the template is everybody's. Whether the
#     game keeps 10000 for ONE soldier with the maximum left at 100 is NOT KNOWN - so the first time an immortal
#     player is on foot the module tries it (set 10000, read back):
#       way A - kept: only the immortal players get it; nobody else is touched;
#       way B - not kept: the maximum of the immortal players' soldier templates is raised to GOD_HP; every other
#               soldier of those templates is cut back to his own maximum (CLAMP, read from the template: 100) every
#               GOD_EVERY s, as medics and crates would heal him up to 10000. A soldier already alive may keep the old
#               maximum - then it works from the immortal player's next spawn ("B, waiting for a spawn");
#       way C - neither: immortal players are only healed to full every GOD_EVERY s (one big hit still kills).
#     Way A that turns out not to hold (his health found cut to 100 after a set) goes on to B, B to C. The chat and
#     the log say which way it took. No immortal player left: the templates get their maximum back.
#   - Flags nobody can take: fldm 1.2.1 (15.11) - ObjectTemplate.unableToChangeTeam 1 on a flag's template, the flag
#     then reads 1 (cp_setParam alone read 0) and the game mode leaves it alone: 0 flags turned in that round. The
#     module also looks at the locked flags every FLAG_WATCH s: side back if it changed, a flag being lowered when it
#     was locked raised again (FLAG_RAISE), a neutral one stopped - every GOD_EVERY s if the flag did not read 1.
#     Owners: cp_setParam team / flag, as fldm (Hotel US, Square MEC on Karkand 16 - seen in the game).
#
# INSTALL (test server only)
#   1. Copy this file to <server folder>/admin/modules/mm_fltools.py
#   2. modmanager.con: modmanager.loadModule "mm_fltools"
#   3. Restart the server; fltools.log (server folder) should say "fltools 0.1.0 loaded".
#   Settings: modmanager.con, mm_fltools.<NAME> <value> (the names below).
#   Note: mm_baseheal with TEST_COMMANDS 1 has a '!tp <point>' of its own (us, usout, mec ...): both answer then.
#
# History
# 0.1.2 (2026-12-15) '!god' (Sagara 14:13: anybody may; if the game cuts 10000 to 100 - the maximum raised for the
#                    templates and the others cut back to 100; a vehicle is not protected; until '!god off' or a
#                    restart, through round ends and reconnects) and '!flags' (lock / unlock all or one flag, until
#                    unlock or a restart; set a flag's side).
# 0.1.1 (2026-12-14) '!bring' (Sagara 18:42 / 19:10: who by a word after the command, vehicles with their crew, a
#                    rank in front of you, a player by the first 3-4 letters of his nick, any case). '!tp': the target
#                    is 1 m over the pole's foot (a soldier's position is ~1 m over his feet).
# 0.1.0 (2026-12-14) first version.

__version__ = 0.12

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

__description__ = 'FL Tools v0.1.2 (ModManager module, test servers only)'

import bf2
import host
import sys

VERSION = '0.1.2'

# ------------------------------------------------------------------ settings
ADMINS = '*'              # names that may use the commands, comma-separated; '*' - anybody; '' - nobody
CRATE = 'supply_crate'    # the commander's supply crate (it carries its own parachute)
SUP_AHEAD = 3.0           # m in front of you
SUP_UP = 10.0             # m up: it is made this high and comes down on its parachute (fldm: 10 for 'here')
SUP_SINK_AFTER = 290.0    # s: then its spawner goes 1000 m under the map (0: never)
SUP_EVERY = 3.0           # s between two '!sup' of one player
RESPAWN_MAX = 300         # s at most for '!respawn'
VEH_UP = 1.0              # m over your feet: the vehicle drops onto the ground
VEH_EVERY = 3.0           # s between two '!veh' of one player
VEH_TYPE = 'PlayerControlObject'   # template type for the 'does the server have it' check
VEHICLES = ('m1a2=ustnk_m1a2,t90=rutnk_t90,type98=tnk_type98,lav25=usapc_lav25,btr90=apc_btr90,wz551=apc_wz551,'
            'm6=usaav_m6,tunguska=aav_tunguska,type95=aav_type95,humvee=usjep_hmmwv,vodnik=jep_vodnik,'
            'nanjing=jep_nanjing,faav=jeep_faav,rib=boat_rib,ah1z=ahe_ah1z,havoc=ahe_havoc,z10=ahe_z10,'
            'uh60=usthe_uh60,mi17=the_mi17,z8=chthe_z8,f35=air_f35b,f15=usair_f15,f18=usair_f18,mig29=ruair_mig29,'
            'su34=ruair_su34,su30=air_su30mkk,j10=air_j10,tow=ats_tow,hj8=ats_hj8,mgus=us_bipod,mgmec=mec_bipod,'
            'lw155=usart_lw155,d30=ars_d30')
KNOWN_MAPS = 'strike_at_karkand=m1a2 t90 lav25 btr90 humvee vodnik tow hj8 mgus mgmec lw155 d30'
                          # used only when the check above finds nothing (a type the server does not take)
AHEAD = 'tnk=8,apc=8,aav=8,jep=6,jeep=6,boat=6,ahe=12,the=12,air=15,ats=3,bipod=3,art=4,ars=4'   # m, by the name's start
AHEAD_DEFAULT = 6.0       # m for a name not in AHEAD
SPAWNER_LOCK = 99999      # s: a spawner's delay after its object is out - it makes no second one
LOCK_AFTER = 3.0          # s after the spawner is put down
CHECK_AFTER = 3.0         # s: is the crate there?
FLAG_ALIASES = 'gas=gasstation,train=trainaccident,cement=cementfactory'
FLAG_NAMES = 'gasstation=Gas Station,trainaccident=Train Accident,cementfactory=Cement Factory'
CP_TYPE = 'dice.hfe.world.ObjectTemplate.ControlPoint'
TP_OFFSET = 1.5           # m from the flag pole, on your side of it
SOLDIER_UP = 1.0          # m: a soldier's position is this much over his feet
TP_UP = 0.3               # m more over a place a soldier is moved to
BRING_AHEAD = 4.0         # m: the first rank in front of you
BRING_GAP = 1.5           # m between two soldiers in a rank
BRING_ROW = 16            # soldiers in a rank
BRING_ROW_GAP = 1.5       # m between two ranks
VEH_BRING_AHEAD = 14.0    # m: the vehicles' rank
VEH_BRING_GAP = 9.0       # m between two vehicles
VEH_BRING_ROW = 6         # vehicles in a rank
VEH_BRING_ROW_GAP = 10.0  # m between two vehicle ranks
VEH_BRING_UP = 1.5        # m over your feet: the vehicle drops onto the ground
FIXED_GUNS = 'ats_,bipod,art_,ars_,igla,stinger,_aa'   # a vehicle whose name has one of these is a fixed gun: left
NICK_MIN = 3              # letters of a nick at least
BRING_EVERY = 3.0         # s between two '!bring' of one player
SKY = 60.0                # m: a move goes up this much over the higher place, across, then down
MOVE_STEP = 0.1           # s between the steps of a move
DIRECT_NEAR = 3.0         # m: nearer than this (and within 1 m of height) - one straight step
ARRIVE_CHECK = 0.25       # s after the last step: there? (else once more straight)
TP_OK = 2.0               # m: arrived
GOD_HP = 10000.0          # health of an immortal player
GOD_EVERY = 0.2           # s: his health put back this often (and the locked flags looked at - see FLAG_WATCH)
GOD_AFTER_SPAWN = 0.3     # s after his spawn: the first time
SOLDIER_TYPE = 'Soldier'  # template type of the soldiers (way B)
SOLDIERS = ('us_light_soldier,us_heavy_soldier,mec_light_soldier,mec_heavy_soldier,ch_light_soldier,'
            'ch_heavy_soldier')   # way B raises these (and every soldier template seen at a spawn); unknown ones skipped
CLAMP_HP = 100.0          # way B: the others' maximum when the template cannot be read
GOD_LOG = 30              # damage lines in the log per immortal player and round
FLAG_WATCH = 1.0          # s between two looks at the locked flags
FLAG_RAISE = 1.0          # a locked flag that was being lowered is raised again at this speed (1.0: the pole in 1 s)
FLAG_TYPE = 'ControlPoint'   # template type of the flags
SIDES = 'us=2,usa=2,usmc=2,mec=1,ch=1,china=1,pla=1,neutral=0,none=0,white=0'   # words for '!flags <side>'
SIDE_NAMES = '1=MEC,2=US,0=neutral'   # when the game does not name the sides
TAG = '[Tools]'
CHAT_MAX = 170
LOG_FILE = 'fltools.log'
BAD = ['not found', 'unknown', 'error', 'invalid', 'no such', 'could not', 'too few']

S = {'on': 0, 'timers': [], 'ps': {}, 'map': '', 'veh_ok': None, 'veh_how': '', 'flags': None,
     'n': 0,                  # spawner templates made (each '!sup' / '!veh' its own)
     'spawned': [],           # (t, template, spot, name, label) of '!veh'
     'sv_old': None,          # sv.spawnTime before the first change
     'sv_now': None,
     'tick': None,            # the GOD_EVERY timer
     'gods': {},              # immortal players: lower name -> name
     'reset': {},             # no longer immortal, health still to be cut back (lower name -> name)
     'way': None,             # None (not tried yet), 'A', 'B', 'B?', 'C' - see the top
     'raised': {},            # way B: soldier template (lower) -> [name, its own maximum (text)]
     'clamps': 0,             # way B: others cut back
     'seen': [],              # soldier templates seen at spawns (not in SOLDIERS)
     'noraise': {},           # soldier templates that cannot be raised (not loaded, no maximum)
     'lock_all': 0, 'lock_keys': {}, 'lock_skip': {},   # flags locked: all (but lock_skip) and lock_keys
     'cp_old': {},            # flag template (lower) -> [name, its own unableToChangeTeam] - changed by this module
     'main': {},              # flag templates that read 1 before any change (main bases)
     'watch': [],             # locked flags: [cp, key, label, side wanted, set back, held]
     'lock_ok': None,         # did the flags read 1 after the template lock (1 / 0 / None)
     'watch_t': -100.0,
     'round_try': 0}

PI = 3.14159265358979

# ------------------------------------------------------------------ log, chat, console
def err_text():
    t, v = sys.exc_info()[:2]
    return '%s: %s' % (t, v)

def stamp():
    try:
        import time
        return time.strftime('%Y-%m-%d %H:%M:%S')
    except:
        try:
            return '%.1f' % host.timer_getWallTime()
        except:
            return '?'

def log(text):
    if not LOG_FILE:
        return
    try:
        f = open(LOG_FILE, 'a')
        try:
            f.write('%s  %s\n' % (stamp(), text))
        finally:
            f.close()
    except:
        pass

def pieces(text):
    out = []
    while len(text) > CHAT_MAX:
        cut = text.rfind(' ', 0, CHAT_MAX)
        if cut < 40:
            cut = CHAT_MAX
        out.append(text[:cut])
        text = '  ' + text[cut:].strip()
    out.append(text)
    return out

def say_all(text):
    for part in pieces(TAG + ' ' + text):
        try:
            host.rcon_invoke('game.sayAll "%s"' % part.replace('"', "'"))
        except:
            pass

def tell(p, text):
    # into the chat with his name (a private message shows nothing on a BF2 server)
    log('to %s: %s' % (name_of(p), text))
    say_all('%s: %s' % (name_of(p), text))

def console(line):
    try:
        a = host.rcon_invoke(line)
    except:
        a = 'ERROR: ' + err_text()
    if a is None:
        a = ''
    a = str(a).replace('\r', ' ').replace('\n', ' ').strip()
    log('  > %s  ->  %s' % (line, a or '(no answer)'))
    return a

def bad_answer(a):
    low = a.lower()
    for b in BAD:
        if low.find(b) >= 0:
            return 1
    return 0

def now():
    try:
        return host.timer_getWallTime()
    except:
        return 0.0

def later(delay, func, data):
    box = {}
    def run(d, box=box, func=func):
        try:
            func(d)
        except:
            log('timer: ' + err_text())
        t = box.get('t')
        if t is not None:
            try:
                S['timers'].remove(t)
            except:
                pass
            try:
                t.destroy()
            except:
                pass
    try:
        t = bf2.Timer(run, delay, 1, data)
        box['t'] = t
        S['timers'].append(t)
    except:
        log('could not make a timer: ' + err_text())

def words(text, sep):
    out = []
    for w in str(text).split(sep):
        w = w.strip()
        if w:
            out.append(w)
    return out

def pairs(text):
    # 'a=b,c=d' -> [(a, b), (c, d)] in that order
    out = []
    for w in words(text, ','):
        k = w.find('=')
        if k > 0:
            out.append((w[:k].strip().lower(), w[k + 1:].strip()))
    return out

def key_of(text):
    # 'Train Accident' / 'train_accident' -> 'trainaccident'
    out = ''
    for c in str(text).lower():
        if c.isalnum():
            out = out + c
    return out

def to_float(text, default):
    try:
        return float(str(text).replace(',', '.'))
    except:
        return default

# ------------------------------------------------------------------ maths
def sin_(a):
    # a in radians
    a = a % (2.0 * PI)
    if a > PI:
        a = a - 2.0 * PI
    term = a
    s = a
    a2 = a * a
    k = 1
    while k < 9:
        term = -term * a2 / ((2.0 * k) * (2.0 * k + 1.0))
        s = s + term
        k = k + 1
    return s

def cos_(a):
    return sin_(a + PI / 2.0)

def hdist(a, b):
    dx = float(a[0]) - float(b[0])
    dz = float(a[2]) - float(b[2])
    return (dx * dx + dz * dz) ** 0.5

def dist3(a, b):
    dx = float(a[0]) - float(b[0])
    dy = float(a[1]) - float(b[1])
    dz = float(a[2]) - float(b[2])
    return (dx * dx + dy * dy + dz * dz) ** 0.5

def ahead_of(q, yaw, d):
    # d m in front of q along the facing (yaw in degrees: 0 = +z, 90 = +x)
    a = float(yaw) * PI / 180.0
    return (q[0] + sin_(a) * d, q[1], q[2] + cos_(a) * d)

# ------------------------------------------------------------------ players
def name_of(p):
    try:
        return p.getName().strip()
    except:
        return '?'

def tpl(o):
    try:
        return str(o.templateName)
    except:
        return '?'

def pos(o):
    try:
        q = o.getPosition()
        return (float(q[0]), float(q[1]), float(q[2]))
    except:
        return None

def rot(o):
    try:
        r = o.getRotation()
        return (float(r[0]), float(r[1]), float(r[2]))
    except:
        return None

def pos_text(q):
    if q is None:
        return '?'
    return '%.1f/%.1f/%.1f' % (q[0], q[1], q[2])

def alive(p):
    try:
        return p.isAlive()
    except:
        return 0

def soldier_of(p):
    try:
        return p.getDefaultVehicle()
    except:
        return None

def is_bot(p):
    try:
        return p.isAIPlayer()
    except:
        return 0

def health(o):
    try:
        return float(o.getDamage())
    except:
        return None

def man_down(p):
    try:
        return p.isManDown()
    except:
        return 0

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

def team_of(p):
    try:
        t = int(p.getTeam())
    except:
        t = 0
    if t not in (1, 2):
        t = 1
    return t

def in_vehicle(p):
    try:
        v = p.getVehicle()
        s = p.getDefaultVehicle()
    except:
        return 0, None
    if v is None or s is None:
        return 0, None
    if tpl(v).lower() == tpl(s).lower():
        return 0, None
    return 1, v

def ps(p):
    n = name_of(p)
    st = S['ps'].get(n)
    if st is None:
        st = {'sup': -100.0, 'veh': -100.0, 'bring': -100.0, 'moves': 0}
        S['ps'][n] = st
    return st

def map_name():
    try:
        return str(bf2.gameLogic.getMapName())
    except:
        return '?'

def may_use(name):
    a = str(ADMINS).strip()
    if a == '*':
        return 1
    for n in words(a, ','):
        n = n.lower()
        me = name.lower()
        if me == n or me.endswith(' ' + n):
            return 1
    return 0

def feet_and_facing(p):
    # (his feet, facing) or (None, None) after telling him why not
    if not alive(p):
        tell(p, 'not while dead')
        return None, None
    inv, v = in_vehicle(p)
    if inv:
        tell(p, 'get out of the vehicle first')
        return None, None
    s = soldier_of(p)
    q = pos(s)
    if q is None:
        tell(p, 'no position')
        return None, None
    r = rot(s)
    yaw = 0.0
    if r is not None:
        yaw = r[0]
    return q, yaw

# ------------------------------------------------------------------ spawners
def make_spawner(obj_tpl, spot, yaw, team, what):
    # a new ObjectSpawner template that makes obj_tpl once, put down at spot for team; (its name, answers)
    S['n'] = S['n'] + 1
    sp = 'fltools_sp_%d' % S['n']
    ans = []
    for ln in ('ObjectTemplate.create ObjectSpawner %s' % sp,
               'ObjectTemplate.activeSafe ObjectSpawner %s' % sp,
               'ObjectTemplate.isNotSaveable 1',
               'ObjectTemplate.hasMobilePhysics 0',
               'ObjectTemplate.setObjectTemplate 1 %s' % obj_tpl,
               'ObjectTemplate.setObjectTemplate 2 %s' % obj_tpl,
               'ObjectTemplate.minSpawnDelay 0',
               'ObjectTemplate.maxSpawnDelay 0',
               'ObjectTemplate.maxNrOfObjectSpawned 1'):
        a = console(ln)
        if a:
            ans.append('%s: "%s"' % (ln.split()[0].split('.')[-1], a))
    a1 = console('Object.create %s' % sp)
    a2 = console('Object.absolutePosition %.2f/%.2f/%.2f' % (spot[0], spot[1], spot[2]))
    a3 = console('Object.rotation %.1f/0/0' % yaw)
    a4 = console('Object.layer 1')
    a5 = console('Object.team %d' % team)
    for nm, a in (('create', a1), ('position', a2), ('rotation', a3), ('layer', a4), ('team', a5)):
        if a and not (nm == 'create' and a.lower().startswith('id')):
            ans.append('%s: "%s"' % (nm, a))
    log('%s: spawner %s for %s at %s facing %.0f, team %d%s' % (what, sp, obj_tpl, pos_text(spot), yaw, team,
        (ans and ' - answers: ' + '; '.join(ans)) or ''))
    later(float(LOCK_AFTER), lock_spawner, (sp, what))
    return sp, ans

def lock_spawner(data):
    sp, what = data
    a0 = console('ObjectTemplate.activeSafe ObjectSpawner %s' % sp)
    a1 = console('ObjectTemplate.minSpawnDelay %d' % int(SPAWNER_LOCK))
    a2 = console('ObjectTemplate.maxSpawnDelay %d' % int(SPAWNER_LOCK))
    log('%s: spawner %s locked (delay %d s: no second one)%s' % (what, sp, int(SPAWNER_LOCK),
        ((a0 or a1 or a2) and ' - answers "%s" "%s" "%s"' % (a0, a1, a2)) or ''))

def sink_spawner(data):
    sp, what = data
    try:
        objs = bf2.objectManager.getObjectsOfTemplate(sp)
    except:
        objs = []
    n = 0
    for o in objs:
        q = pos(o)
        if q is None:
            continue
        try:
            o.setPosition((q[0], -1000.0, q[2]))
            n = n + 1
        except:
            log('%s: spawner %s could not be moved: %s' % (what, sp, err_text()))
    log('%s: spawner %s put 1000 m under the map (%d object(s))' % (what, sp, n))

# ------------------------------------------------------------------ !sup
def cmd_sup(p):
    st = ps(p)
    t = now()
    if t - st['sup'] < float(SUP_EVERY):
        tell(p, 'one crate every %.0f s' % float(SUP_EVERY))
        return
    q, yaw = feet_and_facing(p)
    if q is None:
        return
    st['sup'] = t
    f = ahead_of(q, yaw, float(SUP_AHEAD))
    spot = (f[0], q[1] - 1.0 + 0.3, f[2])         # as fldm: his position is ~1 m over his feet
    high = (spot[0], spot[1] + float(SUP_UP), spot[2])
    team = team_of(p)
    what = 'crate for %s' % name_of(p)
    sp, ans = make_spawner(CRATE, high, yaw, team, what)
    tell(p, 'a supply crate comes down %.0f m in front of you' % float(SUP_AHEAD))
    later(float(CHECK_AFTER), check_crate, (p, spot, high, what, t))
    if float(SUP_SINK_AFTER) > 0:
        later(float(SUP_SINK_AFTER), sink_spawner, (sp, what))

def check_crate(data):
    p, spot, high, what, t0 = data
    try:
        objs = bf2.objectManager.getObjectsOfTemplate(CRATE)
    except:
        log('%s: the crates cannot be listed: %s' % (what, err_text()))
        return
    best = None
    for o in objs:
        q = pos(o)
        if q is None:
            continue
        d = hdist(q, high)
        if d <= 3.0 and spot[1] - 3.0 <= q[1] <= high[1] + 3.0:
            if best is None or d < best[0]:
                best = (d, q)
    if best is not None:
        log('%s: crate there %.1f s after it was asked for, at %s (%.1f m over its spot)' % (what, now() - t0,
            pos_text(best[1]), best[1][1] - spot[1]))
    else:
        log('%s: NO crate near %s %.1f s after it was asked for (%d crates on the map)' % (what, pos_text(spot),
            now() - t0, len(objs)))
        tell(p, 'no crate came - see %s' % LOG_FILE)

# ------------------------------------------------------------------ !respawn
def sv_read():
    a = console('sv.spawnTime')
    w = a.split()
    if not w or bad_answer(a):
        return None
    v = to_float(w[0], None)
    return v

def num_text(v):
    if v is None:
        return '?'
    if abs(v - int(v)) < 0.001:
        return '%d' % int(v)
    return '%.1f' % v

def cmd_respawn(p, arg):
    cur = sv_read()
    a = str(arg).strip().lower()
    if not a:
        if S['sv_old'] is not None:
            tell(p, 'respawn time %s s for everybody (the server had %s s)' % (num_text(cur), num_text(S['sv_old'])))
        else:
            tell(p, 'respawn time %s s for everybody' % num_text(cur))
        return
    if a in ('default', 'reset', 'back'):
        if S['sv_old'] is None:
            tell(p, 'not changed - it is the server\'s own %s s' % num_text(cur))
            return
        v = S['sv_old']
    else:
        v = to_float(a, None)
        if v is None or v < 0 or v > float(RESPAWN_MAX):
            tell(p, "'!respawn <0-%d>' or '!respawn default'" % int(RESPAWN_MAX))
            return
        v = float(int(v + 0.5))       # whole seconds
    if S['sv_old'] is None and cur is not None:
        S['sv_old'] = cur
    ans = console('sv.spawnTime %s' % num_text(v))
    back = sv_read()
    S['sv_now'] = back
    log('respawn time set by %s: %s -> %s (answer "%s", reads %s; the server had %s)' % (name_of(p), num_text(cur),
        num_text(v), ans, num_text(back), num_text(S['sv_old'])))
    if back is None or abs(back - v) > 0.01:
        tell(p, 'the server did not take it: sv.spawnTime reads %s (see %s)' % (num_text(back), LOG_FILE))
        return
    if a in ('default', 'reset', 'back'):
        say_all('respawn time back to the server\'s %s s (by %s)' % (num_text(v), name_of(p)))
        S['sv_old'] = None
    else:
        say_all('respawn time now %s s for everybody, from the next death (was %s s; by %s)' % (num_text(v),
                num_text(cur), name_of(p)))

# ------------------------------------------------------------------ !veh
def vehicle_table():
    return pairs(VEHICLES)

def vehicles_here():
    # [(short, template)] the server has on this map - checked once a round
    m = map_name()
    if S['veh_ok'] is not None and S['map'] == m:
        return S['veh_ok']
    S['map'] = m
    ok = []
    for short, t in vehicle_table():
        a = console('ObjectTemplate.activeSafe %s %s' % (VEH_TYPE, t))
        if not bad_answer(a):
            ok.append((short, t))
    how = 'the server has %d of %d' % (len(ok), len(vehicle_table()))
    if not ok:
        for mp, names in pairs(KNOWN_MAPS):
            if m.lower().find(mp) >= 0:
                want = words(names, ' ')
                for short, t in vehicle_table():
                    if short in want:
                        ok.append((short, t))
                how = 'the check found none: the built-in list of %s' % mp
    S['veh_ok'] = ok
    S['veh_how'] = how
    shorts = []
    for short, t in ok:
        shorts.append(short)
    log('vehicles on %s: %s (%s)' % (m, ', '.join(shorts) or 'none', how))
    return ok

def ahead_for(t):
    low = t.lower()
    best = None
    for k, v in pairs(AHEAD):
        if low.startswith(k) or low.find('_' + k) >= 0 or low.find(k + '_') >= 0:
            if best is None or len(k) > best[0]:
                best = (len(k), to_float(v, float(AHEAD_DEFAULT)))
    if best is None:
        return float(AHEAD_DEFAULT)
    return best[1]

def cmd_veh(p, arg):
    ok = vehicles_here()
    a = key_of(arg)
    if not a:
        shorts = []
        for short, t in ok:
            shorts.append(short)
        if not shorts:
            tell(p, 'no vehicle of this map found - see %s' % LOG_FILE)
        else:
            tell(p, "'!veh <name>' - on this map: %s" % ', '.join(shorts))
        return
    found = None
    for short, t in ok:
        if a == key_of(short) or a == key_of(t):
            found = (short, t)
    if found is None:
        for short, t in vehicle_table():
            if a == key_of(short) or a == key_of(t):
                tell(p, '%s is not on this map' % short)
                return
        tell(p, "no vehicle '%s' - '!veh' lists them" % arg)
        return
    st = ps(p)
    tn = now()
    if tn - st['veh'] < float(VEH_EVERY):
        tell(p, 'one vehicle every %.0f s' % float(VEH_EVERY))
        return
    q, yaw = feet_and_facing(p)
    if q is None:
        return
    st['veh'] = tn
    short, t = found
    d = ahead_for(t)
    f = ahead_of(q, yaw, d)
    spot = (f[0], q[1] - 1.0 + float(VEH_UP), f[2])
    what = '%s for %s' % (short, name_of(p))
    sp, ans = make_spawner(t, spot, yaw, team_of(p), what)
    S['spawned'].append((tn, t.lower(), spot, name_of(p), short))
    del S['spawned'][:-50]
    tell(p, 'a %s %.0f m in front of you' % (short, d))

def on_enter(player, vehicle=None, *rest):
    # the first time somebody gets into a spawned vehicle: it is there (the module never lists vehicles itself)
    if not S['on'] or vehicle is None:
        return
    try:
        top = vehicle
        k = 0
        while k < 10:
            try:
                par = top.getParent()
            except:
                par = None
            if par is None:
                break
            top = par
            k = k + 1
        t = tpl(top).lower()
        q = pos(top)
        keep = []
        for row in S['spawned']:
            t0, vt, spot, who, short = row
            if vt == t and q is not None and hdist(q, spot) < 30.0 and now() - t0 < 900.0:
                log('%s (spawned for %s %.0f s ago at %s) is in the game: %s got into it at %s' % (short, who,
                    now() - t0, pos_text(spot), name_of(player), pos_text(q)))
                continue
            keep.append(row)
        S['spawned'] = keep
    except:
        log('enter: ' + err_text())

# ------------------------------------------------------------------ !tp
def flags_here():
    # [(key, label, position, template, cp)] of this map's flags (the game's control points), sorted by label
    try:
        cps = bf2.objectManager.getObjectsOfType(CP_TYPE)
    except:
        log('flags cannot be listed: ' + err_text())
        return []
    names = {}
    for k, v in pairs(FLAG_NAMES):
        names[key_of(k)] = v
    out = []
    for cp in cps:
        q = pos(cp)
        if q is None:
            continue
        t = tpl(cp)
        parts = words(t, '_')
        rest = []
        k = len(parts) - 1
        while k >= 0 and not parts[k].isdigit():
            rest.insert(0, parts[k])
            k = k - 1
        if not rest or k < 0:
            rest = parts[-1:]
        key = key_of(''.join(rest))
        if not key:
            continue
        label = names.get(key)
        if label is None:
            label = ' '.join(rest)
            label = label[:1].upper() + label[1:]
        out.append((label.lower(), key, len(out), label, q, t, cp))
    out.sort()
    res = []
    for row in out:
        res.append((row[1], row[3], row[4], row[5], row[6]))
    return res

def flag_words(fl):
    aliases = {}
    for k, v in pairs(FLAG_ALIASES):
        aliases[key_of(v)] = k
    out = []
    for row in fl:
        out.append(aliases.get(row[0]) or row[1].lower())
    return out

def find_flag(fl, arg):
    # the row of flags_here() that arg names (key, alias, label or template), or None
    a = key_of(arg)
    for k, v in pairs(FLAG_ALIASES):
        if a == key_of(k):
            a = key_of(v)
    found = None
    for row in fl:
        if a == row[0] or a == key_of(row[1]) or a == key_of(row[3]):
            found = row
    return found

def cmd_tp(p, arg):
    fl = flags_here()
    if not fl:
        tell(p, 'no flags on this map')
        return
    a = key_of(arg)
    if not a:
        tell(p, "'!tp <flag>': %s" % ', '.join(flag_words(fl)))
        return
    found = find_flag(fl, arg)
    if found is None:
        tell(p, "no flag '%s' - flags: %s" % (arg, ', '.join(flag_words(fl))))
        return
    me, yaw = feet_and_facing(p)
    if me is None:
        return
    key, label, cq = found[:3]
    d = hdist(me, cq)
    x = cq[0]
    z = cq[2]
    if d > 0.01:
        x = cq[0] + (me[0] - cq[0]) / d * float(TP_OFFSET)
        z = cq[2] + (me[2] - cq[2]) / d * float(TP_OFFSET)
    go_to(p, (x, cq[1] + float(SOLDIER_UP), z, yaw), label)
    tell(p, 'to %s (%.0f m)' % (label, d))

def go_to(p, pt, label='', quiet=0):
    # as jumptest / fldm: straight up SKY m over the higher of the two places, across, down - MOVE_STEP s apart
    s = soldier_of(p)
    if s is None:
        return 0
    q = pos(s)
    x, y, z, yaw = pt
    target = (x, y + float(TP_UP), z)
    st = ps(p)
    st['moves'] = st.get('moves', 0) + 1
    n = st['moves']
    if q is None or (hdist(q, target) < float(DIRECT_NEAR) and abs(q[1] - target[1]) < 1.0):
        steps = [target]
    else:
        sky = max(q[1], target[1]) + float(SKY)
        steps = [(q[0], sky, q[2]), (x, sky, z), target]
    log('%s: move #%d to "%s" %s from %s in %d step(s)' % (name_of(p), n, label, pos_text(target), pos_text(q),
        len(steps)))
    k = 0
    for xyz in steps:
        if k == 0:
            move_step((p, xyz, yaw, n, k == len(steps) - 1))
        else:
            later(k * float(MOVE_STEP), move_step, (p, xyz, yaw, n, k == len(steps) - 1))
        k = k + 1
    later((len(steps) - 1) * float(MOVE_STEP) + float(ARRIVE_CHECK), arrive_check, (p, target, yaw, n, label, 0,
          quiet))
    return 1

def move_step(data):
    p, xyz, yaw, n, last = data
    st = ps(p)
    if st.get('moves') != n or not alive(p):
        return
    inv, v = in_vehicle(p)
    if inv:
        return
    s = soldier_of(p)
    try:
        s.setPosition(xyz)
    except:
        log('setPosition on %s failed: %s' % (name_of(p), err_text()))
        return
    if last:
        try:
            s.setRotation((yaw, 0.0, 0.0))
        except:
            pass

def arrive_check(data):
    p, target, yaw, n, label, tries, quiet = data
    st = ps(p)
    if st.get('moves') != n or not alive(p):
        return
    q = pos(soldier_of(p))
    if q is None:
        return
    d = dist3(q, target)
    if d <= float(TP_OK):
        log('%s: move #%d to "%s" took (%.1f m off)' % (name_of(p), n, label, d))
        return
    log('%s: move #%d to "%s" did not take: at %s, %.1f m off (try %d)' % (name_of(p), n, label, pos_text(q), d,
        tries + 1))
    if tries == 0:
        move_step((p, target, yaw, n, 1))
        later(float(ARRIVE_CHECK), arrive_check, (p, target, yaw, n, label, 1, quiet))
    elif not quiet:
        tell(p, 'could not get to %s (stopped %.0f m away)' % (label, d))

# ------------------------------------------------------------------ !bring
BRING_WORDS = ('', 'all', 'bots', 'people', 'team', 'enemy')

def nick_of(name):
    # the nick without a clan tag before it ('=FL= Sagara' -> 'Sagara')
    w = words(name, ' ')
    if not w:
        return name
    return w[-1]

def nick_match(name, key):
    # key (lower, no spaces) starts his nick or his whole name without spaces
    return nick_of(name).lower().startswith(key) or name.lower().replace(' ', '').startswith(key)

def is_fixed_gun(t):
    low = t.lower()
    for k in words(FIXED_GUNS, ','):
        if low.find(k.lower()) >= 0:
            return 1
    return 0

def rank_spot(me, yaw, i, n, ahead, gap, per_row, row_gap):
    # the i-th of n places in ranks in front of me: (x, z); ranks of per_row, centred on my line of sight
    row = i // per_row
    col = i % per_row
    in_row = min(per_row, n - row * per_row)
    side = (col - (in_row - 1) / 2.0) * gap
    dist = ahead + row * row_gap
    a = float(yaw) * PI / 180.0
    fx = sin_(a)
    fz = cos_(a)
    rx = cos_(a)
    rz = -sin_(a)
    return (me[0] + fx * dist + rx * side, me[2] + fz * dist + rz * side)

def pick_players(p, arg):
    # (players, what) for '!bring <arg>'; None after telling him why not
    a = str(arg).strip().lower()
    try:
        L = bf2.playerManager.getPlayers()
    except:
        L = []
    mine = team_of(p)
    me = name_of(p)
    if a in BRING_WORDS:
        out = []
        for q in L:
            if name_of(q) == me:
                continue
            bot = is_bot(q)
            if a == 'bots' and not bot:
                continue
            if a == 'people' and bot:
                continue
            if a == 'team' and team_of(q) != mine:
                continue
            if a == 'enemy' and team_of(q) == mine:
                continue
            out.append(q)
        what = {'': 'everybody', 'all': 'everybody', 'bots': 'the bots', 'people': 'the people',
                'team': 'his side', 'enemy': 'the other side'}[a]
        return out, what
    key = a.replace(' ', '')
    if len(key) < int(NICK_MIN):
        tell(p, "'!bring <first %d+ letters of a nick>' or '!bring [bots|people|team|enemy]'" % int(NICK_MIN))
        return None, None
    found = []
    for q in L:
        n = name_of(q)
        if n == me:
            continue
        if nick_match(n, key):
            found.append(q)
    if not found:
        tell(p, "no player whose nick starts with '%s'" % arg)
        return None, None
    if len(found) > 1:
        names = []
        for q in found:
            names.append(name_of(q))
        tell(p, "several: %s - type more letters" % ', '.join(names))
        return None, None
    q = found[0]
    if not alive(q):
        tell(p, '%s is dead' % name_of(q))
        return None, None
    return found, name_of(q)

def cmd_bring(p, arg):
    st = ps(p)
    t = now()
    if t - st['bring'] < float(BRING_EVERY):
        tell(p, "one '!bring' every %.0f s" % float(BRING_EVERY))
        return
    L, what = pick_players(p, arg)
    if L is None:
        return
    me, yaw = feet_and_facing(p)
    if me is None:
        return
    st['bring'] = t
    soldiers = []
    vehicles = []          # [top, [players]]
    guns = []
    dead = 0
    for q in L:
        if not alive(q):
            dead = dead + 1
            continue
        inv, v = in_vehicle(q)
        if not inv:
            soldiers.append(q)
            continue
        top = top_of(v)
        if is_fixed_gun(tpl(top)):
            guns.append(q)
            continue
        hit = None
        for row in vehicles:
            if row[0] is top:
                hit = row
        if hit is None:
            vehicles.append([top, [q]])
        else:
            hit[1].append(q)
    back = yaw + 180.0
    if back >= 360.0:
        back = back - 360.0
    k = 0
    bots = 0
    for q in soldiers:
        x, z = rank_spot(me, yaw, k, len(soldiers), float(BRING_AHEAD), float(BRING_GAP), int(BRING_ROW),
                         float(BRING_ROW_GAP))
        go_to(q, (x, me[1], z, back), name_of(p), 1)
        if is_bot(q):
            bots = bots + 1
        k = k + 1
    k = 0
    moved_v = 0
    for top, crew in vehicles:
        x, z = rank_spot(me, yaw, k, len(vehicles), float(VEH_BRING_AHEAD), float(VEH_BRING_GAP),
                         int(VEH_BRING_ROW), float(VEH_BRING_ROW_GAP))
        k = k + 1
        y = me[1] - float(SOLDIER_UP) + float(VEH_BRING_UP)
        names = []
        for q in crew:
            names.append(name_of(q))
            if is_bot(q):
                bots = bots + 1
        try:
            top.setPosition((x, y, z))
            try:
                top.setRotation((back, 0.0, 0.0))
            except:
                pass
            moved_v = moved_v + 1
            log('bring: %s with %s moved to %s' % (tpl(top), ', '.join(names), pos_text((x, y, z))))
        except:
            log('bring: %s with %s could not be moved: %s' % (tpl(top), ', '.join(names), err_text()))
    crew_n = 0
    for top, crew in vehicles:
        crew_n = crew_n + len(crew)
    total = len(soldiers) + crew_n
    gun_names = []
    for q in guns:
        gun_names.append(name_of(q))
    log('%s: bring %s ("%s"): %d soldiers, %d vehicles with %d in them, left on guns: %s, dead: %d' % (name_of(p),
        what, arg, len(soldiers), len(vehicles), crew_n, ', '.join(gun_names) or '-', dead))
    if total == 0:
        if guns:
            tell(p, 'nobody to bring: %s on a fixed gun' % ', '.join(gun_names))
        elif dead:
            tell(p, 'nobody to bring: dead')
        else:
            tell(p, 'nobody to bring')
        return
    if len(L) == 1 and total == 1:
        line = '%s brought %s in front of him' % (name_of(p), what)
        if vehicles:
            line = line + ' (with his %s)' % tpl(vehicles[0][0])
        say_all(line)
        return
    extra = ''
    if vehicles:
        extra = '; %d vehicle(s) with their crew' % moved_v
    if guns:
        extra = extra + '; left on fixed guns: %d' % len(guns)
    say_all('%s brought %s: %d (%d bots, %d people)%s' % (name_of(p), what, total, bots, total - bots, extra))

# ------------------------------------------------------------------ !god
def lname(p):
    return name_of(p).lower()

def god_state(p):
    st = ps(p)
    if 'god_log' not in st:
        st['god_log'] = 0        # damage lines this round
        st['set_ok'] = 0         # a set this life read back GOD_HP
        st['full'] = None        # way C: what a set reads back
        st['seated_told'] = 0
        st['spawn_t'] = None     # his last spawn (way B: did it come after his template was raised?)
    return st

def way_text():
    w = S['way']
    if w is None:
        return 'not tried yet (when an immortal player is first on foot)'
    if w == 'A':
        return 'A (%d health only for them)' % int(float(GOD_HP))
    if w == 'B':
        return 'B (soldier maximum raised, the others cut back to %s)' % clamp_text()
    if w == 'B?':
        return 'B, waiting for an immortal player to spawn'
    return 'C (only healed to full)'

def clamp_text():
    vals = []
    for row in S['raised'].values():
        v = num_text(to_float(row[1], float(CLAMP_HP)))
        if v not in vals:
            vals.append(v)
    return '/'.join(vals) or num_text(float(CLAMP_HP))

def soldier_names():
    out = []
    for t in words(SOLDIERS, ',') + S['seen']:
        if t.lower() not in [x.lower() for x in out]:
            out.append(t)
    return out

def raise_template(t):
    # way B: the soldier template t gets the maximum GOD_HP (its own kept); 1 if it reads GOD_HP afterwards
    low = t.lower()
    if low in S['noraise']:
        return 0
    a = console('ObjectTemplate.activeSafe %s %s' % (SOLDIER_TYPE, t))
    if a and bad_answer(a):
        S['noraise'][low] = 1
        log('god: soldier template %s: "%s" - not raised' % (t, a))
        return 0
    before = console('ObjectTemplate.armor.maxHitPoints')
    w = before.split()
    if not w or bad_answer(before) or to_float(w[0], None) is None:
        S['noraise'][low] = 1
        log('god: %s armor.maxHitPoints reads "%s" - not raised' % (t, before))
        return 0
    if low not in S['raised']:
        S['raised'][low] = [t, w[0], now()]
    if to_float(w[0], 0.0) >= float(GOD_HP) - 0.5:
        return 1
    console('ObjectTemplate.armor.maxHitPoints %s' % num_text(float(GOD_HP)))
    back = console('ObjectTemplate.armor.maxHitPoints')
    S['raised'][low][2] = now()          # soldiers made from now on have the new maximum
    ok = to_float((back.split() or ['x'])[0], 0.0) >= float(GOD_HP) - 0.5
    log('god: soldier template %s: armor.maxHitPoints %s -> %s, reads "%s" (its own: %s)' % (t, before,
        num_text(float(GOD_HP)), back, S['raised'][low][1]))
    if not ok:
        console('ObjectTemplate.armor.maxHitPoints %s' % S['raised'][low][1])
        del S['raised'][low]
        S['noraise'][low] = 1
    return ok

def raise_all():
    n = 0
    for t in soldier_names():
        n = n + raise_template(t)
    return n

def lower_templates(why):
    # the raised templates get their own maximum back
    n = 0
    for low in list(S['raised'].keys()):
        t, old = S['raised'][low][:2]
        a = console('ObjectTemplate.activeSafe %s %s' % (SOLDIER_TYPE, t))
        if not (a and bad_answer(a)):
            console('ObjectTemplate.armor.maxHitPoints %s' % old)
            n = n + 1
        del S['raised'][low]
    if n:
        log('god: %d soldier template(s) back to their own maximum (%s)' % (n, why))

def own_max(s):
    # the maximum of soldier s as the map made it (way B: his template's own)
    row = S['raised'].get(tpl(s).lower())
    if row is not None:
        return to_float(row[1], float(CLAMP_HP))
    return float(CLAMP_HP)

def set_hp(p, s, v):
    try:
        s.setDamage(float(v))
    except:
        log('setDamage on %s failed: %s' % (name_of(p), err_text()))
        return None
    return health(s)

def on_foot_soldier(p):
    # his soldier when he is alive, not down and on foot; else None
    if not alive(p) or man_down(p):
        return None
    inv, v = in_vehicle(p)
    if inv:
        return None
    return soldier_of(p)

def go_way_b(p, s, why):
    # every soldier template gets the maximum GOD_HP; 'B' when his soldier then takes it, else 'B?' (his next spawn)
    n = raise_all()
    if not n or tpl(s).lower() not in S['raised']:
        go_way_c(p, s, 'his soldier template %s could not be raised' % tpl(s))
        return
    back = set_hp(p, s, GOD_HP)
    if back is not None and back >= float(GOD_HP) - 1.0:
        S['way'] = 'B'
        god_state(p)['set_ok'] = 1
        log('god: way B (%s): %s reads %s after the templates were raised' % (why, name_of(p), num_text(back)))
        say_all("immortality: way B - the soldiers' maximum is raised to %d, the others are kept at %s" %
                (int(float(GOD_HP)), clamp_text()))
    else:
        S['way'] = 'B?'
        log("god: way B? (%s): %d template(s) read %d but %s still reads %s - waiting for an immortal player's "
            "spawn" % (why, n, int(float(GOD_HP)), name_of(p), num_text(back)))
        say_all("immortality: the soldiers' maximum is raised - %s gets %d health from his next spawn" %
                (name_of(p), int(float(GOD_HP))))

def go_way_c(p, s, why):
    S['way'] = 'C'
    clamp_all('way C')
    lower_templates('way C')
    log('god: way C (%s): immortal players are only healed to full' % why)
    say_all('immortality: the game does not take more health (%s) - immortal players are only healed to full every '
            '%s s' % (why, num_text(float(GOD_EVERY))))

def probe(p, s, h):
    back = set_hp(p, s, GOD_HP)
    if back is not None and back >= float(GOD_HP) - 1.0:
        S['way'] = 'A'
        god_state(p)['set_ok'] = 1
        log('god: way A - %s health %s -> set %d, reads %s with the maximum untouched' % (name_of(p), num_text(h),
            int(float(GOD_HP)), num_text(back)))
        say_all('immortality: way A - immortal players have %d health, nobody else is changed' % int(float(GOD_HP)))
        return
    log('god: %s health %s -> set %d, reads %s: the game keeps its maximum' % (name_of(p), num_text(h),
        int(float(GOD_HP)), num_text(back)))
    go_way_b(p, s, 'one soldier cannot go over the maximum')

def keep_god(p):
    s = on_foot_soldier(p)
    st = god_state(p)
    if s is None:
        if alive(p) and not man_down(p) and not st['seated_told']:
            st['seated_told'] = 1
            log('god: %s is in a vehicle - his health is left alone (health %s)' % (name_of(p),
                num_text(health(soldier_of(p)))))
        return
    st['seated_told'] = 0
    h = health(s)
    if h is None or h <= 0:
        return
    w = S['way']
    if w is None:
        probe(p, s, h)
        return
    if w == 'C':
        full = st['full']
        if full is not None and h >= full - 0.5:
            return
        st['full'] = set_hp(p, s, GOD_HP)
        return
    if h >= float(GOD_HP) - 0.5:
        return
    if st['set_ok'] and h <= own_max(s) + 0.5:
        # it held GOD_HP this life and is now at the maximum or under it: the game cut it
        log('god: %s had %d and now reads %s - the game cut it to its maximum' % (name_of(p), int(float(GOD_HP)),
            num_text(h)))
        st['set_ok'] = 0
        if w == 'A':
            go_way_b(p, s, 'way A did not hold')
        else:
            go_way_c(p, s, 'way B did not hold')
        return
    back = set_hp(p, s, GOD_HP)
    if back is None:
        return
    if back < float(GOD_HP) - 1.0:
        if w == 'A':
            go_way_b(p, s, 'way A did not take for %s' % name_of(p))
            return
        # way B: a soldier made before his template was raised keeps the old maximum - wait for his next spawn
        row = S['raised'].get(tpl(s).lower())
        if row is None:
            if raise_template(tpl(s)):
                log('god: %s has a new soldier template %s - raised; his next spawn takes it' % (name_of(p),
                    tpl(s)))
            return
        if st['spawn_t'] is not None and row[2] < st['spawn_t']:
            log('god: %s spawned after %s was raised and still reads %s' % (name_of(p), tpl(s), num_text(back)))
            go_way_c(p, s, 'not even after a spawn')
        return
    if w == 'B?':
        S['way'] = 'B'
        log('god: way B works: %s reads %s after his spawn' % (name_of(p), num_text(back)))
        say_all('immortality: way B works - %s has %d health' % (name_of(p), int(float(GOD_HP))))
    first = not st['set_ok']
    st['set_ok'] = 1
    if first:
        return
    if st['god_log'] < int(GOD_LOG):
        st['god_log'] = st['god_log'] + 1
        log('god: %s took %s - health %s -> %d, reads %s%s' % (name_of(p), num_text(float(GOD_HP) - h), num_text(h),
            int(float(GOD_HP)), num_text(back), (st['god_log'] == int(GOD_LOG) and ' (no more such lines for him '
            'this round)') or ''))

def clamp_one(p):
    # back to his own maximum when he is over it (way B: medics and crates heal up to the raised maximum);
    # 0 when he cannot be looked at now (dead, down, in a vehicle)
    s = on_foot_soldier(p)
    if s is None:
        return 0
    h = health(s)
    m = own_max(s)
    if h is None or h <= m + 0.5:
        return 1
    set_hp(p, s, m)
    S['clamps'] = S['clamps'] + 1
    if S['clamps'] <= 20:
        log('god: %s health %s -> %s (not immortal)%s' % (name_of(p), num_text(h), num_text(m), (S['clamps'] == 20
            and ' (no more such lines)') or ''))
    return 1

def clamp_all(why):
    try:
        L = bf2.playerManager.getPlayers()
    except:
        L = []
    for p in L:
        if lname(p) in S['gods']:
            continue
        if not clamp_one(p) and alive(p):
            S['reset'][lname(p)] = name_of(p)

def god_tick():
    if not S['gods'] and not S['raised'] and not S['reset']:
        return
    try:
        L = bf2.playerManager.getPlayers()
    except:
        return
    for p in L:
        n = lname(p)
        try:
            if n in S['gods']:
                keep_god(p)
            elif n in S['reset']:
                if not alive(p) or clamp_one(p):
                    del S['reset'][n]
            elif S['raised']:
                clamp_one(p)
        except:
            log('god %s: %s' % (name_of(p), err_text()))

def god_off_one(n):
    name = S['gods'][n]
    del S['gods'][n]
    S['reset'][n] = name
    return name

def no_gods_left(why):
    if S['gods']:
        return
    if S['raised']:
        clamp_all(why)
        lower_templates(why)
    if S['way'] in ('B', 'B?'):
        S['way'] = None      # tried again with the next immortal player

def cmd_god(p, arg):
    a = str(arg).strip()
    low = a.lower()
    me = name_of(p)
    if low == 'list':
        names = list(S['gods'].values())
        names.sort()
        tell(p, 'immortal: %s; way %s' % (', '.join(names) or 'nobody', way_text()))
        return
    if low == 'off' or low.startswith('off '):
        rest = a[3:].strip()
        rl = rest.lower().replace(' ', '')
        if not rest:
            if lname(p) not in S['gods']:
                tell(p, 'you are not immortal')
                return
            god_off_one(lname(p))
            say_all('%s is mortal again' % me)
        elif rl == 'all':
            if not S['gods']:
                tell(p, 'nobody is immortal')
                return
            names = []
            for n in list(S['gods'].keys()):
                names.append(god_off_one(n))
            names.sort()
            say_all('nobody is immortal now (by %s): %s' % (me, ', '.join(names)))
        else:
            if len(rl) < int(NICK_MIN):
                tell(p, "'!god off <first %d+ letters of a nick>' or '!god off all'" % int(NICK_MIN))
                return
            found = []
            for n, name in S['gods'].items():
                if nick_match(name, rl):
                    found.append(n)
            if not found:
                tell(p, "nobody immortal whose nick starts with '%s'" % rest)
                return
            if len(found) > 1:
                names = []
                for n in found:
                    names.append(S['gods'][n])
                names.sort()
                tell(p, 'several: %s - type more letters' % ', '.join(names))
                return
            name = god_off_one(found[0])
            say_all('%s is mortal again (by %s)' % (name, me))
        log('god off by %s ("%s"); immortal now: %s' % (me, a, ', '.join(S['gods'].values()) or 'nobody'))
        no_gods_left('nobody immortal')
        god_tick()
        return
    if not a:
        q = p
    else:
        key = low.replace(' ', '')
        if len(key) < int(NICK_MIN):
            tell(p, "'!god' (you), '!god <first %d+ letters of a nick>', '!god off [nick|all]', '!god list'" %
                 int(NICK_MIN))
            return
        try:
            L = bf2.playerManager.getPlayers()
        except:
            L = []
        found = []
        for x in L:
            if nick_match(name_of(x), key):
                found.append(x)
        if not found:
            tell(p, "no player whose nick starts with '%s'" % a)
            return
        if len(found) > 1:
            names = []
            for x in found:
                names.append(name_of(x))
            tell(p, 'several: %s - type more letters' % ', '.join(names))
            return
        q = found[0]
    n = lname(q)
    if n in S['gods']:
        tell(p, '%s is immortal already' % name_of(q))
        return
    S['gods'][n] = name_of(q)
    if n in S['reset']:
        del S['reset'][n]
    st = god_state(q)
    st['set_ok'] = 0
    note = ''
    if not alive(q):
        note = ' - from his next spawn'
    elif in_vehicle(q)[0]:
        note = ' - not while he is in a vehicle'
    by = ''
    if q is not p:
        by = ' (by %s)' % me
    say_all('%s is immortal now%s%s' % (name_of(q), by, note))
    log('god on for %s by %s; immortal now: %s; way %s' % (name_of(q), me, ', '.join(S['gods'].values()),
        way_text()))
    keep_god(q)

def god_spawn(p):
    if lname(p) not in S['gods'] or not S['on']:
        return
    keep_god(p)

# ------------------------------------------------------------------ !flags
def side_name(t):
    try:
        t = int(t)
    except:
        return '?'
    if t in (1, 2):
        try:
            n = str(bf2.gameLogic.getTeamName(t)).strip()
            if n and n.lower() != 'none':
                return n
        except:
            pass
    for k, v in pairs(SIDE_NAMES):
        if k == str(t):
            return v
    return str(t)

def side_of_word(w):
    w = key_of(w)
    if w in ('0', '1', '2'):
        return int(w)
    for k, v in pairs(SIDES):
        if key_of(k) == w:
            try:
                return int(v)
            except:
                return None
    for t in (1, 2):
        if key_of(side_name(t)) == w:
            return t
    return None

def cp_get(cp, name):
    try:
        return cp.cp_getParam(name)
    except:
        return None

def cp_set(cp, name, v):
    try:
        cp.cp_setParam(name, v)
        return 1
    except:
        log('flag: cp_setParam %s %s failed: %s' % (name, v, err_text()))
        return 0

def flag_team(cp):
    try:
        return int(cp_get(cp, 'team'))
    except:
        return None

def is_locked(key):
    if S['lock_keys'].get(key):
        return 1
    return S['lock_all'] and not S['lock_skip'].get(key)

def any_lock():
    return S['lock_all'] or S['lock_keys']

def word_of(row):
    for k, v in pairs(FLAG_ALIASES):
        if key_of(v) == row[0]:
            return k
    return row[1].lower()

def tpl_lock(name, want):
    # a flag template: want 1 - unableToChangeTeam 1 (its own kept); want 0 - its own back. -> what it reads
    low = name.lower()
    a = console('ObjectTemplate.activeSafe %s %s' % (FLAG_TYPE, name))
    if a and bad_answer(a):
        log('flag template %s: "%s" - left alone' % (name, a))
        if not want and low in S['cp_old']:
            del S['cp_old'][low]
        return None
    cur = (console('ObjectTemplate.unableToChangeTeam').split() or ['?'])[0]
    if want:
        if low not in S['cp_old']:
            if cur == '1':
                S['main'][low] = 1
                return '1'
            if cur != '0':
                log('flag template %s: unableToChangeTeam reads "%s" - left alone' % (name, cur))
                return None
            S['cp_old'][low] = [name, cur]
        if cur != '1':
            console('ObjectTemplate.unableToChangeTeam 1')
            cur = (console('ObjectTemplate.unableToChangeTeam').split() or ['?'])[0]
        return cur
    row = S['cp_old'].get(low)
    if row is None:
        return cur
    console('ObjectTemplate.unableToChangeTeam %s' % row[1])
    del S['cp_old'][low]
    return (console('ObjectTemplate.unableToChangeTeam').split() or ['?'])[0]

def hold_speed(rec, quiet=0):
    # a locked flag: a side's flag being lowered is raised again; a neutral one does not move
    cp = rec[0]
    want = rec[3]
    try:
        sp = float(cp_get(cp, 'takeOverChangePerSecond'))
    except:
        return
    fix = None
    if want in (1, 2) and sp < 0:
        fix = float(FLAG_RAISE)
    elif want == 0 and sp != 0:
        fix = 0.0
    if fix is None:
        return
    if cp_set(cp, 'takeOverChangePerSecond', fix):
        rec[5] = rec[5] + 1
        if rec[5] <= 3 and not quiet:
            log('flag %s was moving (%.3f a second) - set to %s' % (rec[2], sp, num_text(fix)))

def apply_locks(why):
    # the locks as wanted on this map's flags -> (flags locked now, flags unlocked now)
    fl = flags_here()
    want = {}
    rows = {}
    for row in fl:
        low = row[3].lower()
        rows.setdefault(low, []).append(row)
        if is_locked(row[0]):
            want[low] = 1
        else:
            want.setdefault(low, 0)
    old_keys = {}
    for rec in S['watch']:
        old_keys[rec[1]] = rec
    watch = []
    locked = []
    unlocked = []
    reads = []
    all_ok = None
    for low, w in want.items():
        if w:
            r = tpl_lock(rows[low][0][3], 1)
            obj = cp_get(rows[low][0][4], 'unableToChangeTeam')
            reads.append('%s: template %s, flag %s' % (rows[low][0][3], r, obj))
            for row in rows[low]:
                rec = old_keys.get(row[0])
                if rec is None or rec[0] is not row[4]:
                    rec = [row[4], row[0], row[1], flag_team(row[4]), 0, 0]
                    if not is_locked(row[0]):
                        log('flag %s shares its template %s with a locked flag: locked too' % (row[1], row[3]))
                watch.append(rec)
                if row[0] not in old_keys:
                    locked.append(row[1])
                hold_speed(rec)
            try:
                ok = int(obj) == 1
            except:
                ok = 0
            if all_ok is None or not ok:
                all_ok = ok
        else:
            if low in S['cp_old']:
                r = tpl_lock(rows[low][0][3], 0)
                reads.append('%s: back to %s' % (rows[low][0][3], r))
            for row in rows[low]:
                if row[0] in old_keys:
                    unlocked.append(row[1])
    S['watch'] = watch
    S['lock_ok'] = all_ok
    log('flags (%s): %d locked%s%s' % (why, len(watch), (locked and ', now: ' + ', '.join(locked)) or '',
        (unlocked and '; unlocked now: ' + ', '.join(unlocked)) or ''))
    if reads:
        log('  unableToChangeTeam: ' + '; '.join(reads))
    return locked, unlocked

def watch_flags():
    n = 0
    for rec in S['watch']:
        cp = rec[0]
        t = flag_team(cp)
        if t is None:
            continue
        n = n + 1
        if rec[3] is None:
            rec[3] = t
        if t != rec[3]:
            if cp_set(cp, 'team', rec[3]) and cp_set(cp, 'flag', rec[3]):
                rec[4] = rec[4] + 1
                if rec[4] <= 3:
                    log('flag %s (locked) went to %s - set back to %s' % (rec[2], side_name(t), side_name(rec[3])))
        hold_speed(rec)
    return n

def set_side(row, t):
    cp = row[4]
    before = flag_team(cp)
    ok = cp_set(cp, 'team', t) and cp_set(cp, 'flag', t)
    if t in (1, 2):
        cp_set(cp, 'takeOverChangePerSecond', float(FLAG_RAISE))
    else:
        cp_set(cp, 'takeOverChangePerSecond', 0.0)
    after = flag_team(cp)
    for rec in S['watch']:
        if rec[0] is cp:
            rec[3] = t
    log('flag %s: side %s -> %s (reads %s)' % (row[1], side_name(before), side_name(t), side_name(after)))
    return ok and after == t

def is_main(row):
    low = row[3].lower()
    if S['main'].get(low):
        return 1
    if low in S['cp_old']:
        return 0
    try:
        return int(cp_get(row[4], 'unableToChangeTeam')) == 1
    except:
        return 0

def flags_text(fl):
    out = []
    for row in fl:
        t = flag_team(row[4])
        x = '%s %s' % (word_of(row), side_name(t))
        if is_locked(row[0]):
            x = x + ' (locked)'
        elif is_main(row):
            x = x + ' (main base)'
        out.append(x)
    return ', '.join(out)

def lock_note():
    if S['lock_ok'] == 0:
        return ' - the game did not take the lock: the script puts them back every %s s' % num_text(float(GOD_EVERY))
    return ''

def cmd_flags(p, arg):
    fl = flags_here()
    if not fl:
        tell(p, 'no flags on this map')
        return
    w = str(arg).split(None, 1)
    sub = ''
    rest = ''
    if w:
        sub = w[0].lower()
    if len(w) > 1:
        rest = w[1].strip()
    me = name_of(p)
    if not sub:
        tell(p, 'flags: %s' % flags_text(fl))
        return
    usage = ("'!flags', '!flags lock|unlock [flag|all]', '!flags us|mec|neutral <flag|all>' - flags: %s" %
             ', '.join(flag_words(fl)))
    allw = key_of(rest) in ('', 'all')
    if sub in ('lock', 'unlock'):
        if allw:
            if sub == 'lock':
                S['lock_all'] = 1
                S['lock_skip'] = {}
                apply_locks('lock all by %s' % me)
                say_all('flags locked: nobody can take them (by %s)%s' % (me, lock_note()))
            else:
                S['lock_all'] = 0
                S['lock_skip'] = {}
                S['lock_keys'] = {}
                apply_locks('unlock all by %s' % me)
                say_all('flags unlocked: they can be taken again (by %s)' % me)
            return
        row = find_flag(fl, rest)
        if row is None:
            tell(p, "no flag '%s' - flags: %s" % (rest, ', '.join(flag_words(fl))))
            return
        key = row[0]
        if sub == 'lock':
            if is_locked(key):
                tell(p, '%s is locked already' % row[1])
                return
            if S['lock_all']:
                if key in S['lock_skip']:
                    del S['lock_skip'][key]
            else:
                S['lock_keys'][key] = 1
            apply_locks('lock %s by %s' % (row[1], me))
            say_all('%s locked: nobody can take it (by %s)%s' % (row[1], me, lock_note()))
        else:
            if not is_locked(key):
                if is_main(row):
                    tell(p, '%s is a main base: the map does not let it be taken' % row[1])
                else:
                    tell(p, '%s is not locked' % row[1])
                return
            if key in S['lock_keys']:
                del S['lock_keys'][key]
            if S['lock_all']:
                S['lock_skip'][key] = 1
            apply_locks('unlock %s by %s' % (row[1], me))
            say_all('%s unlocked: it can be taken again (by %s)' % (row[1], me))
        return
    t = side_of_word(sub)
    if t is None or not rest:
        tell(p, usage)
        return
    if allw:
        done = []
        left = []
        bad = []
        for row in fl:
            if is_main(row):
                left.append(word_of(row))
                continue
            if set_side(row, t):
                done.append(row[1])
            else:
                bad.append(row[1])
        line = 'all flags are %s now (by %s)' % (side_name(t), me)
        if left:
            line = line + ', main bases left: %s' % ', '.join(left)
        if bad:
            line = line + '; could not change: %s (see %s)' % (', '.join(bad), LOG_FILE)
        say_all(line)
        return
    row = find_flag(fl, rest)
    if row is None:
        tell(p, "no flag '%s' - flags: %s" % (rest, ', '.join(flag_words(fl))))
        return
    if set_side(row, t):
        say_all('%s is %s now (by %s)' % (row[1], side_name(t), me))
    else:
        tell(p, '%s could not be changed - see %s' % (row[1], LOG_FILE))

def round_flags(tries):
    if not S['on'] or not any_lock():
        return
    if not flags_here() and tries < 10:
        later(2.0, round_flags, tries + 1)
        return
    S['watch'] = []
    apply_locks('round start')

# ------------------------------------------------------------------ the tick
def tick(data=None):
    if not S['on']:
        return
    try:
        god_tick()
    except:
        log('god: ' + err_text())
    try:
        if S['watch']:
            t = now()
            every = float(FLAG_WATCH)
            if S['lock_ok'] == 0:
                every = 0.0
            if t - S['watch_t'] >= every - 0.001:
                S['watch_t'] = t
                watch_flags()
    except:
        log('flags: ' + err_text())

def on_spawn(player, *rest):
    if not S['on']:
        return
    try:
        if lname(player) in S['gods']:
            st = god_state(player)
            st['set_ok'] = 0
            st['full'] = None
            st['spawn_t'] = now()        # his soldier is made: a template raised from now on is for his next one
            later(float(GOD_AFTER_SPAWN), god_spawn, player)
        s = soldier_of(player)
        t = tpl(s)
        if s is not None and t != '?' and t.lower() not in [x.lower() for x in soldier_names()]:
            S['seen'].append(t)
            log('new soldier template seen: %s' % t)
            if S['way'] in ('B', 'B?'):
                raise_template(t)
    except:
        log('PlayerSpawn: ' + err_text())

# ------------------------------------------------------------------ chat
HELP = ("'!sup' - a supply crate in front of you; '!respawn [s|default]' - the respawn time; '!veh [name]' - a "
        "vehicle of this map in front of you; '!tp [flag]' - to a flag (gas, train, hotel ...); '!bring [bots|"
        "people|team|enemy|<nick>]' - everybody (or them) to you; '!god [nick|off [nick|all]|list]' - immortal; "
        "'!flags [lock|unlock [flag|all]]', '!flags us|mec|neutral <flag|all>' - flags nobody can take, a flag's "
        "side")

COMMANDS = ('!sup', '!respawn', '!veh', '!tp', '!bring', '!god', '!flags', '!tools')

def on_chat(playerId, text, channel=None, flags=None):
    if not S['on']:
        return
    try:
        s = str(text)
    except:
        return
    i = s.find('!')
    if i < 0:
        return
    w = s[i:].split()
    if not w or w[0].lower() not in COMMANDS:
        return
    try:
        p = bf2.playerManager.getPlayerByIndex(int(playerId))
    except:
        p = None
    if p is None:
        return
    if not may_use(name_of(p)):
        log('%s may not use %s (ADMINS)' % (name_of(p), w[0]))
        return
    cmd = w[0].lower()
    arg = ' '.join(w[1:])
    log('%s: "%s"' % (name_of(p), ' '.join(w)))
    try:
        if cmd == '!sup':
            cmd_sup(p)
        elif cmd == '!respawn':
            cmd_respawn(p, arg)
        elif cmd == '!veh':
            cmd_veh(p, arg)
        elif cmd == '!tp':
            cmd_tp(p, arg)
        elif cmd == '!bring':
            cmd_bring(p, arg)
        elif cmd == '!god':
            cmd_god(p, arg)
        elif cmd == '!flags':
            cmd_flags(p, arg)
        else:
            tell(p, HELP)
    except:
        log('command %s: %s' % (cmd, err_text()))
        tell(p, 'the command failed - see %s' % LOG_FILE)

def on_status(status):
    if not S['on']:
        return
    try:
        if status == bf2.GameStatus.Playing:
            S['veh_ok'] = None
            S['spawned'] = []
            log('round on %s' % map_name())
            for st in S['ps'].values():
                if 'god_log' in st:
                    st['god_log'] = 0
            if S['gods']:
                names = list(S['gods'].values())
                names.sort()
                log('immortal: %s; way %s' % (', '.join(names), way_text()))
            S['noraise'] = {}            # another map may have them
            if S['way'] in ('B', 'B?'):
                raise_all()
            S['watch'] = []
            if any_lock():
                later(1.0, round_flags, 0)
    except:
        log('status: ' + err_text())

def fltools_init():
    if S['on']:
        return
    S['on'] = 1
    log('fltools %s loaded on %s (admins: %s) - FOR A TEST SERVER ONLY' % (VERSION, map_name(), ADMINS or 'nobody'))
    for ev, fn in (('ChatMessage', on_chat), ('EnterVehicle', on_enter), ('PlayerSpawn', on_spawn)):
        try:
            host.registerHandler(ev, fn, 1)
        except:
            log('could not register %s: %s' % (ev, err_text()))
    try:
        host.registerGameStatusHandler(on_status)
    except:
        log('could not register the status handler: ' + err_text())
    try:
        t = bf2.Timer(tick, float(GOD_EVERY), 1, None)
        t.setRecurring(float(GOD_EVERY))
        S['tick'] = t
    except:
        log('could not make the timer: ' + err_text())

# ------------------------------------------------------------------ ModManager interface
configDefaults = {}
for _k in ['ADMINS', 'CRATE', 'SUP_AHEAD', 'SUP_UP', 'SUP_SINK_AFTER', 'SUP_EVERY', 'RESPAWN_MAX', 'VEH_UP',
           'VEH_EVERY', 'VEH_TYPE', 'VEHICLES', 'KNOWN_MAPS', 'AHEAD', 'AHEAD_DEFAULT', 'SPAWNER_LOCK', 'LOCK_AFTER',
           'CHECK_AFTER', 'FLAG_ALIASES', 'FLAG_NAMES', 'CP_TYPE', 'TP_OFFSET', 'SOLDIER_UP', 'TP_UP', 'BRING_AHEAD',
           'BRING_GAP', 'BRING_ROW', 'BRING_ROW_GAP', 'VEH_BRING_AHEAD', 'VEH_BRING_GAP', 'VEH_BRING_ROW',
           'VEH_BRING_ROW_GAP', 'VEH_BRING_UP', 'FIXED_GUNS', 'NICK_MIN', 'BRING_EVERY', 'SKY', 'MOVE_STEP',
           'DIRECT_NEAR', 'ARRIVE_CHECK', 'TP_OK', 'GOD_HP', 'GOD_EVERY', 'GOD_AFTER_SPAWN', 'SOLDIER_TYPE',
           'SOLDIERS', 'CLAMP_HP', 'GOD_LOG', 'FLAG_WATCH', 'FLAG_RAISE', 'FLAG_TYPE', 'SIDES', 'SIDE_NAMES', 'TAG',
           'CHAT_MAX', 'LOG_FILE']:
    configDefaults[_k] = globals()[_k]

class FLTools( object ):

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
        for k in ('SUP_AHEAD', 'SUP_UP', 'SUP_SINK_AFTER', 'SUP_EVERY', 'VEH_UP', 'VEH_EVERY', 'AHEAD_DEFAULT',
                  'LOCK_AFTER', 'CHECK_AFTER', 'TP_OFFSET', 'SOLDIER_UP', 'TP_UP', 'BRING_AHEAD', 'BRING_GAP',
                  'BRING_ROW_GAP', 'VEH_BRING_AHEAD', 'VEH_BRING_GAP', 'VEH_BRING_ROW_GAP', 'VEH_BRING_UP', 'BRING_EVERY',
                  'SKY', 'MOVE_STEP', 'DIRECT_NEAR', 'ARRIVE_CHECK', 'TP_OK', 'GOD_HP', 'GOD_EVERY',
                  'GOD_AFTER_SPAWN', 'CLAMP_HP', 'FLAG_WATCH', 'FLAG_RAISE'):
            try:
                g[k] = float(g[k])
            except:
                g[k] = configDefaults[k]
        for k in ('RESPAWN_MAX', 'SPAWNER_LOCK', 'CHAT_MAX', 'BRING_ROW', 'VEH_BRING_ROW', 'NICK_MIN', 'GOD_LOG'):
            try:
                g[k] = int(g[k])
            except:
                g[k] = configDefaults[k]
        self.__state = 1
        fltools_init()
        try:
            self.mm.info( 'fltools %s is running - FOR A TEST SERVER ONLY (see %s)' % ( VERSION, LOG_FILE ) )
        except:
            pass

    def shutdown( self ):
        self.__state = 2
        if S['on']:
            try:
                lower_templates('the module stops')
            except:
                pass
            try:
                for low in list(S['cp_old'].keys()):
                    tpl_lock(S['cp_old'][low][0], 0)
                log('fltools stops: flag templates and soldier templates back as they were')
            except:
                pass
        S['on'] = 0
        for t in S['timers'][:]:
            try:
                t.destroy()
            except:
                pass
        S['timers'] = []
        if S['tick'] is not None:
            try:
                S['tick'].destroy()
            except:
                pass
            S['tick'] = None

    def update( self ):
        pass

def mm_load( modManager ):
    return FLTools( modManager )
