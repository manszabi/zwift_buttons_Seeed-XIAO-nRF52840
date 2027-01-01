# Átnézés – 2026. december 31.

- **Branch:** `claude/atnezes-2026-12-31`, a `main` `ed7137e` commitjára épül. Nem készült PR, és semmi nincs beolvasztva.
- **Verzió:** a projektnek nincs verziószáma. A soros protokoll, az eszközön tárolt mentés és a JSON-fájl formátuma nem változott, a meglévő kiosztásod megmarad.
- **Röviden:** A firmware-ben 5, a konfiguráló programban 9 hibát javítottam. A két legfontosabb: **magyar billentyűzeten a program több billentyűt rossz kóddal vett fel**, és **egy rövid rádiós kiesés után beragadhatott egy billentyű** a PC-n vagy a telefonon. Az új firmware-t neked kell feltöltened, a kész `.zip` a GitHub Actions futás végéről letölthető. Valódi eszközön még nem futott.

[Minden változás a GitHubon](https://github.com/manszabi/zwift_buttons_Seeed-XIAO-nRF52840/compare/main...claude/atnezes-2026-12-31)

## 1. Javított hibák

Az 5. kivételével mindegyiket előidéztem a régi kódon, majd ellenőriztem, hogy az újon már nem jön elő.

### Firmware

| # | Mi volt a baj | Mikor jön elő | Javítás |
|---|---|---|---|
| 1 | **Beragadt billentyű a PC-n vagy a telefonon.** A firmware kb. 20 próbálkozás után feladta a felengedést. | Ha lenyomás közben a fogadó gép pár másodpercig nem válaszol (például a hatótávolság szélén), de a kapcsolat nem szakad meg. | Megjegyzi, melyik eszköz nem kapta meg, és addig küldi újra, amíg sikerül vagy a kapcsolat megszűnik. |
| 2 | Amíg az egyik eszköz nem válaszolt, a másik sem kapott új parancsot. | Ugyanekkor, ha a PC és a telefon is csatlakozik. | Az egyik kiesése nem tartja fel a másikat. |
| 3 | Az ébresztés utáni első gombnyomás elveszett. | Ha a Gomb 2-t gyorsan, még az indulás közben elengedted. | Az első nyomás is számít. |
| 4 | A konfiguráló program hibával elutasította a teljes beolvasást. | Régi (2-es vagy 3-as formátumú) mentésnél, ha rövid vagy dupla nyomáshoz ismétlés is be volt jelölve. | A firmware a hatástalan jelölést betöltéskor elhagyja. |
| 5 | Üzemmódváltáskor az eszköz megállhatott, és 10 másodperc múlva újraindult. Ezt a könyvtár forráskódjából látom, nem idéztem elő. | Ha a soros port nyitva van, de senki nem olvassa, például ha a konfiguráló program sokáig csatlakoztatva marad. | Ilyenkor az üzemmódváltás nem ír a portra. |

### Konfiguráló program

| # | Mi volt a baj | Mikor jön elő | Javítás |
|---|---|---|---|
| 6 | **Rossz billentyűt vett fel.** A `Z` és az `Y` felcserélődött, a `0` helyett `Ö`, a `-` helyett `Ü` ment ki, az ékezetes betűket nem lehetett felvenni. | Magyar kiosztású gépen. | A billentyű helye számít, nem a karakter. Windowson a nevek is a te kiosztásod szerintiek. |
| 7 | A numerikus billentyűk a felső számsor kódját kapták, a `Numpad *` például `8` lett. | Windowson, minden kiosztásnál. | Külön billentyűnek számítanak. |
| 8 | A jobb Shift „beragadt", és minden további felvételbe belekerült. A jobb Ctrl mellé a bal is odakerült, az `AltGr+V`-ből `Ctrl+Alt+AltGr+V` lett. | Windowson. | Az kerül be, amit tényleg lenyomtál. |
| 9 | A küldési hossz megadása után az ismétlést nem lehetett bekapcsolni. | Ha a számot beírtad, és nem a nyilakkal állítottad. | Gépelés közben is követi. |
| 10 | Az ismeretlen billentyűkód helyén „(nincs)" látszott, a 2000 ms-nál hosszabb ismétlési időt pedig szó nélkül 2000-re vágta. | Ha a beállítás fájlból vagy soros terminálból jött, és a cellát OK-val zártad be. | Az látszik, ami be van állítva, és OK után is az marad. |
| 11 | Az OK gomb lelógott a képernyőről. | Kis vagy nagyított kijelzőn: a szerkesztő ablak 816 képpont magas volt. | Kéthasábos, 458 képpont magas. |
| 12 | Az elküldött, de el nem mentett kiosztás szó nélkül elveszett. | Ha bontás vagy kilépés előtt kimaradt a „Mentés az eszköz memóriájába". | A program rákérdez, és el is menti. |
| 13 | Nem az eszköz portját választotta ki. | Windowson, ha több soros port van. Ott az eszköz neve csak „USB Serial Device". | Az USB gyártó-azonosítóról ismeri fel. |
| 14 | A felvevő mező nem mutatta, mit vett fel, és azt sem, ha valamit nem ismert fel. | Mindig. | Mindkettő látszik benne. |

## 2. Viselkedésváltozások – ezekre figyelj

- **Magyar kiosztású Windowson nézd át a cellákat.** Amit a régi programmal lenyomva vettél fel, rossz kódot kaphatott, és az eszköz azóta is azt küldi. A cellák most azt mutatják, ami a gépedre ténylegesen megérkezik: a felcserélt `Z` helyén például `Y` áll. Ezeket vedd fel újra. A gyári kiosztást ez nem érinti.
- **Új kérdés bontáskor és kilépéskor,** ha az eszközre küldött beállítás nincs elmentve. Igen: ment, aztán bont. Nem: mentés nélkül bont. Mégse: marad minden.
- **Az ébresztés utáni első gombnyomás már parancsot küld.** Maga az ébresztő nyomás továbbra sem.
- **Linuxon és macOS-en a billentyűk neve az amerikai kiosztás szerinti.** Magyar billentyűzeten a `Z` lenyomása után Linuxon `Y` látszik, és ez így helyes. macOS-en a nem amerikai billentyűket továbbra is a listából kell kiválasztani.

## 3. Modernizálás, rendbetétel

- **Windowsos CI.** A konfiguráló program tesztje minden pushnál valódi Windowson is lefut. Egy új teszt valódi leütésekkel próbálja ki a felvételt, amerikai és magyar kiosztással.
- **Több teszt.** Három új firmware-tesztcsoport készült, a felület ellenőrzéseinek száma 214-ről 264-re nőtt.
- **Frissebb CI.** A `checkout` és az `upload-artifact` a legújabb főverzión fut, és egy új push leállítja az előző, már fölösleges futást.
- **Új fájl:** `tools/keyboard_layout.py`. Ez dönti el, melyik billentyűt nyomtad le, és mi van ráírva.
- **Leírások.** Új a *Magyar billentyűzet* fejezet. Javítottam, hogy az eszközt csak a Gomb 2 ébreszti fel, és hogyan kell Debianon és Ubuntun telepíteni. A hardveres ellenőrzőlista a mostani javításokra is kiterjed.
- **`zwift_config.bat`:** elírás javítva a fejlécben.

## 4. Amit nem változtattam meg, de érdemes eldöntened

1. **Elaludjon-e az eszköz, amíg a konfiguráló program csatlakozik?** Most 15 perc tétlenség után elalszik akkor is, ha USB-n van, és ilyenkor az el nem mentett kiosztás elvész. Azt javaslom, hogy nyitott soros portnál maradjon ébren. Azért nem írtam át, mert a leírás szerint a mostani működés szándékos.
2. **Legyen-e a firmware-nek verziószáma?** Az eszközről most nem lehet megmondani, melyik változat fut rajta. A `PING` válaszába beférne, és a konfiguráló program ki is írhatná.
3. **Kell-e minden csatlakozáskor újra felderíttetni a szolgáltatásokat?** A firmware minden alkalommal azt jelzi a PC-nek és a telefonnak, hogy megváltozott a szolgáltatáslistája. Elég lenne egyszer, firmware-frissítés után.
4. **Éles betűk nagyított Windows-kijelzőn.** A program most nem jelzi a Windowsnak, hogy kezeli a nagyítást, ezért 125–150%-nál elmosódott. Egyszerű átállítani, de az ablakok mérete is változna.
5. **Elalváskor az eszköz nem várja meg, hogy a bontás kimenjen.** A PC és a telefon ezért csak az időkorlát lejártakor veszi észre, hogy eltűnt. Egy rövid várakozás valószínűleg megoldaná.

## 5. Ellenőrzés

| Mit | Eredmény |
|---|---|
| Firmware-tesztek utánzott könyvtárakkal | Mind sikeres. Az új tesztek a régi firmware-en elbuknak. |
| Ébresztés a valódi gombkezelő könyvtárral, 16 időzítéssel | A régi firmware-nél 10 esetben elveszett az első nyomás, az újnál egyszer sem. |
| Fordítás a valódi Seeed csomaggal | Sikeres, 0 figyelmeztetés. 141 400 bájt, a hely 17%-a. |
| Konfiguráló program a valódi firmware-kóddal összekötve | Sikeres, 2500 véletlen beállítással is. |
| A felület tesztje | Sikeres Windowson (Python 3.13), valamint Linuxon (3.9, 3.12 és 3.15). |
| Felvétel valódi Windowson, valódi leütésekkel | Mind a 48 karakteres billentyű neve és kódja jó, amerikai és magyar kiosztással is. Az AltGr és a jobb Shift is rendben van. |
| Ugyanez a régi programmal, windowsos Tk-val Wine alatt | 23 próbából magyar kiosztásnál 17, amerikainál 10 rossz. |

**Amit nem tudtam kipróbálni:** az új firmware-t valódi XIAO-n, PC-vel és telefonnal; az elalvást és az ébresztést élőben; a programot macOS-en. Feltöltés után a `tools/tests/README.md` végén lévő lista 3. és 7. pontját érdemes először végigcsinálni.
