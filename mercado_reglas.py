"""Reglas del informe de mercado: puestos concretos y diccionario de skills. Sin modelos de IA.

Si cambias algo aqui, sube VERSION: la siguiente actualizacion vuelve a leer todas las ofertas.
"""
import re

VERSION = 2

# ------------------------------------------------------------------ PUESTOS
# (id, nombre visible, grupo, patron sobre el titulo en minusculas y sin acentos). Gana el primero que coincide.
_P = [
 ("ia_implantacion", "Implantación de IA y automatización", "IA y automatización",
  r"\b(ai|gen ?ai|llm|agentic|ia)\b.{0,25}\b(implementation|deployment|adoption|enablement|operations|ops|automations?|workflows?|solutions?|strategist|consultant|specialist|transformation|integration)\b"
  r"|\b(automation|automations|automatizacion|automatisation|no-?code|low-?code|workflow|n8n|zapier|rpa)\b.{0,20}\b(specialist|consultant|manager|analyst|builder|lead|expert|especialista|consultor\w*|operations|developer)\b"),
 ("fde", "Forward deployed e ingeniería de soluciones", "IA y automatización",
  r"forward[- ]deployed|\bfde\b|deployment (strategist|engineer)|\bsolutions? (engineer|architect|consultant)|\bsales engineer|\bpre-?sales|\bpreventa"),
 ("ia_ingenieria", "Ingeniería de IA y machine learning", "IA y automatización",
  r"\b(machine learning|ml|ai|llm|deep learning|nlp|computer vision|genai)\b.{0,20}\b(engineer|scientist|researcher|developer|architect|ops)|\bmlops\b|\bapplied scientist|\bresearch (scientist|engineer)|\bprompt engineer"),
 ("datos_ing", "Ingeniería de datos", "Datos",
  r"\b(data|analytics|etl|big data|dataops)\b.{0,12}\b(engineer|architect|platform)|ingenier\w+ de datos"),
 ("datos_ciencia", "Ciencia de datos", "Datos", r"\bdata scien|cientific\w+ de datos|\bstatistician|\bquantitative (analyst|researcher)"),
 ("datos_analisis", "Análisis de datos y BI", "Datos",
  r"\b(data|bi|business intelligence|insights|reporting|product|marketing|web) analy|\bbusiness intelligence|analista de datos|\bpower bi\b|\btableau\b"),
 ("rev_ops", "RevOps y operaciones de ventas", "Operaciones",
  r"\brev ?ops\b|\b(revenue|sales|gtm|go[- ]to[- ]market|marketing|growth|crm) (operations|ops)\b|\bgtm engineer|\bcrm (manager|specialist|administrator|admin)|\bsalesforce admin"),
 ("cx_ops", "Operaciones de soporte y producto", "Operaciones",
  r"\b(customer|support|cx|service|product|community) (operations|ops)\b"),
 ("founders", "Founder's Associate y Chief of Staff", "Operaciones",
  r"founder'?s?'? ?(associate|office)|chief of staff|ceo office|office of the ceo|entrepreneur in residence|\bfounding (operations|generalist|associate)"),
 ("biz_ops", "Operaciones de negocio y estrategia", "Operaciones",
  r"\bbiz ?ops\b|\bbusiness operations|\bstrategy (and|&) operations|\bstrateg(y|ic) (associate|analyst|manager|consultant|operations)|\boperations (associate|analyst|specialist|generalist|coordinator)|\bops (associate|analyst|specialist)"),
 ("procesos", "Mejora de procesos y análisis de negocio", "Operaciones",
  r"\bprocess (improvement|excellence|manager|analyst|owner|specialist)|mejora continua|\bcontinuous improvement|\bbusiness process|\boperational excellence|\bbusiness analyst|analista de negocio|\blean\b|\bsix sigma\b"),
 ("proyectos", "Gestión de proyectos y programas", "Operaciones",
  r"\b(project|program|programme|projekt|delivery) ?(manager|coordinator|lead|management|leiter\w*)|\bpmo\b|\bscrum master|\bagile coach|jef[ea] de proyecto|gestor\w* de proyecto|\bprojektleit"),
 ("implantacion", "Implantación y onboarding de clientes", "Clientes",
  r"\b(implementation|onboarding|integration) (specialist|consultant|manager|lead|analyst|associate|coordinator)|implantacion"),
 ("csm", "Customer success", "Clientes", r"\bcustomer success|\bclient success|\bcsm\b|\bcustomer experience manager"),
 ("soporte_tec", "Soporte técnico", "Clientes",
  r"\b(technical|tech|product|application|software|it|desktop) support|\bsupport engineer|\bhelp ?desk|\bservice desk|soporte tecnico|\btechnical account manager|\bit technician"),
 ("soporte", "Atención al cliente", "Clientes",
  r"\bcustomer (support|service|care|experience|advocate|champion|happiness)|\bclient (support|service)|atencion al cliente|\bcall cent(er|re)|\bcontact cent(er|re)|\bsupport (specialist|agent|associate|representative)|kundenservice|kundenberat"),
 ("sdr", "SDR y BDR (abrir ventas)", "Ventas y negocio",
  r"\b(sdr|bdr|xdr)\b|\b(sales|account) development (rep|representative|associate|manager|specialist|executive)|\bbusiness development (rep|representative|associate)|\binside sales|\blead generation"),
 ("ae", "Account executive y ventas", "Ventas y negocio",
  r"\baccount executive|\bsales (executive|manager|representative|rep|specialist|consultant|associate|director|lead)|\bae\b|\bterritory manager|\bcomercial\b|\bvertriebs?|\bkey account|\benterprise sales"),
 ("am", "Account management", "Ventas y negocio", r"\baccount (manager|director)|\bclient (partner|manager|director)|\brelationship manager"),
 ("alianzas", "Desarrollo de negocio y alianzas", "Ventas y negocio",
  r"\bbusiness develop|\bpartnerships?\b|\bpartner (manager|development|success)|\balliances?\b|desarrollo de negocio"),
 ("expansion", "Expansión y lanzamiento de mercados", "Ventas y negocio",
  r"\b(expansion|launch|market (entry|launch)|city|country) (manager|lead|associate|specialist)\b|\bnew markets\b"),
 ("producto", "Product management", "Producto y diseño",
  r"\bproduct (manager|owner|lead|director|management)|\bhead of product\b|\b(vp|chief) (of )?product\b|responsable de producto"),
 ("diseno", "Diseño de producto y UX", "Producto y diseño",
  r"\b(product|ux|ui|ux/ui|ui/ux|web|interaction|service) design|\bux\b|\buser (experience|research)"),
 ("diseno_graf", "Diseño gráfico y contenido visual", "Producto y diseño",
  r"\bgraphic (design|artist)|\bgrafik|\bvisual design|\bbrand design|\bmotion (design|graphic)|\bvideo (editor|producer)|\bcreative (director|designer|lead|producer)|\bart director|\billustrator|disenador"),
 ("growth", "Growth y captación digital", "Marketing",
  r"\bgrowth\b|\b(performance|paid|digital|acquisition|demand gen\w*|lifecycle|email|crm|affiliate) (marketing|media|social|search|manager|marketer|specialist)|\bseo\b|\bsem\b|\bppc\b"),
 ("contenido", "Contenido, redes y comunidad", "Marketing",
  r"\bcontent\b|\bcopywriter|\bsocial media|\bcommunity (manager|lead|specialist)|\beditor\b|\bcommunications?\b|\bpublic relations|\bredactor"),
 ("marketing", "Marketing y marca", "Marketing", r"\bmarketing\b|\bbrand (manager|lead|strategist|marketing|specialist)|\bmarketer\b"),
 ("frontend", "Frontend", "Programación", r"\bfront[- ]?end\b|\b(react|angular|vue)\b.{0,12}(developer|engineer)|\bweb developer"),
 ("movil", "Desarrollo móvil", "Programación", r"\b(ios|android|mobile|flutter|react native)\b.{0,15}(developer|engineer|entwickler)"),
 ("fullstack", "Full stack", "Programación", r"\bfull[- ]?stack\b"),
 ("backend", "Backend", "Programación", r"\bback[- ]?end\b|\b(java|python|golang|go|php|ruby|node\.?js|\.net|c#|scala|rust)\b.{0,12}(developer|engineer|entwickler)"),
 ("devops", "DevOps, cloud y sistemas", "Programación",
  r"\bdevops|\bdevsecops|\bsre\b|\bsite reliability|\b(platform|cloud|infrastructure|network|systems?) (engineer|architect|administrator|admin)|\bsysadmin"),
 ("seguridad", "Ciberseguridad", "Programación",
  r"\bcyber|\binfosec|\bappsec|\b(security|soc) (engineer|analyst|architect|consultant|operations)|\bpenetration test|\bpentest|ciberseguridad"),
 ("qa", "Pruebas y calidad de software", "Programación", r"\bqa\b|\bsdet\b|\b(test automation|software test) engineer|\btest automation|\bsoftware tester"),
 ("software", "Ingeniería de software (general)", "Programación",
  r"\bsoftware\b.{0,20}(engineer|developer|architect|entwickler)|\bsoftwareentwick|\b(engineering manager|tech lead|swe)\b|\bdesarrollador|\bprogramador|\bprogrammer|\bdeveloper\b|\bmember of technical staff"),
 ("rrhh", "Selección y recursos humanos", "Empresa",
  r"\brecruit|\btalent (acquisition|partner)|\bhuman resources|\bhr\b|\bpeople (operations|ops|partner|manager|business)|recursos humanos|\brrhh\b|\bpayroll"),
 ("finanzas", "Finanzas y contabilidad", "Empresa",
  r"\baccountant|\baccounting|\bfinanc|\bfp&a\b|\baccounts? (payable|receivable)|\bcontroller\b|\bcontroller?ing|\btreasury|\bbookkeep|\btax\b|\baudit|contable|buchhalt"),
 ("legal", "Legal y cumplimiento", "Empresa",
  r"\bcounsel\b|\blawyer|\bparalegal|\battorney|\blegal\b|\bcompliance\b|\bprivacy\b|abogad|juridic|\brechtsanw|\bjurist"),
 ("admin", "Administración y asistencia", "Empresa",
  r"\b(executive|administrative|personal|office|virtual) (assistant|administrator|manager|coordinator)|administrativ\w+|\breceptionist|\bsekret|\bback ?office"),
]
PUESTOS = [(i, n, g) for i, n, g, _ in _P]
_RX = [(i, re.compile(p)) for i, _, _, p in _P]

_POR_ID = dict(_RX)
_TECNICO = re.compile(r"\b(software|full[- ]?stack|back[- ]?end|front[- ]?end|web|mobile|ios|android|java|python|react|angular|php|\.net)\b.{0,20}(engineer|developer|entwickler|architect)|\bengineering manager|\bdirector of engineering|\bsoftwareentwick|\bdesarrollador|\bprogramador")
_TEC_IDS = ("ia_ingenieria", "datos_ing", "qa", "frontend", "movil", "fullstack", "backend", "devops", "seguridad", "software")
_AUTOM_FISICA = re.compile(r"\b(industrial|factory|building|home|controls?|plc|scada|manufacturing|warehouse|laboratory|lab|electrical|mechanical|robotics)\b")

def puesto(titulo_norm):
    # un titulo claramente tecnico o de seleccion no debe caer en "growth" o "alianzas" por una palabra suelta
    if _TECNICO.search(titulo_norm):
        for i in _TEC_IDS:
            if _POR_ID[i].search(titulo_norm): return i
    if re.search(r"\brecruit|\btalent acquisition", titulo_norm): return "rrhh"
    for i, rx in _RX:
        if rx.search(titulo_norm):
            if i == "ia_implantacion" and _AUTOM_FISICA.search(titulo_norm): continue
            return i
    return None

# ------------------------------------------------------------------ SKILLS
# Alias separados por |, en minusculas y sin acentos: se buscan como palabras enteras.
# Empieza por re: cuando la palabra es ambigua (Excel, Go, R, Make...): patron sobre el texto original, con mayusculas,
# y delante de ~ la palabra que tiene que estar para molestarse en probarlo.
_S = {
"Herramientas de oficina y gestión": {
 "Excel": r"re:Excel~(?:Microsoft |MS |Advanced |advanced )Excel|\bExcel\b(?! (?:in|at|as|and grow|within|in our)\b)|\bEXCEL\b",
 "Google Sheets y Workspace": "google sheets|google workspace|g suite|gsuite|google suite|google docs",
 "Apps Script": "apps script|google apps script", "Microsoft Office": "microsoft office|ms office|office 365|microsoft 365|ms office suite|paquete office",
 "PowerPoint": "powerpoint|google slides", "Notion": r"re:Notion~\bNotion\b", "Airtable": "airtable", "Slack": r"re:Slack~\bSlack\b",
 "Asana": "asana", "Trello": "trello", "Monday": r"re:onday~\b[Mm]onday\.com\b", "Jira": "jira", "Confluence": r"re:Confluence~\bConfluence\b",
 "ClickUp": "clickup", "Miro": r"re:Miro~\bMiro\b", "SharePoint": "sharepoint",
 "SAP": r"re:SAP~\bSAP\b", "NetSuite": "netsuite", "Odoo": "odoo", "Workday": r"re:Workday~\bWorkday\b", "ServiceNow": "servicenow", "DocuSign": "docusign",
 "QuickBooks": "quickbooks", "DATEV": "datev", "AutoCAD": "autocad",
},
"CRM, soporte y ventas": {
 "Salesforce": "salesforce|sfdc", "HubSpot": "hubspot|hub spot", "Pipedrive": "pipedrive", "Zoho": "zoho", "Microsoft Dynamics": "dynamics 365|microsoft dynamics|ms dynamics",
 "Zendesk": "zendesk", "Intercom": r"re:Intercom~\bIntercom\b", "Freshdesk": "freshdesk|freshworks", "Zammad": "zammad", "Gainsight": "gainsight",
 "Gong": r"re:Gong~\bGong\b", "Outreach (herramienta)": r"re:Outreach~\bOutreach\.io\b|(?:Salesloft|SalesLoft|Gong|Apollo|ZoomInfo)[,/ ]+(?:and |or )?Outreach\b|\bOutreach[,/ ]+(?:and |or )?(?:Salesloft|SalesLoft|Gong|Apollo|ZoomInfo)",
 "Salesloft": "salesloft", "Apollo": r"re:Apollo~\bApollo(?:\.io)?\b(?! (?:Client|GraphQL|Federation|Server|Hospital))", "Clay": r"re:Clay~\bClay\b",
 "ZoomInfo": "zoominfo", "LinkedIn Sales Navigator": "sales navigator", "CRM (en general)": "crm|crms", "Stripe": r"re:Stripe~\bStripe\b", "Shopify": "shopify",
},
"IA y automatización": {
 "IA generativa y LLM": "llm|llms|large language models|large language model|generative ai|genai|gen ai|ia generativa",
 "Herramientas de IA en el día a día": "ai tools|ai powered tools|ai assisted|ai native|ai fluency|ai first|leverage ai|using ai|use ai|herramientas de ia",
 "ChatGPT": "chatgpt|chat gpt", "Claude": r"re:Claude~\bClaude\b", "OpenAI": "openai", "Copilot": "copilot", "Cursor": r"re:Cursor~\bCursor\b", "Claude Code": "claude code",
 "Prompts": "prompt engineering|prompting|prompt design|prompts", "Agentes de IA": "ai agents|ai agent|agentic|agentes de ia|autonomous agents",
 "RAG": r"re:RAG~\bRAG\b|", "MCP": r"re:MCP~\bMCP\b", "LangChain": "langchain|langgraph", "Evaluación de modelos": "evals|model evaluation|llm evaluation|evaluation frameworks",
 "Zapier": "zapier", "Make": r"re:Make~\bMake\.com\b|\b(?:Zapier|n8n|N8N|Workato)[,/ ]+(?:and |or |y |o )?Make\b|\bMake[,/ ]+(?:and |or |y |o )?(?:Zapier|n8n|N8N|Workato)\b",
 "n8n": "n8n", "Power Automate": "power automate|power platform", "RPA (UiPath y similares)": "rpa|uipath|automation anywhere|robotic process automation",
 "No-code y low-code": "no code|low code|nocode|lowcode", "Automatizar procesos": "process automation|workflow automation|automate workflows|automating processes|automate processes|automating workflows|automatizacion de procesos|automatizar procesos",
 "Machine learning": "machine learning|aprendizaje automatico", "Deep learning": "deep learning", "PyTorch": "pytorch", "TensorFlow": "tensorflow", "Hugging Face": "hugging face|huggingface",
 "Visión por computador": "computer vision", "NLP": "nlp|natural language processing",
},
"Datos": {
 "SQL": "sql", "Power BI": "power bi|powerbi", "Tableau": "tableau", "Looker": "looker|looker studio|data studio", "BigQuery": "bigquery|big query", "Snowflake": "snowflake",
 "Databricks": "databricks", "dbt": "dbt", "Airflow": "airflow", "Spark": r"re:Spark~\b(?:Apache |Py)?Spark\b(?! (?:a|the|your|joy|new|curiosity|change)\b)|\bPySpark\b", "Kafka": "kafka",
 "ETL y pipelines": "etl|elt|data pipelines|data pipeline", "Pandas": r"re:andas~\b[Pp]andas\b", "R": r"re:R~(?:Python|SQL|SAS|Stata|MATLAB|Matlab)(?:,| or| and|/| &) ?(?:or |and )?R\b(?!&)|\bR(?:,| or| and|/) ?(?:or |and )?(?:Python|SQL|SAS|Stata)\b|\bR programming",
 "Google Analytics": "google analytics|ga4", "Amplitude y Mixpanel": r"re:~\bAmplitude\b|\bMixpanel\b", "Segment": r"re:Segment~\bSegment\.(?:io|com)\b|\bSegment,? (?:and |or )?(?:Amplitude|Mixpanel|Braze)",
 "Tests A/B": "a b testing|a b tests|ab testing|a b test|split testing", "Estadística": "statistics|statistical analysis|estadistica|statistical modeling", "Análisis de datos": "data analysis|analyze data|analisis de datos|analytical skills|data driven|datenanalyse",
 "Cuadros de mando y KPI": "dashboards|dashboard|kpis|kpi|cuadros de mando", "Modelos de datos": "data modeling|data modelling|data models",
},
"Programación": {
 "Python": "python", "JavaScript": "javascript", "TypeScript": "typescript", "Java": "java", "C#": "c#", ".NET": r"re:NET~\.NET\b", "C++": "c++", "C": r"re:C~\bC/C\+\+|\bC,? (?:and |or )?C\+\+", "Go": r"re:Go~\bGolang\b|\bGo(?=[,/)])|(?:Python|Java|Rust|Kotlin|TypeScript|Ruby)(?:,| or| and|/) ?(?:or |and )?Go\b(?!-)",
 "Rust": r"re:Rust~\bRust\b", "Ruby": r"re:Ruby~\bRuby\b", "PHP": "php", "Scala": r"re:Scala~\bScala\b", "Kotlin": "kotlin", "Swift": r"re:Swift~\bSwift(?:UI)?\b(?! (?:Transport|response))",
 "React": r"re:React~\bReact(?:\.?js|JS)?\b(?! Native)", "React Native": "react native", "Vue": r"re:Vue~\bVue(?:\.?js|JS)?\b(?! (?:Cinema|International|Entertainment|d))", "Angular": "angular", "Next.js": "next js|nextjs", "Node.js": "node js|nodejs", "Django y Flask": "django|flask|fastapi", "Spring": "spring boot|spring framework",
 "GraphQL": "graphql", "APIs REST": "rest api|rest apis|restful|restful apis|api integration|api integrations|apis", "Webhooks": "webhooks|webhook", "Git": "git|github|gitlab", "HTML y CSS": "html|css|html5|css3",
 "Microservicios": "microservices|microservicios", "Arquitectura de sistemas": "system design|distributed systems|software architecture", "Tests automáticos": "unit testing|automated testing|test automation|selenium|cypress|playwright",
 "PostgreSQL": "postgresql|postgres", "MySQL": "mysql", "MongoDB": "mongodb", "Redis": "redis",
},
"Nube, sistemas y seguridad": {
 "AWS": "aws|amazon web services", "Azure": "azure", "Google Cloud": "gcp|google cloud|google cloud platform", "Docker": "docker", "Kubernetes": "kubernetes|k8s", "Terraform": "terraform|infrastructure as code", "CI/CD": "ci cd|continuous integration|jenkins|github actions",
 "Linux": "linux|unix", "Redes": "tcp ip|networking protocols|vpn|dns|firewalls", "Observabilidad": "datadog|grafana|prometheus|splunk|observability", "Active Directory": "active directory|entra id", "ITIL": "itil",
 "ISO 27001 y SOC 2": "iso 27001|soc 2|soc2|nist", "SIEM": "siem", "RGPD": "gdpr|rgpd|dsgvo",
},
"Marketing y diseño": {
 "SEO": "seo", "Google Ads": "google ads|adwords|search engine marketing|ppc|paid search", "Meta Ads": "meta ads|facebook ads|paid social", "Email marketing": "email marketing|mailchimp|klaviyo|braze|marketo", "Redes sociales": "social media|redes sociales|tiktok|instagram",
 "Redacción": "copywriting|content creation|content writing|redaccion|content strategy", "WordPress": "wordpress", "Webflow": "webflow", "Figma": "figma", "Adobe (Photoshop, etc.)": "adobe|photoshop|illustrator|indesign|adobe creative suite|adobe creative cloud", "Canva": "canva", "Edición de vídeo": "video editing|premiere pro|after effects|adobe premiere|capcut",
 "Sistemas de diseño": "design systems|design system", "Investigación de usuarios": "user research|usability testing|user interviews", "Prototipos": "prototyping|prototypes|wireframes|wireframing", "Lanzamientos (go to market)": "go to market|gtm|product launches",
},
"Métodos y negocio": {
 "Agile y Scrum": "agile|scrum|kanban", "Gestión de proyectos": "project management|gestion de proyectos|projektmanagement|manage projects|manage multiple projects", "PMP o Prince2": "pmp|prince2", "Lean y Six Sigma": "six sigma|lean manufacturing|lean six sigma|lean management|lean principles|lean methodology|lean methodologies",
 "Mejora de procesos": "process improvement|process improvements|improve processes|optimize processes|mejora de procesos|continuous improvement|mejora continua|process optimization|streamline processes", "Documentar procesos": "sops|standard operating procedures|process documentation|playbooks|documentation|runbooks|knowledge base",
 "Trabajo con otras áreas": "cross functional|cross functionally|cross functional teams|interdisciplinary", "Gestión de interesados": "stakeholder management|stakeholders|manage stakeholders", "Previsiones y presupuesto": "forecasting|budgeting|budget management|manage budgets", "Modelos financieros": "financial modeling|financial modelling|financial models",
 "Contabilidad US GAAP o IFRS": "gaap|us gaap|ifrs", "Prospección": "prospecting|cold calling|outbound|cold calls|cold outreach|lead generation|prospeccion", "Negociación": "negotiation|negotiating|negotiate|negociacion|negotiation skills", "MEDDIC y venta consultiva": "meddic|meddpicc|consultative selling|solution selling|spin selling|challenger",
 "Retención y renovaciones": "churn|renewals|retention|upsell|upselling|cross sell", "Onboarding de clientes": "customer onboarding|client onboarding|onboarding customers|onboarding new customers|onboarding new clients", "Resolver incidencias": "troubleshooting|troubleshoot|root cause analysis|debugging|ticketing", "SLA y colas de soporte": "sla|slas|csat|nps|service level agreements|ticketing system",
 "Formación a usuarios": "train users|user training|training sessions|deliver training|workshops", "Gestión del cambio": "change management|gestion del cambio", "Selección (ATS)": "applicant tracking|full cycle recruiting|sourcing candidates|candidate experience", "Contratos": "contract negotiation|contract negotiations|contract management|drafting contracts|contract drafting|contract review",
 "Hojas de ruta de producto": "product roadmap|roadmap|roadmaps|product strategy|product vision", "Entrevistas con clientes": "customer interviews|customer discovery|discovery calls|customer feedback|voice of the customer",
},
"Personales": {
 "Comunicación": "communication skills|communicator|excellent communication|strong communication|written communication|verbal communication|habilidades de comunicacion|kommunikationsstark|kommunikationsfahigkeit", "Trabajo en equipo": "team player|teamwork|trabajo en equipo|teamfahigkeit|teamplayer|collaborative", "Organización": "organizational skills|well organized|organisational skills|organized|attention to detail|detail oriented|time management|organizado",
 "Autonomía": "self starter|self motivated|independently|autonomously|autonomous|proactive|proactively|autonomia|selbststandig\\w*|eigeninitiative", "Resolver problemas": "problem solving|problem solver|solve problems|resolucion de problemas", "Adaptación y ritmo rápido": "fast paced|adaptable|adaptability|ambiguity|adaptabilidad", "Liderazgo": "leadership skills|team leadership|leadership experience|lead a team|lead teams|people management|team management|liderazgo|mentoring|mentor|coaching",
 "Responsabilidad de principio a fin": "ownership|own the|end to end ownership|accountability|accountable", "Empatía con el cliente": "empathy|customer centric|customer focused|customer obsessed|customer first|empatia", "Aprender rápido": "quick learner|fast learner|eager to learn|willingness to learn|growth mindset|curiosity|curious|ganas de aprender", "Presentar en público": "presentation skills|presentations|public speaking|presenting",
 "Pensamiento analítico": "analytical|analytical mindset|critical thinking|pensamiento analitico|analytisch\\w*",
},
}
SKILLS, GRUPO = [], {}
ALIAS, ESPECIALES = [], []      # (id, [" alias "...])   (id, pista, regex)
for _g, _d in _S.items():
    for _n, _a in _d.items():
        i = len(SKILLS); SKILLS.append(_n); GRUPO[i] = _g
        if _a.startswith("re:"):
            pista, pat = _a[3:].split("~", 1)
            ESPECIALES.append((i, pista, re.compile(pat.rstrip("|"))))
        else:
            ALIAS.append((i, [" " + x.replace("\\w*", "") + ("" if x.endswith("\\w*") else " ") for x in _a.split("|")]))
GRUPOS = list(_S)

_ACENTOS = str.maketrans("áàâäãåéèêëíìîïóòôöõúùûüñçß", "aaaaaaeeeeiiiiooooouuuuncs")
_NO_PALABRA = re.compile(r"[^a-z0-9+#]+")

def normalizar(t):
    return " " + _NO_PALABRA.sub(" ", t.lower().translate(_ACENTOS)) + " "

def titulo_norm(t):
    return (t or "").lower().translate(_ACENTOS)

# Indice para no buscar cada alias uno a uno: palabras sueltas por conjunto y frases solo si aparece su primera palabra
_SUELTAS, _FRASES, _PREFIJOS = {}, {}, []
for _i, _al in ALIAS:
    for _x in _al:
        if not _x.endswith(" "): _PREFIJOS.append((_x, _i))
        elif " " in _x.strip(): _FRASES.setdefault(_x.split()[0], []).append((_x, _i))
        else: _SUELTAS.setdefault(_x.strip(), []).append(_i)
_CLAVES1, _CLAVES2 = frozenset(_SUELTAS), frozenset(_FRASES)

def skills(texto, empresa=""):
    """Ids de las skills que nombra la oferta. No cuenta la herramienta que fabrica la propia empresa."""
    n = normalizar(texto)
    pal = set(n.split())
    out = set()
    for w in pal & _CLAVES1: out.update(_SUELTAS[w])
    for w in pal & _CLAVES2:
        for f, i in _FRASES[w]:
            if i not in out and f in n: out.add(i)
    for f, i in _PREFIJOS:
        if f in n: out.add(i)
    for i, pista, rx in ESPECIALES:
        if pista in texto and rx.search(texto): out.add(i)
    if empresa:
        e = normalizar(empresa).replace(" ", "")
        out = {i for i in out if len(SKILLS[i]) < 4 or normalizar(SKILLS[i]).replace(" ", "") not in e}
    return sorted(out)

# ------------------------------------------------------------------ AÑOS DE EXPERIENCIA
_ANOS = re.compile(r"(\d{1,2})\s*(?:\+|plus)?\s*(?:(?:-|–|to|a|bis)\s*(\d{1,2})\s*\+?\s*)?(?:years?|yrs?|años|jahre)\b(?=.{0,60}(?:experien|erfahrung|working|in a|in an|as a|within))", re.I | re.S)

def anos(texto):
    """Años que pide la oferta: la primera cifra creible (0 a 15) junto a "experiencia", o None."""
    for m in _ANOS.finditer(texto):
        if int(m.group(1)) <= 15: return int(m.group(1))
    return None

# ------------------------------------------------------------------ SUELDO
_SIMB = [("CA$", "CAD"), ("A$", "AUD"), ("AU$", "AUD"), ("NZ$", "NZD"), ("HK$", "HKD"), ("MX$", "MXN"), ("R$", "BRL"), ("S$", "SGD"), ("US$", "USD"), ("€", "EUR"), ("£", "GBP"), ("₹", "INR"), ("¥", "JPY"), ("zł", "PLN"), ("$", "USD")]
_COD = re.compile(r"\b(USD|EUR|GBP|CAD|AUD|CHF|SEK|NOK|DKK|PLN|CZK|HUF|RON|INR|JPY|SGD|HKD|NZD|MXN|BRL|ZAR|PHP|ILS|TRY|IDR|MYR|THB|KRW|CNY)\b")
_NUM = re.compile(r"(\d[\d,]*(?:\.\d+)?)\s*([KkM])?")
HORAS, MESES, DIAS, SEMANAS = 1800, 12, 225, 52     # para pasar a sueldo anual

def sueldo(s, cambio):
    """(minimo, maximo) bruto anual en euros, o None. cambio: unidades de cada moneda por euro."""
    if not s: return None
    s = s.replace("\xa0", " ").split("•")[0]
    m = _COD.search(s)
    mon = m.group(1) if m else next((c for sim, c in _SIMB if sim in s), None)
    if mon not in cambio: return None
    low = s.lower()
    if "hour" in low: f = HORAS
    elif "day" in low: f = DIAS
    elif "week" in low: f = SEMANAS
    elif "month" in low: f = MESES
    elif "year" in low: f = 1
    else: f = None
    nums = []
    for a, suf in _NUM.findall(s):
        x = float(a.replace(",", "")) * {"K": 1e3, "k": 1e3, "M": 1e6}.get(suf, 1)
        if x > 0: nums.append(x)
    if not nums: return None
    lo, hi = nums[0], nums[1] if len(nums) > 1 else nums[0]
    if f is None:
        if lo < 1000 * (cambio[mon] if cambio[mon] > 5 else 1) * 10: return None   # sin periodo y cifra baja: no se adivina
        f = 1
    lo, hi = lo * f / cambio[mon], hi * f / cambio[mon]
    if hi < lo or hi > lo * 4 or lo < 6000 or hi > 900000: return None
    return round(lo), round(hi)
