# 🧪 Tesztek

Ezek a tesztek **valódi hardver nélkül** futnak, mégis a **valódi kódot**
vizsgálják: a firmware `.ino` fájlját és a konfiguráló program Python
moduljait – nem másolatot, nem újraírt logikát.

## Futtatás

```bash
tools/tests/run_all.sh
```

Szükséges: `g++`, `python3` a `tkinter` modullal, és fejnélküli (kijelző
nélküli) futtatáshoz `xvfb-run`.

Debian / Ubuntu:

```bash
sudo apt install g++ python3-tk xvfb
```

Ha a rendszer alapértelmezett `python3`-ában nincs tkinter, a parancsfájl
magától megkeres egy alkalmasat; kézzel is megadható:

```bash
PYTHON=/usr/bin/python3.12 tools/tests/run_all.sh
```

Windowson a felület tesztje és a valódi leütéseket küldő teszt futtatható:

```bash
python tools/tests/gui_test.py
python tools/tests/windows_keys_test.py
```

A második alatt ne nyúlj a géphez: a leütéseket az éppen elöl lévő ablak kapja.

## Mit futtat

| Teszt | Mit vizsgál |
|-------|-------------|
| `firmware_test.cpp` | A teljes `.ino` a `stubs/` alatti Arduino/BLE/LittleFS utánzatok ellen: gombkezelés, ismétlés, időzített küldés, cél-eszközök, kapcsolat-vesztés, beragadt gomb, watchdog, akkumulátor-jelzés, mentés/betöltés, formátum-migráció, soros protokoll. Több mint 100 tesztcsoport. |
| `single_conn.cpp` | Ugyanaz a firmware `ZW_MAX_CONNECTIONS=1`-gyel fordítva – az egykapcsolatos mód is működőképes marad. |
| `gui_test.py` | A valódi Tkinter felület felépítése és végigkattintgatása: szerkesztő ablak, billentyű-felvétel, ellenőrzések, JSON mentés/betöltés, cella-feliratok. A Windows billentyűzet-függvényeit utánzat helyettesíti, amerikai és magyar kiosztással. Több mint 260 ellenőrzés. |
| `windows_keys_test.py` | Csak Windowson: a szerkesztő ablak **valódi leütéseket** kap, amerikai és magyar kiosztással. Ellenőrzi mind a 48 karakteres billentyű nevét és kódját, a numerikus billentyűket és a módosítókat (jobb Shift, AltGr). |
| `integration_test.py` | A valódi Python `DeviceLink` a valódi firmware-kóddal beszélget: a `bridge.cpp` a lefordított firmware-t soros hídként futtatja, a program pedig ezen keresztül olvassa/írja a kiosztást. A két oldal értékellenőrzését 2500 reprodukálható esettel hasonlítja össze. |
| `conn_test.py` | Kapcsolat-hibák: nem nyitható port, néma eszköz, régi protokoll-verzió, bontás. |
| `proto_test.py` | A soros protokoll mezői és a `default_keymap.json` egyezése a firmware gyári kiosztásával. |

## Amit a stubok tudnak

A `stubs/` könyvtár minimális, de a lényeges viselkedésben **hűséges**
utánzata az Arduino, a Bluefruit BLE és a LittleFS API-nak:

- a HID jelentések **állapotként** viselkednek (a felengedés külön esemény), és
  a küldés **el is bukhat** (`g_notifyFail`), ahogy a valódi rádiónál, ha nincs
  szabad puffer – a könyvtár ilyenkor eldobja a jelentést; egy-egy kapcsolat
  tartósan **el is némulhat** (`notifySilent()`), és a küldés ilyenkor a valódihoz
  hasonlóan 100 ms-ig várakozik,
- a `FILE_O_WRITE` nem csonkol és a fájl végére pozicionál – ahogy a valódi
  LittleFS,
- a BLE kapcsolatok külön címmel és „bonded" állapottal rendelkeznek, a hirdetés
  pedig a valódi szabály szerint indul újra magától (csak ha **minden**
  kapcsolat megszűnt),
- a gombok lábai olvashatók (`digitalRead`), a kimeneti lábak állapota pedig
  visszakérdezhető – így a LED-ek tényleges ki/be állapota is ellenőrizhető,
  nem csak egy jelzőbit,
- a chip perifériáiból megvan a **watchdog** (`NRF_WDT`), az ADC
  (`analogRead`) és a **System OFF** hívás, így az újraindulás-védelem, az
  akkumulátor-mérés és az elalvás is ellenőrizhető,
- az ADC **mintavételi ideje és túlmintavételezése** is rögzül
  (`g_adcSampleTime`, `g_adcOversampling`), mert az akku-osztó 338 kΩ-os
  forrásellenállásához ezek nem elhagyható beállítások – a teszt ellenőrzi,
  hogy a firmware tényleg beállítja őket,
- a SAADC **eltolás-kalibrálása** is modellezve van: a valódi chipen a
  `TASKS_CALIBRATEOFFSET` írása indítja a műveletet, és a hardver állítja be
  később a kész-jelzést. A `g_saadcCalibStuck` kapcsolóval szimulálható, hogy a
  kész-jelzés sosem érkezik meg – így ellenőrizhető, hogy a firmware
  időkorlátja tényleg kivezet a várakozásból (a könyvtár saját
  `analogCalibrateOffset()`-je itt örökre bennragadna),
- a SoftDevice `sd_ble_gatts_service_changed()` hívása is megvan, és a valódihoz
  hasonlóan **hibázhat** (`g_svcChangedFail`), amíg a peer nem engedélyezte az
  indikációt – így ellenőrizhető, hogy a firmware újrapróbálkozik, de nem
  végtelenül,
- `millis()` és `delay()` a tesztből léptethető, így az időzítések
  ellenőrizhetők valós várakozás nélkül.

## Fordítási szabvány

A firmware-teszt **`-std=gnu++11`**-gyel fordul, mert a Seeed/Adafruit nRF52
board csomag is ezzel fordít (`platform.txt`). Így nem csúszhat be olyan kód,
ami a fejlesztőgépen lefordul, az eszközön viszont nem.

## Amit ezek a tesztek NEM helyettesítenek

Ezek a tesztek a fejlesztőgépen futnak, nem az eszközön. Nem fedik le a
LittleFS viselkedését igazi flash memórián, a BLE párosítást és RAM-igényt, sem
az USB soros időzítést – ezeket feltöltés után kézzel kell kipróbálni.

A **valódi board csomaggal történő fordítást** (Seeed nRF52 Boards,
`arduino-cli`, `--warnings all`) a GitHub Actions CI végzi minden push-nál
(`.github/workflows/ci.yml`); ugyanott fut ez a tesztkészlet is (a két
windowsos teszt valódi Windowson), és a lefordított, feltölthető `.zip`
letölthető a futás eredményei közül.

A firmware-nek a 2026. decemberi átnézés **előtti** állapota valódi hardveren
ellenőrzött: Windows PC és telefon egyidejű kapcsolattal, a Siri indításával
együtt. Az akkor módosított részeket (az újraküldött felengedést és az ébresztés
utáni első gombnyomást) az alábbi lista 3. és 7. pontjával lehet kipróbálni.

## Hardveres ellenőrzés

A szoftveres tesztek után XIAO nRF52840-en is érdemes ellenőrizni a rádiót,
a tényleges időzítést és a mentést. Tesztelés előtt mentsd fájlba a kiosztást,
és jegyezd fel a PC és a telefon hozzárendelését.

1. Párosíts egy PC-t és egy telefont. Ellenőrizd külön a PC, a telefon és a
   mindkettő célbeállítást. Ismételd meg fordított csatlakozási sorrenddel.
2. Média módban tartsd nyomva a Gomb 2-t. Két Alt+Tab lépés között vedd át
   az ismétlést a Gomb 4-gyel. Az Alt engedjen fel, és a hangerő csak a
   Gomb 4 felengedéséig változzon.
3. Ismétlés közben kapcsold le az egyik host Bluetooth-kapcsolatát.
   A másikon a gomb elengedése állítsa le az ismétlést. Próbáld ki az
   újracsatlakozást is. Ismétlés közben vidd a telefont pár másodpercre a
   hatótávolság szélére is: a PC közben is kapja meg a parancsokat, és a
   telefonon ne maradjon beragadt billentyű.
4. Próbálj 50, 500 és 5000 ms-os küldést. Hosszú küldésnél egy újabb
   felismert gombesemény szakítsa meg a küldést.
5. Ellenőrizd a `BAT` választ és a fogadókon megjelenő töltöttséget.
   A `SENT` mező a könyvtár által elfogadott küldést jelzi.
6. Küldj és ments egy tesztkiosztást, válts üzemmódot, majd indítsd újra
   az eszközt. Olvasd vissza a kiosztást, ellenőrizd a hozzárendeléseket és
   az üzemmódot. Próbáld ki a 15 perces alvást és a D2 gombos ébresztést.
7. Ébreszd fel az eszközt a Gomb 2 egészen rövid megnyomásával. Az ébresztő
   nyomás ne küldjön semmit, a csatlakozás utáni első gombnyomás viszont már igen.
