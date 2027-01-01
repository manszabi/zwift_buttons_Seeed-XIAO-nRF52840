"""HID billentyűkódok és Tkinter keysym -> HID leképezés.

A kódok a USB HID Usage Tables (Keyboard/Keypad page 0x07, Consumer page 0x0C)
szerintiek, ugyanazok, amiket az Adafruit TinyUSB `HID_KEY_*` és
`HID_USAGE_CONSUMER_*` makrói használnak.
"""

# --- Művelet-típusok (egyeznek a firmware ZwActionType enumjával) ---
ACT_NONE = 0
ACT_KEY = 1
ACT_CONSUMER = 2
ACT_MODE_NEXT = 3
ACT_VIEW_CYCLE = 4
ACT_TYPE_COUNT = 5  # érvényesség-ellenőrzéshez (egyezik a firmware-rel)

# --- Események (egyeznek a firmware ZwEvent enumjával) ---
EV_CLICK = 0
EV_DOUBLE = 1
EV_LONG = 2

EVENT_NAMES = ["Rövid nyomás", "Dupla kattintás", "Hosszú nyomás"]
EVENT_KEYS = ["click", "double", "long"]
MODE_NAMES = ["Normál (Zwift)", "Verseny / Edzés", "Média vezérlő"]

# --- Cél-eszköz fiókok (egyeznek a firmware ZW_SLOT_* / ZW_TARGET_* értékeivel) ---
SLOT_PC = 0
SLOT_PHONE = 1
SLOT_NAMES = ["Windows PC", "Telefon"]

TARGET_PC = 1 << SLOT_PC       # 0x01
TARGET_PHONE = 1 << SLOT_PHONE  # 0x02
TARGET_ALL = TARGET_PC | TARGET_PHONE

TARGET_CHOICES = [
    (TARGET_PC, "Csak a Windows PC-re"),
    (TARGET_PHONE, "Csak a telefonra"),
    (TARGET_ALL, "Mindkét eszközre"),
]

# A firmware gyári beállítása: a Zwift vezérlés a PC-re, a média mindkettőre.
DEFAULT_TARGETS = [TARGET_PC, TARGET_PC, TARGET_ALL]


# --- Ismétlés bitjei (egyeznek a firmware ZW_REPEAT_* értékeivel) ---
#
# A HID billentyűzet-jelentés a billentyű ÁLLAPOTÁT írja le, nem egy leütést:
# felengedés nélkül ismételve a host végig lenyomva tartottnak látja, és a
# saját sebességével pörgeti – a beállított ismétlési idő így nem érvényesül.
# A REPEAT_HOLD_MOD csak a REPEAT_RELEASE mellett értelmes: ilyenkor az
# ismétlések között csak a billentyű engedődik fel, a módosító (Alt, Ctrl, …)
# végig nyomva marad. Ez kell az Alt+Tab ablakváltáshoz: a Windows csak addig
# lépked tovább, amíg az Alt nyomva van.
REPEAT_ENABLED = 0x01
REPEAT_RELEASE = 0x02
REPEAT_HOLD_MOD = 0x04
REPEAT_MASK = REPEAT_ENABLED | REPEAT_RELEASE | REPEAT_HOLD_MOD

# Külön leütéseknél a firmware a leütés-impulzus (20 ms) miatt ennél rövidebb
# ismétlési időt nem tud tartani, és csendben felhúzná – lásd repeatInterval().
REPEAT_MIN_MS_RELEASE = 30

# A rövid és a dupla nyomásnál beállítható, hogy a parancs meddig menjen ki
# (ms). 0 = a korábbi viselkedés, azaz egyetlen rövid impulzus. Amíg tart,
# az eszköz más parancsot nem küld, ezért van felső határ (ZW_MAX_HOLD_MS).
HOLD_MS_MAX = 5000
HOLD_MS_MIN = 50


# A műveletenkénti felülbírálás választéka (0 = az üzemmód célpontja).
TARGET_INHERIT = 0

TARGET_SHORT = {TARGET_PC: "PC", TARGET_PHONE: "telefon", TARGET_ALL: "mindkettő"}


def target_short(mask):
    return TARGET_SHORT.get(mask, f"0x{mask:02X}")


def target_label(mask):
    for value, name in TARGET_CHOICES:
        if value == mask:
            return name
    return f"Ismeretlen (0x{mask:02X})"

# --- Módosító bitek (KEYBOARD_MODIFIER_*) ---
MOD_LCTRL = 0x01
MOD_LSHIFT = 0x02
MOD_LALT = 0x04
MOD_LGUI = 0x08
MOD_RCTRL = 0x10
MOD_RSHIFT = 0x20
MOD_RALT = 0x40
MOD_RGUI = 0x80

# Sorrend számít: a felirat ebben a sorrendben áll össze.
MODIFIERS = [
    (MOD_LCTRL, "Ctrl"),
    (MOD_LSHIFT, "Shift"),
    (MOD_LALT, "Alt"),
    (MOD_LGUI, "Win"),
    (MOD_RCTRL, "R-Ctrl"),
    (MOD_RSHIFT, "R-Shift"),
    (MOD_RALT, "AltGr"),
    (MOD_RGUI, "R-Win"),
]


def _build_key_names():
    names = {0x00: "(nincs)"}
    for i in range(26):
        names[0x04 + i] = chr(ord("A") + i)
    for i in range(9):
        names[0x1E + i] = str(i + 1)
    names[0x27] = "0"
    names.update({
        0x28: "Enter",
        0x29: "Esc",
        0x2A: "Backspace",
        0x2B: "Tab",
        0x2C: "Szóköz",
        0x2D: "- (kötőjel)",
        0x2E: "= (egyenlő)",
        0x2F: "[",
        0x30: "]",
        0x31: "\\",
        0x32: "# (Europe1)",
        0x33: "; (pontosvessző)",
        0x34: "' (aposztróf)",
        0x35: "` (backtick)",
        0x36: ", (vessző)",
        0x37: ". (pont)",
        0x38: "/ (per)",
        0x39: "Caps Lock",
    })
    for i in range(12):
        names[0x3A + i] = f"F{i + 1}"
    names.update({
        0x46: "Print Screen",
        0x47: "Scroll Lock",
        0x48: "Pause",
        0x49: "Insert",
        0x4A: "Home",
        0x4B: "Page Up",
        0x4C: "Delete",
        0x4D: "End",
        0x4E: "Page Down",
        0x4F: "Jobbra nyíl",
        0x50: "Balra nyíl",
        0x51: "Le nyíl",
        0x52: "Fel nyíl",
        0x53: "Num Lock",
        0x54: "Numpad /",
        0x55: "Numpad *",
        0x56: "Numpad -",
        0x57: "Numpad +",
        0x58: "Numpad Enter",
    })
    for i in range(9):
        names[0x59 + i] = f"Numpad {i + 1}"
    names.update({
        0x62: "Numpad 0",
        0x63: "Numpad .",
        0x64: "Í / < (a bal Shift mellett)",
        0x65: "Menü (Application)",
    })
    for i in range(12):
        names[0x68 + i] = f"F{i + 13}"
    return names


# HID keycode -> emberi olvasható név. A kód egy billentyű HELYÉT jelöli, a nevek
# az amerikai kiosztás szerintiek; Windowson a keyboard_layout.py a helyi
# kiosztáshoz igazítja őket.
KEY_NAMES = _build_key_names()

# Jel -> magyarázattal bővített név: a magában álló „-” vagy „,” alig látszana.
SIGN_NAMES = {KEY_NAMES[code][0]: KEY_NAMES[code]
              for code in (0x2D, 0x2E, 0x33, 0x34, 0x35, 0x36, 0x37, 0x38)}

# A legördülő listában használt sorrend
KEY_CHOICES = sorted(KEY_NAMES.items(), key=lambda kv: kv[0])


def _build_keysym_map():
    m = {}
    for i in range(26):
        ch = chr(ord("a") + i)
        m[ch] = 0x04 + i
        m[ch.upper()] = 0x04 + i
    for i in range(9):
        m[str(i + 1)] = 0x1E + i
    m["0"] = 0x27
    m.update({
        "Return": 0x28,
        "Escape": 0x29,
        "BackSpace": 0x2A,
        "Tab": 0x2B,
        "ISO_Left_Tab": 0x2B,
        "space": 0x2C,
        "minus": 0x2D,
        "equal": 0x2E,
        "bracketleft": 0x2F,
        "bracketright": 0x30,
        "backslash": 0x31,
        "semicolon": 0x33,
        "apostrophe": 0x34,
        "grave": 0x35,
        "comma": 0x36,
        "period": 0x37,
        "slash": 0x38,
        "Caps_Lock": 0x39,
        # Shift-tel elért jelek: a fizikai billentyűre képezzük le
        "exclam": 0x1E, "at": 0x1F, "numbersign": 0x20, "dollar": 0x21,
        "percent": 0x22, "asciicircum": 0x23, "ampersand": 0x24,
        "asterisk": 0x25, "parenleft": 0x26, "parenright": 0x27,
        "underscore": 0x2D, "plus": 0x2E, "braceleft": 0x2F,
        "braceright": 0x30, "bar": 0x31, "colon": 0x33, "quotedbl": 0x34,
        "asciitilde": 0x35, "less": 0x36, "greater": 0x37, "question": 0x38,
        # Navigáció / vezérlés
        "Print": 0x46, "Sys_Req": 0x46, "Scroll_Lock": 0x47, "Pause": 0x48,
        "Insert": 0x49, "Home": 0x4A, "Prior": 0x4B, "Delete": 0x4C,
        "End": 0x4D, "Next": 0x4E,
        "Right": 0x4F, "Left": 0x50, "Down": 0x51, "Up": 0x52,
        "Num_Lock": 0x53,
        "KP_Divide": 0x54, "KP_Multiply": 0x55, "KP_Subtract": 0x56,
        "KP_Add": 0x57, "KP_Enter": 0x58, "KP_Decimal": 0x63,
        "KP_Delete": 0x63, "KP_Separator": 0x63,
        "Menu": 0x65, "App": 0x65,
    })
    for i in range(24):
        m[f"F{i + 1}"] = (0x3A + i) if i < 12 else (0x68 + i - 12)
    for i in range(9):
        m[f"KP_{i + 1}"] = 0x59 + i
    m["KP_0"] = 0x62
    # Numpad Num Lock nélkül (X11 nevek)
    m.update({
        "KP_End": 0x59, "KP_Down": 0x5A, "KP_Next": 0x5B, "KP_Left": 0x5C,
        "KP_Begin": 0x5D, "KP_Right": 0x5E, "KP_Home": 0x5F, "KP_Up": 0x60,
        "KP_Prior": 0x61, "KP_Insert": 0x62,
    })
    return m


KEYSYM_TO_HID = _build_keysym_map()


def _build_scancode_map():
    """PC-s scan-kód -> HID keycode a karaktert író billentyűkre.

    Mindkettő a billentyű helyét jelöli, a helyi kiosztástól függetlenül.
    """
    rows = {
        0x02: (0x1E, 0x1F, 0x20, 0x21, 0x22, 0x23, 0x24, 0x25, 0x26, 0x27,
               0x2D, 0x2E),                                       # 1 … 0 - =
        0x10: (0x14, 0x1A, 0x08, 0x15, 0x17, 0x1C, 0x18, 0x0C, 0x12, 0x13,
               0x2F, 0x30),                                       # Q … P [ ]
        0x1E: (0x04, 0x16, 0x07, 0x09, 0x0A, 0x0B, 0x0D, 0x0E, 0x0F,
               0x33, 0x34, 0x35),                                 # A … L ; ' `
        0x2B: (0x31, 0x1D, 0x1B, 0x06, 0x19, 0x05, 0x11, 0x10,
               0x36, 0x37, 0x38),                                 # \ Z … M , . /
        0x56: (0x64,),                                            # a bal Shift mellett
    }
    return {first + i: code for first, codes in rows.items()
            for i, code in enumerate(codes)}


SCANCODE_TO_HID = _build_scancode_map()

# A Windowson a Tkinter a numerikus billentyűket a főbillentyűzetével azonos néven
# („7”, „plus”) jelenti; megkülönböztetni csak a virtuális kódjukról lehet őket.
WIN_NUMPAD_VK_TO_HID = {
    0x60: 0x62, 0x6A: 0x55, 0x6B: 0x57, 0x6D: 0x56, 0x6E: 0x63, 0x6F: 0x54,
}
WIN_NUMPAD_VK_TO_HID.update({0x61 + i: 0x59 + i for i in range(9)})

# Módosító billentyűk keysym -> módosító bit
MODIFIER_KEYSYMS = {
    "Control_L": MOD_LCTRL,
    "Control_R": MOD_RCTRL,
    "Shift_L": MOD_LSHIFT,
    "Shift_R": MOD_RSHIFT,
    "Alt_L": MOD_LALT,
    "Alt_R": MOD_RALT,
    "Meta_L": MOD_LALT,
    "Meta_R": MOD_RALT,
    "ISO_Level3_Shift": MOD_RALT,
    "Super_L": MOD_LGUI,
    "Super_R": MOD_RGUI,
    "Win_L": MOD_LGUI,
    "Win_R": MOD_RGUI,
}

# --- Média (consumer) usage kódok ---
#
# A HID jelentés-leíró (TUD_HID_REPORT_DESC_CONSUMER) a 0x0000..0x03FF
# tartományt hirdeti meg, ezért ennél nagyobb kódot hiába küldenénk ki: a
# fogadó eszköz eldobná.
CONSUMER_MAX_USAGE = 0x03FF

CONSUMER_KEYS = [
    (0x00CD, "Lejátszás / Szünet"),
    (0x00B0, "Lejátszás"),
    (0x00B1, "Szünet"),
    (0x00B7, "Stop"),
    (0x00B5, "Következő szám"),
    (0x00B6, "Előző szám"),
    (0x00B3, "Gyors előre"),
    (0x00B4, "Visszatekerés"),
    (0x00E2, "Némítás"),
    (0x00E9, "Hangerő +"),
    (0x00EA, "Hangerő -"),
    (0x006F, "Fényerő +"),
    (0x0070, "Fényerő -"),
    # Hangasszisztens.
    #   0x00CF = „Voice Command" (HID szabvány). A Linux/Android bemeneti réteg
    #           KEY_VOICECOMMAND-ként veszi át (hid-input.c: case 0x0cf), amit a
    #           Generic.kl a VOICE_ASSIST gombra képez le -> elindul a Segéd.
    #           Apple ezt jelöli meg a Siri indítására, de BLE HID-ről iPhone-on
    #           nem megbízható (lásd a tools/README.md megjegyzését).
    #   0x01CB = „AL Context-aware Desktop Assistant" -> KEY_ASSISTANT -> ASSIST
    #           (a listában: Desktop Assistant).
    (0x00CF, "Hangasszisztens (Siri/Google)"),
    (0x01CB, "Desktop Assistant"),
    (0x0040, "Menü / Home gomb"),
    (0x0183, "Médialejátszó indítása"),
    (0x018A, "E-mail"),
    (0x0192, "Számológép"),
    (0x0194, "Fájlkezelő"),
    (0x0221, "Keresés"),
    (0x0223, "Böngésző: Kezdőlap"),
    (0x0224, "Böngésző: Vissza"),
    (0x0225, "Böngésző: Előre"),
    (0x0226, "Böngésző: Leállítás"),
    (0x0227, "Böngésző: Frissítés"),
    (0x022A, "Könyvjelzők"),
]

CONSUMER_NAMES = dict(CONSUMER_KEYS)


def modifier_label(modifier):
    """0x0C -> 'Alt+Win'"""
    return "+".join(name for bit, name in MODIFIERS if modifier & bit)


def key_label(modifier, code):
    """Billentyű-kombináció felirata, pl. 'Ctrl+Alt+R'."""
    name = KEY_NAMES.get(code, f"0x{code:02X}")
    mods = modifier_label(modifier)
    return (mods + "+" + name) if mods else name


def consumer_label(code):
    return CONSUMER_NAMES.get(code, f"Média 0x{code:04X}")


def keysym_to_hid(keysym):
    """Tkinter keysym -> HID keycode, vagy None ha nem ismert."""
    return KEYSYM_TO_HID.get(keysym)
