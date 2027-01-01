"""GUI smoke-teszt Xvfb alatt: a valodi Tkinter feluletet epiti fel."""
import sys
from pathlib import Path
# A vizsgalt program a szulo konyvtarban van (tools/), a repo gyokere eggyel feljebb.
TOOLS = Path(__file__).resolve().parent.parent
REPO = TOOLS.parent
sys.path.insert(0, str(TOOLS))

import sys, os, time, json, types, tempfile
import tkinter as tk
import zwift_config_gui as g
from hid_tables import (ACT_KEY, ACT_CONSUMER, ACT_NONE, ACT_VIEW_CYCLE,
                        ACT_MODE_NEXT,
                        MOD_LCTRL, MOD_LSHIFT, MOD_LALT, CONSUMER_KEYS,
                        TARGET_PC, TARGET_PHONE, TARGET_ALL, SLOT_NAMES,
                        TARGET_INHERIT, EV_CLICK, EV_DOUBLE, EV_LONG, HOLD_MS_MAX,
                        HOLD_MS_MIN, REPEAT_ENABLED, REPEAT_RELEASE,
                        REPEAT_HOLD_MOD, MOD_LALT as _MOD_LALT)

fails = []
def check(cond, msg):
    print(("  OK   " if cond else "  HIBA ") + msg)
    if not cond: fails.append(msg)

root = tk.Tk(); root.geometry("980x640+0+0")
app = g.App(root)
root.update()

print("\n[1] Fooablak felepitese")
check(len(app.cells) == 45, "45 cella jott letre")
check(app.cells[(0, 0, 0)].cget("text") == "Balra nyíl  → PC",
      "Normal/G1/rovid felirata a default_keymap.json-bol: %r" % app.cells[(0,0,0)].cget("text"))
check(app.cells[(2, 3, 2)].cget("text").startswith("Hangerő -"),
      "Media/G4/hosszu felirata: %r" % app.cells[(2,3,2)].cget("text"))
check(app.notebook.index("end") == 3, "3 uzemmod-ful")

print("\n[2] ActionDialog - ismeretlen media kod megorzese (5. talalat)")
unknown = 0x00B9   # nincs a CONSUMER_KEYS listaban
check(unknown not in dict(CONSUMER_KEYS), "a 0x00B9 tenyleg ismeretlen kod")
d = g.ActionDialog(root, "teszt", g.Action(ACT_CONSUMER, 0, unknown), event=EV_CLICK)
root.update()
d._on_ok(); root.update()
check(d.result is not None and d.result.code == unknown,
      "OK utan is 0x%04X marad (kapott: 0x%04X)" % (unknown, d.result.code if d.result else 0))

print("\n[3] ActionDialog - ismert media kod es tipusvaltas")
d = g.ActionDialog(root, "teszt", g.Action(ACT_CONSUMER, 0, 0x00E9), event=EV_LONG)
root.update(); d._on_ok(); root.update()
check(d.result.type == ACT_CONSUMER and d.result.code == 0x00E9, "Hangero+ valtozatlan")

print("\n[4] Billentyu-felvetel (keysym -> HID + modositok)")
d = g.ActionDialog(root, "teszt", g.Action(), event=EV_CLICK)
d.wait_visibility(); root.update()
d.capture.focus_force(); root.update()
d.capture.event_generate("<KeyPress-Control_L>"); root.update()
d.capture.event_generate("<KeyPress-Shift_L>"); root.update()
d.capture.event_generate("<KeyPress-r>"); root.update()
act = d._build_action()
check(act.type == ACT_KEY and act.code == 0x15, "az 'r' HID kodja 0x15 (kapott 0x%02X)" % act.code)
check(act.modifier == (MOD_LCTRL | MOD_LSHIFT),
      "Ctrl+Shift felvéve (kapott 0x%02X)" % act.modifier)
check(act.label() == "Ctrl+Shift+R", "felirat: %r" % act.label())
check(d.capture.cget("text") == "Ctrl+Shift+R",
      "a felvevo mezoben is latszik: %r" % d.capture.cget("text"))

print("\n[5] Felvetel utan a modosito-pipak is frissulnek")
check(d.mod_vars[MOD_LCTRL].get() == 1 and d.mod_vars[MOD_LALT].get() == 0,
      "Ctrl pipa be, Alt pipa ki")
d._clear_key(); root.update()
check(d._build_action().code == 0 and d._build_action().modifier == 0, "Törlés gomb urit")
d._on_cancel()

print("\n[5b] A listak/pipak akkor is hasznalhatok, ha a cella nem billentyu")
d = g.ActionDialog(root, "teszt", g.Action(ACT_CONSUMER, 0, 0x00CD), event=EV_CLICK)
d.wait_visibility(); root.update()
check(d.key_combo.instate(["!disabled"]), "billentyu-lista hasznalhato")
check(d.consumer_combo.instate(["!disabled"]), "media-lista hasznalhato")
check(d.capture.cget("state") == "normal", "felvevo mezo aktiv")
d.key_combo.current([c for c, _ in __import__("hid_tables").KEY_CHOICES].index(0x28))
d._on_key_combo(None); root.update()
check(d._build_action().type == ACT_KEY and d._build_action().code == 0x28,
      "listabol valasztas atallitja a tipust billentyure (Enter)")
d._on_cancel()

print("\n[6] Hosszu nyomas: ismetles csak billentyu/media tipusnal")
d = g.ActionDialog(root, "teszt", g.Action(ACT_KEY, 0, 0x51, REPEAT_ENABLED, 250),
                   event=EV_LONG)
root.update()
check(d._build_action().repeat == REPEAT_ENABLED and d._build_action().repeat_ms == 250,
      "ismetles betoltve")
d.type_var.set(ACT_VIEW_CYCLE); d._refresh_state(); root.update()
check(d._build_action().repeat == 0, "nezetvaltasnal az ismetles kikapcsol")
d._on_cancel()

print("\n[7] Rovid nyomasnal kuldesi hossz van, ismetles csak hossz mellett")
d = g.ActionDialog(root, "teszt", g.Action(ACT_KEY, 0, 0x28), event=EV_CLICK)
d.wait_visibility(); root.update()
check(d.hold_spin is not None, "van kuldesi hossz mezo")
check(d._build_action().hold_ms == 0, "alapbol 0 (rovid impulzus)")
d.repeat_var.set(1); d._refresh_state(); root.update()
check(d._build_action().repeat == 0, "hossz nelkul az ismetles nem kapcsolhato be")
d.hold_ms_var.set(1000); d._refresh_state(); root.update()
check(d._build_action().hold_ms == 1000, "1000 ms-os kuldes beallitva")
d.repeat_var.set(1); d._refresh_state(); root.update()
check(d._build_action().repeat & REPEAT_ENABLED, "hossz mellett mar ismetelheto")
d._on_cancel()
# hosszu nyomasnal nincs hossz-mezo, es a hossz mindig 0
d = g.ActionDialog(root, "teszt", g.Action(ACT_KEY, 0, 0x28), event=EV_LONG)
d.wait_visibility(); root.update()
check(d.hold_spin is None, "hosszu nyomasnal nincs kuldesi hossz mezo")
check(d._build_action().hold_ms == 0, "es a mentett ertek is 0")
d._on_cancel()

print("\n[8] JSON korbeeres a fooablakon at")
app.keymap[0][0][0] = g.Action(ACT_KEY, MOD_LALT, 0x3A)      # Alt+F1
app.keymap[1][2][1] = g.Action(ACT_CONSUMER, 0, unknown)     # ismeretlen kod
path = os.path.join(tempfile.mkdtemp(), "km.json")
g.filedialog.asksaveasfilename = lambda **k: path
g.filedialog.askopenfilename = lambda **k: path
app.on_save_file()
app.keymap = g.empty_keymap()
app.on_open_file(); root.update()
check(app.keymap[0][0][0].label() == "Alt+F1", "Alt+F1 tulelte a mentest")
check(app.keymap[1][2][1].code == unknown, "ismeretlen media kod tulelte a mentest")
check(app.cells[(0, 0, 0)].cget("text") == "Alt+F1  → PC", "a cella felirata is frissult")

print("\n[9] Hibas JSON elutasitasa")
bad = os.path.join(os.path.dirname(path), "bad.json")
open(bad, "w").write('{"format":"valami-mas","modes":[]}')
g.filedialog.askopenfilename = lambda **k: bad
errors = []
g.messagebox.showerror = lambda t, m, **k: errors.append(t)
before = app.keymap[0][0][0].label()
app.on_open_file()
check(errors and app.keymap[0][0][0].label() == before,
      "idegen fajl elutasitva, a kiosztas valtozatlan")

print("\n[10] Nincs kapcsolat -> az eszkoz-muveletek nem futnak")
warns = []
g.messagebox.showwarning = lambda t, m, **k: warns.append(t)
app.on_read_device(); app.on_write_device(); app.on_save_device()
check(len(warns) == 3, "mindharom muvelet figyelmeztet (kapott: %d)" % len(warns))

print("\n[11] Uzemmodonkenti cel-eszkoz a feluleten")
check(app.targets == [TARGET_PC, TARGET_PC, TARGET_ALL],
      "gyari celpontok betoltve a default_keymap.json-bol: %s" % app.targets)
check([app.keymap[2][b][EV_LONG].target for b in range(3)] == [TARGET_PC] * 3,
      "a Media/G1-G3 hosszu nyomas gyarilag csak a PC-re megy")
check("→ PC" in app.cells[(2, 2, EV_LONG)].cget("text"),
      "a G3 cella felirata jelzi: %r" % app.cells[(2, 2, EV_LONG)].cget("text"))
check(app.target_vars[0].get() == TARGET_PC, "Normal ful radiogombja: csak PC")
check(app.target_vars[2].get() == TARGET_ALL, "Media ful radiogombja: mindketto")
app.target_vars[1].set(TARGET_PHONE)
app.on_target_changed(1) if hasattr(app, "on_target_changed") else app._on_target_changed(1)
root.update()
check(app.targets[1] == TARGET_PHONE, "radiogomb atallitasa frissiti a modellt")
check(app.dirty, "a modositas piszkosnak jeloli a konfiguraciot")

print("\n[12] A celpont is bejarja a JSON korbeerest")
app.targets = [TARGET_ALL, TARGET_PHONE, TARGET_PC]
path2 = os.path.join(os.path.dirname(path), "km2.json")
g.filedialog.asksaveasfilename = lambda **k: path2
g.filedialog.askopenfilename = lambda **k: path2
app.on_save_file()
saved = json.load(open(path2, encoding="utf-8"))
check([m["target"] for m in saved["modes"]] == [TARGET_ALL, TARGET_PHONE, TARGET_PC],
      "a fajlba a celpontok is bekerultek")
check(saved["version"] == 5, "fajlverzio 5 (kapott: %s)" % saved["version"])
app.targets = [TARGET_PC, TARGET_PC, TARGET_PC]
app.on_open_file(); root.update()
check(app.targets == [TARGET_ALL, TARGET_PHONE, TARGET_PC], "celpontok visszatoltve")
check(app.target_vars[1].get() == TARGET_PHONE, "a radiogombok is frissultek")

print("\n[13] Regi (1-es verzioju), celpont nelkuli fajl betoltese")
old = json.load(open(path2, encoding="utf-8"))
old["version"] = 1
for m in old["modes"]:
    m.pop("target")
path3 = os.path.join(os.path.dirname(path), "km_v1.json")
json.dump(old, open(path3, "w", encoding="utf-8"))
g.filedialog.askopenfilename = lambda **k: path3
app.targets = [TARGET_PHONE, TARGET_PHONE, TARGET_PHONE]
app.on_open_file(); root.update()
check(app.targets == [TARGET_PC, TARGET_PC, TARGET_ALL],
      "celpont nelkuli fajlnal a gyari beallitas lep eletbe: %s" % app.targets)

print("\n[13b] 2-es verzioju fajl (nincs muveletenkenti felulbiralas)")
v2 = json.load(open(path2, encoding="utf-8"))
v2["version"] = 2
for m in v2["modes"]:
    for b in m["buttons"]:
        for k in ("click", "double", "long"):
            b[k].pop("target", None)
path_v2 = os.path.join(os.path.dirname(path), "km_v2.json")
json.dump(v2, open(path_v2, "w", encoding="utf-8"))
g.filedialog.askopenfilename = lambda **k: path_v2
app.on_open_file(); root.update()
check(all(app.keymap[m][b][e].target == 0
          for m in range(3) for b in range(5) for e in range(3)),
      "a hianyzo muveletenkenti celpont 0 (oroklodik) lesz")
check(app.targets == [TARGET_ALL, TARGET_PHONE, TARGET_PC],
      "az uzemmod-celpontok viszont megmaradtak: %s" % app.targets)

print("\n[14] PeersDialog felepitese (hamis eszkozzel)")
class FakeLink:
    def __init__(self): self.assigned = []; self.cleared = []
    def read_peers(self):
        slots = [{"valid": True, "addr": "A5:A4:A3:A2:A1:A0"}, {"valid": False, "addr": "-"}]
        conns = [{"handle": 0, "addr": "A5:A4:A3:A2:A1:A0", "slot": 0},
                 {"handle": 1, "addr": "B5:B4:B3:B2:B1:B0", "slot": -1}]
        return slots, conns
    def assign_slot(self, s, h): self.assigned.append((s, h))
    def clear_slot(self, s): self.cleared.append(s)
fake = FakeLink()
pd = g.PeersDialog(root, fake)
pd.wait_visibility(); root.update()
check(pd.slot_labels[0].cget("text") == "A5:A4:A3:A2:A1:A0", "PC fiok cime latszik")
check("nincs hozzárendelve" in pd.slot_labels[1].cget("text"), "ures fiok jelzese")
pd._assign(1, 1); root.update()
check(fake.assigned == [(1, 1)], "hozzarendeles tovabbitva az eszkoznek: %s" % fake.assigned)
pd._clear(0); root.update()
check(fake.cleared == [0], "fiok torlese tovabbitva")
pd._close()

print("\n[15] Eszkoz nelkul a hozzarendeles nem nyithato")
warns2 = []
g.messagebox.showwarning = lambda t, m, **k: warns2.append(t)
app.on_peers()
check(len(warns2) == 1, "figyelmeztet, ha nincs kapcsolat")

print("\n[16] PeersDialog: parositatlan eszkoz nem rendelheto hozza")
class FakeLink2(FakeLink):
    def read_peers(self):
        slots = [{"valid": False, "addr": "-"}, {"valid": False, "addr": "-"}]
        conns = [{"handle": 0, "addr": "C5:C4:C3:C2:C1:C0", "slot": -1, "bonded": False}]
        return slots, conns
pd2 = g.PeersDialog(root, FakeLink2())
pd2.wait_visibility(); root.update()
check("nincs párosítva" in pd2.status.cget("text") or "párosítva" in pd2.status.cget("text"),
      "figyelmeztet a parositas hianyara")
btns = [w for r in pd2.conn_frame.winfo_children() for w in r.winfo_children()
        if w.winfo_class() == "TButton"]
check(btns and all(b.instate(["disabled"]) for b in btns),
      "a hozzarendelo gombok tiltva (%d gomb)" % len(btns))
pd2._close()

print("\n[17] PeersDialog: figyelmeztet a hozzarendeletlen eszkozre")
class FakeLink3(FakeLink):
    def read_peers(self):
        slots = [{"valid": True, "addr": "A5:A4:A3:A2:A1:A0"}, {"valid": False, "addr": "-"}]
        conns = [{"handle": 0, "addr": "A5:A4:A3:A2:A1:A0", "slot": 0, "bonded": True},
                 {"handle": 1, "addr": "B5:B4:B3:B2:B1:B0", "slot": -1, "bonded": True}]
        return slots, conns
pd3 = g.PeersDialog(root, FakeLink3())
pd3.wait_visibility(); root.update()
check("sem kapnak meg" in pd3.status.cget("text"),
      "jelzi, hogy a hozzarendeletlen eszkoz semmit nem kap")
pd3._close()

print("\n[18] Regi firmware elutasitasa (protokoll-verzio)")
import time as _t
class OldFw:
    is_open = True
    def __init__(self, banner): self.banner = banner; self.sent = []
    def reset_input_buffer(self): pass
    def flush(self): pass
    def write(self, d): self.sent.append(d)
    def readline(self): _t.sleep(0.01); return self.banner
    def close(self): self.is_open = False
for banner, proto in ((b"OK ZWIFT_BUTTONS PROTO=1 MODES=3 BUTTONS=5 EVENTS=3\r\n", 1),
                      (b"OK ZWIFT_BUTTONS MODES=3\r\n", 1)):
    fake_ser = OldFw(banner)
    g.serial = types.SimpleNamespace(Serial=lambda *a, **k: fake_ser)
    link2 = g.DeviceLink()
    try:
        link2.open("FAKE"); check(False, "regi firmware atment (%r)" % banner)
    except g.DeviceError as exc:
        check("régi firmware" in str(exc), "elutasitva: %s" % str(exc)[:52])
    check(not link2.connected, "a port lezarva maradt")
    check(not any(b"SET " in x for x in fake_ser.sent), "egyetlen SET sem ment ki")
check(g.DeviceLink._parse_proto("OK ZWIFT_BUTTONS PROTO=2 SLOTS=2") == 2, "PROTO=2 kiolvasva")

print("\n[19] Cel-felulbiralas MINDEN cellanal valaszthato, alapbol oroklodik")
missing, not_inherit = [], []
for mode in range(3):
    for btn in range(5):
        for ev in range(3):
            d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28),
                               event=ev)
            d.wait_visibility(); root.update()
            radios = [w for w in d.target_box.winfo_children()
                      if w.winfo_class() == "TRadiobutton"]
            if len(radios) != 1 + len(g.TARGET_CHOICES) or not d.target_box.winfo_ismapped():
                missing.append((mode, btn, ev))
            if d._build_action().target != TARGET_INHERIT:
                not_inherit.append((mode, btn, ev))
            d._on_cancel()
check(not missing, "mind a 45 cellanal ott a valaszto (hianyzik: %s)" % missing)
check(not not_inherit, "mind a 45 cellanal az oroklodes az alapertelmezes")

print("\n[19b] A valaszto letiltodik, ha a muveletnek nincs celpontja")
for atype, expect in ((ACT_KEY, True), (ACT_CONSUMER, True), (ACT_VIEW_CYCLE, True),
                      (ACT_MODE_NEXT, False), (ACT_NONE, False)):
    d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28, 0, 60, TARGET_PHONE),
                       event=EV_LONG)
    d.wait_visibility(); root.update()
    d.type_var.set(atype); d._refresh_state(); root.update()
    radio = [w for w in d.target_box.winfo_children()
             if w.winfo_class() == "TRadiobutton"][0]
    enabled = "disabled" not in radio.state()
    check(enabled == expect, "tipus %d: valaszto %s" % (atype, "aktiv" if enabled else "tiltva"))
    if not expect:
        check(d._build_action().target == TARGET_INHERIT,
              "  tipus %d: a felulbiralas visszaall oroklodesre" % atype)
    d._on_cancel()

print("\n[20] A felulbiralas beallitasa es megorzese a szerkesztoben")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, MOD_LALT, 0x2B), event=EV_LONG)
d.wait_visibility(); root.update()
check(d._build_action().target == TARGET_INHERIT, "alapertelmezes: oroklodik")
d.action_target_var.set(TARGET_PC); d._update_preview(); root.update()
a = d._build_action()
check(a.target == TARGET_PC, "csak PC-re allitva")
check(a.label().endswith("→ PC"), "a felirat mutatja: %r" % a.label())
check("→ PC" in d.preview.cget("text"), "az elonezet is mutatja")
d._on_ok()
check(d.result.target == TARGET_PC, "OK utan megmarad")

print("\n[21] A meglevo felulbiralas nem vesz el egy erintetlen szerkesztesnel")
for ev_repeat in (False, True):
    d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28, 0, 60, TARGET_PHONE),
                       event=(EV_LONG if ev_repeat else EV_CLICK))
    d.wait_visibility(); root.update()
    check(d.action_target_var.get() == TARGET_PHONE,
          "a megnyitott ertek a valasztoban is latszik (repeat=%s)" % ev_repeat)
    d._on_ok()
    check(d.result.target == TARGET_PHONE,
          "OK utan megmarad (%s)" % d.result.target)

print("\n[22] A felulbiralas bejarja a JSON korbeerest")
app.keymap[2][0][2] = g.Action(ACT_KEY, MOD_LALT, 0x15, 0, 60, TARGET_PC)
app.keymap[2][1][2] = g.Action(ACT_KEY, MOD_LALT, 0x2B, 0, 60, TARGET_PHONE)
path4 = os.path.join(os.path.dirname(path), "km_tgt.json")
g.filedialog.asksaveasfilename = lambda **k: path4
g.filedialog.askopenfilename = lambda **k: path4
app.on_save_file()
saved4 = json.load(open(path4, encoding="utf-8"))
check(saved4["modes"][2]["buttons"][0]["long"]["target"] == TARGET_PC,
      "a fajlba bekerult a felulbiralas")
app.keymap = g.empty_keymap()
app.on_open_file(); root.update()
check(app.keymap[2][0][2].target == TARGET_PC, "G1 hosszu visszatoltve")
check(app.keymap[2][1][2].target == TARGET_PHONE, "G2 hosszu visszatoltve")
check("→ PC" in app.cells[(2, 0, EV_LONG)].cget("text"),
      "a cella felirata: %r" % app.cells[(2, 0, EV_LONG)].cget("text"))

print("\n[23] Ervenytelen konfiguraciot egyaltalan ne kuldjon ki")
sent = []
class RecordingLink(g.DeviceLink):
    def __init__(self): super().__init__(); self.ser = object()
    @property
    def connected(self): return True
    def command(self, cmd, timeout=2.0):
        sent.append(cmd); return "OK"
rl = RecordingLink()
bad = g.empty_keymap()
bad[0][0][0] = g.Action(ACT_KEY, 0, 0x150)          # billentyukod > 0xFF
bad[1][2][1] = g.Action(9, 0, 4)                     # ismeretlen tipus
bad[2][4][2] = g.Action(ACT_KEY, 0, 0x28, 0, 60, 7)  # ervenytelen cel-maszk
try:
    rl.write_config(bad, [TARGET_PC, TARGET_PC, TARGET_ALL])
    check(False, "hibas konfiguracio atment")
except g.DeviceError as exc:
    check("semmit nem küldtem el" in str(exc), "elutasitva: %s" % str(exc).split(chr(10))[0])
check(sent == [], "egyetlen parancs sem ment ki (%d)" % len(sent))
problems = g.validate_config(bad, [TARGET_PC, TARGET_PC, 9])
check(len(problems) == 4, "mind a 4 hiba felsorolva (%d)" % len(problems))
ok_km, ok_t = g.empty_keymap(), g.default_targets()
check(g.validate_config(ok_km, ok_t) == [], "hibatlan konfiguracion nincs kifogas")
rl.write_config(ok_km, ok_t)
check(len(sent) == 48, "hibatlan konfiguracio kimegy (%d parancs)" % len(sent))

print("\n[24] Felulbiralas a nezetvaltas/uzemmodvaltas cellan is latszik")
check(g.Action(ACT_VIEW_CYCLE, 0, 0, 0, 60, TARGET_PC).label() == "Nézetváltás (1-9)  → PC",
      "nezetvaltas + felulbiralas: %r" % g.Action(ACT_VIEW_CYCLE, 0, 0, 0, 60, TARGET_PC).label())
check(g.Action(g.ACT_MODE_NEXT, 0, 0, 0, 60, TARGET_PHONE).label().endswith("→ telefon"),
      "uzemmodvaltas + felulbiralas")
check(g.Action().label() == "—", "ures cella valtozatlan")

print("\n[25] Hibas alapertelmezes-fajl: reszleges betoltes helyett semmi")
import io, contextlib
bad_json = {"format": "zwift-buttons-keymap", "version": 3,
            "modes": [{"name": "a", "target": 1,
                       "buttons": [{"click": {"type": 1, "code": 80}} for _ in range(5)]}]}
tmpdir = os.path.dirname(path)
bad_path = os.path.join(tmpdir, "bad_default.json")
json.dump(bad_json, open(bad_path, "w", encoding="utf-8"))
saved_defaults = g.DEFAULTS_PATH
try:
    g.DEFAULTS_PATH = g.Path(bad_path)
    app2 = g.App(tk.Toplevel(root))
    root.update()
    check(all(a.type == ACT_NONE for mode in app2.keymap for button in mode for a in button),
          "hiányos alapértelmezésből egyetlen cella sem töltődött be")
    g.DEFAULTS_PATH = g.Path(os.path.join(tmpdir, "nincs_ilyen.json"))
    app3 = g.App(tk.Toplevel(root)); root.update()
    check(all(app3.keymap[m][b][e].type == 0
              for m in range(3) for b in range(5) for e in range(3)),
          "hianyzo fajlnal ures, de konzisztens kiosztas")
finally:
    g.DEFAULTS_PATH = saved_defaults

print("\n[26] Ismetles: felengedes az ismetlesek kozott (kapcsolo)")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51, REPEAT_ENABLED, 2000),
                   event=EV_LONG)
d.wait_visibility(); root.update()
check(d.release_var.get() == 0, "nyomva tartva modban a pipa ki van kapcsolva")
check("nyomva tartva" in d._build_action().label(),
      "felirat: %r" % d._build_action().label())
d.release_var.set(1); d._update_preview(); root.update()
a = d._build_action()
check(a.repeat == REPEAT_ENABLED | REPEAT_RELEASE, "bekapcsolva repeat=3 (kapott %d)" % a.repeat)
check("külön leütések" in a.label(), "felirat: %r" % a.label())
check("külön leütések" in d.preview.cget("text"), "az elonezet is mutatja")
d._on_ok()
check(d.result.repeat == REPEAT_ENABLED | REPEAT_RELEASE, "OK utan megmarad")

print("\n[27] Ismetles kikapcsolva -> a leutes-mod sem szamit")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51, REPEAT_ENABLED | REPEAT_RELEASE, 500),
                   event=EV_LONG)
d.wait_visibility(); root.update()
check(d.repeat_var.get() == 1 and d.release_var.get() == 1, "mindket pipa be")
d.repeat_var.set(0); d._refresh_state(); root.update()
check(d._build_action().repeat == 0, "ismetles nelkul a maszk 0 (kapott %d)" % d._build_action().repeat)
check("ismétlő" not in d._build_action().label(), "a felirat sem emliti")
d._on_cancel()

print("\n[28] Rovid nyomasnal a kuldesi hossz hatarai ervenyesulnek")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28), event=EV_CLICK)
d.wait_visibility(); root.update()
d.hold_ms_var.set(10); d._refresh_state(); root.update()
check(d._build_action().hold_ms == HOLD_MS_MIN, "10 ms -> %d ms" % d._build_action().hold_ms)
d.hold_ms_var.set(99999); d._refresh_state(); root.update()
check(d._build_action().hold_ms == HOLD_MS_MAX, "99999 ms -> %d ms" % d._build_action().hold_ms)
d.hold_ms_var.set(0); d._refresh_state(); root.update()
check(d._build_action().hold_ms == 0 and d._build_action().repeat == 0,
      "0 = rovid impulzus, ismetles nelkul")
d._on_cancel()
d._on_cancel()

print("\n[29] A gyari kiosztasban az ismetlodo muveletek kulon leutesek")
rep_cells = [(m, b, e) for m in range(3) for b in range(5) for e in range(3)
             if app.keymap[m][b][e].repeat & REPEAT_ENABLED]
check(len(rep_cells) == 4, "4 ismetlodo bejegyzes (%d)" % len(rep_cells))
check(all(app.keymap[m][b][e].repeat & REPEAT_RELEASE for m, b, e in rep_cells),
      "mindegyik kulon leutesekkel megy")

print("\n[30] Ervenytelen ismetles-maszk elutasitva")
bad2 = g.empty_keymap()
bad2[0][0][EV_LONG] = g.Action(ACT_KEY, 0, 0x28, 8)   # 8 > REPEAT_MASK
problems = g.validate_config(bad2, g.default_targets())
check(len(problems) == 1 and "ismétlés" in problems[0], "hiba: %s" % (problems[0] if problems else "-"))

print("\n[31] Modosito nyomva tartasa (Alt+Tab)")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, MOD_LALT, 0x2B,
                                       REPEAT_ENABLED | REPEAT_RELEASE, 500),
                   event=EV_LONG)
d.wait_visibility(); root.update()
check(d.holdmod_var.get() == 0, "alapbol nincs bepipalva")
check(d.holdmod_check.instate(["!disabled"]), "kulon leutesek mellett hasznalhato")
d.holdmod_var.set(1); d._update_preview(); root.update()
a = d._build_action()
check(a.repeat == REPEAT_ENABLED | REPEAT_RELEASE | REPEAT_HOLD_MOD,
      "repeat=7 (kapott %d)" % a.repeat)
check("módosító nyomva" in a.label(), "felirat: %r" % a.label())
d._on_ok(); check(d.result.repeat == 7, "OK utan megmarad")

print("\n[32] Nyomva tartva modban a modosito-kapcsolo tiltva")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, MOD_LALT, 0x2B, REPEAT_ENABLED, 500),
                   event=EV_LONG)
d.wait_visibility(); root.update()
check(d.holdmod_check.instate(["disabled"]), "tiltva, mert nincs kulon leutes")
d.release_var.set(1); d._refresh_state(); root.update()
check(d.holdmod_check.instate(["!disabled"]), "kulon leutesre valtva hasznalhatova valik")
d._on_cancel()

print("\n[33] A gyari Alt+Tab lepked tovabb ket ablaknal")
# frissen a gyari fajlbol (az app kiosztasat a korabbi tesztek modositottak)
fresh_km, _ = g._parse_keymap_file(json.loads(g.DEFAULTS_PATH.read_text(encoding="utf-8")))
alt_tab = fresh_km[2][1][EV_LONG]
check(alt_tab.modifier == MOD_LALT and alt_tab.code == 0x2B, "Alt+Tab a helyen")
check(alt_tab.repeat == REPEAT_ENABLED | REPEAT_RELEASE | REPEAT_HOLD_MOD,
      "ismetlodo, kulon leutesek, modosito nyomva (repeat=%d)" % alt_tab.repeat)
check(alt_tab.repeat_ms == 500, "500 ms-onkent lep (kapott %d)" % alt_tab.repeat_ms)
check("módosító nyomva" in alt_tab.label(), "felirat: %r" % alt_tab.label())
check(alt_tab.target == TARGET_PC, "es tovabbra is csak a PC-re megy")

print("\n[34] Eddig fedetlen fooablak-utak")
# refresh_ports hamis portlistaval
class FakePort:
    def __init__(s, dev, desc, man=None, vid=None):
        s.device, s.description, s.manufacturer, s.vid = dev, desc, man, vid
g.list_ports = types.SimpleNamespace(comports=lambda: [
    FakePort("/dev/ttyS0", "soros port"),
    FakePort("/dev/ttyACM0", "XIAO nRF52840", "Seeed")])
app.refresh_ports(); root.update()
check(len(app.port_combo["values"]) == 2, "ket port listazva")
check(app._ports[app.port_combo.current()] == "/dev/ttyACM0",
      "az eszkozre utalo portot valasztja elore")
# Windowson a leirasbol nem latszik, hogy ez az eszkoz: a gyarto-azonosito dont
g.list_ports = types.SimpleNamespace(comports=lambda: [
    FakePort("COM1", "Communications Port (COM1)", "(Standard port types)"),
    FakePort("COM5", "USB Serial Device (COM5)", "Microsoft", 0x2341),
    FakePort("COM7", "USB Serial Device (COM7)", "Microsoft", 0x2886)])
app.refresh_ports(); root.update()
check(app._ports[app.port_combo.current()] == "COM7",
      "Windowson az USB gyarto-azonosito alapjan (kapott: %s)"
      % app._ports[app.port_combo.current()])
g.list_ports = types.SimpleNamespace(comports=lambda: [])
app.refresh_ports(); root.update()
check(app.port_combo.get() == "", "ures lista eseten nincs kivalasztva semmi")

# toggle_connection: kapcsolodas + bontas hamis eszkozzel
import time as _t2
class GoodFw:
    is_open = True
    def __init__(s): s.closed = False; s.lines = []
    def reset_input_buffer(s): pass
    def flush(s): pass
    def write(s, d):
        cmd = d.decode().strip().split()[0]
        s.lines = {"PING": [b"OK ZWIFT_BUTTONS PROTO=6 MODES=3 BUTTONS=5 EVENTS=3 SLOTS=2 CONNS=2\r\n"],
                   "DBG": [b"OK DBG 0\r\n"]}.get(cmd, [b"OK\r\n"])
    def readline(s): _t2.sleep(0.005); return s.lines.pop(0) if s.lines else b""
    def close(s): s.closed = True; s.is_open = False
fake_ser2 = GoodFw()
g.serial = types.SimpleNamespace(Serial=lambda *a, **k: fake_ser2)
g.list_ports = types.SimpleNamespace(comports=lambda: [FakePort("COM3", "XIAO")])
app.refresh_ports(); root.update()
g.messagebox.askyesno = lambda *a, **k: False      # ne olvasson be
app.toggle_connection(); root.update()
check(app.link.connected, "csatlakozott")
check(app.connect_btn.cget("text") == "Bontás", "a gomb felirata valtozott")
app.toggle_connection(); root.update()
check(not app.link.connected and fake_ser2.closed, "bontas lezarta a portot")
check(app.connect_btn.cget("text") == "Csatlakozás", "a gomb felirata visszaallt")

print("\n[35] edit_cell es on_close")
class StubDialog:
    def __init__(s, master, title, action, event):
        s.result = g.Action(ACT_KEY, 0, 0x29)      # Esc
real_dialog = g.ActionDialog
g.ActionDialog = StubDialog
real_wait = app.master.wait_window
app.master.wait_window = lambda w: None
app.dirty = False
app.edit_cell(0, 0, 0); root.update()
check(app.keymap[0][0][0].code == 0x29, "edit_cell atirta a cellat")
check(app.cells[(0, 0, 0)].cget("text")
      == "Esc  → " + g.target_short(app.targets[0]), "a cella felirata frissult")
check(app.dirty, "a modositas piszkosnak jeloli")
g.ActionDialog = real_dialog
app.master.wait_window = real_wait

closed = []
app.master.destroy = lambda: closed.append(True)
g.messagebox.askokcancel = lambda *a, **k: False
app.dirty = True
app.on_close()
check(not closed, "piszkos allapotban a Megse megtartja az ablakot")
g.messagebox.askokcancel = lambda *a, **k: True
app.on_close()
check(closed, "megerositve bezar")

print("\n[36] Ismetles-kapcsolok csak ott aktivak, ahol hatnak")
# media billentyunel a modosito-kapcsolo tiltott (a firmware figyelmen kivul hagyna)
d = g.ActionDialog(root, "t", g.Action(ACT_CONSUMER, 0, 0x00E9,
                                       REPEAT_ENABLED | REPEAT_RELEASE, 70),
                   event=EV_LONG)
d.wait_visibility(); root.update()
check(d.holdmod_check.instate(["disabled"]), "media billentyunel tiltva")
d._on_cancel()
# modosito nelkuli billentyunel is tiltott
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51,
                                       REPEAT_ENABLED | REPEAT_RELEASE, 30),
                   event=EV_LONG)
d.wait_visibility(); root.update()
check(d.holdmod_check.instate(["disabled"]), "modosito nelkul tiltva")
d.mod_vars[MOD_LALT].set(1); d._refresh_state(); root.update()
check(d.holdmod_check.instate(["!disabled"]), "Alt bepipalasa utan hasznalhato")
d._on_cancel()
# ismetles nelkul a "kulon leutesek" is tiltott
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51), event=EV_LONG)
d.wait_visibility(); root.update()
check(d.release_check.instate(["disabled"]), "ismetles nelkul a leutes-mod tiltva")
d.repeat_var.set(1); d._refresh_state(); root.update()
check(d.release_check.instate(["!disabled"]), "ismetlessel hasznalhato")
d._on_cancel()

print("\n[37] Ertelmetlen ismetles-kombinaciok elutasitva")
for mask, why in ((2, "RELEASE ismetles nelkul"), (4, "csak HOLD_MOD"),
                  (5, "HOLD_MOD RELEASE nelkul"), (6, "RELEASE+HOLD ismetles nelkul")):
    bad3 = g.empty_keymap()
    bad3[0][0][EV_LONG] = g.Action(ACT_KEY, MOD_LALT, 0x2B, mask)
    probs = g.validate_config(bad3, g.default_targets())
    check(len(probs) == 1, "rep=%d elutasitva (%s)" % (mask, why))
for mask in (0, 1, 3, 7):
    ok3 = g.empty_keymap()
    ok3[0][0][EV_LONG] = g.Action(ACT_KEY, MOD_LALT, 0x2B, mask)
    check(g.validate_config(ok3, g.default_targets()) == [], "rep=%d elfogadva" % mask)

print("\n[38] Hangasszisztens-kodok a media listaban")
codes = dict(CONSUMER_KEYS)
check(codes.get(0x00CF) is not None, "0x00CF (Voice Command) benne van: %r" % codes.get(0x00CF))
check(codes.get(0x01CB) is not None, "0x01CB (Assistant) benne van: %r" % codes.get(0x01CB))
check(codes.get(0x0040) is not None, "0x0040 (Menu/Home) benne van: %r" % codes.get(0x0040))
check(len(codes) == len(CONSUMER_KEYS), "nincs duplikalt kod a listaban")
check(all(0 <= c <= g.CONSUMER_MAX_USAGE for c in codes),
      "minden listaelem a HID tartomanyon belul van")
# a szerkesztobol tenylegesen kivalaszthato es tulel egy korbeerest
d = g.ActionDialog(root, "t", g.Action(ACT_CONSUMER, 0, 0x00CF), event=EV_LONG)
d.wait_visibility(); root.update()
check(d.consumer_var.get() == 0x00CF, "a szerkeszto a 0x00CF-et valasztja ki")
d._on_ok()
check(d.result.code == 0x00CF and d.result.type == ACT_CONSUMER, "OK utan megmarad")
check("asszisztens" in d.result.label().lower(), "felirat: %r" % d.result.label())

print("\n[39] HID tartomanyon kivuli media kod elutasitva")
bad4 = g.empty_keymap()
bad4[0][0][0] = g.Action(ACT_CONSUMER, 0, 0x0400)
probs = g.validate_config(bad4, g.default_targets())
check(len(probs) == 1 and "tartomány" in probs[0], "0x0400 elutasitva: %s" % probs)
for good in (0x0000, 0x00CF, 0x01CB, g.CONSUMER_MAX_USAGE):
    ok4 = g.empty_keymap()
    ok4[0][0][0] = g.Action(ACT_CONSUMER, 0, good)
    check(g.validate_config(ok4, g.default_targets()) == [], "0x%04X elfogadva" % good)

print("\n[40] Hibas gyokeru JSON nem szall el kezeletlen kivetellel")
import json as _json
bad_path = os.path.join(os.path.dirname(path), "nem_dict.json")
open(bad_path, "w").write("[1, 2, 3]")
g.filedialog.askopenfilename = lambda **k: bad_path
errors = []
real_err = g.messagebox.showerror
g.messagebox.showerror = lambda t, m, **k: errors.append((t, m))
before40 = app.keymap[0][0][0].code
try:
    app.on_open_file(); root.update()
    check(len(errors) == 1, "hibauzenetet kaptunk: %s" % (errors[0][0] if errors else None))
    check(app.keymap[0][0][0].code == before40, "a kiosztas valtozatlan maradt")
except AttributeError as exc:
    check(False, "kezeletlen kivetel: %s" % exc)
finally:
    g.messagebox.showerror = real_err

print("\n[41] Felbeszakadt kuldes: a hibauzenet megmondja, hol tartott")
class HalfSer:
    def __init__(s): s.is_open=True; s.n=0; s.buf=b""
    def reset_input_buffer(s): pass
    def write(s, d):
        s.n += 1
        s.buf = b"" if s.n > 5 else b"OK\n"    # az 6. parancsra elnemul
    def flush(s): pass
    def readline(s):
        d, s.buf = s.buf, b""
        return d
    def close(s): s.is_open=False
link41 = g.DeviceLink()
link41.ser = HalfSer()
try:
    link41.write_config(g.empty_keymap(), g.default_targets())
    check(False, "hibat kellett volna dobnia")
except g.DeviceError as exc:
    msg = str(exc)
    check("5/48" in msg, "kiirja a mar elkuldott mennyiseget: %r" % msg.splitlines()[-1])
    check("f\u00e9lig alkalmazott" in msg, "figyelmeztet a felig alkalmazott allapotra")

print("\n[42] Ujonnan bekapcsolt ismetles alapbol KULON LEUTESEK")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51), event=EV_LONG)  # repeat=0
d.wait_visibility(); root.update()
d.repeat_var.set(1); d._refresh_state(); root.update()
a42 = d._build_action()
check(a42.repeat == (REPEAT_ENABLED | REPEAT_RELEASE),
      "rep=%d (3 = kulon leutesek, 1 = a beragado mod)" % a42.repeat)
d._on_cancel()
# a mar nyomva-tartva modra allitott cella viszont maradjon az
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51, REPEAT_ENABLED, 60), event=EV_LONG)
d.wait_visibility(); root.update()
check(d._build_action().repeat == REPEAT_ENABLED, "a meglevo 'nyomva tartva' nem valtozik")
d._on_cancel()

print("\n[43] Regi (4 elotti) fajl betoltesekor a repeat=1 atalakul")
old_file = os.path.join(os.path.dirname(path), "v3.json")
v3 = {"format": g.FILE_FORMAT, "version": 3, "modes": [
    {"name": "m%d" % m, "target": 1, "buttons": [
        {"click": {"type": ACT_NONE}, "double": {"type": ACT_NONE},
         "long": {"type": ACT_KEY, "modifier": 0, "code": 0x51,
                  "repeat": 1, "repeat_ms": 30}}
        for _ in range(5)]} for m in range(3)]}
json.dump(v3, open(old_file, "w", encoding="utf-8"))
km43, _ = g._parse_keymap_file(json.load(open(old_file, encoding="utf-8")))
check(km43[0][0][EV_LONG].repeat == (REPEAT_ENABLED | REPEAT_RELEASE),
      "a regi repeat=1 -> %d" % km43[0][0][EV_LONG].repeat)
km43b, _ = g._parse_keymap_file(json.load(open(path2, encoding="utf-8")))
check(json.load(open(path2, encoding="utf-8"))["version"] == 5, "a mai fajl 5-os verzioju")

print("\n[44] Kulon leutesek: az ismetlesi ido nem mehet 30 ms ala")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51,
                                       REPEAT_ENABLED | REPEAT_RELEASE, 60),
                   event=EV_LONG)
d.wait_visibility(); root.update()
d.repeat_ms_var.set(10); d._refresh_state(); root.update()
a44 = d._build_action()
check(a44.repeat_ms == 30, "10 ms -> %d ms (a firmware is ennyire huzna fel)" % a44.repeat_ms)
check("30 ms" in a44.label(), "a felirat is a valos erteket mutatja: %r" % a44.label())
d._on_cancel()
# nyomva tartva modban marad a 10 ms
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x51, REPEAT_ENABLED, 10), event=EV_LONG)
d.wait_visibility(); root.update()
check(d._build_action().repeat_ms == 10, "nyomva tartva modban nincs also hatar")
d._on_cancel()

print("\n[45] Fajlba mentes / megnyitas utan nincs 'elveszo munka' figyelmeztetes")
g.filedialog.asksaveasfilename = lambda **k: path2
g.filedialog.askopenfilename = lambda **k: path2
app.dirty = True
app.on_save_file(); root.update()
check(not app.dirty, "mentes utan nincs mentetlen valtozas")
app.dirty = True
app.on_open_file(); root.update()
check(not app.dirty, "megnyitas utan sincs")
app.keymap[0][0][0] = g.Action(ACT_KEY, 0, 0x28)
app.cells[(0, 0, 0)].configure(text="x")
app.dirty = True
check(app.dirty, "szerkesztes utan viszont igen")

print("\n[46] A kuldesi hossz ellenorzese kuldes elott")
km46 = g.empty_keymap()
km46[0][0][EV_LONG] = g.Action(ACT_KEY, 0, 0x28, 0, 60, TARGET_INHERIT, 1000)
probs = g.validate_config(km46, g.default_targets())
check(len(probs) == 1 and "hosszú nyomásnál" in probs[0],
      "hosszu nyomasnal nincs kuldesi hossz: %s" % (probs[0] if probs else "-"))
km46 = g.empty_keymap()
km46[0][0][EV_CLICK] = g.Action(ACT_KEY, 0, 0x28, 0, 60, TARGET_INHERIT, 9000)
probs = g.validate_config(km46, g.default_targets())
check(len(probs) == 1 and "küldési hossz" in probs[0], "9000 ms elutasitva: %s" % probs)
km46 = g.empty_keymap()
km46[0][0][EV_DOUBLE] = g.Action(ACT_KEY, 0, 0x28, REPEAT_ENABLED, 60, TARGET_INHERIT, 0)
probs = g.validate_config(km46, g.default_targets())
check(len(probs) == 1 and "nincs küldési hossz" in probs[0],
      "ismetles hossz nelkul elutasitva: %s" % probs)
for hold in (0, HOLD_MS_MIN, 1000, HOLD_MS_MAX):
    km46 = g.empty_keymap()
    km46[0][0][EV_CLICK] = g.Action(ACT_KEY, 0, 0x28, REPEAT_ENABLED | REPEAT_RELEASE if hold else 0,
                                    100, TARGET_INHERIT, hold)
    check(g.validate_config(km46, g.default_targets()) == [], "%d ms elfogadva" % hold)

print("\n[47] A kuldesi hossz bejarja a JSON korbeerest es latszik a feliraton")
app.keymap[0][0][EV_CLICK] = g.Action(ACT_KEY, 0, 0x28, 0, 60, TARGET_INHERIT, 1500)
app.keymap[0][1][EV_DOUBLE] = g.Action(ACT_CONSUMER, 0, 0x00CF,
                                       REPEAT_ENABLED | REPEAT_RELEASE, 120,
                                       TARGET_PHONE, 2000)
path47 = os.path.join(os.path.dirname(path), "km_hold.json")
g.filedialog.asksaveasfilename = lambda **k: path47
g.filedialog.askopenfilename = lambda **k: path47
app.on_save_file()
app.keymap = g.empty_keymap()
app.on_open_file(); root.update()
check(app.keymap[0][0][EV_CLICK].hold_ms == 1500, "1500 ms tulelte a mentest")
check(app.keymap[0][1][EV_DOUBLE].hold_ms == 2000
      and app.keymap[0][1][EV_DOUBLE].repeat == 3, "a dupla kattintas beallitasai is")
lab = app.keymap[0][0][EV_CLICK].label()
check("1500 ms-ig" in lab and "végig nyomva" in lab, "felirat: %r" % lab)
lab = app.keymap[0][1][EV_DOUBLE].label()
check("2000 ms-ig" in lab and "külön leütések" in lab, "felirat: %r" % lab)
# regi (5 elotti) fajlban nincs hold_ms -> 0 lesz
old47 = json.load(open(path47, encoding="utf-8"))
for mode in old47["modes"]:
    for btn in mode["buttons"]:
        for ev in btn:
            btn[ev].pop("hold_ms", None)
old47["version"] = 4
km47, _ = g._parse_keymap_file(old47)
check(all(km47[m][b][e].hold_ms == 0 for m in range(3) for b in range(5) for e in range(3)),
      "a regi fajlbol 0 kuldesi hossz jon")

print("\n[48] A fokepernyo cella-feliratai")
app.keymap = g.empty_keymap()
app.targets = [TARGET_PC, TARGET_PC, TARGET_ALL]
app.keymap[0][0][EV_CLICK] = g.Action(ACT_KEY, MOD_LALT, 0x2B)                    # Alt+Tab
app.keymap[0][1][EV_LONG] = g.Action(ACT_KEY, MOD_LALT, 0x2B,
                                     REPEAT_ENABLED | REPEAT_RELEASE | REPEAT_HOLD_MOD, 500)
app.keymap[0][2][EV_CLICK] = g.Action(ACT_CONSUMER, 0, 0x00CF, 0, 60, TARGET_PHONE, 2000)
app.keymap[0][3][EV_CLICK] = g.Action(ACT_MODE_NEXT)
app.keymap[2][0][EV_CLICK] = g.Action(ACT_KEY, 0, 0x28)                           # oroklodo
app._refresh_all_cells(); root.update()
t = app.cells[(0, 0, EV_CLICK)].cget("text")
check(t == "Alt+Tab  → PC", "egyszeru parancs: %r" % t)
t = app.cells[(0, 1, EV_LONG)].cget("text")
check(t == "Alt+Tab  (ismétlő)  → PC", "ismetlodo, reszletek nelkul: %r" % t)
check("külön leütések" not in t and "módosító" not in t and "500" not in t,
      "a leutes-mod, a modosito es az ismetlesi ido nem latszik")
t = app.cells[(0, 2, EV_CLICK)].cget("text")
check(t == "Hangasszisztens (Siri/Google)  (2000 ms)  → telefon",
      "kuldesi hossz + felulbiralt cel: %r" % t)
t = app.cells[(0, 3, EV_CLICK)].cget("text")
check(t == "Üzemmód váltás", "uzemmodvaltasnal nincs nyil (nem megy eszkozre): %r" % t)
t = app.cells[(2, 0, EV_CLICK)].cget("text")
check(t == "Enter  → mindkettő", "oroklodo cellanal is latszik a cel: %r" % t)
# az uzemmod celjanak atallitasa frissiti az oroklodo cellakat
app.target_vars[2].set(TARGET_PHONE); app._on_target_changed(2); root.update()
t = app.cells[(2, 0, EV_CLICK)].cget("text")
check(t == "Enter  → telefon", "uzemmod-cel valtasa utan: %r" % t)
check(app.cells[(0, 2, EV_CLICK)].cget("text").endswith("→ telefon"),
      "a felulbiralt cella valtozatlan")

print("\n[49] Desktop Assistant a media listaban")
check(dict(CONSUMER_KEYS)[0x01CB] == "Desktop Assistant",
      "0x01CB neve: %r" % dict(CONSUMER_KEYS)[0x01CB])

print("\n[50] A review altal jelzett Python-hibak")
# a kuldesi hossz csak billentyu/media muveletnel ervenyes (a firmware is ezt mondja)
for atype in (ACT_MODE_NEXT, ACT_VIEW_CYCLE, ACT_NONE):
    km50 = g.empty_keymap()
    km50[0][0][EV_CLICK] = g.Action(atype, 0, 0, 0, 60, TARGET_INHERIT, 500)
    probs = g.validate_config(km50, g.default_targets())
    check(any("billentyű vagy média" in p for p in probs),
          "tipus %d + hossz elutasitva" % atype)
# az ismetles-kapcsolo tiltva, ha nincs kuldesi hossz
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28), event=EV_CLICK)
d.wait_visibility(); root.update()
check(d.repeat_check.instate(["disabled"]), "hossz nelkul az ismetles-kapcsolo tiltva")
d.hold_ms_var.set(1000); d._refresh_state(); root.update()
check(d.repeat_check.instate(["!disabled"]), "hossz mellett hasznalhato")
d._on_cancel()
# a regi fajl atalakitasa nem nema
notes = []
old50 = {"format": g.FILE_FORMAT, "version": 3, "modes": [
    {"target": 1, "buttons": [
        {"click": {"type": ACT_NONE}, "double": {"type": ACT_NONE},
         "long": {"type": ACT_KEY, "code": 0x51, "repeat": 1, "repeat_ms": 30}}
        for _ in range(5)]} for _ in range(3)]}
km50, _ = g._parse_keymap_file(old50, notes)
check(km50[0][0][EV_LONG].repeat == 3, "a regi repeat=1 atalakult")
check(len(notes) == 1 and "15" in notes[0], "figyelmeztetes keletkezett: %r" % (notes[0][:60] if notes else None))
check(g._parse_keymap_file(json.load(open(path2, encoding="utf-8")), []) and True, "mai fajlnal nincs uzenet")
notes2 = []
g._parse_keymap_file(json.load(open(path2, encoding="utf-8")), notes2)
check(notes2 == [], "mai (5-os) fajlnal nincs figyelmeztetes")

print("\n[51] Hibás mentés nem írhatja felül az aktuális kiosztást")
from copy import deepcopy
original = app.keymap
g.filedialog.askopenfilename = lambda **k: bad_path
for change in (
    lambda d: d.update(version=6),
    lambda d: d["modes"].pop(),
    lambda d: d["modes"].__setitem__(0, None),
    lambda d: d["modes"][0].update(target=0),
    lambda d: d["modes"][0]["buttons"][0].pop("click"),
    lambda d: d["modes"][0]["buttons"][0].update(click=[]),
    lambda d: d["modes"][0]["buttons"][0]["click"].update(code=1.5),
    lambda d: d["modes"][0]["buttons"][0]["click"].update(code=256),
):
    invalid = deepcopy(saved)
    change(invalid)
    with open(bad_path, "w", encoding="utf-8") as fh:
        json.dump(invalid, fh)
    errors = []
    g.messagebox.showerror = lambda *a, **k: errors.append(a)
    app.on_open_file()
    check(len(errors) == 1 and app.keymap is original, "hibás fájl elutasítva")

sent.clear()
invalid_map = g.empty_keymap()
invalid_map[2][4][EV_LONG] = g.Action(ACT_NONE, code=65536)
try:
    rl.write_config(invalid_map, g.default_targets())
    check(False, "túl nagy kód elfogadva")
except g.DeviceError:
    check(not sent, "túl nagy kóddal a küldés el sem indult")

print("\n[52] Mentési és felülírási hibák")
from unittest.mock import patch
destination = Path(path2)
old_bytes = destination.read_bytes()
app.dirty = True
g.filedialog.asksaveasfilename = lambda **k: path2
with patch.object(g.os, "fsync", side_effect=OSError("Nincs hely")):
    app.on_save_file()
check(destination.read_bytes() == old_bytes and app.dirty,
      "írási hibánál megmarad a régi fájl és a módosításjelzés")
g.messagebox.askokcancel = lambda *a, **k: False
g.filedialog.askopenfilename = lambda **k: path2
app.on_open_file()
check(app.keymap is original and app.dirty, "a helyi szerkesztés megtartható")
app.link = rl
app.device_synced = False
app.on_read_device()
app.on_save_device()
check(not sent and app.dirty, "eltérő kiosztásnál megszakítható a beolvasás és a mentés")
app.on_write_device()
check(app.device_synced and not app.dirty, "sikeres küldés után egyezik az eszköz")
app.on_save_device()
check(sent[-1] == "SAVE", "küldés után közvetlenül menthető a kiosztás")

print("\n[53] A felvetel a billentyu HELYET veszi, a helyi kiosztastol fuggetlenul")
import keyboard_layout as kl
import hid_tables as ht


class FakeUser32:
    """A Windows ket billentyuzet-fuggvenye egy adott kiosztassal."""
    def __init__(self, rows, signs):
        self.vk = {first + i: signs.get(ch) or ord(ch.upper())
                   for first, row in rows.items() for i, ch in enumerate(row)}
        self.char = {self.vk[first + i]: ch
                     for first, row in rows.items() for i, ch in enumerate(row)}
    def GetKeyboardLayout(self, _thread): return 1
    def MapVirtualKeyExW(self, value, kind, _hkl):
        if kind == 0:
            return next((scan for scan, vk in self.vk.items() if vk == value), 0)
        if kind == 3:
            return self.vk.get(value, 0)
        ch = self.char.get(value, "\0")
        # A Windows a betuket nagybetukent, az onallo ekezetet felso bittel jelzi.
        return ord(ch.upper()) if ch.isascii() else ord(ch)


US = FakeUser32({0x02: "1234567890-=", 0x10: "qwertyuiop[]", 0x1E: "asdfghjkl;'`",
                 0x2B: "\\zxcvbnm,./", 0x56: "<"},
                {"-": 0xBD, "=": 0xBB, "[": 0xDB, "]": 0xDD, ";": 0xBA, "'": 0xDE,
                 "`": 0xC0, "\\": 0xDC, ",": 0xBC, ".": 0xBE, "/": 0xBF, "<": 0xE2})
US.char[0xE2] = "\\"                      # az amerikai kiosztasban ez is „\”
HU = FakeUser32({0x02: "123456789öüó", 0x10: "qwertzuiopőú", 0x1E: "asdfghjkléá0",
                 0x2B: "űyxcvbnm,.-", 0x56: "í"},
                {"ö": 0x30, "ü": 0xBF, "ó": 0xBB, "ő": 0xDB, "ú": 0xDD, "é": 0xBA,
                 "á": 0xDE, "0": 0xC0, "ű": 0xDC, ",": 0xBC, ".": 0xBE, "-": 0xBD,
                 "í": 0xE2})


def key(keysym, keycode=0, state=0, time=0):
    return types.SimpleNamespace(keysym=keysym, keycode=keycode, state=state, time=time)


check(len(set(ht.SCANCODE_TO_HID.values())) == len(ht.SCANCODE_TO_HID) == 48
      and all(c in ht.KEY_NAMES for c in ht.SCANCODE_TO_HID.values()),
      "48 kulonbozo billentyu, mindegyiknek van neve")
# A hely szerinti tabla az amerikai kiosztasnal ugyanazt adja, mint a nev szerinti.
us_names = {"-": "minus", "=": "equal", "[": "bracketleft", "]": "bracketright",
            ";": "semicolon", "'": "apostrophe", "`": "grave", "\\": "backslash",
            ",": "comma", ".": "period", "/": "slash"}
wrong = [ch for scan, vk in US.vk.items() for ch in [US.char[vk]] if scan != 0x56
         and ht.SCANCODE_TO_HID[scan] != ht.keysym_to_hid(us_names.get(ch, ch))]
check(not wrong, "amerikai kiosztasnal egyezik a nev szerinti tablaval (elter: %s)" % wrong)

real_user32 = kl._user32
try:
    for name, layout in (("amerikai", US), ("magyar", HU)):
        kl._user32 = layout
        wrong = [scan for scan, vk in layout.vk.items()
                 if kl.event_to_hid(key("valami", vk)) != ht.SCANCODE_TO_HID[scan]]
        check(not wrong, "Windows, %s kiosztas: mind a 48 billentyu a helyen (rossz: %s)"
              % (name, wrong))
    kl._user32 = HU
    check(kl.event_to_hid(key("z", ord("Z"))) == 0x1C, "a magyar Z az amerikai Y helyen van")
    check(kl.event_to_hid(key("1", 0x61)) == 0x59 and kl.event_to_hid(key("plus", 0x6B)) == 0x57,
          "a numerikus 1 es + nem a felso sori")
    check(kl.event_to_hid(key("Return", 0x0D, 0x40000)) == 0x58
          and kl.event_to_hid(key("Return", 0x0D)) == 0x28, "a ket Enter megkulonboztetve")
    check(kl.event_to_hid(key("F9", 0x78)) == 0x42 and kl.event_to_hid(key("Down", 0x28)) == 0x51,
          "F9 es a Le nyil nev szerint")

    print("\n[54] A nevek Windowson a helyi kiosztas szerintiek")
    check(kl.refresh_key_names(), "a magyar kiosztas mas neveket ad")
    check([ht.KEY_NAMES[c] for c in (0x1C, 0x1D, 0x27, 0x33, 0x35, 0x38, 0x64)]
          == ["Z", "Y", "Ö", "É", "0", "- (kötőjel)", "Í"],
          "Z, Y, Ö, É, 0, -, Í a helyukon")
    check(not kl.refresh_key_names(), "valtozatlan kiosztasnal nincs mit frissiteni")
    d = g.ActionDialog(root, "t", g.Action(), event=EV_CLICK)
    d.wait_visibility(); root.update()
    d._on_key_press(key("z", ord("Z"))); root.update()
    check(d._build_action().code == 0x1C and d.capture.cget("text") == "Z"
          and d.key_combo.get() == "Z", "a szerkeszto is Z-t mutat: %r" % d.key_combo.get())
    d._on_cancel()
    kl._user32 = US
    app.keymap[0][0][0] = g.Action(ACT_KEY, 0, 0x1C)
    g.ActionDialog, app.master.wait_window = StubDialog, lambda w: None
    app.edit_cell(0, 0, 1); root.update()
    g.ActionDialog, app.master.wait_window = real_dialog, real_wait
    check(app.cells[(0, 0, 0)].cget("text").startswith("Y "),
          "kiosztasvaltas utan a cellak is frissulnek: %r" % app.cells[(0, 0, 0)].cget("text"))
    check(ht.KEY_NAMES == kl._US_KEY_NAMES, "amerikai kiosztasnal az eredeti nevek vannak")
finally:
    kl._user32 = real_user32

if sys.platform.startswith("linux"):
    check(kl.event_to_hid(key("z", 0x15 + 8)) == 0x1C
          and kl.event_to_hid(key("eacute", 0x27 + 8)) == 0x33,
          "Linuxon is a hely szamit (Z es É magyar kiosztassal)")
    check(kl.event_to_hid(key("KP_Add", 86)) == 0x57, "a numerikus + Linuxon nev szerint")

print("\n[55] Modositok a felvetelnel")
def record(*steps):
    """Lepesek: '+Shift_R' = lenyom, '-Shift_R' = elenged; az ido lepesenkent 100 ms."""
    d._clear_key()
    for i, step in enumerate(steps):
        sym, _, ms = step[1:].partition("@")
        ev = key(sym, ord(sym.upper()) if len(sym) == 1 else 0, state[0], int(ms or 1000 + 100 * i))
        (d._on_key_press if step[0] == "+" else d._on_key_release)(ev)
    return d._build_action().label()
state = [0]
d = g.ActionDialog(root, "t", g.Action(), event=EV_CLICK)
d.wait_visibility(); root.update()
try:
    kl._user32 = US
    check(record("+Shift_R", "+r", "-r", "-Shift_L") == "R-Shift+R", "jobb Shift+R")
    got = record("+r", "-r")
    check(got == "R", "a jobb Shift nem ragad be a kovetkezo felvetelbe: %r" % got)
    state[0] = 0x0004
    got = record("+Control_R", "+r", "-r", "-Control_R")
    check(got == "R-Ctrl+R", "a jobb Ctrl melle nem kerul bal: %r" % got)
    state[0] = 0x20004
    got = record("+Control_L@5000", "+Alt_R@5000", "+v", "-v", "-Control_L", "-Alt_R")
    check(got == "AltGr+V", "az AltGr al-Ctrl-je kimarad: %r" % got)
    got = record("+Control_L@5000", "+Alt_R@5900", "+v", "-v", "-Alt_R", "-Control_L")
    check(got == "Ctrl+AltGr+V", "a valodi Ctrl megmarad: %r" % got)
    state[0] = 0x0005
    check(record("+r") == "Ctrl+Shift+R", "a mezon kivul lenyomott modosito is szamit")
    state[0] = 0
    d._clear_key()
    d._on_key_press(key("Shift_L")); d._on_key_press(key("Control_L")); root.update()
    check(d.capture.cget("text") == "Ctrl+Shift+…",
          "a nyomva tartott modositok latszanak: %r" % d.capture.cget("text"))
    d._on_key_release(key("Shift_L")); d._on_key_release(key("Control_L")); root.update()
    check(d.capture.cget("text") == "", "elengedve eltunnek")
    record("+Control_L", "+r", "-r", "-Control_L")
    d._on_key_press(key("XF86AudioMute", 0xAD)); root.update()
    check("nem vehető fel" in d.capture.cget("text") and d._build_action().label() == "Ctrl+R",
          "ismeretlen billentyunel szol, es a beallitas marad: %r" % d.capture.cget("text"))
finally:
    kl._user32 = real_user32
d._on_cancel()

print("\n[56] Begepelt szamok a szerkesztoben")
def typed(spin, text):
    spin.delete(0, "end"); spin.insert(0, text)
    spin.focus_force(); root.update()
    spin.event_generate("<KeyRelease-0>"); root.update()
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28), event=EV_CLICK)
d.wait_visibility(); root.update()
typed(d.hold_spin, "1000")
check(d.repeat_check.instate(["!disabled"]), "begepelt hossz utan az ismetles bekapcsolhato")
d.repeat_check.invoke(); root.update()
check("1000 ms-ig" in d.preview.cget("text") and "ismétlő" in d.preview.cget("text"),
      "az elonezet koveti: %r" % d.preview.cget("text"))
typed(d.hold_spin, "")
typed(d.hold_spin, "500")
check(d._build_action().hold_ms == 500 and d._build_action().repeat,
      "az atmenetileg ures mezo nem kapcsolja ki az ismetlest")
typed(d.repeat_spin, "250")
check("250 ms" in d.preview.cget("text"), "a begepelt ismetlesi ido is latszik")
typed(d.hold_spin, "0")
check(not d._build_action().repeat and d.repeat_check.instate(["disabled"]),
      "0 hossznal viszont nincs ismetles")
d._on_cancel()

print("\n[57] A szerkeszto nem irja at csendben, amit nem ismer, es kifer a kepernyore")
d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x87, 3, 5000), event=EV_LONG)
d.wait_visibility(); root.update()
check(d.key_combo.get() == "0x87", "a listaban nem szereplo kod is latszik: %r" % d.key_combo.get())
d._on_ok()
check(d.result.code == 0x87 and d.result.repeat_ms == 5000,
      "OK utan is megmarad a kod es az 5000 ms (kapott: 0x%02X, %d)"
      % (d.result.code, d.result.repeat_ms))
for ev in (EV_CLICK, EV_LONG):
    d = g.ActionDialog(root, "t", g.Action(ACT_KEY, 0, 0x28), event=ev)
    d.wait_visibility(); root.update()
    # 1280x720 (ennyi marad a 1920x1080-bol 150%-os nagyitasnal), cimsorral es talcaval
    check(d.winfo_reqheight() <= 650 and d.winfo_reqwidth() <= 1280,
          "%s: %dx%d" % (ht.EVENT_NAMES[ev], d.winfo_reqwidth(), d.winfo_reqheight()))
    d._on_cancel()

print("\n[58] Ami csak az eszkoz RAM-jaban van, nem vesz el szo nelkul")
class RamLink(RecordingLink):
    def __init__(self):
        super().__init__(); self.up = True; self.fail = False
    @property
    def connected(self): return self.up
    def close(self): self.up = False
    def command(self, cmd, timeout=2.0):
        if cmd == "SAVE" and self.fail: raise g.DeviceError("nem ment")
        return super().command(cmd, timeout)
    def read_config(self, timeout=6.0): return g.empty_keymap(), g.default_targets()
asked = []
def device(answer, sent_to_device=True):
    """Uj kapcsolat, rajta elkuldott, de el nem mentett kiosztassal."""
    asked.clear(); closed.clear()
    app.link, app.dirty, app.device_unsaved = RamLink(), False, False
    app.keymap, app.targets = g.empty_keymap(), g.default_targets()
    g.messagebox.askyesnocancel = lambda t, m, **k: asked.append(m) or answer
    g.messagebox.askokcancel = lambda t, m, **k: asked.append(m) or bool(answer)
    if sent_to_device: app.on_write_device()
    sent.clear()
    return app.link
link = device(True, sent_to_device=False); app.toggle_connection()
check(not asked and not link.up, "ha nem kuldtunk semmit, a bontas nem kerdez")
link = device(None); app.toggle_connection()
check(len(asked) == 1 and link.up and not sent, "bontas: Mégse -> a kapcsolat marad")
link = device(True); app.toggle_connection()
check(sent == ["SAVE"] and not link.up, "bontas: Igen -> ment, aztan bont")
link = device(True); link.fail = True; app.toggle_connection()
check(link.up and app.device_unsaved, "sikertelen mentesnel nem bont")
link = device(False); app.toggle_connection(); app.on_close()
check(len(asked) == 1 and not sent and closed, "Nem -> mentes nelkul bont, kilepeskor sem kerdez ujra")
link = device(True); app.on_close()
check(sent == ["SAVE"] and closed, "kilepes: Igen -> ment, aztan bezar")
link = device(None); app.on_close()
check(not closed and link.up, "kilepes: Mégse -> nyitva marad")
link = device(None); app.on_save_device(); asked.clear(); app.on_close()
check(not asked and closed, "elmentett kiosztasnal nincs kerdes")
link = device(None); link.close(); app.on_close()
check(len(asked) == 1 and not closed, "megszakadt kapcsolatnal is figyelmeztet kilepeskor")
link = device(None, sent_to_device=False)
g.messagebox.askyesno = lambda *a, **k: True
app.on_device_defaults()
check(app.device_unsaved, "a gyari visszaallitas is csak a RAM-ban van")
for changed in (False, True):
    link = device(None, sent_to_device=False)
    with patch.object(g, "PeersDialog", lambda *a: types.SimpleNamespace(changed=changed)), \
            patch.object(app.master, "wait_window", lambda w: None):
        app.on_peers()
    check(app.device_unsaved == changed, "hozzarendeles (valtozott: %s)" % changed)
pd = g.PeersDialog(root, FakeLink())
pd.wait_visibility(); root.update()
check(not pd.changed, "a hozzarendelo ablak megnyitasa nem valtoztatas")
pd._clear(0); check(pd.changed, "a fiok torlese az")
pd._close()

root.destroy()
print("\n" + ("HIBAK: %d" % len(fails) if fails else "MINDEN GUI TESZT SIKERES"))
sys.exit(1 if fails else 0)
