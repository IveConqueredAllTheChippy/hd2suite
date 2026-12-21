#!/usr/bin/env python3
"""
savemap.py - read a Helldivers 2 profile save (testament_new.sav) and write everything in it as a readable
.md and .html page: the fields hd2suite already edits, the blocks mapped on 2026-12-16, and every byte nobody
has explained yet.

    py -3 savemap.py                       find the saves itself (AppData + Steam Cloud), report each one
    py -3 savemap.py <file.sav> [...]      report these files
    py -3 savemap.py --diff <old.sav> <new.sav>   what changed between two saves, field by field
    py -3 savemap.py --format              the field map alone (no save values): save-format-map.md / .html
    options: --out <folder> (default: reports\\ next to this file)   --show-private (print the session token)

Read only: it opens the saves for reading and never writes to them or near them. Copy the save first if the
game is running. Needs testament.py (container) and data/savemap_names.json;
without the names file it still works, with ids only.
"""
import datetime, glob, html, json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import testament as T

WAR_START = 1706040313          # galactic war 801 start, 2024-01-23 20:05:13 UTC (the game's "war time" epoch)

# ---------------------------------------------------------------- names
N = {'ids': {}, 'kinds': {}, 'vo_lines': {}, 'weapon_entities': {}, 'vehicles': {'skins': {}, 'slots': {}}}
_np = os.path.join(HERE, 'data', 'savemap_names.json')
if not os.path.exists(_np): _np = os.path.join(HERE, 'savemap_names.json')
if os.path.exists(_np):
    with open(_np, encoding='utf-8') as fh: N.update(json.load(fh))


def name(i):
    if i == 0: return 'empty'
    if i == 0xffffffff: return '-1 (none)'
    s = N['ids'].get(str(i)); k = N['kinds'].get(str(i))
    if s and k and k.lower() not in s.lower(): return '%s [%s]' % (s, k)
    if s: return s
    if k: return '(unnamed %s)' % k
    return '(unknown id)'


def utc(t): return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime('%Y-%m-%d %H:%M UTC')

# ---------------------------------------------------------------- the layout (body version 0x107)
# status: known = hd2suite 0.3.2 already uses it; new = mapped 2026-12-16 with evidence;
#         guess = what it holds is clear, what it means is inferred; unknown = only its shape is known
U32, U16, U8, F32, F64, U64 = 'u32', 'u16', 'u8', 'f32', 'f64', 'u64'


def u(b, o, t):
    return struct.unpack_from({'u32': '<I', 'u16': '<H', 'u8': '<B', 'f32': '<f', 'f64': '<d', 'u64': '<Q'}[t], b, o)[0]


def show_id(b, o): v = u(b, o, U32); return '%d  %s' % (v, name(v))


def id_list(b, o, cap, step=4):
    out = []
    for k in range(cap):
        v = u(b, o + k * step, U32)
        if v: out.append((k, v, name(v)))
    return out


FIELDS = []  # (offset, size, status, title, meaning, renderer)
def F(off, size, status, title, meaning, render=None): FIELDS.append((off, size, status, title, meaning, render))


def r_u32(b, o): return str(u(b, o, U32))
def r_hex(b, o, n): return b[o:o + n].hex(' ')

F(0, 4, 'known', 'Body version', '0x107 since Nov 2026 (0x100 June 2026, 0xFE 2025). Older versions have no field at 4, so everything up to the slot block sits 4 bytes earlier.',
  lambda b, o: hex(u(b, o, U32)))
F(4, 4, 'guess', 'Layout id', 'Same value (0x57e387b6) in every 0x107 file, local or cloud, fresh or old: most likely a hash of the struct layout that the game checks with the version. Not a name hash we know.',
  lambda b, o: '0x%08x' % u(b, o, U32))
F(8, 4, 'known', 'Body length', 'Bytes in the body (572092 for 0x107).', r_u32)
F(12, 4, 'known', 'Body hash', 'Low 32 bits of MurmurHash64A (seed 0) over the body with this field zeroed. Wrong hash = profile wiped.', lambda b, o: '0x%08x (%s)' % (u(b, o, U32), 'valid' if T.body_hash_ok(b) else 'WRONG'))
F(16, 1, 'unknown', 'Flag byte', 'Always 1 so far. It is what makes every later field sit at an odd offset (the struct is packed).', lambda b, o: str(b[o]))
F(17, 4, 'known', 'Primary weapon', 'LoadoutEntryComponent id.', show_id)
F(21, 4, 'known', 'Secondary weapon', '', show_id)
F(25, 4, 'known', 'Grenade', '', show_id)
for k in range(4):
    F(29 + 8 * k, 4, 'known', 'Stratagem %d' % (k + 1), '', show_id)
    F(33 + 8 * k, 4, 'known', 'Stratagem %d uses left' % (k + 1), 'Eagles: uses left; 0xFFFFFFFF for the rest.', lambda b, o: str(u(b, o, U32)) if u(b, o, U32) != 0xffffffff else '-1 (not limited)')
F(61, 224, 'unknown', 'Reserved after the loadout', '224 bytes, zero in every file seen (rich, fresh, in-mission). Room for 28 more stratagem pairs, or a second loadout; nothing writes it today.', None)
for off, t in ((285, 'Body type'), (289, 'Helmet'), (293, 'Cape'), (297, 'Armor'), (301, 'Booster'), (305, 'Voice'), (309, 'Victory pose'), (313, 'Player card')):
    F(off, 4, 'known', t, 'Equipped. Kit ids are thin hashes of the kit name (for example "armor_warbond_spec_ops_2"): new 2026-12-16.' if t in ('Helmet', 'Cape', 'Armor') else 'Equipped.', show_id)
F(317, 4, 'unknown', 'Slot between card and title', 'Zero in every file. Probably a cosmetic slot the game does not use yet (or the emote slot of an older design).', show_id)
F(321, 4, 'known', 'Title', 'Equipped.', show_id)
F(325, 2604, 'unknown', 'Zero gap after the slots', 'Zero in every file.', None)
F(2929, 4, 'unknown', 'Flag before the item lists', '1 in every file, even fresh ones.', r_u32)


def r_list(b, o, cap, step=4):
    L = id_list(b, o, cap, step)
    if not L: return 'empty'
    return L


SEEN = (' Evidence 2026-11-10: picking one new player card added 37 card ids at once (every card shown in the menu),'
        ' and picking a victory pose added 5 poses. So these are "seen in the menu" lists (the NEW badge), not ownership'
        ' and not only what was equipped; owned items never opened in a menu are missing. hd2suite reads them as usage'
        ' history for its "(!)" mark.')
F(2933, 2048, 'new', 'Cosmetics seen list (512 slots)', 'Armour, helmets, capes, body types, voices, victory poses, player cards and titles, in the order the player first saw them in the customisation menus.' + SEEN, lambda b, o: r_list(b, o, 512))
F(4981, 2048, 'new', 'Weapons seen list (512 slots)', 'Primaries, secondaries and grenades, same rule (first-seen order).', lambda b, o: r_list(b, o, 512))
F(7029, 512, 'new', 'Stratagems seen list (128 slots)', 'Stratagems, same rule.', lambda b, o: r_list(b, o, 128))
F(7541, 512, 'new', 'Emotes and boosters seen list (128 slots)', 'Emotes, victory poses shown in the emote menu, and boosters, same rule. Assigning 8 emotes on 2026-11-10 appended the emotes viewed.', lambda b, o: r_list(b, o, 128))


def r_pairs(b, o):
    out = []
    for k in range(64):
        i, c = struct.unpack_from('<II', b, o + 8 * k)
        if i: out.append((k, i, '%s, count %d' % (name(i), c)))
    return out or 'empty'
F(8053, 512, 'guess', 'Id -> counter table (64 pairs)', '{u32 id, u32 count}. A handful of pairs on a played profile, fewer on a fresh one. Counts are mostly 3 (a few larger): the shape of "hint shown N times, stop at 3" or "seen N times" counters. None of the ids is a known item, string or name hash yet: name-guesser targets.', r_pairs)
F(8565, 1, 'unknown', 'Byte before the war id', '', lambda b, o: str(b[o]))
F(8566, 4, 'unknown', 'Value next to the war id', 'Non-zero on a played profile, 0 on fresh ones. Same in every save of a profile.', lambda b, o: '0x%08x' % u(b, o, U32))
F(8570, 2, 'new', 'War id', '801 = the galactic war the game has run since launch (0x0321). In every file.', lambda b, o: str(u(b, o, U16)))
F(10626, 4, 'guess', 'War-time stamp', 'Seconds since the war started (2024-01-23 20:05 UTC). It did not move over a month of saves. Probably when this profile first joined / was set up for the current war season.',
  lambda b, o: '%d s = %s' % (u(b, o, U32), utc(WAR_START + u(b, o, U32))) if u(b, o, U32) else '0')
F(10630, 4, 'unknown', 'Zero', '', r_u32)
F(10634, 4, 'guess', 'Ring size', '10 in every file: the size of the list after it.', r_u32)
F(10638, 1, 'unknown', 'Ring flag', '1 in every file.', lambda b, o: str(b[o]))
F(10639, 40, 'guess', 'Recent server ids (ring of 10)', 'Ten u32 values close together (about 1501027 to 1501113), newest first and replaced one by one. They are not items, strings or times. The likely reading is ids of server messages the player has seen (dispatches / news feed or orders); check against the live API before relying on it.',
  lambda b, o: [(k, u(b, o + 4 * k, U32), '') for k in range(10) if u(b, o + 4 * k, U32)] or 'empty')
F(10679, 8192, 'unknown', 'Zero gap', 'Zero in every file.', None)
F(18871, 16, 'guess', 'Four weights', 'Four floats that always add up to 1 (for example 0.03 / 0.97 / 0 / 0, or 0 / 0 / 1 / 0); change at every write. A blend between four states: the ship scene / lighting state is the best guess.', lambda b, o: ' / '.join('%.3f' % u(b, o + 4 * k, F32) for k in range(4)))
F(18887, 8, 'unknown', 'Counter', 'Changes at every write and does not only grow (large and small values on the same profile). Maybe seconds spent in the current screen or session.', lambda b, o: str(u(b, o, U64)))
F(18895, 8, 'unknown', 'Constant hash', '0xfb0ef49f912d1756 in every file. A 64-bit name hash we cannot name yet (not a file name in our lists).', lambda b, o: '0x%016x' % u(b, o, U64))
F(18903, 16, 'guess', 'Constant rotation', 'A unit quaternion (0.259, -0.284, -0.080, -0.920), the same in every file: a stored camera or ship orientation.', lambda b, o: ', '.join('%.3f' % u(b, o + 4 * k, F32) for k in range(4)))
F(18919, 8, 'new', 'War time at last save', 'f64 seconds since the war started. Matches the file time of every sample to within the copy delay.', lambda b, o: '%.0f s = %s' % (u(b, o, F64), utc(WAR_START + u(b, o, F64))))
F(18927, 535056, 'unknown', 'Big zero area (523 KB)', 'Zero in every file ever seen: fixed-size arrays that nothing fills today (or fills only in situations we never saved in). The tool lists any non-zero byte here.', None)


def r_vo(b, o):
    out = []
    for k in range(512):
        i, v, t, z = struct.unpack_from('<IIII', b, o + 10 + 16 * k)
        if i or v or t:
            line = N['vo_lines'].get(str(i)) or name(i)
            out.append((k, i, '%s | value %d%s | "%s"' % ('voice line' if str(i) in N['vo_lines'] else 'id', v, (' | ' + utc(t)) if t > 1.6e9 else '', line[:90])))
    return out or 'empty'
F(553983, 6, 'unknown', 'VO block header', 'u16, differs between profiles; then u16 1, u8 0, u8 1.', lambda b, o: r_hex(b, o, 6))
F(553989, 4, 'new', 'Ship voice lines: count', '', r_u32)
F(553993, 8192, 'new', 'Ship voice lines heard (512 x 16 bytes)', '{u32 subtitle string id, u32 value, u32 unix time or 0, u32 0}. The ids are ship voice-over lines ("The Super Destroyer is fully upgraded..."), so this is the game remembering which one-off ship lines were already played. The value is the same number for lines heard together (491, 553, 565): probably a play counter at the time.', lambda b, o: r_vo(b, o - 10))
F(562185, 4, 'guess', 'Unix time', 'Set on a played profile, 0 on fresh ones. A one-off event time (first time on this build? first warbond?).', lambda b, o: (utc(u(b, o, U32)) if u(b, o, U32) else '0'))
F(562189, 4, 'unknown', 'Zero', '', r_u32)
F(562193, 4, 'unknown', 'Small number', '4 in every file (fresh too): a default setting or a version.', r_u32)
F(562197, 4, 'unknown', 'Small number', 'Small value on a played profile, 0 on fresh ones.', r_u32)
F(562201, 24, 'unknown', '24-byte value', 'Random-looking 24 bytes on a played profile, zero on fresh ones: a GUID or a 128-bit hash.', lambda b, o: r_hex(b, o, 24))


def r_veh(b, o):
    out = []
    for k in range(12):
        v = u(b, o + 4 * k, U32)
        slot = N['vehicles']['slots'].get(str(k), 'slot %d' % k)
        nm = N['vehicles']['skins'].get(str(v)) or name(v)
        out.append((k, v, '%s: %s' % (slot, nm)))
    return out
F(563001, 4, 'new', 'Vehicle skins: count', '12 = one per vehicle collection type.', r_u32)
F(563005, 48, 'new', 'Vehicle skins equipped (12 slots)', 'Skin id per collection type of unit_customization_settings, in collection_type order: 0 shuttle, 1 hellpod, 2 hellpod part, 3-6 exosuits (Patriot, ?, Emancipator, ?), 7-11 FRV-family vehicles. Ids are UnitCustomizationSkin ids from that table.', r_veh)


def r_wc(b, o):
    out = []
    for k in range(512):
        h, f = struct.unpack_from('<QQ', b, o + 16 * k)
        if h: out.append((k, '%016x' % h, '%s -> %d' % (N['weapon_entities'].get('%016x' % h, '(unknown entity hash)'), f)))
    return out or 'empty'
F(563053, 4, 'unknown', 'Zero', '', r_u32)
F(563057, 4, 'unknown', 'Weapon block value', 'Non-zero on a played profile.', lambda b, o: '0x%08x' % u(b, o, U32))
F(563061, 4, 'new', 'Weapons with flag 1', 'Equals the number of entries below whose flag is 1 .', r_u32)
F(563065, 5, 'unknown', 'Weapon block value', 'u32 + u8 0.', lambda b, o: r_hex(b, o, 5))
F(563070, 8192, 'new', 'Weapon customisation flags (512 x 16 bytes)', '{u64 murmur64 of the weapon entity path, u64 flag 0/1}. Every weapon the profile has opened in the armory customisation screen. Flag 1 for about half of them. Probably "customisation seen / new-badge cleared" (attachment choices themselves are not here; they are server side).', r_wc)


def r_wheel(b, o):
    return [(k, u(b, o + 4 * k, U32), ('wheel slot %d: ' % (k + 1) if k < 8 else 'extra: ') + name(u(b, o + 4 * k, U32))) for k in range(9)]
F(571262, 36, 'new', 'Emote wheel (8 slots + 1)', 'The 8 emote wheel slots, in wheel order, then one more emote id (unknown role). Seen in the 2026-11-10 test: assigning 8 emotes rewrote exactly these 36 bytes. Earlier notes said the wheel was not in the file; it is.', r_wheel)
F(571298, 256, 'new', 'Online session token (private)', 'Text like "2:<platform account id>:<session guid>.r-<build>:cv2:...|<n>|kv1:<base64>". Written while the game is in an online session, cleared later. Holds account and session ids: hidden unless --show-private.', None)
F(571554, 4, 'guess', 'Unix time', 'Set on local saves while playing (equals the file time), 0 on most cloud saves. Last session start or last online check.', lambda b, o: (utc(u(b, o, U32)) if u(b, o, U32) else '0'))
F(571558, 4, 'unknown', 'Zero', '', r_u32)
F(571562, 2, 'unknown', 'Two flags', '"01 01" or "00 01".', lambda b, o: r_hex(b, o, 2))
F(571564, 516, 'unknown', 'Zero gap', '', None)
F(572080, 8, 'unknown', '64-bit value at the end', 'Constant per profile (the cloud profile always has the same value, the local one another), absent on new profiles. A profile id or a hash of one.', lambda b, o: '0x%016x' % u(b, o, U64))
F(572088, 4, 'unknown', 'Last 4 bytes', '', r_u32)

STATUS = {'known': 'known (hd2suite)', 'new': 'mapped 2026-12-16', 'guess': 'content known, meaning guessed', 'unknown': 'unknown'}


# ---------------------------------------------------------------- report building
def session_text(b, show):
    s = b[571298:571554].split(b'\0')[0].decode('latin-1')
    if not s: return 'empty'
    if show: return s
    parts = s.split(':')
    return '(%d characters, hidden; starts "%s:", build tag %s)' % (len(s), parts[0], next((p.split('.')[-1] for p in parts if '.r-' in p), '?'))


def analyse(b, show_private=False):
    v = u(b, 0, U32)
    rows = []; covered = bytearray(len(b))
    if v == 0x107 and len(b) == 572092:
        for off, size, st, title, meaning, render in FIELDS:
            for k in range(off, min(off + size, len(b))): covered[k] = 1
            if off == 571298: val = session_text(b, show_private)
            elif render: val = render(b, off)
            else:
                nz = sum(1 for k in range(off, off + size) if b[k])
                val = 'all zero' if not nz else '%d non-zero bytes! see "Unexplained bytes"' % nz
                if nz:
                    for k in range(off, off + size): covered[k] = 0
            rows.append((off, size, st, title, meaning, val))
    extra = []  # non-zero bytes no field explains
    i = 0
    while i < len(b):
        if b[i] and not covered[i]:
            s = i
            while i < len(b) and (b[i] or any(b[i:i + 8])) and not covered[i]: i += 1
            extra.append((s, b[s:i]))
        i += 1
    return v, rows, extra


def named_inside(b, off, n):
    """known ids inside an unexplained block (any byte offset): helps place fields in a new body version"""
    out = []; k = off
    while k + 4 <= off + n:
        v = u(b, k, U32)
        if str(v) in N['ids'] or str(v) in N['kinds']:
            out.append((k, v, name(v))); k += 4
        else: k += 1
    return out


def esc(s): return html.escape(str(s))


def fmt_val_md(val):
    if isinstance(val, list):
        return '%d entries (list below)' % len(val)
    return str(val).replace('|', '\\|')


def write_reports(src, label, b, info, outdir, show_private):
    v, rows, extra = analyse(b, show_private)
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, label)
    st_count = {}
    for r in rows: st_count[r[2]] = st_count.get(r[2], 0) + r[1]
    head = ['Save report: %s' % os.path.basename(src),
            'Read %s from %s. Container %s, body version 0x%x, %d bytes, crc %s, body hash %s.' % (
                datetime.datetime.now().strftime('%Y-%m-%d %H:%M'), src, info['kind'], v, len(b),
                'ok' if info['crc_ok'] else 'BAD', 'ok' if info['hash_ok'] else 'BAD'),
            'Non-zero bytes in the body: %d of %d.' % (sum(1 for x in b if x), len(b))]
    # ---- markdown
    md = ['# ' + head[0], '', head[1], '', head[2], '']
    if v != 0x107:
        md += ['**Body version 0x%x is not 0x107:** the field map below is for 0x107 only, so only the generic list of non-zero blocks is shown.' % v, '']
    md += ['Status: **known** = hd2suite already edits it; **mapped** = identified 2026-12-16 with evidence; **guess** = content clear, meaning inferred; **unknown** = only the shape is known.', '',
           '| Offset | Size | Status | Field | Value | What it is |', '|---:|---:|---|---|---|---|']
    lists = []
    for off, size, st, title, meaning, val in rows:
        md.append('| %d | %d | %s | %s | %s | %s |' % (off, size, STATUS[st], title, fmt_val_md(val), meaning.replace('|', '\\|')))
        if isinstance(val, list) and val: lists.append((off, title, val))
    for off, title, val in lists:
        md += ['', '## %s (offset %d)' % (title, off), '', '| # | Value | Name |', '|---:|---|---|']
        md += ['| %d | %s | %s |' % (k, x, str(n).replace('|', '\\|')) for k, x, n in val]
    md += ['', '## Unexplained bytes', '']
    if not extra: md.append('None: every non-zero byte in this save belongs to a field above.')
    for off, chunk in extra:
        md.append('- offset %d, %d bytes: `%s`' % (off, len(chunk), chunk[:64].hex(' ') + (' ...' if len(chunk) > 64 else '')))
        for o2, v2, n2 in named_inside(b, off, len(chunk)): md.append('  - at %d: %d = %s' % (o2, v2, n2))
    with open(base + '.md', 'w', encoding='utf-8') as fh: fh.write('\n'.join(md) + '\n')
    # ---- html
    css = ('body{font:14px/1.45 system-ui,Segoe UI,sans-serif;margin:24px auto;max-width:1200px;color:#1d1d1f;background:#fafafa}'
           'table{border-collapse:collapse;width:100%;margin:8px 0 18px}th,td{border-bottom:1px solid #ddd;padding:5px 8px;text-align:left;vertical-align:top}'
           'th{background:#eee;position:sticky;top:0}td.n{text-align:right;font-family:Consolas,monospace;color:#555}'
           '.b{display:inline-block;padding:1px 7px;border-radius:9px;font-size:12px;white-space:nowrap}'
           '.known{background:#dfe9f7}.new{background:#d8f0dc}.guess{background:#fbefcf}.unknown{background:#f6d9d9}'
           'details{margin:2px 0}summary{cursor:pointer;color:#0b57d0}code{font-family:Consolas,monospace;font-size:12px}'
           '.m{color:#555;font-size:13px}input{padding:6px 10px;width:320px;margin:8px 0;font-size:14px}')
    h = ['<!DOCTYPE html><html><head><meta charset="utf-8"><title>%s</title><style>%s</style></head><body>' % (esc(head[0]), css),
         '<h1>%s</h1><p>%s<br>%s</p>' % (esc(head[0]), esc(head[1]), esc(head[2]))]
    if v != 0x107: h.append('<p><b>Body version 0x%x is not 0x107:</b> only the generic list of non-zero blocks is shown.</p>' % v)
    h.append('<p>' + ' '.join('<span class="b %s">%s: %d bytes</span>' % (k, esc(STATUS[k]), st_count.get(k, 0)) for k in STATUS) + '</p>')
    h.append('<input id="q" placeholder="Filter fields and names..." oninput="f()"><table id="t"><tr><th>Offset</th><th>Size</th><th>Status</th><th>Field</th><th>Value</th><th>What it is</th></tr>')
    for off, size, st, title, meaning, val in rows:
        if isinstance(val, list):
            inner = '<table>' + ''.join('<tr><td class="n">%d</td><td><code>%s</code></td><td>%s</td></tr>' % (k, esc(x), esc(n)) for k, x, n in val) + '</table>'
            vh = '<details><summary>%d entries</summary>%s</details>' % (len(val), inner)
        else: vh = esc(val)
        h.append('<tr><td class="n">%d</td><td class="n">%d</td><td><span class="b %s">%s</span></td><td><b>%s</b></td><td>%s</td><td class="m">%s</td></tr>' % (off, size, st, esc(STATUS[st]), esc(title), vh, esc(meaning)))
    h.append('</table><h2>Unexplained bytes</h2>')
    h.append('<p>None: every non-zero byte belongs to a field above.</p>' if not extra else
             '<ul>' + ''.join('<li>offset %d, %d bytes: <code>%s</code>%s</li>' % (o, len(c), esc(c[:64].hex(' ')),
                 ''.join('<br>&nbsp;&nbsp;at %d: %d = %s' % (o2, v2, esc(n2)) for o2, v2, n2 in named_inside(b, o, len(c)))) for o, c in extra) + '</ul>')
    h.append('<script>function f(){var q=document.getElementById("q").value.toLowerCase();for(const r of document.querySelectorAll("#t>tbody>tr")){if(!r.querySelector("td"))continue;r.style.display=r.textContent.toLowerCase().includes(q)?"":"none"}}</script></body></html>')
    with open(base + '.html', 'w', encoding='utf-8') as fh: fh.write('\n'.join(h))
    return base


def diff(a, b):
    va, ra, _ = analyse(a); vb, rb, _ = analyse(b)
    out = []
    if va != vb or len(a) != len(b): out.append('different body versions or sizes: 0x%x/%d vs 0x%x/%d' % (va, len(a), vb, len(b)))
    for (off, size, st, title, _, x), (_, _, _, _, _, y) in zip(ra, rb):
        if off in (12,): continue
        if a[off:off + size] != b[off:off + size]:
            if isinstance(x, list) or isinstance(y, list):
                xs = set(map(str, x)) if isinstance(x, list) else set(); ys = set(map(str, y)) if isinstance(y, list) else set()
                out.append('%7d %-40s removed %s | added %s' % (off, title, sorted(xs - ys) or '-', sorted(ys - xs) or '-'))
            else:
                out.append('%7d %-40s %s  ->  %s' % (off, title, x, y))
    return out


INTRO = [
    'Helldivers 2 keeps the player profile in `testament_new.sav`: locally in `%APPDATA%\\Arrowhead\\Helldivers2\\saves\\<id>_testament_new.sav`, '
    'and in Steam Cloud as `Steam\\userdata\\<account>\\553850\\remote\\testament_new.sav` (12 extra header bytes, otherwise the same). '
    'The container (crc32, LZ4 chunks) and the body hash are described in hd2suite notes/testament_save.md and are unchanged.',
    'The body is one packed, fixed-size C struct: 572,092 bytes in version 0x107 (Nov 2026 to at least the 2026-12-15 save), '
    'of which a rich profile uses about 2,700 non-zero bytes. Every list is a fixed-capacity array, zero-filled after the last entry, '
    'which is why the file is mostly zeros. The struct is not in any game typelib (we checked all 1,208 types of the live typelib): '
    'it is defined in game code, so names come from matching ids, not from a schema. The Stingray SDK save system (c_api_save_system.h) '
    'only hands raw bytes to the game, so it says nothing about this layout either.',
    'How the blocks were identified (2026-12-16): 25 saves (two profiles, cloud and local copies, Nov 10 to Dec 15, plus single-change '
    'test saves of Nov 10-11) were decoded and compared; every u32/u64 was matched against item, kit, weapon, stratagem, emote, card, title and '
    'booster ids (hd2suite data + the public item list), 24,840 game strings, 1.3 million name hashes (file names, typelib names, '
    'game.dll strings, Lua strings; full murmur64 and the 32-bit thin hash), the live tables (unit customisation, stratagems, armour), '
    'and dates (unix time and the galactic war clock).',
    'New facts on the way: kit ids are thin hashes of the kit\'s internal name (armor_warbond_spec_ops_2 -> 3389596022); the emote wheel '
    'is in the file after all; the "usage" lists are menu-seen lists; the save stores the war id (801) and war time (seconds since '
    '2024-01-23 20:05:13 UTC).',
]


def write_format(outdir):
    os.makedirs(outdir, exist_ok=True)
    md = ['# Helldivers 2 save file (testament_new.sav): full map of body version 0x107', ''] + [p + '\n' for p in INTRO]
    cnt = {}
    for off, size, st, *_ in FIELDS: cnt[st] = cnt.get(st, 0) + size
    md += ['Bytes by status: ' + ', '.join('%s %d' % (STATUS[k], cnt.get(k, 0)) for k in STATUS) + '. Most "unknown" bytes are zero gaps that no save has ever filled.', '',
           '| Offset | Size | Status | Field | What it is |', '|---:|---:|---|---|---|']
    md += ['| %d | %d | %s | %s | %s |' % (off, size, STATUS[st], t, m.replace('|', '\\|')) for off, size, st, t, m, _ in FIELDS]
    md += ['', '## Still open', '',
           '- Id -> counter table (8053): 16 ids no list names. A name-guesser job, or a single-change test (watch which count moves after a hint shows).',
           '- Recent server ids (10639): compare with the live API dispatch / assignment ids on a day you play.',
           '- Four weights, counter, constant hash and rotation (18871-18918): a test that saves on the ship, in the armory and on the galaxy map would show what the weights follow.',
           '- 562185-562224 and the 64-bit value at 572080: profile-level ids; compare with a second account.',
           '- The 523 KB zero area and the reserved 224 bytes: never filled in any save we have. If a future save fills them, savemap.py lists the bytes under "Unexplained bytes" with any known ids inside.',
           '- Body versions 0xFE and 0x100: same blocks, other offsets (no field at 4, length 583,304 / 572,048). savemap.py shows them as generic blocks with names.']
    p = os.path.join(outdir, 'save-format-map')
    with open(p + '.md', 'w', encoding='utf-8') as fh: fh.write('\n'.join(md) + '\n')
    css = ('body{font:14px/1.5 system-ui,Segoe UI,sans-serif;margin:24px auto;max-width:1150px;color:#1d1d1f;background:#fafafa}'
           'table{border-collapse:collapse;width:100%}th,td{border-bottom:1px solid #ddd;padding:5px 8px;text-align:left;vertical-align:top}'
           'th{background:#eee;position:sticky;top:0}td.n{text-align:right;font-family:Consolas,monospace;color:#555}'
           '.b{display:inline-block;padding:1px 7px;border-radius:9px;font-size:12px;white-space:nowrap}'
           '.known{background:#dfe9f7}.new{background:#d8f0dc}.guess{background:#fbefcf}.unknown{background:#f6d9d9}code{font-family:Consolas,monospace}')
    import re
    para = lambda t: re.sub(r'`([^`]*)`', r'<code>\1</code>', esc(t))
    h = ['<!DOCTYPE html><html><head><meta charset="utf-8"><title>HD2 save file map</title><style>%s</style></head><body>' % css,
         '<h1>Helldivers 2 save file (testament_new.sav): full map of body version 0x107</h1>'] + ['<p>%s</p>' % para(x) for x in INTRO]
    h.append('<p>' + ' '.join('<span class="b %s">%s: %d bytes</span>' % (k, esc(STATUS[k]), cnt.get(k, 0)) for k in STATUS) + '</p>')
    h.append('<table><tr><th>Offset</th><th>Size</th><th>Status</th><th>Field</th><th>What it is</th></tr>')
    h += ['<tr><td class="n">%d</td><td class="n">%d</td><td><span class="b %s">%s</span></td><td><b>%s</b></td><td>%s</td></tr>' % (off, size, st, esc(STATUS[st]), esc(t), esc(m)) for off, size, st, t, m, _ in FIELDS]
    h.append('</table><h2>Still open</h2><ul>' + ''.join('<li>%s</li>' % esc(x[2:]) for x in md[md.index('## Still open') + 2:]) + '</ul></body></html>')
    with open(p + '.html', 'w', encoding='utf-8') as fh: fh.write('\n'.join(h))
    return p


def find_saves():
    home = os.path.expanduser('~')
    pats = [os.path.join(os.environ.get('APPDATA', os.path.join(home, 'AppData', 'Roaming')), 'Arrowhead', 'Helldivers2', 'saves', '*testament_new.sav'),
            r'C:\Program Files (x86)\Steam\userdata\*\553850\remote\*testament_new.sav']
    return [f for p in pats for f in glob.glob(p)]


def main():
    a = sys.argv[1:]
    show = '--show-private' in a; a = [x for x in a if x != '--show-private']
    out = os.path.join(HERE, 'reports')
    if '--out' in a:
        k = a.index('--out'); out = a[k + 1]; del a[k:k + 2]
    if a and a[0] == '--format':
        print(write_format(out) + '.md / .html'); return
    if a and a[0] == '--diff':
        A = T.parse(open(a[1], 'rb').read())['body']; B = T.parse(open(a[2], 'rb').read())['body']
        print('\n'.join(diff(A, B)) or 'no field changed (only the body hash)'); return
    files = a or find_saves()
    if not files: print('No save given and none found. Usage: py -3 savemap.py <file.sav>'); return
    if not os.path.exists(_np): print('note: savemap_names.json not found; Continuing with ids only.')
    for f in files:
        with open(f, 'rb') as fh: data = fh.read()          # read only
        info = T.parse(data)
        tag = 'cloud' if info['kind'] == 'cloud' else 'local'
        label = '%s_%s_%s' % (os.path.basename(f).replace('.sav', ''), tag, datetime.datetime.fromtimestamp(os.path.getmtime(f)).strftime('%Y-%m-%d_%H%M'))
        base = write_reports(f, label, info['body'], info, out, show)
        print('%s -> %s.md / .html' % (f, base))


if __name__ == '__main__':
    main()
