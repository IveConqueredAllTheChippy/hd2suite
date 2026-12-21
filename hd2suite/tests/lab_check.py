#!/usr/bin/env python3
"""
hd2suite / tests/lab_check.py - checks for the 0.4 changes, no window and no real save needed:

    python tests/lab_check.py [folder with .sav files]

Builds made-up saves in the 0x107 layout (nothing from anyone's profile), then checks: the mapped fields are found,
LAB edits (emote wheel, vehicle skins) change exactly those bytes and read back, LOADOUT edits still work, the seen
lists / profile views / full report / compare run. With a folder, every real save in it is also read and round-tripped
in memory (the files are only read). Exit code 0 = all passed.
"""
import os, io, sys, glob, struct, tempfile, contextlib

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import testament, savecore, savemap

done = []
def check(name, fn):
    try:
        with contextlib.redirect_stderr(io.StringIO()): note = fn()
    except Exception as e:
        import traceback; traceback.print_exc(); print('FAIL  %s: %s: %s' % (name, type(e).__name__, e)); done.append(False); return
    print('ok    %s%s' % (name, '  (%s)' % note if note else '')); done.append(True)


items = savecore.load_items()
KITS = {k['kind']: v for v, k in sorted(items['kits'].items(), reverse=True)}       # one id per kind
LAB = savecore.read_json(os.path.join(HERE, 'data', 'lab.json'))


def synthetic(kind='local', fresh=False):
    """a made-up 0x107 body: loadout, slots, seen lists, wheel, vehicle skins, weapon flags, one voice line, war clock"""
    b = bytearray(savecore.BODY_107); p = lambda o, f, *v: struct.pack_into(f, b, o, *v)
    p(0, '<IIII', 0x107, 0x57e387b6, len(b), 0); b[16] = 1
    w = sorted(items['weapons'])[:3]; p(17, '<3I', *w)
    st = sorted(items['stratagems'])[:4]
    for k in range(4): p(29 + 8 * k, '<II', st[k], 0xffffffff)
    body = items['types']['body'][0]
    p(285, '<I', body); p(289, '<III', KITS['Helmet'], KITS['Cape'], KITS['Armor'])
    p(301, '<IIII', items['types']['booster'][0], items['types']['voice'][0], items['types']['pose'][0], items['types']['card'][0])
    p(321, '<I', items['types']['title'][0]); p(2929, '<I', 1); p(8570, '<H', 801)
    p(18919, '<d', 88398817.8); p(563001, '<I', 12)
    if not fresh:
        seen = [KITS['Helmet'], KITS['Cape'], KITS['Armor'], body] + sorted(items['kits'])[:20]
        p(2933, '<%dI' % len(seen), *seen); p(4981, '<3I', *w); p(7029, '<4I', *st)
        p(7541, '<2I', *items['types']['pose'][:2])
        p(571262, '<9I', *(items['types']['pose'][:8] + items['types']['pose'][:1]))
        p(563005, '<12I', *[v['skins'][0][0] for v in LAB['vehicles'][:12]])
        p(563061, '<I', 1); p(563070, '<QQ', 0x2e9d0bdc48b09e60, 1)
        p(553989, '<I', 1); p(553993, '<IIII', 3135458037, 491, 0, 0)
        p(8053, '<II', 0x4cf89c34, 3)
    return testament.build(bytes(b), b'', kind)


def tmpfile(data):
    t = tempfile.NamedTemporaryFile(suffix='.sav', delete=False); t.write(data); t.close(); return t.name


def mapped_fields():
    for kind in ('local', 'cloud'):
        f = tmpfile(synthetic(kind)); s = savecore.Save(f, items); os.unlink(f)
        assert s.mapped and s.kind == kind and s.crc_ok and s.hash_ok
        assert s.original['helmet'] == KITS['Helmet'] and s.original['armor'] == KITS['Armor']
        assert len(s.lab_offsets) == 21 and s.lab_original['vehicles0'] == LAB['vehicles'][0]['skins'][0][0]
        assert KITS['Cape'] in s.seen and s.lab_original['wheel0'] in s.seen
    f = tmpfile(synthetic(fresh=True)); s = savecore.Save(f, items); os.unlink(f)
    assert s.mapped and not s.seen, 'a fresh profile has no seen history'
    return 'local + cloud + fresh'


def lab_edit_exact():
    f = tmpfile(synthetic()); s = savecore.Save(f, items); os.unlink(f)
    ch = {'wheel3': items['types']['pose'][10], 'vehicles7': LAB['vehicles'][7]['skins'][3][0], 'title': items['types']['title'][5]}
    data = s.build(ch); chk = testament.parse(data); assert chk['crc_ok'] and chk['hash_ok']
    nb = chk['body']; diff = [i for i in range(len(nb)) if nb[i] != s.body[i]]
    allowed = set(range(12, 16)) | set(range(571262 + 12, 571262 + 16)) | set(range(563005 + 28, 563005 + 32)) | set(range(321, 325))
    assert diff and set(diff) <= allowed, sorted(set(diff) - allowed)[:10]
    f = tmpfile(data); s2 = savecore.Save(f, items); os.unlink(f)
    assert s2.lab_original['wheel3'] == ch['wheel3'] and s2.lab_original['vehicles7'] == ch['vehicles7'] and s2.original['title'] == ch['title']
    try: s.build({'nonsense': 1}); raise AssertionError('unknown field accepted')
    except ValueError: pass
    return '%d bytes changed, all inside the 3 fields + body hash' % len(diff)


def old_format_no_lab():
    b = bytearray(testament.parse(synthetic())['body'])
    b = b[:4] + b[8:]                     # drop the field at 4: a 0x100-style body (slots 4 bytes earlier)
    struct.pack_into('<II', b, 0, 0x100, len(b)); data = testament.build(bytes(b), b'', 'local')
    f = tmpfile(data); s = savecore.Save(f, items); os.unlink(f)
    assert not s.mapped and not s.lab_offsets and s.kit_offset == 285
    try: s.build({'wheel0': 1}); raise AssertionError('lab field accepted on an unmapped format')
    except ValueError: pass
    s.build({'helmet': KITS['Helmet']}); return 'LAB off, LOADOUT still works'


def views_and_report():
    f = tmpfile(synthetic()); s = savecore.Save(f, items)
    L = savecore.seen_lists(s); assert [len(x[1]) for x in L] == [24, 3, 4, 2], [len(x[1]) for x in L]
    d = savecore.profile_data(s); assert d['war_id'] == 801 and d['weapon_flags'][0][1] == 1 and len(d['voice_lines']) == 1 and d['counters'] == [(0x4cf89c34, 3)]
    out = tempfile.mkdtemp(); base = savemap.write_reports(f, 'x', bytes(s.body), dict(kind='local', crc_ok=True, hash_ok=True), out, False)
    html = open(base + '.html', encoding='utf-8').read(); assert 'Emote wheel' in html and 'Unexplained bytes' in html
    g = tmpfile(s.build({'wheel1': items['types']['pose'][20]})); B = savecore.Save(g, items)
    lines = savecore.lab_diff(s, B); assert any('Emote wheel' in l for l in lines), lines
    os.unlink(f); os.unlink(g); return 'seen lists, profile data, report, compare'


def real_saves(folder):
    def run():
        n = 0
        for p in sorted(glob.glob(os.path.join(folder, '*.sav'))):
            s = savecore.Save(p, items)
            b = testament.parse(s.build({}))['body']; o = bytes(s.body)
            if not s.hash_ok:   # a file with a broken hash comes back with the right one
                b, o = b[:12] + b[16:], o[:12] + o[16:]
            assert b == o, os.path.basename(p)
            if s.mapped:
                savecore.seen_lists(s); savecore.profile_data(s)
                ch = {'wheel0': s.lab_original['wheel0'] or 1, 'vehicles0': s.lab_original['vehicles0']}
                assert savecore.Save(tmpfile(s.build(ch)), items).lab_original['wheel0'] == ch['wheel0']
            n += 1
        return '%d files' % n
    return run


if __name__ == '__main__':
    check('0x107 fields found (made-up saves)', mapped_fields)
    check('LAB edits change only their bytes', lab_edit_exact)
    check('older formats: no LAB fields', old_format_no_lab)
    check('seen lists, profile data, report, compare', views_and_report)
    if len(sys.argv) > 1: check('real saves in ' + sys.argv[1], real_saves(sys.argv[1]))
    print('%d of %d passed' % (sum(done), len(done))); sys.exit(0 if all(done) else 1)
