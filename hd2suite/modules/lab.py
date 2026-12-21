#!/usr/bin/env python3
"""
hd2suite module: LAB - the parts of testament_new.sav that were mapped on 2026-12-16 and are NOT battle tested yet.

Edits (experimental, body version 0x107 only): the emote wheel (8 slots + 1) and the vehicle / hellpod / shuttle skins
(12 slots). Views (read only): the four "seen in the menus" lists, war clock, weapon customisation flags, ship voice lines
heard, counters. Tools: the full save report (.html / .md, every byte) and COMPARE two saves field by field.

Writing goes through the same checks as LOADOUT (game closed, Steam rules for cloud, backup + receipt, read-back).
Nothing here has been confirmed in game: EXPORT COPY and test the copy first.
"""
import os, time, webbrowser
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

import savecore
from theme import BG, FIELD, YELLOW, ORANGE, TEXT, MUTED, FONT, AutoCombo

WARN = ('LAB = not battle tested. These fields were mapped from save files on 2026-12-16 and have not been confirmed in game. '
        'Use EXPORT COPY and try the copy first; APPLY makes a backup like LOADOUT does.')
CLOUD_STEPS = ('Cloud saves only take effect with this exact order:\n\n'
               '  1. Disable Steam Cloud for Helldivers 2\n  2. Exit Steam completely\n'
               '  3. Apply here (replaces testament_new.sav)\n  4. Start Steam\n'
               '  5. Enable Steam Cloud again\n  6. Start the game')
TABS = (('wheel', 'EMOTE WHEEL'), ('vehicles', 'VEHICLE SKINS'), ('seen', 'SEEN LISTS'), ('profile', 'PROFILE DATA'), ('tools', 'REPORT + COMPARE'))


class LabPage(ttk.Frame):
    def __init__(self, parent, app):
        super().__init__(parent)
        self.app = app; self.items = savecore.load_items(); self.save = None
        self.lab = savecore.read_json(os.path.join(savecore.HERE, 'data', 'lab.json'))
        self.combos = {}; self.tabbtn = {}; self.tabs = {}; self.cur = None
        top = ttk.Frame(self, padding=(18, 14, 18, 4)); top.pack(fill='x')
        ttk.Label(top, text='LAB  ·  EXPERIMENTAL', style='Title.TLabel').grid(row=0, column=0, columnspan=4, sticky='w')
        tk.Frame(top, bg=ORANGE, height=2).grid(row=1, column=0, columnspan=4, sticky='ew', pady=(4, 8))
        tk.Label(top, text=WARN, bg=BG, fg=ORANGE, font=(FONT, 9), wraplength=1000, justify='left').grid(row=2, column=0, columnspan=4, sticky='w')
        self.src = ttk.Label(top, text='No save loaded.', style='MutedBG.TLabel'); self.src.grid(row=3, column=0, sticky='w', pady=(8, 0))
        ttk.Button(top, text='USE LOADOUT\'S SAVE', style='Small.TButton', command=self.from_loadout).grid(row=3, column=1, padx=(10, 0), pady=(8, 0))
        ttk.Button(top, text='OPEN OTHER .SAV', style='Small.TButton', command=self.browse).grid(row=3, column=2, padx=(6, 0), pady=(8, 0))
        top.columnconfigure(0, weight=1)
        bar = ttk.Frame(self, padding=(18, 6, 18, 0)); bar.pack(fill='x')
        for key, label in TABS:
            b = ttk.Button(bar, text=label, style='Small.TButton', command=lambda k=key: self.show_tab(k)); b.pack(side='left', padx=(0, 6)); self.tabbtn[key] = b
        self.body = ttk.Frame(self, padding=(18, 8, 18, 4)); self.body.pack(fill='both', expand=True)
        self.bottom = ttk.Frame(self, padding=(18, 4, 18, 10)); self.bottom.pack(fill='x', side='bottom')
        self.apply_btn = ttk.Button(self.bottom, text='APPLY TO SAVE (EXPERIMENTAL)', command=self.apply)
        self.export_btn = ttk.Button(self.bottom, text='EXPORT COPY', style='Go.TButton', command=self.export)
        self.reset_btn = ttk.Button(self.bottom, text='RESET', command=self.reset)
        self._build_tabs(); self.show_tab('wheel')

    # ---------------------------------------------------------------- source
    def on_show(self):
        s = self.app.shared.get('save') if hasattr(self.app, 'shared') else None
        if s is not None and (self.save is None or (self.save.path == s.path and self.save.raw != s.raw)): self.use(s)

    def from_loadout(self):
        s = self.app.shared.get('save')
        if s is None: messagebox.showinfo('Lab', 'Load a save in LOADOUT first, or use OPEN OTHER .SAV.'); return
        self.use(savecore.Save(s.path, self.items))      # a fresh read, so the lab never works on stale bytes

    def browse(self):
        p = filedialog.askopenfilename(title='Open a testament_new.sav (read only until you apply)', filetypes=[('Helldivers 2 save', '*.sav *.old *.bak'), ('All files', '*.*')])
        if not p: return
        try: self.use(savecore.Save(p, self.items))
        except Exception as e: messagebox.showerror('Lab', 'This file could not be read as a Helldivers 2 save:\n\n%s' % e)

    def use(self, save):
        self.save = save
        state = 'mapped (0x107): every LAB view works' if save.mapped else 'format 0x%x: the LAB map is for 0x107 only, so only the report works' % save.version
        self.src.configure(text='%s save: %s   ·   %s' % (save.kind.upper(), save.path, state))
        self.fill(); self.app.say('LAB: loaded %s' % save.path)

    # ---------------------------------------------------------------- tabs
    def show_tab(self, key):
        self.cur = key
        for k, f in self.tabs.items():
            if k == key: f.pack(fill='both', expand=True)
            else: f.pack_forget()
            self.tabbtn[k].configure(style='On.Small.TButton' if k == key else 'Small.TButton')
        editable = key in ('wheel', 'vehicles')
        for b in (self.export_btn, self.apply_btn, self.reset_btn):
            if editable: b.pack(side='left', padx=(0, 8))
            else: b.pack_forget()

    def _text(self, parent):
        f = ttk.Frame(parent, style='Panel.TFrame'); f.pack(fill='both', expand=True)
        t = tk.Text(f, bg=FIELD, fg=TEXT, insertbackground=TEXT, relief='flat', font=(FONT, 10), wrap='word', padx=10, pady=8,
                    highlightthickness=0, selectbackground=YELLOW, selectforeground='#111')
        sb = ttk.Scrollbar(f, command=t.yview); t.configure(yscrollcommand=sb.set)
        sb.pack(side='right', fill='y'); t.pack(side='left', fill='both', expand=True)
        t.tag_configure('h', foreground=YELLOW, font=(FONT, 11, 'bold'), spacing1=10, spacing3=4)
        t.tag_configure('m', foreground=MUTED, font=(FONT, 9)); t.tag_configure('o', foreground=ORANGE)
        t.configure(state='disabled'); return t

    def _write(self, t, parts):
        t.configure(state='normal'); t.delete('1.0', 'end')
        for text, tag in parts: t.insert('end', text, tag)
        t.configure(state='disabled')

    def _build_tabs(self):
        # emote wheel
        f = self.tabs['wheel'] = ttk.Frame(self.body, style='Panel.TFrame', padding=14)
        ttk.Label(f, text='EMOTE WHEEL  (offset 571262, 8 slots + 1)', style='Head.TLabel').grid(row=0, column=0, columnspan=3, sticky='w')
        ttk.Label(f, text='Found 2026-12-16: assigning emotes in game rewrote exactly these slots. The 9th id\'s role is unknown '
                  '(on the main profile it repeats slot 1); leave it unless you are testing. Emotes you never unlocked may get the save reset.',
                  style='Muted.TLabel', wraplength=900, justify='left').grid(row=1, column=0, columnspan=3, sticky='w', pady=(2, 10))
        for k in range(9):
            lab = 'Slot %d' % (k + 1) if k < 8 else 'Extra (unknown)'
            ttk.Label(f, text=lab, style='Panel.TLabel').grid(row=2 + k, column=0, sticky='w', padx=(0, 12), pady=2)
            cb = AutoCombo(f, width=46, on_change=self.changed); cb.grid(row=2 + k, column=1, sticky='w', pady=2); self.combos['wheel%d' % k] = cb
        # vehicle skins
        f = self.tabs['vehicles'] = ttk.Frame(self.body, style='Panel.TFrame', padding=14)
        ttk.Label(f, text='VEHICLE SKINS  (offset 563005, 12 slots, one per vehicle type)', style='Head.TLabel').grid(row=0, column=0, columnspan=4, sticky='w')
        ttk.Label(f, text='Skin ids from the game\'s unit customisation table (b26251122). 0 = the default look. Slot order = the table\'s '
                  'collection type. A skin you do not own may get the save reset, like an unowned kit.',
                  style='Muted.TLabel', wraplength=900, justify='left').grid(row=1, column=0, columnspan=4, sticky='w', pady=(2, 10))
        for k, v in enumerate(self.lab['vehicles'][:12]):
            r, c = 2 + k % 6, (k // 6) * 2
            ttk.Label(f, text=v['name'], style='Panel.TLabel').grid(row=r, column=c, sticky='w', padx=(0 if c == 0 else 24, 10), pady=3)
            cb = AutoCombo(f, width=26, on_change=self.changed); cb.grid(row=r, column=c + 1, sticky='w', pady=3); self.combos['vehicles%d' % k] = cb
        # read-only views
        for key in ('seen', 'profile'):
            f = self.tabs[key] = ttk.Frame(self.body); setattr(self, key + '_text', self._text(f))
        # tools
        f = self.tabs['tools'] = ttk.Frame(self.body, style='Panel.TFrame', padding=14)
        ttk.Label(f, text='FULL SAVE REPORT', style='Head.TLabel').grid(row=0, column=0, sticky='w')
        ttk.Label(f, text='Every field and every byte of the loaded save as a page (.html + .md) in the dumps folder: known, mapped, '
                  'guessed and unknown, with names. The session token is hidden.', style='Muted.TLabel', wraplength=900, justify='left').grid(row=1, column=0, sticky='w')
        ttk.Button(f, text='MAKE REPORT AND OPEN IT', command=self.report).grid(row=2, column=0, sticky='w', pady=(6, 14))
        ttk.Label(f, text='COMPARE TWO SAVES', style='Head.TLabel').grid(row=3, column=0, sticky='w')
        ttk.Label(f, text='For single-change tests: copy the save, change ONE thing in game, quit, copy again, then compare. '
                  'Shows each field that changed, by name.', style='Muted.TLabel', wraplength=900, justify='left').grid(row=4, column=0, sticky='w')
        ttk.Button(f, text='PICK TWO .SAV FILES...', command=self.compare).grid(row=5, column=0, sticky='w', pady=(6, 6))
        g = ttk.Frame(f); g.grid(row=6, column=0, sticky='nsew'); f.rowconfigure(6, weight=1); f.columnconfigure(0, weight=1)
        self.diff_text = self._text(g)

    # ---------------------------------------------------------------- data into the tabs
    def wheel_options(self):
        it = self.items; pose = it['misc'].get('pose', {}); ids = list(it.get('types', {}).get('pose', [])) + list(self.lab.get('emotes', []))
        rows = []; done = set()
        for vid in ids + list(pose):
            vid = int(vid)
            if vid in done: continue
            done.add(vid); n = pose.get(vid) or savecore.any_name(it, vid)
            rows.append((n if not n.startswith('unknown id') else 'id %d (name not known)' % vid, vid))
        rows.sort(key=lambda r: (r[0].startswith('id ') or r[0].startswith('(unnamed'), r[0].lower()))
        return [(l, v, False) for l, v in [('(empty)', 0)] + rows]

    def label_for(self, opts, vid):
        for l, v, _ in opts:
            if v == vid: return l
        return str(vid)

    def fill(self):
        s = self.save
        on = bool(s and s.mapped)
        for key, cb in self.combos.items():
            cb.entry.configure(state='normal' if on else 'disabled')
        if on:
            wopts = self.wheel_options()
            for k in range(9):
                v = s.lab_original['wheel%d' % k]; o = wopts if any(x[1] == v for x in wopts) else wopts + [('id %d (name not known)' % v, v, False)]
                self.combos['wheel%d' % k].set_options(o); self.combos['wheel%d' % k].set_text(self.label_for(o, v))
            for k, veh in enumerate(self.lab['vehicles'][:12]):
                o = [('(default)', 0, False)] + [(n, i, False) for i, n in veh['skins']]; v = s.lab_original['vehicles%d' % k]
                if not any(x[1] == v for x in o): o.append(('id %d (name not known)' % v, v, False))
                self.combos['vehicles%d' % k].set_options(o); self.combos['vehicles%d' % k].set_text(self.label_for(o, v))
        self.changed()
        # seen lists
        parts = []
        if not on: parts = [('Body format 0x%x: the seen lists are only mapped for 0x107.' % s.version if s else 'Load a save first.', 'm')]
        else:
            parts.append(('What these are: ', 'o'))
            parts.append(('the game\'s own "seen in the menus" lists (the NEW badge), in first-seen order. Opening a menu adds what it showed '
                          '(picking one player card added 37 cards at once in the 2026-11-10 test). Not ownership: owned items never opened are missing. '
                          'LOADOUT\'s (!) mark is "not in these lists".\n', 'm'))
            for label, ids in savecore.seen_lists(s):
                parts.append(('%s: %d\n' % (label, len(ids)), 'h'))
                parts += [('%3d  %s\n' % (n + 1, savecore.any_name(self.items, v)), '') for n, v in enumerate(ids)]
        self._write(self.seen_text, parts)
        # profile data
        parts = []
        if on:
            d = savecore.profile_data(s)
            parts += [('WAR CLOCK\n', 'h'), ('War id %d  ·  last save at %s\nWar-time stamp (meaning guessed: when this profile joined the season): %s\n'
                                             'Online session token: %s\n' % (d['war_id'], d['war_time'], d['war_stamp'], d['session_token']), '')]
            parts += [('WEAPON CUSTOMISATION FLAGS: %d weapons, %d with flag 1\n' % (len(d['weapon_flags']), sum(1 for _, f in d['weapon_flags'] if f == 1)), 'h'),
                      ('Weapons opened in the armory customisation screen; flag meaning guessed ("seen" / NEW badge). Attachments themselves are server side.\n', 'm')]
            parts += [('%s  ->  %d\n' % (n.split('  (')[0], f), '') for n, f in d['weapon_flags']]
            parts += [('SHIP VOICE LINES ALREADY PLAYED: %d\n' % len(d['voice_lines']), 'h')]
            parts += [('[%d%s] %s\n' % (v, (', ' + t) if t else '', line), '') for line, v, t in d['voice_lines']]
            parts += [('UNKNOWN COUNTERS (id -> count): %d\n' % len(d['counters']), 'h'),
                      ('Ids not found in any list yet; counts are mostly 3 (hint counters?).\n', 'm')]
            parts += [('%d -> %d\n' % (i, c), '') for i, c in d['counters']]
            parts += [('RECENT SERVER IDS (ring of 10): ', 'h'), ('%s\n' % ', '.join(map(str, d['recent_ids'])) if d['recent_ids'] else 'none\n', '')]
        else: parts = [('Load a 0x107 save first.', 'm')]
        self._write(self.profile_text, parts)

    # ---------------------------------------------------------------- edits
    def current(self, silent=False):
        out = {}
        for key, cb in self.combos.items():
            try: out[key] = cb.get_value()
            except ValueError as e:
                if not silent: raise ValueError('%s: %s' % (key, e))
        return out

    def changes(self):
        if not (self.save and self.save.mapped): return {}
        return {k: v for k, v in self.current().items() if v != self.save.lab_original[k]}

    def changed(self):
        if not (self.save and self.save.mapped): return
        cur = self.current(silent=True); n = 0
        for k, cb in self.combos.items():
            ch = k in cur and cur[k] != self.save.lab_original[k]; cb.mark(ch); n += ch
        self.app.say('LAB: %d field(s) changed.' % n if n else 'LAB: no changes.')

    def reset(self):
        if self.save: self.fill()

    def _get(self):
        if not (self.save and self.save.mapped): messagebox.showinfo('Lab', 'Load a 0x107 save first.'); return None
        try: ch = self.changes()
        except ValueError as e: messagebox.showerror('Lab', str(e)); return None
        if not ch: messagebox.showinfo('Lab', 'Nothing has been changed.'); return None
        return ch

    def describe(self, ch):
        return '\n'.join('  %s:  %d  ->  %d  (%s)' % (k, self.save.lab_original[k], v, savecore.any_name(self.items, v) if v else 'empty/default') for k, v in ch.items())

    def export(self):
        ch = self._get()
        if not ch: return
        p = filedialog.asksaveasfilename(title='Export LAB-edited save as', defaultextension='.sav', initialfile='lab_' + os.path.basename(self.save.path), filetypes=[('Helldivers 2 save', '*.sav')])
        if not p: return
        if os.path.abspath(p) == os.path.abspath(self.save.path): messagebox.showerror('Export', 'That is the loaded save itself. Use APPLY for that (it makes a backup).'); return
        try:
            with open(p, 'wb') as f: f.write(self.save.build(ch))
        except Exception as e: messagebox.showerror('Export', str(e)); return
        self.app.say('LAB: exported %d change(s) to %s. The loaded save was not touched.' % (len(ch), p))

    def apply(self):
        ch = self._get()
        if not ch: return
        if not messagebox.askokcancel('Experimental', 'These LAB fields are NOT confirmed in game. If the game rejects the file it resets the profile; '
                                      'the backup lets you put it back.\n\nContinue?', icon='warning'): return
        running = savecore.process_running('helldivers2.exe')
        if running: messagebox.showerror('Apply', 'Helldivers 2 is running. Close the game first.'); return
        if running is None and not messagebox.askokcancel('Apply', 'Could not check whether Helldivers 2 is running. Is the game closed?'): return
        if self.save.kind == 'cloud':
            if savecore.process_running('steam.exe'): messagebox.showerror('Apply', 'Steam is running.\n\n' + CLOUD_STEPS); return
            if not messagebox.askokcancel('Apply to cloud save', CLOUD_STEPS + '\n\nSteam Cloud disabled and Steam closed?'): return
        if not messagebox.askokcancel('Apply', 'Write these changes to\n%s ?\n\n%s\n\nThe current file is copied to the backups folder first.' % (self.save.path, self.describe(ch))): return
        try: bak = savecore.backup_and_write(self.save, self.save.build(ch), self.app.folder('backups'), ch)
        except Exception as e: messagebox.showerror('Apply', str(e)); return
        self.use(savecore.Save(self.save.path, self.items)); self.app.say('LAB: applied %d change(s). Backup: %s' % (len(ch), bak))

    # ---------------------------------------------------------------- tools
    def report(self):
        if not self.save: messagebox.showinfo('Lab', 'Load a save first.'); return
        import savemap
        d = self.app.folder('dumps'); os.makedirs(d, exist_ok=True)
        info = dict(kind=self.save.kind, crc_ok=self.save.crc_ok, hash_ok=self.save.hash_ok)
        label = '%s_report_%s_%s' % (time.strftime('%Y%m%d-%H%M%S'), self.save.kind, os.path.splitext(os.path.basename(self.save.path))[0])
        base = savemap.write_reports(self.save.path, label, bytes(self.save.body), info, d, False)
        self.app.say('LAB: report written to %s.html / .md' % base)
        try: webbrowser.open('file:///' + os.path.abspath(base + '.html').replace('\\', '/'))
        except Exception: pass
        return base

    def compare(self, a=None, b=None):
        if a is None:
            ps = filedialog.askopenfilenames(title='Pick the OLDER save, then the NEWER one (two files)', filetypes=[('Helldivers 2 save', '*.sav *.old *.bak'), ('All files', '*.*')])
            if len(ps) != 2: messagebox.showinfo('Compare', 'Pick exactly two files (Ctrl+click the second).'); return
            a, b = sorted(ps, key=os.path.getmtime)
        try: A = savecore.Save(a, self.items); B = savecore.Save(b, self.items)
        except Exception as e: messagebox.showerror('Compare', str(e)); return
        lines = savecore.lab_diff(A, B)
        parts = [('%s  ->  %s\n' % (os.path.basename(a), os.path.basename(b)), 'h')]
        parts += [(l + '\n', '') for l in lines] if lines else [('No field changed (only the body hash).', 'm')]
        self._write(self.diff_text, parts); self.show_tab('tools')
        return lines


MODULE = dict(name='LAB (BETA)', order=50, factory=lambda parent, app: LabPage(parent, app))
