"""Reglas de familia, nivel e idiomas (sin LLM)."""
import re
from geo import sin_acentos

def R(p): return re.compile(p, re.I)

# ---------------- FAMILIA ----------------
# (familia, patron) en orden; gana la primera que coincide en el titulo
FAMILIAS_TITULO = [
 ("personas", R(r"\b(recruit\w*|talent acquisition|sourcer|sourcing specialist|talent partner|hr\b|human resources|people (partner|operations|ops|business partner|team|& culture|and culture|experience|success)|hrbp|payroll|compensation|learning (and|&) development|l&d|rrhh|recursos humanos|seleccion|reclutador\w*|headhunter|employer brand\w*|culture|total rewards|benefits (specialist|manager|analyst)|chief people|head of people|vp people|people lead|people manager|people & talent|talent (manager|lead|specialist|partner|business)|personalverantwortliche|personal(sachbearbeiter|referent))\b")),
 ("legal", R(r"\b(legal|counsel|lawyer|paralegal|attorney|abogad\w*|juridic\w*|jurist\w*|general counsel|contracts? (manager|specialist|counsel|administrator)|data protection officer|dpo|privacy (counsel|officer|lead|manager|analyst)|regulatory (affairs|counsel)|legal ops|rechtsanw\w*|jurist)\b")),
 ("preventa", R(r"\b(solutions? (engineer|architect|consultant|specialist)|sales engineer\w*|pre-?sales|preventa|pre sales|presales|technical (account (manager|executive)|sales|pre-?sales)|sales (consultant|architect)|customer (engineer|solutions engineer)|ingeniero (de )?(preventa|ventas)|forward deployed|field engineer|solution (consultant|engineer|architect|specialist)|technical solutions|value engineer|demo engineer|partner (solutions|engineer))\b")),
 ("soporte", R(r"\b(customer (success|support|service|care|experience|operations|onboarding|education|advocate|champion|happiness|excellence|relations)|csm\b|support (engineer|specialist|agent|analyst|associate|representative|lead|manager|technician|team)|technical support|tech support|help ?desk|service desk|soporte|atencion al cliente|atenci.n al cliente|client (success|support|service)|customer.facing|implementation (specialist|consultant|manager|engineer|lead)|onboarding (specialist|manager|consultant)|escalation|it support|desktop support|customer service|care (agent|specialist|advisor)|technical account support|success (manager|specialist|associate|lead|engineer)|account support|support$|^support\b|^customer\b|contact center|call center|kundenservice|kundensupport)\b")),
 ("producto", R(r"\b(product (manager|owner|lead|director|operations|ops|analyst|strategy|management|specialist|head|partner|analytics|leader|marketing manager)|head of product|vp (of )?product|chief product|cpo\b|group product|technical product|principal product|staff product|associate product|apm\b|po\b|producto|gerente de producto|responsable de producto|product & engineering|product and engineering)\b")),
 ("datos", R(r"\b(data (scien\w+|engineer\w*|analy\w+|architect|platform|science|analytics|infrastructure|steward|governance|product|labeler|annotat\w+|quality|operations)|machine learning|ml\b|mlops|ai (engineer\w*|scientist|researcher|research|specialist|architect|trainer|developer|consultant|lead|ml)|(engineer|scientist|researcher|trainer|specialist),? (ai|ml)|ai/ml|ml/ai|ai & ml|artificial intelligence|llm\w*|nlp|computer vision|deep learning|research (scientist|engineer)|applied scientist|scientist|analytics|bi\b|business intelligence|analista de datos|cient.fico de datos|ingenier\w+ de datos|big data|etl|dataops|prompt engineer|generative|genai|gen ai|statistician|quantitative|quant\b|econometric\w*|insights analyst|reporting analyst|data$|^data\b)\b")),
 ("infra", R(r"\b(devops|devsecops|sre\b|site reliability|platform engineer\w*|infrastructure|cloud (engineer|architect|ops|operations|infrastructure|security|support engineer)|security|ciberseguridad|cyber\w*|infosec|appsec|sysadmin|system(s)? (administrator|engineer|admin)|network (engineer|administrator|architect|security)|dba\b|database (administrator|engineer|reliability)|soc (analyst|engineer)|pentest\w*|penetration|vulnerability|incident response|grc\b|iam\b|identity and access|release engineer|build engineer|kubernetes|linux (engineer|admin)|observability|production engineer|reliability engineer|it (administrator|engineer|infrastructure|operations)|noc\b|ingeniero de sistemas|administrador de sistemas|seguridad (inform|de la informaci))\b")),
 ("software", R(r"\b(software|developer\w*|desarrollador\w*|programad\w+|programmer|backend|back-end|back end|frontend|front-end|front end|full[- ]?stack|web (developer|engineer)|mobile (engineer|developer)|ios\b|android|swift|kotlin|java\b|python|golang|rust\b|typescript|javascript|react\b|node\.?js|\.net|c\+\+|c#|ruby|php|scala|qa\b|sdet|quality assurance|test (engineer|automation)|automation engineer|firmware|embedded|game (developer|engineer|programmer)|unity|unreal|engineering manager|ingeniero de software|tech lead|technical lead|architect|swe\b|api engineer|integration engineer|application engineer|applications engineer|systems? software|salesforce (developer|engineer)|sap (developer|abap)|abap|erp developer|low-?code|blockchain|smart contract|solidity|devrel|developer advocate|developer relations|developer experience|technical writer|computer scientist|software$)\b")),
 ("software_gen", R(r"\b(engineer\w*|ingenier\w+)\b")),
 ("marketing", R(r"\b(marketing|growth|seo\b|sem\b|content (writer|creator|manager|strategist|marketing|lead|editor|specialist|designer)|copywriter|brand|communications?|comunicaci.n|social media|community (manager|lead|specialist|marketing)|public relations|pr (manager|specialist)|demand gen\w*|lifecycle|crm (manager|specialist)|campaign|performance (marketing|manager)|paid (media|social|search|acquisition)|affiliate|events? (manager|marketing|coordinator|specialist)|influencer|publicist|journalist|editor|storytelling|ppc|abm|field marketing|product marketing|pmm|email marketing|digital marketing|e-?commerce marketing|merchandis\w+|trade marketing|media buyer|communications)\b")),
 ("diseno", R(r"\b(design(er)?s?|ux\b|ui\b|user experience|user interface|dise.ador\w*|dise.o\b|creative|art director|illustrat\w+|graphic|motion|animator|3d artist|artist|visual|ux researcher|user research\w*|researcher|content design\w*|brand design\w*|product design\w*|interaction|figma|videograph\w+|video (editor|producer)|photograph\w*|concept art\w*|vfx|technical artist)\b")),
 ("finanzas", R(r"\b(financ\w+|accountant|accounting|accounts? (payable|receivable)|controller|controlling|fp&a|treasury|tax\b|audit\w*|contable|contabilidad|fiscal|billing|collections|credit (analyst|manager|risk|control)|risk (analyst|manager)|cfo\b|bookkeep\w*|invoice\w*|revenue (accountant|accounting|recognition)|actuar\w+|investor relations|m&a|investment|underwrit\w+|procurement|purchasing|buyer\b|expense|pricing (analyst|manager)|buchhalt\w+|payments? (operations|analyst)|reconciliation|general ledger|gl accountant|financial (analyst|planning))\b")),
 ("ventas", R(r"\b(sales|account (executive|manager|director|owner|representative|exec)|sdr\b|bdr\b|business development|ventas|comercial\w*|vendedor\w*|partnerships?|partner (manager|development|success|lead|account)|channel|revenue (manager|director|leader|lead|executive)|inside sales|key account|territory|commercial|go-to-market|gtm\b|alliances?|enterprise (account|sales)|bizdev|biz dev|business developer|lead (gen\w*|development)|client (partner|director|manager|executive|solutions)|relationship manager|vertriebs\w+|verkauf\w*|account development|ejecutiv\w+ (de )?(cuentas|ventas)|retail|store manager|ae\b|cro\b|chief revenue|renewals?|upsell|outbound|prospecting|telesales|telemarketing)\b")),
 ("operaciones", R(r"\b(operations?|ops\b|operaciones|project (manager|coordinator|management|lead|director|analyst|controller|engineer)|program (manager|management|coordinator|lead|director|analyst)|chief of staff|strategy|strategic|logistic\w*|supply chain|office (manager|coordinator|administrator|assistant)|administrat\w+|assistant|asistente|biztech|business (operations|analyst|manager|partner|process|excellence|support|intelligence)|gestor\w*|coordinat\w+|facilities|workplace|warehouse|fulfil\w+|executive assistant|secretar\w+|receptionist|recepcion\w*|dispatcher|driver|delivery|courier|driver|conductor|chofer|mantenimiento|maintenance|technician|t.cnico|manufactur\w+|production|quality (manager|engineer|control|assurance)|inventory|planner|planning|scheduler|compliance|process (improvement|engineer|manager)|lean|six sigma|transformation|pmo\b|delivery (manager|lead)|scrum master|agile coach|site manager|regional manager)\b")),
]
RX_ING_GENERICA = R(r"\b(engineer\w*|ingenier\w+|developer|architect)\b")
RX_ING_NO_SW = R(r"\b(mechanical|electrical|electronic\w*|civil|chemical|industrial|manufacturing|hardware|process|structural|aerospace|mechatronic\w*|rf\b|optical|test engineer|quality engineer|field service|petroleum|mining|materials|biomedical|nuclear|automotive|energy|power|thermal|facilities|construction|piping|hvac|plant|maintenance|reliability|asic|fpga|silicon|chip|vlsi|analog|pcb|circuit|semiconductor|supply chain|packaging|cad\b|sustaining|ingenier\w+ (mec|el|civil|ind|quim)|ingeniero (mec|el|civil|ind|quim))\b")

def familia(titulo, departamento="", descripcion=""):
    t = sin_acentos(titulo)
    for fam, rx in FAMILIAS_TITULO:
        if rx.search(t):
            # "Product Designer" -> diseno antes que producto; "Product Marketing" -> marketing
            if fam == "producto" and re.search(r"\b(designer|design)\b", t): return "diseno"
            if fam == "software_gen": return "otros" if RX_ING_NO_SW.search(t) else "software"
            return _fix(fam)
    if RX_ING_GENERICA.search(t):
        if RX_ING_NO_SW.search(t): return "otros"
        return "software"
    # sin pistas en el titulo: probar con el departamento
    d = sin_acentos(departamento)
    if d:
        for fam, rx in FAMILIAS_DEP:
            if rx.search(d): return _fix(fam)
    return "otros"

FAMILIAS_DEP = [
 ("software", R(r"\b(engineering|software|development|desarrollo|r&d|technology|tecnolog\w+|ingenieria|tech)\b")),
 ("datos", R(r"\b(data|analytics|datos|machine learning|ai\b|research)\b")),
 ("infra", R(r"\b(security|infrastructure|devops|seguridad|it\b|sistemas|platform)\b")),
 ("producto", R(r"\bproduct\w*\b")),
 ("diseno", R(r"\bdesign\w*|creative|dise.o\b")),
 ("ventas", R(r"\b(sales|ventas|business development|revenue|partnerships|commercial|comercial)\b")),
 ("soporte", R(r"\b(customer|support|soporte|success|client services|care)\b")),
 ("marketing", R(r"\b(marketing|growth|communications|brand|content)\b")),
 ("personas", R(r"\b(people|hr\b|human resources|talent|recruit\w*|recursos humanos|rrhh)\b")),
 ("finanzas", R(r"\b(finance|financ\w+|accounting|tax|treasury|finanzas)\b")),
 ("legal", R(r"\b(legal|compliance|juridico|privacy)\b")),
 ("operaciones", R(r"\b(operations|ops\b|operaciones|administration|administracion|general|business|strategy|logistics|supply|g&a|corporate)\b")),
]
NOMBRES_FAMILIA = {
 "software": "Ingeniería de software", "datos": "Datos, IA y ML", "infra": "Infraestructura, DevOps y seguridad",
 "producto": "Producto", "diseno": "Diseño", "ventas": "Ventas", "preventa": "Preventa y solutions",
 "soporte": "Customer success y soporte", "marketing": "Marketing y growth", "operaciones": "Operaciones y negocio",
 "personas": "Personas y RRHH", "finanzas": "Finanzas", "legal": "Legal", "otros": "Otros",
}
def _fix(f): return f

# ---------------- NIVEL ----------------
RX_PRACT = R(r"\b(intern(ship)?s?|pr.cticas|practicas|becari\w+|beca\b|trainee|working student|werkstudent\w*|apprentice\w*|aprendiz\w*|stagiaire|praktikum|praktikant\w*|co-?op\b|estudiante|alternance|alternanza|graduate programme|graduate program)\b")
RX_DIR = R(r"\b(director\w*|vp\b|v\.p\.|vice president|vicepresident\w*|head of|chief|cto\b|cfo\b|ceo\b|coo\b|cmo\b|cpo\b|cro\b|ciso\b|c-level|svp\b|evp\b|managing director|general manager|country manager|president|directora?\b|head)\b")
RX_MGR_IC = R(r"\b(product|account|project|program|customer success|community|social media|content|brand|growth|marketing|partner(ship)?s?|campaign|technical account|digital|e-?commerce|category|portfolio|relationship|key account|solutions|implementation|onboarding|release|incident|vendor|sourcing|procurement|payroll|benefits|events?|pr|communications|seo|paid|lifecycle|crm|business development|talent acquisition|recruiting|trade|merchandising|buyer|licensing|customer)\s+manager\b")
RX_MGR = R(r"\bmanager\b|\bresponsable\b|\bgerente\b|\bjefe\b|\bjefa\b|\bsupervisor\w*\b|\bencargad\w+\b|\bteam leader\b")
RX_LEAD = R(r"\b(staff|principal|lead|tech lead|team lead|distinguished|architect|fellow|l5|l6|l7|e6|e7|ic5|ic6|ic7|expert|lider|l.der|squad lead)\b")
RX_SENIOR = R(r"\b(senior|sr\.?|s.nior|experienced|iii|iv|level 3|l4)\b")
RX_JUNIOR = R(r"\b(junior|jr\.?|entry[- ]level|graduate|new grad\w*|early career|early talent|associate|nivel de entrada|level 1|l1|l2|campus|recent grad\w*|j.nior)\b")

def nivel(titulo, descripcion=""):
    t = sin_acentos(titulo)
    if RX_PRACT.search(t): return "practicas"
    if RX_DIR.search(t): return "director"
    if RX_MGR.search(t) and not RX_MGR_IC.search(t) and not re.search(r"\b(senior|sr\.?|junior|jr\.?|associate)\s+(?!manager)", t[:0]):
        return "manager"
    if RX_LEAD.search(t): return "lead"
    if RX_SENIOR.search(t): return "senior"
    if RX_JUNIOR.search(t): return "junior"
    m = re.search(r"\b(engineer|developer|analyst|scientist|designer|consultant|specialist|manager|programmer)\s+(i{1,3}|[1-4])\b", t)
    if m:
        v = m.group(2)
        if v in ("i", "1"): return "junior"
        if v in ("iii", "3", "4"): return "senior"
        return "medio"
    d = descripcion[:4000].lower() if descripcion else ""
    mm = re.findall(r"(\d{1,2})\s*\+?\s*(?:-\s*\d{1,2}\s*)?(?:years|yrs|a.os|jahre|ans)\b", d)
    if mm:
        n = min(int(x) for x in mm)
        if n >= 6: return "senior"
        if n <= 1 and re.search(r"(0\s*-\s*[12]|no (previous|prior) experience|sin experiencia|entry)", d): return "junior"
    return "medio"

NOMBRES_NIVEL = {"practicas": "Prácticas", "junior": "Junior", "medio": "Medio", "senior": "Senior", "lead": "Lead, staff o principal", "manager": "Manager", "director": "Director o VP"}

# ---------------- IDIOMAS ----------------
LENGUAS = {
 "es": r"spanish|espa.ol|castellano|castilian|spanisch|espagnol",
 "en": r"english|ingl.s|englisch|anglais",
 "de": r"german|alem.n|deutsch(?!land)|allemand",
 "fr": r"french|franc.s|franz.sisch|fran.ais",
 "it": r"italian|italiano|italienisch",
 "pt": r"portuguese|portugu.s|portugiesisch",
 "ca": r"catalan|catal.n|catal.|valenciano",
 "nl": r"dutch|holand.s|niederl.ndisch|nederlands",
 "ru": r"russian|ruso|russisch",
 "zh": r"mandarin|chinese|chino",
 "ar": r"arabic|.rabe",
 "pl": r"polish|polaco|polnisch",
}
RX_LENG = {k: re.compile(r"(?<![a-z])(" + v + r")(?![a-z])", re.I) for k, v in LENGUAS.items()}
RX_CTX = re.compile(r"(fluen\w*|proficien\w*|native|mother tongue|speak\w*|written|verbal|language\w*|bilingual|multilingual|c1|c2|b2|b1|nivel|idioma\w*|fluido|nativo|biling\w+|hablar|requerid\w+|se valora|imprescindible|excellent|strong|advanced|command of|communicat\w*|sprachkenntnisse|flie.end|verhandlungssicher|comunicaci.n|dominio|manejo)", re.I)

_ES_STOP = re.compile(r"\b(los|las|para|con|una|que|del|por|nuestro|equipo|experiencia|trabajo|buscamos|empresa|ofrecemos|requisitos)\b")
_EN_STOP = re.compile(r"\b(the|and|with|for|our|you|your|will|team|experience|work|we are|looking|requirements)\b")

def idiomas(titulo, descripcion):
    txt = (titulo + "\n" + (descripcion or ""))
    out = []
    for cod, rx in RX_LENG.items():
        for m in rx.finditer(txt):
            ini, fin = max(0, m.start() - 70), min(len(txt), m.end() + 70)
            if RX_CTX.search(txt[ini:fin]):
                out.append(cod); break
    # idioma del propio texto
    low = (descripcion or "")[:1500].lower()
    es, en = len(_ES_STOP.findall(low)), len(_EN_STOP.findall(low))
    if es > 12 and es > en * 1.5 and "es" not in out: out.append("es")
    if en > 12 and en > es * 1.5 and "en" not in out: out.append("en")
    return ",".join(out)

# ---------------- REQUIERE PROGRAMAR ----------------
RX_COD_TIT = R(r"\b(engineer\w*|ingenier\w+|developer\w*|desarrollador\w*|programmer|programador\w*|swe|sde|sdet|devops|sre|architect|arquitecto|data scientist|full[- ]?stack|back[- ]?end|front[- ]?end)\b")
RX_COD_NO = R(r"\b(grc|compliance|it (support|operations|administrator)|help ?desk|service desk|sales|ventas|account (executive|manager|director)|business development|bdm|export|bid|marketing|recruit\w*|talent|prevenci.n|comercial)\b")
_LENGS = r"(programming|coding|python|java\b|javascript|typescript|golang|c\+\+|c#|ruby\b|react\b|node\.?js|programaci.n)"
RX_COD_DESC = R(r"(\b(proficien\w+|fluen\w+|expert\w*|strong|solid|hands[- ]on)\b[^.\n;]{0,40}" + _LENGS
                + r"|\b\d\+? (years|yrs|a.os)[^.\n;]{0,40}(" + _LENGS + r"|software (development|engineering))"
                + r"|\b(write|writing|ship|shipping) (production[- ](grade |quality |ready )?)?code\b)")
RX_COD_OPC = R(r"(preferred|a plus|bonus|nice to have|valorable|se valora|not (expected|required)|(do not|don.t|no) need|used to ship)")

def requiere_codigo(titulo, fam, descripcion=""):
    """True si la oferta es para alguien que sabe programar (ingenieros)."""
    t = titulo or ""
    if RX_COD_TIT.search(t): return True
    if fam in ("software", "infra") and not RX_COD_NO.search(t): return True
    d = (descripcion or "")[:5000]
    return any(not RX_COD_OPC.search(d[max(0, m.start() - 80):m.end() + 60]) for m in RX_COD_DESC.finditer(d))
