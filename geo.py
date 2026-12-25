"""Diccionarios y deteccion de pais, ciudad y modalidad."""
import re, unicodedata

def sin_acentos(s):
    return unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()

# ---- Paises: nombre (sin acentos, minusculas) -> (codigo, nombre en espanol)
_P = """
ES|España|spain,espana,spanien,espagne,spagna,spanje
PT|Portugal|portugal
FR|Francia|france,francia,frankreich
DE|Alemania|germany,deutschland,alemania,allemagne,german
IT|Italia|italy,italia,italien,italie
GB|Reino Unido|united kingdom,uk,u.k.,great britain,england,scotland,wales,northern ireland,reino unido,inglaterra,britain,vereinigtes koenigreich,vereinigtes konigreich
IE|Irlanda|ireland,irlanda,republic of ireland
NL|Países Bajos|netherlands,the netherlands,holland,paises bajos,niederlande,nederland,pays-bas
BE|Bélgica|belgium,belgica,belgien,belgique,belgie
LU|Luxemburgo|luxembourg,luxemburgo,luxemburg
CH|Suiza|switzerland,suiza,schweiz,suisse,svizzera
AT|Austria|austria,osterreich,oesterreich
SE|Suecia|sweden,suecia,schweden,sverige
NO|Noruega|norway,noruega,norwegen,norge
DK|Dinamarca|denmark,dinamarca,danemark,danmark
FI|Finlandia|finland,finlandia,finnland,suomi
IS|Islandia|iceland,islandia
PL|Polonia|poland,polonia,polen,polska
CZ|Chequia|czech republic,czechia,chequia,tschechien,republica checa
SK|Eslovaquia|slovakia,eslovaquia,slowakei
HU|Hungría|hungary,hungria,ungarn
RO|Rumanía|romania,rumania,rumanien
BG|Bulgaria|bulgaria,bulgarien
GR|Grecia|greece,grecia,griechenland
HR|Croacia|croatia,croacia,kroatien
SI|Eslovenia|slovenia,eslovenia
RS|Serbia|serbia
UA|Ucrania|ukraine,ucrania
EE|Estonia|estonia
LV|Letonia|latvia,letonia
LT|Lituania|lithuania,lituania
MT|Malta|malta
CY|Chipre|cyprus,chipre
TR|Turquía|turkey,turkiye,turquia
US|Estados Unidos|united states,united states of america,usa,u.s.a.,u.s.,america,estados unidos,ee.uu.,eeuu,vereinigte staaten
CA|Canadá|canada,canada
MX|México|mexico
BR|Brasil|brazil,brasil
AR|Argentina|argentina
CL|Chile|chile
CO|Colombia|colombia
PE|Perú|peru
UY|Uruguay|uruguay
VE|Venezuela|venezuela
CR|Costa Rica|costa rica
PA|Panamá|panama
DO|Rep. Dominicana|dominican republic
EC|Ecuador|ecuador
IN|India|india
CN|China|china
JP|Japón|japan,japon
KR|Corea del Sur|south korea,korea,corea del sur
SG|Singapur|singapore,singapur
HK|Hong Kong|hong kong
TW|Taiwán|taiwan
AU|Australia|australia
NZ|Nueva Zelanda|new zealand,nueva zelanda
AE|Emiratos Árabes|united arab emirates,uae,emiratos arabes,dubai,abu dhabi
SA|Arabia Saudí|saudi arabia,arabia saudi,saudi
IL|Israel|israel
EG|Egipto|egypt,egipto
ZA|Sudáfrica|south africa,sudafrica
NG|Nigeria|nigeria
KE|Kenia|kenya
MA|Marruecos|morocco,marruecos
PH|Filipinas|philippines,filipinas
ID|Indonesia|indonesia
MY|Malasia|malaysia,malasia
TH|Tailandia|thailand,tailandia
VN|Vietnam|vietnam,viet nam
PK|Pakistán|pakistan
BD|Bangladés|bangladesh
LK|Sri Lanka|sri lanka
QA|Catar|qatar
BH|Baréin|bahrain
KW|Kuwait|kuwait
JO|Jordania|jordan,jordania
GE|Georgia|georgia country
AM|Armenia|armenia
BY|Bielorrusia|belarus
KZ|Kazajistán|kazakhstan
"""
PAISES = {}   # nombre -> codigo
NOMBRE_PAIS = {}  # codigo -> nombre es
for ln in _P.strip().splitlines():
    cod, nom, alias = ln.split("|")
    NOMBRE_PAIS[cod] = nom
    for a in alias.split(","):
        PAISES[a.strip()] = cod
# "georgia" se omite (estado de EE. UU.), "america" tambien es ambiguo pero se deja como EE. UU.
PAISES.pop("georgia country", None)
PAISES.pop("america", None)
PAISES.pop("german", None)
EUROPA_ISO = set("ES PT FR DE IT GB IE NL BE LU CH AT SE NO DK FI IS PL CZ SK HU RO BG GR HR SI RS UA EE LV LT MT CY TR".split())
UE_EEE = set("ES PT FR DE IT IE NL BE LU AT SE DK FI PL CZ SK HU RO BG GR HR SI EE LV LT MT CY NO IS".split())

# ciudades (sin acentos) -> codigo de pais, para ubicaciones sin pais
CIUDADES = {}
for cod, lst in {
 "GB": "london,manchester,edinburgh,glasgow,bristol,cambridge,oxford,leeds,birmingham,belfast,cardiff,reading,liverpool,sheffield,nottingham,newcastle,brighton",
 "DE": "berlin,munich,munchen,hamburg,frankfurt,cologne,koln,stuttgart,dusseldorf,leipzig,dresden,nuremberg,hannover,bonn,karlsruhe,mannheim,heidelberg,essen,dortmund,bremen,potsdam",
 "FR": "paris,lyon,marseille,toulouse,nantes,bordeaux,lille,nice,strasbourg,rennes,grenoble,montpellier,sophia antipolis",
 "NL": "amsterdam,rotterdam,utrecht,eindhoven,the hague,den haag,delft,groningen",
 "PT": "lisbon,lisboa,porto,braga,coimbra,faro,aveiro",
 "IT": "milan,milano,rome,roma,turin,torino,bologna,florence,firenze,naples,napoli,padova,genoa",
 "IE": "dublin,cork,galway,limerick",
 "BE": "brussels,bruxelles,antwerp,ghent,leuven",
 "CH": "zurich,geneva,basel,lausanne,bern,zug,lugano",
 "AT": "vienna,wien,graz,salzburg,linz",
 "SE": "stockholm,gothenburg,goteborg,malmo,uppsala",
 "DK": "copenhagen,kobenhavn,aarhus,odense",
 "NO": "oslo,bergen,trondheim",
 "FI": "helsinki,espoo,tampere,turku",
 "PL": "warsaw,warszawa,krakow,cracow,wroclaw,gdansk,poznan,lodz,katowice",
 "CZ": "prague,praha,brno",
 "HU": "budapest",
 "RO": "bucharest,cluj,cluj-napoca,iasi,timisoara,brasov",
 "BG": "sofia,plovdiv,varna",
 "GR": "athens,thessaloniki",
 "HR": "zagreb,split",
 "RS": "belgrade,novi sad",
 "UA": "kyiv,kiev,lviv,kharkiv",
 "EE": "tallinn,tartu",
 "LV": "riga",
 "LT": "vilnius,kaunas",
 "TR": "istanbul,ankara,izmir",
 "US": "new york,nyc,san francisco,los angeles,seattle,austin,boston,chicago,denver,atlanta,dallas,houston,miami,san diego,san jose,palo alto,mountain view,menlo park,redwood city,sunnyvale,santa clara,washington,portland,philadelphia,pittsburgh,phoenix,las vegas,salt lake city,minneapolis,detroit,raleigh,charlotte,nashville,brooklyn,cupertino,oakland,boulder,irvine,santa monica,bay area,silicon valley,mclean,reston,arlington,cambridge ma,stamford,columbus,indianapolis,kansas city,tampa,orlando,baltimore,st. louis,san mateo,foster city,south san francisco,burlingame,culver city,playa vista,plano",
 "CA": "toronto,vancouver,montreal,ottawa,calgary,waterloo,quebec,edmonton,winnipeg,mississauga",
 "MX": "mexico city,ciudad de mexico,guadalajara,monterrey,cdmx",
 "BR": "sao paulo,rio de janeiro,belo horizonte,curitiba,porto alegre,brasilia,florianopolis",
 "AR": "buenos aires,cordoba argentina,rosario",
 "CO": "bogota,medellin,cali,barranquilla",
 "CL": "santiago de chile,santiago chile",
 "PE": "lima",
 "IN": "bangalore,bengaluru,mumbai,delhi,new delhi,hyderabad,pune,chennai,gurgaon,gurugram,noida,kolkata,ahmedabad,jaipur,kochi",
 "SG": "singapore",
 "AU": "sydney,melbourne,brisbane,perth,adelaide,canberra",
 "NZ": "auckland,wellington",
 "JP": "tokyo,osaka,yokohama,kyoto",
 "CN": "beijing,shanghai,shenzhen,guangzhou,hangzhou,chengdu",
 "KR": "seoul",
 "IL": "tel aviv,jerusalem,haifa,herzliya,ra'anana,petah tikva",
 "AE": "dubai,abu dhabi",
 "PH": "manila,cebu,makati,taguig",
 "ZA": "cape town,johannesburg,pretoria",
 "EG": "cairo",
 "NG": "lagos",
 "KE": "nairobi",
 "ID": "jakarta",
 "VN": "ho chi minh,hanoi",
 "TH": "bangkok",
 "MY": "kuala lumpur",
 "PK": "karachi,lahore,islamabad",
}.items():
    for c in lst.split(","): CIUDADES[c.strip()] = cod

# Espana: ciudades inequivocas (sin acentos)
CIUDADES_ES = {
 "madrid":"Madrid","barcelona":"Barcelona","sevilla":"Sevilla","seville":"Sevilla","malaga":"Málaga","bilbao":"Bilbao","zaragoza":"Zaragoza",
 "alicante":"Alicante","alacant":"Alicante","murcia":"Murcia","palma":"Palma de Mallorca","palma de mallorca":"Palma de Mallorca","mallorca":"Palma de Mallorca","las palmas":"Las Palmas","tenerife":"Tenerife","santa cruz de tenerife":"Tenerife",
 "a coruna":"A Coruña","la coruna":"A Coruña","coruna":"A Coruña","vigo":"Vigo","valladolid":"Valladolid","pamplona":"Pamplona","san sebastian":"San Sebastián",
 "donostia":"San Sebastián","gijon":"Gijón","oviedo":"Oviedo","castellon":"Castellón","castello":"Castellón","elche":"Elche","elx":"Elche","cadiz":"Cádiz","girona":"Girona","gerona":"Girona",
 "tarragona":"Tarragona","sabadell":"Sabadell","hospitalet":"L'Hospitalet","l'hospitalet":"L'Hospitalet","terrassa":"Terrassa","getafe":"Getafe","alcobendas":"Alcobendas",
 "pozuelo":"Pozuelo de Alarcón","las rozas":"Las Rozas","mostoles":"Móstoles","sant cugat":"Sant Cugat","cornella":"Cornellà","leganes":"Leganés","alcala de henares":"Alcalá de Henares",
 "vitoria":"Vitoria-Gasteiz","vitoria-gasteiz":"Vitoria-Gasteiz","santander":"Santander","logrono":"Logroño","badajoz":"Badajoz","salamanca":"Salamanca","burgos":"Burgos","albacete":"Albacete",
 "lleida":"Lleida","reus":"Reus","granada":"Granada","cordoba":"Córdoba","almeria":"Almería","huelva":"Huelva","jaen":"Jaén","leon":"León","toledo":"Toledo","guadalajara":"Guadalajara","menorca":"Menorca","ibiza":"Ibiza","eivissa":"Ibiza",
 "marbella":"Marbella","torrejon":"Torrejón de Ardoz","alcorcon":"Alcorcón","fuenlabrada":"Fuenlabrada","majadahonda":"Majadahonda","tres cantos":"Tres Cantos","boadilla":"Boadilla del Monte","san sebastian de los reyes":"San Sebastián de los Reyes",
 "rivas":"Rivas-Vaciamadrid","coslada":"Coslada","badalona":"Badalona","mataro":"Mataró","granollers":"Granollers","manresa":"Manresa","vilanova":"Vilanova","sitges":"Sitges","esplugues":"Esplugues","cerdanyola":"Cerdanyola","viladecans":"Viladecans","sant joan despi":"Sant Joan Despí",
 "catalonia":"Cataluña","cataluna":"Cataluña","catalunya":"Cataluña","andalusia":"Andalucía","andalucia":"Andalucía","basque country":"País Vasco","pais vasco":"País Vasco","euskadi":"País Vasco","galicia":"Galicia","canary islands":"Canarias","canarias":"Canarias","balearic islands":"Baleares","baleares":"Baleares",
 "castilla":"Castilla","asturias":"Asturias","cantabria":"Cantabria","navarra":"Navarra","aragon":"Aragón","extremadura":"Extremadura","la rioja":"La Rioja",
}
# ambiguas: solo cuentan con marca explicita de Espana
AMBIGUAS_ES = {"cordoba","granada","leon","toledo","guadalajara","santander","palma","vitoria","salamanca","burgos","rivas","reus","murcia","castello","vigo","badajoz","lleida","jaen","huelva","almeria","albacete","logrono","mataro","alicante","girona","menorca","ibiza","tenerife","mallorca","galicia","castilla","aragon","navarra","asturias","cantabria","extremadura","andalusia","catalonia","coruna"}

# Valencia (provincia)
VALENCIA_ES = ["valencia","valencia city","paterna","burjassot","torrent","sagunto","sagunt","gandia","alzira","manises","mislata","xirivella","godella","alboraya","alboraia","cheste","riba-roja","ribarroja","silla","catarroja","paiporta",
  "sueca","xativa","ontinyent","requena","quart de poblet","aldaia","picassent","benetusser","alaquas","massanassa","alfafar","pucol","puzol","moncada","foios","albal","sedavi","l'eliana","eliana","betera","bétera","llíria","liria","cullera","oliva","utiel","carlet","algemesi","almussafes","benifaio","canals","chiva","buñol","bunol","mutxamel_no","la pobla de vallbona","vilamarxant","lliria","xirivella","torrent","rocafort","burjasot","alginet","tavernes","alcasser","alcàsser","pobla","foios","meliana","massalfassar","el puig","puig","rafelbunyol","bonrepos","tavernes de la valldigna","valencian","comunidad valenciana","comunitat valenciana","valencian community","comunitat","valencia region"]

PAISES_TOK = sorted(PAISES, key=len, reverse=True)
RX_PAIS = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(p) for p in PAISES_TOK) + r")(?![a-z0-9])")
_CIU = sorted(CIUDADES, key=len, reverse=True)
RX_CIUDAD = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(p) for p in _CIU) + r")(?![a-z0-9])")
_CES = sorted(CIUDADES_ES, key=len, reverse=True)
RX_CES = re.compile(r"(?<![a-z0-9])(" + "|".join(re.escape(p) for p in _CES) + r")(?![a-z0-9'])")
RX_ES_ISO = re.compile(r"(?<![A-Za-z])(ES|ESP)(?![A-Za-z:])")
ESTADOS_US = "AL AK AZ AR CA CO CT DE FL GA HI ID IL IN IA KS KY LA ME MD MA MI MN MS MO MT NE NV NH NJ NM NY NC ND OH OK OR PA RI SC SD TN TX UT VT VA WA WV WI WY DC".split()
RX_ESTADO_US = re.compile(r",\s*(" + "|".join(ESTADOS_US) + r")(?![A-Za-z])")
RX_ESTADO_CA = re.compile(r",\s*(ON|BC|QC|AB|NS|NB|MB|SK)(?![A-Za-z])")
RX_EUROPA = re.compile(r"(?<![a-z0-9])(europe|european|emea|eu|e\.u\.|european union|eea|cet|cest|ue|union europea|europa|iberia|southern europe|western europe|eu/eea|europe/uk|eu-based|europe-based)(?![a-z0-9])")
RX_GLOBAL = re.compile(r"(?<![a-z0-9])(anywhere|worldwide|world wide|global|globally|work from anywhere|anywhere in the world|any location|everywhere|todo el mundo|cualquier lugar|cualquier parte)(?![a-z0-9])")
RX_REGION_OTRA = re.compile(r"(?<![a-z0-9])(eastern europe|central europe|central and eastern europe|cee|dach|nordics|nordic|benelux|baltics|baltic|latam|latin america|latinoamerica|north america|americas|apac|asia pacific|asia|mena|africa|middle east|oceania|anz|emea\s*\(no|na)(?![a-z0-9])")
RX_REMOTO = re.compile(r"(?<![a-z0-9])(remote|remoto|remota|remotely|teletrabajo|telecommut\w*|home ?office|wfh|work from home|work from anywhere|distributed|fully remote|trabajo en remoto|a distancia|teleworking|telework|desde casa|home[- ]based|home based)(?![a-z0-9])")

_NOEU = re.compile(r"(non[- ]?eu\b|non[- ]?european|outside (of )?(the )?(eu|europe|emea)|ex[- ]?eu\b)")
def quitar_noeu(norm): return _NOEU.sub(' ', norm)

def esp_marcas(norm, raw):
    """Devuelve (es_espana, ciudad_es, es_valencia)."""
    es = bool(RX_ES_ISO.search(raw))
    explicita = es or bool(re.search(r"(?<![a-z0-9])(spain|espana|spanien|espagne|spagna)(?![a-z0-9])", norm))
    otro_pais = set(RX_PAIS.findall(norm)) - {"spain", "espana", "spanien", "espagne", "spagna", "spanje"}
    ciudad = None
    for m in RX_CES.finditer(norm):
        k = m.group(1)
        if k in AMBIGUAS_ES and not explicita: continue
        # Madrid/Barcelona etc fuera de Espana son raros; si hay otro pais explicito y no Espana, ignoramos
        if otro_pais and not explicita and k not in ("madrid", "barcelona"): continue
        if RX_ESTADO_US.search(raw) and not explicita: continue
        ciudad = ciudad or CIUDADES_ES[k]
        es = True
    # Valencia
    valencia = False
    if "valencia" in norm or "valència" in raw.lower() or "valencian" in norm or "comunitat valenciana" in norm:
        mal = re.search(r"valencia,?\s*(ca\b|california|venezuela|carabobo|philippines|trinidad|ecuador|costa rica|mexico|colombia|pa\b)", norm)
        if not mal and (explicita or not otro_pais) and not (RX_ESTADO_US.search(raw) and not explicita):
            valencia = True; es = True; ciudad = ciudad or "Valencia"
    else:
        for v in VALENCIA_ES:
            if v in ("valencia","comunitat","pobla","puig","oliva","canals","silla","torrent","benidorm"): continue
            if re.search(r"(?<![a-z])" + re.escape(v) + r"(?![a-z])", norm):
                if explicita or not otro_pais:
                    valencia = True; es = True; ciudad = ciudad or v.title()
                    break
    if explicita:
        es = True
    return es, ciudad, valencia

def paises_en(norm, raw):
    norm = norm.replace('new mexico', 'nm us')
    """Conjunto de codigos de pais mencionados en una ubicacion."""
    cods = {PAISES[m] for m in RX_PAIS.findall(norm)}
    for c in RX_CIUDAD.findall(norm):
        cods.add(CIUDADES[c])
    if RX_ESTADO_US.search(raw): cods.add("US")
    if RX_ESTADO_CA.search(raw): cods.add("CA")
    return cods

RX_US_RAW = re.compile(r"(?<![A-Za-z])(US|USA|U\.S\.A?\.?)(?![A-Za-z])")
def paises_en_total(norm, raw):
    cods = paises_en(norm, raw)
    if RX_US_RAW.search(raw): cods.add("US")
    if RX_ES_ISO.search(raw): cods.add("ES")
    return cods
