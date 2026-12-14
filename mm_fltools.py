# mm_fltools.py - FL Tools 0.1.0: FOR A TEST SERVER ONLY - test helpers in the chat: a commander's supply crate,
# the respawn time, a vehicle of the map in front of you, a move to a flag.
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
#
# INSTALL (test server only)
#   1. Copy this file to <server folder>/admin/modules/mm_fltools.py
#   2. modmanager.con: modmanager.loadModule "mm_fltools"
#   3. Restart the server; fltools.log (server folder) should say "fltools 0.1.0 loaded".
#   Settings: modmanager.con, mm_fltools.<NAME> <value> (the names below).
#   Note: mm_baseheal with TEST_COMMANDS 1 has a '!tp <point>' of its own (us, usout, mec ...): both answer then.
#
# History
# 0.1.0 (2026-12-14) first version.

__version__ = 0.10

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

__description__ = 'FL Tools v0.1.0 (ModManager module, test servers only)'

import bf2
import host
import sys

VERSION = '0.1.0'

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
TP_UP = 0.3               # m over the pole's foot
SKY = 60.0                # m: a move goes up this much over the higher place, across, then down
MOVE_STEP = 0.1           # s between the steps of a move
DIRECT_NEAR = 3.0         # m: nearer than this (and within 1 m of height) - one straight step
ARRIVE_CHECK = 0.25       # s after the last step: there? (else once more straight)
TP_OK = 2.0               # m: arrived
TAG = '[Tools]'
CHAT_MAX = 170
LOG_FILE = 'fltools.log'
BAD = ['not found', 'unknown', 'error', 'invalid', 'no such', 'could not', 'too few']

S = {'on': 0, 'timers': [], 'ps': {}, 'map': '', 'veh_ok': None, 'veh_how': '', 'flags': None,
     'n': 0,                  # spawner templates made (each '!sup' / '!veh' its own)
     'spawned': [],           # (t, template, spot, name, label) of '!veh'
     'sv_old': None,          # sv.spawnTime before the first change
     'sv_now': None}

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
        st = {'sup': -100.0, 'veh': -100.0, 'moves': 0}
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
    # [(key, label, position)] of this map's flags (the game's control points), sorted by label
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
        out.append((label.lower(), key, label, q, t))
    out.sort()
    res = []
    for row in out:
        res.append((row[1], row[2], row[3], row[4]))
    return res

def flag_words(fl):
    aliases = {}
    for k, v in pairs(FLAG_ALIASES):
        aliases[key_of(v)] = k
    out = []
    for key, label, q, t in fl:
        out.append(aliases.get(key) or label.lower())
    return out

def cmd_tp(p, arg):
    fl = flags_here()
    if not fl:
        tell(p, 'no flags on this map')
        return
    a = key_of(arg)
    if not a:
        tell(p, "'!tp <flag>': %s" % ', '.join(flag_words(fl)))
        return
    for k, v in pairs(FLAG_ALIASES):
        if a == key_of(k):
            a = key_of(v)
    found = None
    for key, label, q, t in fl:
        if a == key or a == key_of(label) or a == key_of(t):
            found = (key, label, q)
    if found is None:
        tell(p, "no flag '%s' - flags: %s" % (arg, ', '.join(flag_words(fl))))
        return
    me, yaw = feet_and_facing(p)
    if me is None:
        return
    key, label, cq = found
    d = hdist(me, cq)
    x = cq[0]
    z = cq[2]
    if d > 0.01:
        x = cq[0] + (me[0] - cq[0]) / d * float(TP_OFFSET)
        z = cq[2] + (me[2] - cq[2]) / d * float(TP_OFFSET)
    go_to(p, (x, cq[1], z, yaw), label)
    tell(p, 'to %s (%.0f m)' % (label, d))

def go_to(p, pt, label=''):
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
    later((len(steps) - 1) * float(MOVE_STEP) + float(ARRIVE_CHECK), arrive_check, (p, target, yaw, n, label, 0))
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
    p, target, yaw, n, label, tries = data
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
        later(float(ARRIVE_CHECK), arrive_check, (p, target, yaw, n, label, 1))
    else:
        tell(p, 'could not get to %s (stopped %.0f m away)' % (label, d))

# ------------------------------------------------------------------ chat
HELP = ("'!sup' - a supply crate in front of you; '!respawn [s|default]' - the respawn time; '!veh [name]' - a "
        "vehicle of this map in front of you; '!tp [flag]' - to a flag (gas, train, hotel ...)")

COMMANDS = ('!sup', '!respawn', '!veh', '!tp', '!tools')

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
    except:
        log('status: ' + err_text())

def fltools_init():
    if S['on']:
        return
    S['on'] = 1
    log('fltools %s loaded on %s (admins: %s) - FOR A TEST SERVER ONLY' % (VERSION, map_name(), ADMINS or 'nobody'))
    for ev, fn in (('ChatMessage', on_chat), ('EnterVehicle', on_enter)):
        try:
            host.registerHandler(ev, fn, 1)
        except:
            log('could not register %s: %s' % (ev, err_text()))
    try:
        host.registerGameStatusHandler(on_status)
    except:
        log('could not register the status handler: ' + err_text())

# ------------------------------------------------------------------ ModManager interface
configDefaults = {}
for _k in ['ADMINS', 'CRATE', 'SUP_AHEAD', 'SUP_UP', 'SUP_SINK_AFTER', 'SUP_EVERY', 'RESPAWN_MAX', 'VEH_UP',
           'VEH_EVERY', 'VEH_TYPE', 'VEHICLES', 'KNOWN_MAPS', 'AHEAD', 'AHEAD_DEFAULT', 'SPAWNER_LOCK', 'LOCK_AFTER',
           'CHECK_AFTER', 'FLAG_ALIASES', 'FLAG_NAMES', 'CP_TYPE', 'TP_OFFSET', 'TP_UP', 'SKY', 'MOVE_STEP',
           'DIRECT_NEAR', 'ARRIVE_CHECK', 'TP_OK', 'TAG', 'CHAT_MAX', 'LOG_FILE']:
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
                  'LOCK_AFTER', 'CHECK_AFTER', 'TP_OFFSET', 'TP_UP', 'SKY', 'MOVE_STEP', 'DIRECT_NEAR', 'ARRIVE_CHECK',
                  'TP_OK'):
            try:
                g[k] = float(g[k])
            except:
                g[k] = configDefaults[k]
        for k in ('RESPAWN_MAX', 'SPAWNER_LOCK', 'CHAT_MAX'):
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
        S['on'] = 0
        for t in S['timers'][:]:
            try:
                t.destroy()
            except:
                pass
        S['timers'] = []

    def update( self ):
        pass

def mm_load( modManager ):
    return FLTools( modManager )
