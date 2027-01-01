"""Cartoons für den Tagesgruß (gruss.json) zeichnen.
Aufruf im Repo-Ordner: python3 werkzeuge/gruss_cartoons.py
Baut aus CARTOONS die Cartoon-Liste in gruss.json neu; Witze und Sprüche bleiben unverändert.
Neuer Cartoon: Eintrag (Kennung, Beschreibung, Hintergrund, Figuren, Sprechblasen) anhängen. Kennungen nie wiederverwenden.
Bildfläche 320 x 200, Boden ab y=172; je Sprechblasenzeile höchstens ca. 18 Zeichen."""
import json
S='stroke="#1f2937" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"'
def face(x,y,s=1,m='lach',c='#1f2937'):
    e=f'<circle cx="{x-9*s}" cy="{y}" r="{2.8*s}" fill="{c}"/><circle cx="{x+9*s}" cy="{y}" r="{2.8*s}" fill="{c}"/>'
    if m=='muede': e=f'<path d="M{x-13*s} {y}h{8*s}M{x+5*s} {y}h{8*s}" fill="none" {S}/>'
    k={'lach':f'M{x-8*s} {y+8*s}q{8*s} {9*s} {16*s} 0','oh':f'M{x-3*s} {y+12*s}a{3*s} {4*s} 0 1 0 {6*s} 0a{3*s} {4*s} 0 1 0 {-6*s} 0','muede':f'M{x-5*s} {y+12*s}h{10*s}','trau':f'M{x-7*s} {y+14*s}q{7*s} {-8*s} {14*s} 0'}[m]
    return e+f'<path d="{k}" fill="none" {S}/>'
def blase(x,y,w,z,tx,ty):
    """Sprechblase: links oben x,y, Breite w, Zeilen z, Spitze tx,ty"""
    h=16+19*len(z); cx=min(max(tx,x+24),x+w-24); u=ty>y
    by=y+h if u else y
    tail=f'<path d="M{cx-9} {by}L{tx} {ty}L{cx+9} {by}" fill="#fff" {S}/><path d="M{cx-7} {by}h14" stroke="#fff" stroke-width="4"/>'
    t=''.join(f'<text x="{x+w/2}" y="{y+24+19*i}">{l}</text>' for i,l in enumerate(z))
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" fill="#fff" {S}/>{tail}<g font-family="system-ui,sans-serif" font-size="14" font-weight="600" text-anchor="middle" fill="#1f2937">{t}</g>'
def beine(x,y,d=12): return f'<path d="M{x-d} {y}v16h-7M{x+d} {y}v16h7" fill="none" {S}/>'
def boden(c): return f'<rect width="320" height="200" rx="12" fill="{c}"/><path d="M0 172h320v16a12 12 0 0 1-12 12H12a12 12 0 0 1-12-12z" fill="#0000001a"/>'
def svg(t,*a): return f'<svg viewBox="0 0 320 200" role="img" aria-label="{t}">'+''.join(a)+'</svg>'
def stift(x,y,h,c,m): return beine(x,y+h,8)+f'<path d="M{x-17} {y+24}L{x} {y}L{x+17} {y+24}V{y+h}H{x-17}z" fill="{c}" {S}/><path d="M{x-17} {y+24}L{x} {y}L{x+17} {y+24}z" fill="#fde7c3" {S}/><path d="M{x-6} {y+9}L{x} {y}L{x+6} {y+9}z" fill="#1f2937"/>'+face(x,y+46,.8,m)
def buch(x,y,c,m,t=''): return beine(x,y+84,16)+f'<rect x="{x-32}" y="{y}" width="64" height="84" rx="5" fill="{c}" {S}/><path d="M{x-22} {y}v84" {S}/><text x="{x+6}" y="{y+22}" text-anchor="middle" font-family="system-ui,sans-serif" font-size="{13 if len(t)<6 else 11}" font-weight="700" fill="#fff">{t}</text>'+face(x+6,y+46,.85,m,'#1f2937')
def wecker(x,y,m): return beine(x,y+34,16)+f'<circle cx="{x-22}" cy="{y-32}" r="12" fill="#f87171" {S}/><circle cx="{x+22}" cy="{y-32}" r="12" fill="#f87171" {S}/><circle cx="{x}" cy="{y}" r="38" fill="#fca5a5" {S}/><circle cx="{x}" cy="{y}" r="29" fill="#fff" {S}/>'+face(x,y-4,.95,m)
def schnecke(x,y): return f'<path d="M{x-46} {y}q40 -10 70 0q16 -4 16 -30" fill="none" stroke="#1f2937" stroke-width="19" stroke-linecap="round"/><path d="M{x-46} {y}q40 -10 70 0q16 -4 16 -30" fill="none" stroke="#fcd9a5" stroke-width="13" stroke-linecap="round"/><circle cx="{x-8}" cy="{y-27}" r="27" fill="#c084fc" {S}/><path d="M{x-8} {y-27}m0 0a6 6 0 1 1 -8 6a14 14 0 1 1 22 4" fill="none" {S}/><path d="M{x+36} {y-38}l-5 -15M{x+45} {y-37}l7 -14" {S}/><circle cx="{x+31}" cy="{y-55}" r="4" fill="#1f2937"/><circle cx="{x+53}" cy="{y-53}" r="4" fill="#1f2937"/>'
def wolke(x,y,c,m): return f'<path d="M{x-42} {y+20}a20 20 0 0 1 4 -39a27 27 0 0 1 50 -8a22 22 0 0 1 28 47z" fill="{c}" {S}/>'+face(x,y-2,1,m)
def socke(x,y,c,m,f=1): return f'<g transform="translate({x} {y}) scale({f} 1)"><path d="M-16 0h32v48q0 10 12 14q14 5 10 18q-3 8 -14 8h-22q-18 0 -18 -20z" fill="{c}" {S}/><path d="M-16 13h32" {S}/></g>'+face(x,y+30,.7,m)
def radierer(x,y,m): return beine(x,y+46,16)+f'<rect x="{x-34}" y="{y}" width="68" height="46" rx="9" fill="#f9a8d4" {S}/><path d="M{x-34} {y+37}h68" {S}/>'+face(x,y+15,.8,m)
CARTOONS=[
 ('c01','Bleistift und Radierer',boden('#fef3c7'),stift(78,92,74,'#fbbf24','lach'),radierer(236,112,'lach'),blase(16,14,148,['Ich mach','doch mal Fehler!'],78,86),blase(178,38,130,['Dafür hast','du ja mich.'],240,106)),
 ('c02','Mathebuch und Deutschbuch',boden('#dbeafe'),buch(80,86,'#60a5fa','trau','Mathe'),buch(240,86,'#4ade80','lach','Deutsch'),blase(8,8,146,['Ich habe so','viele Probleme.'],84,82),blase(166,8,146,['Erzähl mal –','mit Einleitung!'],240,82)),
 ('c03','Wecker am Morgen',boden('#ede9fe'),wecker(84,122,'lach'),f'<path d="M168 172v-46h140v46z" fill="#93c5fd" {S}/><circle cx="196" cy="126" r="20" fill="#fcd9a5" {S}/><path d="M178 118q6 -18 28 -12" fill="none" stroke="#92400e" stroke-width="9" stroke-linecap="round"/>',face(197,126,.75,'muede'),f'<path d="M168 172v-30h140v30z" fill="#60a5fa" {S}/>',blase(10,10,128,['Guten Morgen!'],84,70),blase(158,38,152,['Beweise es.'],200,102)),
 ('c04','Schnecke kommt zu spät',boden('#dcfce7'),schnecke(90,168),f'<rect x="216" y="88" width="88" height="84" fill="#fecaca" {S}/><path d="M208 90l52 -34l52 34z" fill="#ef4444" {S}/><rect x="247" y="130" width="26" height="42" fill="#7c2d12" {S}/><text x="260" y="114" text-anchor="middle" font-family="system-ui,sans-serif" font-size="15" font-weight="700" fill="#1f2937">Schule</text>',blase(12,14,190,['Ich bin nicht zu spät.','Ich bin für morgen','sehr früh dran.'],134,108)),
 ('c05','Zwei Wolken',boden('#bae6fd'),wolke(76,130,'#fff','lach'),wolke(244,130,'#cbd5e1','oh'),blase(10,18,144,['Was machst du','heute so?'],76,94),blase(168,18,144,['Mal sehen.','Ich lass’s laufen.'],240,94)),
 ('c06','Zwei Socken',boden('#fae8ff'),socke(84,84,'#f472b6','lach'),socke(228,84,'#34d399','lach'),blase(12,10,144,['Wir passen gar','nicht zusammen.'],84,78),blase(170,10,140,['Egal. Wir sind','ein Team!'],230,78)),
 ('c07','Taschenrechner',boden('#e0e7ff'),beine(84,158,16),f'<rect x="48" y="74" width="72" height="86" rx="9" fill="#94a3b8" {S}/><rect x="56" y="82" width="56" height="34" rx="5" fill="#d9f99d" {S}/>'+''.join(f'<circle cx="{64+20*i}" cy="{129+17*j}" r="5" fill="#fff" {S}/>' for i in range(3) for j in range(2)),face(84,92,.75,'lach'),stift(242,92,74,'#fb923c','oh'),blase(10,4,150,['Auf mich kannst','du zählen.'],84,74),blase(180,24,126,['Der war','berechnend.'],242,86)),
 ('c08','Sonne und Regenwolke',boden('#cffafe'),f'<g {S}>'+''.join(f'<path d="M78 82V70" transform="rotate({a} 78 122)"/>' for a in range(0,360,45))+f'</g><circle cx="78" cy="122" r="31" fill="#fde047" {S}/>',face(78,119,1,'lach'),wolke(242,122,'#94a3b8','trau'),f'<path d="M214 150l-4 12M238 150l-4 12M262 150l-4 12" stroke="#0ea5e9" stroke-width="4" stroke-linecap="round"/>',blase(8,6,152,['Kopf hoch!'],78,64),blase(168,14,144,['Wenn du da bist,','gibt’s Regenbogen.'],242,90)),
 ('c09','Radierer und Mathebuch',boden('#fef9c3'),radierer(82,112,'lach'),buch(240,86,'#60a5fa','oh','Mathe'),blase(8,14,150,['Ich radier dir','die Probleme weg!'],82,106),blase(170,8,142,['Geht nicht.','Die sind gedruckt.'],240,82)),
]
if __name__=='__main__':
    d=json.load(open('gruss.json'))
    d['cartoons']=[{'id':c[0],'svg':svg(c[1],*c[2:])} for c in CARTOONS]
    json.dump(d,open('gruss.json','w'),ensure_ascii=False,indent=1); print(len(d['cartoons']),'Cartoons')
