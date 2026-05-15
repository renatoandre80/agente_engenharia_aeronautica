import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent.parent
MATERIALS_DIR = BASE_DIR / "material_aero_anac"
CHROMA_DIR = BASE_DIR / "chroma_db"

GOOGLE_API_KEY: str = os.getenv("GOOGLE_API_KEY", "")
GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
EMBEDDING_MODEL: str = os.getenv("EMBEDDING_MODEL", "models/gemini-embedding-001")

# Chunking parameters (approximate token counts using 4 chars/token heuristic)
CHILD_CHUNK_CHARS = 1200   # ~300 tokens — used for embedding/retrieval
CHILD_OVERLAP_CHARS = 200  # overlap between consecutive child chunks
PARENT_CHUNK_CHARS = 5000  # ~1250 tokens — full context delivered to the agent

# Retrieval
TOP_K_RETRIEVAL = 5

# Each entry maps a ChromaDB collection name to its PDF file and metadata
DOMAIN_CONFIG: dict[str, dict] = {
    "introducao_aviacao": {
        "pdf": "01-asas-do-conhecimento-introducao-a-aviacao.pdf",
        "name": "Introdução à Aviação",
        "description": (
            "Fundamentos da aviação, história, regulamentação ANAC/RBAC, "
            "terminologia básica e estrutura do espaço aéreo"
        ),
    },
    "construcao_aeronaves": {
        "pdf": "03-asas-do-conhecimento-construcao-de-aeronaves.pdf",
        "name": "Construção de Aeronaves",
        "description": (
            "Estruturas de aeronaves, materiais aeronáuticos, fuselagem, asas, "
            "empenagem, trem de pouso, componentes físicos e esforços estruturais"
        ),
    },
    "principios_voo": {
        "pdf": "04-cartilha-asas-do-conhecimento-principios-de-voo.pdf",
        "name": "Princípios de Voo",
        "description": (
            "Quatro forças do voo (sustentação, peso, tração, arrasto), "
            "equilíbrio, estabilidade estática e dinâmica, centro de gravidade"
        ),
    },
    "aerodinamica_voo": {
        "pdf": "05-cartilha-asas-do-conhecimento-aerodinamica-do-voo-RAG.pdf",
        "name": "Aerodinâmica do Voo",
        "description": (
            "Teoria do perfil alar, camada limite, estol, compressibilidade, "
            "número de Mach, coeficientes CL e CD, arrasto induzido e parasita"
        ),
    },
    "controles_voo": {
        "pdf": "06-cartilha-asas-do-conhecimento-controles-de-voo.pdf",
        "name": "Controles de Voo",
        "description": (
            "Superfícies de controle primárias e secundárias, ailerons, profundor, "
            "leme, flaps, sistemas de trim, fly-by-wire, servoatuadores"
        ),
    },
    "sistemas_aeronaves": {
        "pdf": "07-cartilha-asas-do-conhecimento-sistemas-de-aeronaves_.pdf",
        "name": "Sistemas de Aeronaves",
        "description": (
            "Sistemas hidráulico, elétrico, combustível, pressurização, pneumático, "
            "trem de pouso, proteção contra fogo e gelo, oxigênio"
        ),
    },
    "instrumentos_voo": {
        "pdf": "aerosaber-08-instrumentodevoo.pdf",
        "name": "Instrumentos de Voo",
        "description": (
            "Instrumentos pitot-estáticos, giroscópicos, aviônica, EFIS, EICAS, "
            "GPS, sistemas de navegação, alertas GPWS e TCAS"
        ),
    },
    "manuais_voo": {
        "pdf": "aerosaber-09-manuaisdevoo_outrosdocumentos.pdf",
        "name": "Manuais de Voo",
        "description": (
            "POH/AFM, checklists, procedimentos normais e de emergência, "
            "limitações, tabelas de desempenho, massa e balanceamento"
        ),
    },
}
