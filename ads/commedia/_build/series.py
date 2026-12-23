"""The series: copy, prices (read off the handwritten shelf tags in ../../_build/photos), inks and layouts."""
FOOT = ("Inside Sedano’s Plaza, 2305 FL-7, Hollywood", "21+ Please drink responsibly")
# price = (prefix, dollars, cents) | tag = the photo the price was read from
ADS = {
 'reposado': dict(dir='01_la-puerta-negra-reposado', scene='gate', cut='reposado', head=['Enter here.'], two=['Enter', 'here.'], ref='Inferno, Canto III', low=True,
    name='La Puerta Negra Reposado', det='100% puro de agave tequila, 1 liter', price=('', 14, 99), tag='IMG_6663, IMG_6664, IMG_6718',
    stock='#E5341A', ink='#1C0507', hi='#FFC54A', band='#FFEFD8', pr='#FFC54A', h=3.2, r=.47, eye=1.9),
 'blanco': dict(dir='02_la-puerta-negra-blanco', scene='key', cut='blanco', head=['The silver key.'], two=['The silver', 'key.'], ref='Purgatorio, Canto IX', low=True,
    name='La Puerta Negra Blanco', det='100% puro de agave tequila, 1 liter', price=('', 13, 99), tag='IMG_6718', tint=('#CFE0FF', .35),
    stock='#3F78F0', ink='#050A26', hi='#F4F8FF', band='#DCE8FF', pr='#FFFFFF', h=3.2, r=.47, eye=1.9),
 'patron': dict(dir='03_patron-reposado-2-for', scene='wind', cut='patron', head=['Two souls,', 'one price.'], ref='Inferno, Canto V',
    name='Patrón Reposado', det='Tequila, two 375 mL bottles', price=('2 for', 41, 99), tag='IMG_6713', p45=dict(prod=(556, 1140, 690), head=(56, 126, 968, 200)), st=dict(prod=(560, 1408, 780), head=(64, 262, 952, 226)), win=dict(prod=(552, 1570, 980), head=(64, 176, 952, 240)), sq=dict(prod=(766, 878, 606), head=(48, 130, 470, 160)), wide=dict(prod=(1452, 800, 800), head=(72, 160, 880, 220)),
    stock='#FF9FB2', ink='#3B0728', hi='#FFE9E2', band='#FFDDE0', pr='#FF9A3D', h=3.2, r=.9, eye=2.),
 'casamigos': dict(dir='04_casamigos-2-pack', scene='agave', cut='casamigos', head=['Never travel', 'alone.'], ref='Inferno, Canto I',
    name='Casamigos 2-Pack', det='1 Blanco + 1 Reposado, 375 mL each', price=('Sale', 39, 99), tag='IMG_6718', p45=dict(prod=(772, 1096, 712), head=(56, 126, 968, 228)), st=dict(prod=(752, 1390, 764), head=(64, 256, 906, 226)), sq=dict(head=(48, 130, 486, 160)), win=dict(prod=(716, 1556, 1000)),
    stock='#FF9A45', ink='#062B2B', hi='#FFE7A0', band='#FFE9C4', pr='#FFB45C', h=3.2, r=.8, eye=2.2),
 'teremana': dict(dir='05_teremana-blanco', scene='island', cut='teremana', head=['First light.'], two=['First', 'light.'], ref='Purgatorio, Canto I',
    name='Teremana Blanco', det='Small batch tequila, 1 liter', price=('', 29, 99), tag='IMG_6717',
    stock=['#5B7FD8', '#B79BD0', '#FFB3A0', '#FFCF9A', '#8FA3DA'], stops=[0, .22, .38, .47, .8], ink='#101842', hi='#FFF3CF', band='#FFE6CF', pr='#FFC08A', h=3.2, r=.5, eye=2.2, p45=dict(head=(56, 126, 968, 212)), tint=('#FFE0D2', .66)),
 'absolut': dict(dir='06_absolut-1-75', scene='clouds', cut='absolut', head=['Heaven-sized.'], two=['Heaven-', 'sized.'], ref='Paradiso, Canto XXVIII', invert=True,
    name='Absolut Vodka', det='1.75 L handle', price=('', 32, 99), tag='IMG_6717',
    stock='#1238C9', ink='#F5F9FF', hi='#FFD95A', band='#0F2FB0', pr='#0F2FB0', h=3.0, r=.75, eye=1.7, tint=('#C4D3FF', .30)),
 'fris': dict(dir='07_fris-1-75', scene='ice', cut='fris', head=['Hell froze over.'], two=['Hell froze', 'over.'], ref='Inferno, Canto XXXII',
    name='Frïs Vodka', det='1.75 L handle', price=('Sale', 10, 99), tag='IMG_6717, IMG_6718',
    stock='#A9E3F4', ink='#04234A', hi='#FFFFFF', band='#D9F4FB', pr='#FFFFFF', h=3.2, r=.72, eye=2.6),
 'barton': dict(dir='08_barton-1-75', scene='pit', cut='barton', head=['The lowest circle.'], two=['The lowest', 'circle.'], ref='Inferno, Canto XI',
    name='Barton Vodka', det='1.75 L handle', price=('Sale', 10, 49), tag='IMG_6718',
    stock='#FFC414', ink='#1A0B06', hi='#FFF2B0', band='#FFF0C2', pr='#FFC414', h=3.2, r=.55, eye=2.8, tint=('#FFE08A', .38)),
}
LIST = dict(dir='09_all-ye-who-enter', scene='portal', ref='Inferno, Canto III', stock='#E5341A', ink='#1C0507', hi='#FFC54A', band='#FFEFD8', pr='#FFC54A',
    head=['All ye who enter here', 'pay these prices.'],
    rows=[('La Puerta Negra Reposado', '1 liter', '', '', 14, 99), ('La Puerta Negra Blanco', '1 liter', '', '', 13, 99), ('Patrón Reposado', '375 mL', '', '2 for', 41, 99),
          ('Casamigos 2-Pack', '2 x 375 mL', 'Sale', '', 39, 99), ('Teremana Blanco', '1 liter', '', '', 29, 99), ('Absolut Vodka', '1.75 L', '', '', 32, 99),
          ('Frïs Vodka', '1.75 L', 'Sale', '', 10, 99), ('Barton Vodka', '1.75 L', 'Sale', '', 10, 49)], h=3.2, r=.5, eye=1.9)

SIZE = {'p45': (1080, 1350), 'sq': (1080, 1080), 'st': (1080, 1920), 'wide': (1920, 1080), 'win': (1080, 1920)}
# prod = base x, base y, height of the bottle | shade = where the ground falls into solid ink
def layout(ad, f):
    low = ad.get('low')
    L = {'p45': dict(prod=(540, 1098, 720), shade=(1096, 1160), head=(56, 128, 968, 250), name=(56, 1160), price=(1026, 1158, 170), foot=1304, m=56),
         'st': dict(prod=(540, 1395, 850), shade=(1392, 1462), head=(64, 262, 952, 300), name=(64, 1494), price=(1018, 1488, 190), foot=1654, m=64),
         'win': dict(prod=(540, 1560, 1020), shade=(1556, 1636), head=(64, 176, 952, 330), name=(64, 1664), price=(1018, 1662, 208), foot=1832, m=64),
         'sq': dict(prod=(806, 880, 700), shade=(876, 926), head=(48, 130, 520, 158), name=(48, 930), price=(1034, 918, 132), foot=1036, m=48),
         'wide': dict(prod=(1440, 846, 744), shade=(806, 874), head=(72, 160, 920, 220), name=(632, 894), price=(72, 882, 176), foot=1030, m=72)}[f]
    if low: L.update({'p45': dict(prod=(540, 900, 640), shade=(905, 985), head=(56, 990, 0, 170), name=(56, 1160)),
         'st': dict(prod=(540, 1190, 800), shade=(1195, 1275), head=(64, 1276, 952, 236), name=(64, 1494)),
         'win': dict(prod=(540, 1330, 900), shade=(1336, 1420), head=(64, 1410, 952, 240), name=(64, 1660), price=(1018, 1664, 188)),
         'sq': dict(prod=(700, 742, 560), shade=(745, 810), head=(48, 800, 0, 128), name=(48, 928)),
         'wide': dict(prod=(1370, 850, 700), shade=(858, 950), head=(72, 206, 700, 216), left=(740, 1000), name=(72, 632), price=(72, 792, 236))}[f])
    L['lines'] = ad.get('two', ad['head']) if f == 'wide' or (f == 'sq' and not low) else ad['head']
    L.update(ad.get(f, {})); return L

# price list: g = gate centre x, floor y, px per unit, spring height | t = title (centre x, y, size) | r = rows (x0, x1, y0, step, name size)
def LISTL(f):
    return {'p45': dict(g=(540, 1218, 160, 3.0), t=(540, 262, 92), r=(176, 904, 566, 78, 41), shade=(1216, 1262), foot=1296, m=56),
            'st': dict(g=(540, 1560, 176, 3.9), t=(540, 470, 108), r=(136, 944, 836, 86, 46), shade=(1562, 1612), foot=1650, m=64),
            'win': dict(g=(540, 1740, 180, 4.6), t=(540, 448, 106), r=(130, 950, 836, 107, 52), shade=(1742, 1794), foot=1836, m=64),
            'sq': dict(g=(540, 990, 172, 1.95), t=(540, 186, 74), r=(166, 914, 420, 68, 37), shade=(986, 1022), foot=1038, m=48),
            'wide': dict(g=(1390, 1000, 176, 1.95), t=(72, 380, 106), r=(1050, 1730, 366, 77, 41), shade=(998, 1026), left=(740, 930), foot=1030, m=72)}[f]
