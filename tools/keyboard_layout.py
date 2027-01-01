"""Melyik billentyűt nyomták le, és mi van ráírva?

Az eszköz a billentyű HELYÉT küldi el (HID kód), nem a karaktert: hogy abból
„z” vagy „y” lesz, azt a fogadó gép kiosztása dönti el. A Tkinter keysym viszont
már a helyi kiosztás szerinti karakter neve. Abból kiindulva magyar
billentyűzeten a Z és az Y felcserélődne, az ékezetes betűket pedig fel sem
lehetne venni. Ezért itt a billentyű helyét kérdezzük meg a rendszertől.
"""

import sys

from hid_tables import (
    KEY_NAMES, MODIFIER_KEYSYMS, MOD_LALT, MOD_LCTRL, MOD_LSHIFT, MOD_RALT,
    MOD_RCTRL, MOD_RSHIFT, SCANCODE_TO_HID, SIGN_NAMES, WIN_NUMPAD_VK_TO_HID,
    keysym_to_hid,
)


def _load_user32():
    """A Windows billentyűzet-függvényei; más rendszeren None."""
    if sys.platform != "win32":
        return None
    import ctypes
    # Saját példány: a közös ctypes.windll típusait más modul is átírhatja.
    user32 = ctypes.WinDLL("user32")
    user32.GetKeyboardLayout.argtypes = [ctypes.c_uint32]
    user32.GetKeyboardLayout.restype = ctypes.c_void_p
    user32.MapVirtualKeyExW.argtypes = [ctypes.c_uint, ctypes.c_uint, ctypes.c_void_p]
    user32.MapVirtualKeyExW.restype = ctypes.c_uint
    return user32


_user32 = _load_user32()

# A MapVirtualKeyEx átalakításai (MAPVK_*)
_VK_TO_SCANCODE = 0
_VK_TO_CHAR = 2
_SCANCODE_TO_VK = 3

_VK_RETURN = 0x0D
_EXTENDED_KEY = 0x40000  # az event.state ezzel jelzi a numerikus Entert

# A karaktert író billentyűk kódjai a Windowson: 0–9, A–Z és a jelek (VK_OEM_*).
_CHAR_VKS = (set(range(0x30, 0x3A)) | set(range(0x41, 0x5B)) | set(range(0xBA, 0xC1))
             | set(range(0xDB, 0xE0)) | {0xE2})

_US_KEY_NAMES = dict(KEY_NAMES)


def _map_key(value, conversion):
    return _user32.MapVirtualKeyExW(value, conversion, _user32.GetKeyboardLayout(0))


def event_to_hid(event):
    """Tkinter billentyű-esemény -> HID kód; None, ha a billentyű ismeretlen."""
    code = None
    if _user32 is not None:
        vk = event.keycode
        if vk in _CHAR_VKS:
            code = SCANCODE_TO_HID.get(_map_key(vk, _VK_TO_SCANCODE))
        elif vk == _VK_RETURN and event.state & _EXTENDED_KEY:
            code = keysym_to_hid("KP_Enter")
        else:
            code = WIN_NUMPAD_VK_TO_HID.get(vk)
    elif sys.platform.startswith("linux"):
        # Az X11 keycode 8-cal több a Linux billentyűkódjánál, az pedig a
        # karaktert író billentyűknél megegyezik a scan-kóddal.
        code = SCANCODE_TO_HID.get(event.keycode - 8)
    # A nyilak, az F1, az Enter… keysym-e minden kiosztásban ugyanaz.
    return keysym_to_hid(event.keysym) if code is None else code


def refresh_key_names():
    """A KEY_NAMES igazítása a Windowson éppen beállított kiosztáshoz.

    Magyar kiosztásnál így a 0x1C neve „Z”, a 0x27-é „Ö”: az, ami a billentyűn is
    áll. Más rendszeren az amerikai kiosztás szerinti nevek maradnak.
    True = változtak a nevek, a feliratokat újra kell írni.
    """
    if _user32 is None:
        return False
    names = dict(_US_KEY_NAMES)
    for scancode, code in SCANCODE_TO_HID.items():
        vk = _map_key(scancode, _SCANCODE_TO_VK)
        # A felső bitek csak az önálló ékezetet (dead key) jelölik.
        char = chr(_map_key(vk, _VK_TO_CHAR) & 0x7FFF)
        if char.isprintable() and not char.isspace():
            upper = char.upper()
            names[code] = SIGN_NAMES.get(char, upper if len(upper) == 1 else char)
    if names[0x64] == names[0x31]:
        # Az amerikai kiosztásban mindkettő „\”: így nem lehetne megkülönböztetni.
        names[0x64] = _US_KEY_NAMES[0x64]
    if names == KEY_NAMES:
        return False
    KEY_NAMES.update(names)
    return True


class HeldModifiers:
    """A felvevő mezőben éppen nyomva tartott módosítók.

    Két windowsos sajátosságot is kezel:
      - AltGr lenyomásakor a Windows egy bal Ctrl-t is jelent, amit senki nem
        nyomott meg: az AltGr+V-ből így Ctrl+AltGr+V lenne;
      - a Tkinter a jobb Shift ELENGEDÉSÉT is Shift_L néven adja át: egyetlen
        lenyomás után minden további felvételben benne maradna.
    """

    # Ennyi idővel (ms) az AltGr előtt jelentett Ctrl a Windowsé.
    ALTGR_CTRL_MS = 50

    # event.state bitje -> (bal, jobb) módosító
    STATE_BITS = ((0x0001, MOD_LSHIFT, MOD_RSHIFT),
                  (0x0004, MOD_LCTRL, MOD_RCTRL),
                  (0x20000, MOD_LALT, MOD_RALT))  # csak Windowson

    def __init__(self):
        self.clear()

    def clear(self):
        self._held = 0
        self._ctrl_since = 0
        self._altgr_ctrl = False

    def press(self, event):
        """True, ha az esemény egy módosítóé."""
        bit = MODIFIER_KEYSYMS.get(event.keysym)
        if bit is None:
            return False
        if bit == MOD_LCTRL and not self._held & MOD_LCTRL:
            self._ctrl_since = event.time
        if (bit == MOD_RALT and _user32 is not None and self._held & MOD_LCTRL
                and event.time - self._ctrl_since <= self.ALTGR_CTRL_MS):
            self._altgr_ctrl = True
        self._held |= bit
        return True

    def release(self, event):
        """True, ha az esemény egy módosítóé."""
        bits = MODIFIER_KEYSYMS.get(event.keysym)
        if bits is None:
            return False
        if bits in (MOD_LSHIFT, MOD_RSHIFT):
            bits = MOD_LSHIFT | MOD_RSHIFT
        elif bits == MOD_RALT and self._altgr_ctrl:
            self._altgr_ctrl = False
            bits |= MOD_LCTRL
        self._held &= ~bits
        return True

    def mask(self, state=0):
        """A módosítók bitmaszkja.

        Az `event.state` pótolja azt, aminek a lenyomásáról a mező lemaradt; hogy
        az bal vagy jobb oldali volt-e, abból nem derül ki.
        """
        mask = self._held
        for flag, left, right in self.STATE_BITS:
            if state & flag and not mask & (left | right):
                mask |= left
        if self._altgr_ctrl:
            mask &= ~MOD_LCTRL
        return mask
