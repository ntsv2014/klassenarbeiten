#!/usr/bin/env python3
"""Synology-Kalender -> School Desk App (verschlüsselt, nur lesend).

Läuft auf der Synology (Aufgabenplaner, tagsüber stündlich). Liest die
eingestellten Kalender per CalDAV direkt auf dem Gerät (127.0.0.1), nimmt nur
Termine/Aufgaben der nächsten Tage, behält nur Titel und Zeit, verschlüsselt
alles und legt es als kalender.json ins private Repo klassenarbeiten-daten.
Die Synology wird dabei nicht von außen erreichbar gemacht.

Nur Python-Standardbibliothek + openssl (beides auf DSM 7 vorhanden).

  python3 synology_kalender.py --neuer-schluessel   # einmalig: Schlüssel erzeugen
  python3 synology_kalender.py --liste              # zeigt alle Kalender, die das Skript sieht
  python3 synology_kalender.py --test               # nur anzeigen, nichts hochladen
  python3 synology_kalender.py                      # normaler Lauf
"""
import base64, datetime as dt, hashlib, hmac, json, os, re, secrets, ssl, subprocess, sys
import urllib.request, urllib.error

HIER = os.path.dirname(os.path.abspath(__file__))
CONF = os.path.join(HIER, 'synology_kalender.conf.json')
STAND = os.path.join(HIER, '.synology_kalender.stand')
OWNER, REPO, DATEI = 'ntsv2014', 'klassenarbeiten-daten', 'kalender.json'
TAGE_ZURUECK, TAGE_VOR = 1, 28

# ---------------------------------------------------------------- Zeit (Europe/Berlin ohne zoneinfo)
def _letzter_sonntag(j, m):
    d = dt.date(j, m, 31)
    return d - dt.timedelta(days=(d.weekday() + 1) % 7)

def berlin_offset(utc):
    j = utc.year
    a = dt.datetime.combine(_letzter_sonntag(j, 3), dt.time(1))
    e = dt.datetime.combine(_letzter_sonntag(j, 10), dt.time(1))
    return dt.timedelta(hours=2 if a <= utc < e else 1)

def utc_zu_berlin(u):
    return u + berlin_offset(u)

def berlin_zu_utc(l):
    return l - berlin_offset(l - dt.timedelta(hours=1))

# ---------------------------------------------------------------- iCalendar lesen
def entfalten(text):
    return re.sub(r'\r?\n[ \t]', '', text).replace('\r\n', '\n').split('\n')

def zeile(z):
    if ':' not in z:
        return None
    kopf, wert = z.split(':', 1)
    teile = kopf.split(';')
    params = {}
    for p in teile[1:]:
        if '=' in p:
            k, v = p.split('=', 1)
            params[k.upper()] = v.strip('"')
    return teile[0].upper(), params, wert

def ical_text(v):
    return (v.replace('\\n', ' ').replace('\\N', ' ').replace('\\,', ',')
             .replace('\\;', ';').replace('\\\\', '\\').strip())

def zeit(wert, params):
    """-> (datetime in Berliner Ortszeit, ganztägig?)"""
    wert = wert.strip()
    if params.get('VALUE') == 'DATE' or re.fullmatch(r'\d{8}', wert):
        return dt.datetime.strptime(wert[:8], '%Y%m%d'), True
    t = dt.datetime.strptime(wert[:15], '%Y%m%dT%H%M%S')
    if wert.endswith('Z'):
        t = utc_zu_berlin(t)
    # TZID wird als Berliner Ortszeit angenommen (Familienkalender)
    return t, False

def komponenten(ics):
    """Liefert dicts für VEVENT und VTODO (ohne verschachtelte VALARMs)."""
    aus, akt, tiefe = [], None, 0
    for z in entfalten(ics):
        if z in ('BEGIN:VEVENT', 'BEGIN:VTODO'):
            akt, tiefe = {'_typ': z[6:], 'EXDATE': []}, 0
            continue
        if akt is None:
            continue
        if z.startswith('BEGIN:'):
            tiefe += 1; continue
        if z.startswith('END:'):
            if tiefe:
                tiefe -= 1; continue
            aus.append(akt); akt = None; continue
        if tiefe:
            continue
        r = zeile(z)
        if not r:
            continue
        name, params, wert = r
        if name == 'EXDATE':
            for w in wert.split(','):
                akt['EXDATE'].append(zeit(w, params)[0])
        else:
            akt[name] = (params, wert)
    return aus

# ---------------------------------------------------------------- Wiederholungen (Rückfall, falls der Server nicht expandiert)
WT = ['MO', 'TU', 'WE', 'TH', 'FR', 'SA', 'SU']

def wiederholungen(start, rrule, von, bis, exdates):
    r = dict(p.split('=', 1) for p in rrule.split(';') if '=' in p)
    freq = r.get('FREQ', '')
    iv = max(1, int(r.get('INTERVAL', '1')))
    anzahl = int(r['COUNT']) if 'COUNT' in r else None
    ende = None
    if 'UNTIL' in r:
        ende = zeit(r['UNTIL'], {})[0]
        if len(r['UNTIL']) == 8:
            ende = ende + dt.timedelta(days=1) - dt.timedelta(seconds=1)
    tage = [WT.index(x[-2:]) for x in r.get('BYDAY', '').split(',') if x[-2:] in WT]
    aus, n, k = [], 0, 0
    while k < 3000:
        if freq == 'DAILY':
            kand = [start + dt.timedelta(days=k * iv)]
        elif freq == 'WEEKLY':
            woche = start - dt.timedelta(days=start.weekday()) + dt.timedelta(weeks=k * iv)
            kand = sorted(woche + dt.timedelta(days=d) for d in (tage or [start.weekday()]))
            kand = [c for c in kand if c >= start]
        elif freq == 'MONTHLY':
            m = start.month - 1 + k * iv
            try:
                kand = [start.replace(year=start.year + m // 12, month=m % 12 + 1)]
            except ValueError:
                kand = []
        elif freq == 'YEARLY':
            try:
                kand = [start.replace(year=start.year + k * iv)]
            except ValueError:
                kand = []
        else:
            return [start] if von <= start < bis else []
        k += 1
        for c in kand:
            if (ende and c > ende) or c >= bis:
                return aus
            n += 1
            if anzahl and n > anzahl:
                return aus
            if c >= von and c not in exdates:
                aus.append(c)
    return aus

# ---------------------------------------------------------------- CalDAV
def caldav_holen(url, user, pw, von, bis):
    f = lambda d: d.strftime('%Y%m%dT%H%M%SZ')
    body = f'''<?xml version="1.0" encoding="utf-8"?>
<C:calendar-query xmlns:D="DAV:" xmlns:C="urn:ietf:params:xml:ns:caldav">
 <D:prop><C:calendar-data><C:expand start="{f(von)}" end="{f(bis)}"/></C:calendar-data></D:prop>
 <C:filter><C:comp-filter name="VCALENDAR"><C:comp-filter name="VEVENT">
  <C:time-range start="{f(von)}" end="{f(bis)}"/></C:comp-filter></C:comp-filter></C:filter>
</C:calendar-query>'''
    todo = body.replace('name="VEVENT">\n  <C:time-range start="%s" end="%s"/>' % (f(von), f(bis)), 'name="VTODO">')
    ctx = _ctx()
    auth = base64.b64encode(f'{user}:{pw}'.encode()).decode()
    texte = []
    for b in (body, todo):
        req = urllib.request.Request(url, data=b.encode(), method='REPORT', headers={
            'Authorization': 'Basic ' + auth, 'Depth': '1',
            'Content-Type': 'application/xml; charset=utf-8'})
        try:
            with urllib.request.urlopen(req, context=ctx, timeout=60) as r:
                xml = r.read().decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if b is todo:
                continue  # Kalender ohne Aufgaben
            raise
        for m in re.finditer(r'<[^>]*calendar-data[^>]*>(.*?)</[^>]*calendar-data>', xml, re.S):
            texte.append(m.group(1).replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&')
                         .replace('&#13;', '\r').replace('&#xD;', '\r'))
    return texte

def _ctx():
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE  # nur 127.0.0.1, eigenes Zertifikat der Synology
    return ctx

def kalender_finden(basis, user, pw):
    '''Alle Kalender, die der Benutzer sieht (auch freigegebene): {Anzeigename: URL}.'''
    from urllib.parse import urljoin, unquote
    if not basis.endswith('/'):
        basis += '/'
    body = ('<?xml version="1.0" encoding="utf-8"?><D:propfind xmlns:D="DAV:" '
            'xmlns:C="urn:ietf:params:xml:ns:caldav"><D:prop><D:displayname/><D:resourcetype/></D:prop></D:propfind>')
    auth = base64.b64encode(f'{user}:{pw}'.encode()).decode()
    req = urllib.request.Request(basis, data=body.encode(), method='PROPFIND', headers={
        'Authorization': 'Basic ' + auth, 'Depth': '1', 'Content-Type': 'application/xml; charset=utf-8'})
    with urllib.request.urlopen(req, context=_ctx(), timeout=60) as r:
        xml = r.read().decode('utf-8', 'replace')
    aus = {}
    for antwort in re.findall(r'<(?:\w+:)?response\b[^>]*>(.*?)</(?:\w+:)?response>', xml, re.S):
        if not re.search(r'<(?:\w+:)?calendar\s*/>', antwort):
            continue
        href = re.search(r'<(?:\w+:)?href[^>]*>(.*?)</(?:\w+:)?href>', antwort, re.S)
        name = re.search(r'<(?:\w+:)?displayname[^>]*>(.*?)</(?:\w+:)?displayname>', antwort, re.S)
        if href:
            url = urljoin(basis, href.group(1).strip())
            n = name.group(1).strip() if name and name.group(1).strip() else unquote(url.rstrip('/').split('/')[-1])
            aus[n.replace('&amp;', '&')] = url
    return aus

def eintraege(kal, texte, von_l, bis_l):
    aus = []
    ueberschrieben = set()
    alle = [k for t in texte for k in komponenten(t)]
    for k in alle:
        if 'RECURRENCE-ID' in k:
            ueberschrieben.add((k.get('UID', ({}, ''))[1], zeit(k['RECURRENCE-ID'][1], k['RECURRENCE-ID'][0])[0]))
    for k in alle:
        if k.get('STATUS', ({}, ''))[1].upper() in ('CANCELLED', 'COMPLETED'):
            continue
        titel = ical_text(k.get('SUMMARY', ({}, '(ohne Titel)'))[1])[:120]
        if k['_typ'] == 'VTODO':
            if 'DUE' not in k:
                continue
            d, gt = zeit(k['DUE'][1], k['DUE'][0])
            if d < bis_l:
                aus.append({'kal': kal, 'art': 'aufgabe', 'titel': titel,
                            'start': d.strftime('%Y-%m-%d' if gt else '%Y-%m-%dT%H:%M'), 'ganztag': gt})
            continue
        if 'DTSTART' not in k:
            continue
        s, gt = zeit(k['DTSTART'][1], k['DTSTART'][0])
        if 'DTEND' in k:
            e = zeit(k['DTEND'][1], k['DTEND'][0])[0]
        elif 'DURATION' in k:
            m = re.fullmatch(r'P(?:(\d+)W)?(?:(\d+)D)?(?:T(?:(\d+)H)?(?:(\d+)M)?)?', k['DURATION'][1])
            w, d_, h, mi = (int(x or 0) for x in m.groups()) if m else (0, 0, 0, 0)
            e = s + dt.timedelta(weeks=w, days=d_, hours=h, minutes=mi)
        else:
            e = s + (dt.timedelta(days=1) if gt else dt.timedelta(0))
        dauer = e - s
        uid = k.get('UID', ({}, ''))[1]
        if 'RRULE' in k and 'RECURRENCE-ID' not in k:
            starts = [x for x in wiederholungen(s, k['RRULE'][1], von_l - dauer, bis_l, k['EXDATE'])
                      if (uid, x) not in ueberschrieben]
        else:
            starts = [s]
        for st in starts:
            en = st + dauer
            if en <= von_l and not (en == st and st >= von_l) or st >= bis_l:
                continue
            fmt = '%Y-%m-%d' if gt else '%Y-%m-%dT%H:%M'
            if gt:
                en = en - dt.timedelta(days=1)  # DTEND ist bei ganztägig exklusiv
            aus.append({'kal': kal, 'art': 'termin', 'titel': titel,
                        'start': st.strftime(fmt), 'ende': en.strftime(fmt), 'ganztag': gt})
    return aus

# ---------------------------------------------------------------- Verschlüsselung (AES-256-CBC + HMAC-SHA256)
def b64(b):
    return base64.b64encode(b).decode()

def schluessel_lesen(s):
    s = s.strip().replace('-', '+').replace('_', '/')
    return base64.b64decode(s + '=' * (-len(s) % 4))

def verschluesseln(klartext, k):
    ek = hmac.new(k, b'enc', hashlib.sha256).digest()
    mk = hmac.new(k, b'mac', hashlib.sha256).digest()
    iv = secrets.token_bytes(16)
    ct = subprocess.run(['openssl', 'enc', '-aes-256-cbc', '-nosalt', '-K', ek.hex(), '-iv', iv.hex()],
                        input=klartext, stdout=subprocess.PIPE, check=True).stdout
    mac = hmac.new(mk, iv + ct, hashlib.sha256).digest()
    return {'v': 1, 'iv': b64(iv), 'ct': b64(ct), 'mac': b64(mac)}

# ---------------------------------------------------------------- GitHub
def github(token, methode, daten=None):
    url = f'https://api.github.com/repos/{OWNER}/{REPO}/contents/{DATEI}'
    req = urllib.request.Request(url, method=methode, data=json.dumps(daten).encode() if daten else None,
                                 headers={'Authorization': 'Bearer ' + token, 'Accept': 'application/vnd.github+json',
                                          'User-Agent': 'synology-kalender'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        if e.code == 404 and methode == 'GET':
            return None
        raise SystemExit(f'GitHub-Fehler {e.code}: {e.read()[:300]!r}')

# ---------------------------------------------------------------- Ablauf
def main():
    if '--neuer-schluessel' in sys.argv:
        k = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode().rstrip('=')
        print('Neuer Kalender-Schlüssel (in die Konfiguration UND einmal in die App eintragen):\n' + k)
        return
    test = '--test' in sys.argv
    c = json.load(open(CONF, encoding='utf-8'))
    basis = c.get('caldav_basis') or f"https://127.0.0.1:5001/caldav.php/{c['caldav_benutzer']}/"
    gefunden = None
    if '--liste' in sys.argv or any('url' not in k for k in c['kalender']):
        gefunden = kalender_finden(basis, c['caldav_benutzer'], c['caldav_passwort'])
    if '--liste' in sys.argv:
        print('Gefundene Kalender:')
        for n, u in sorted(gefunden.items()):
            print(f'  {n:<28} {u}')
        return
    for kal in c['kalender']:
        if 'url' not in kal:
            if kal['name'] not in gefunden:
                raise SystemExit(f"Kalender „{kal['name']}“ nicht gefunden. Vorhanden: {', '.join(sorted(gefunden))}")
            kal['url'] = gefunden[kal['name']]
    jetzt = utc_zu_berlin(dt.datetime.utcnow())
    von_l = dt.datetime.combine(jetzt.date() - dt.timedelta(days=TAGE_ZURUECK), dt.time())
    bis_l = dt.datetime.combine(jetzt.date() + dt.timedelta(days=TAGE_VOR), dt.time())
    alle, fehler = [], []
    for kal in c['kalender']:
        try:
            t = caldav_holen(kal['url'], c['caldav_benutzer'], c['caldav_passwort'],
                             berlin_zu_utc(von_l), berlin_zu_utc(bis_l))
            alle += eintraege(kal['fuer'], t, von_l, bis_l)
        except Exception as e:  # ein defekter Kalender soll die anderen nicht blockieren
            fehler.append(f"{kal['fuer']}: {e}")
    if fehler and not alle:
        raise SystemExit('Kein Kalender lesbar:\n' + '\n'.join(fehler))
    alle = [dict(t) for t in {json.dumps(x, sort_keys=True): x for x in alle}.values()]
    alle.sort(key=lambda x: (x['start'], x['kal'], x['titel']))
    if test:
        for x in alle:
            print(f"{x['start']:<17} {x['kal']:<9} {x['art']:<8} {x['titel']}")
        print(f'{len(alle)} Einträge' + (f' · Fehler: {fehler}' if fehler else ''))
        return
    fingerabdruck = hashlib.sha256(json.dumps(alle, sort_keys=True).encode()).hexdigest()
    if os.path.exists(STAND) and open(STAND).read().strip() == fingerabdruck:
        return  # nichts geändert -> kein Commit
    klar = json.dumps({'stand': jetzt.strftime('%Y-%m-%dT%H:%M'), 'termine': alle}, ensure_ascii=False).encode()
    inhalt = json.dumps(verschluesseln(klar, schluessel_lesen(c['schluessel']))).encode()
    alt = github(c['github_token'], 'GET')
    d = {'message': 'Kalender aktualisiert', 'content': b64(inhalt)}
    if alt:
        d['sha'] = alt['sha']
    github(c['github_token'], 'PUT', d)
    with open(STAND, 'w') as f:
        f.write(fingerabdruck)
    print(f'{len(alle)} Einträge hochgeladen' + (f' · Fehler: {fehler}' if fehler else ''))

if __name__ == '__main__':
    main()
