# 📁 _CONFIGURA_/__init__.py
"""
Fonte única de verdade para TODOS os valores fixos do projeto.
Nenhum outro arquivo pode ter cores, atalhos, tamanhos ou qualquer
valor fixo — tudo vem daqui.

SEÇÕES:
    APPDATA
    APLICAÇÃO
    FONTES
    JANELA PRINCIPAL
    ATALHOS
    CORES — paleta base
    CORES — UI escuro
    ESTILOS QSS prontos
"""

import os

# ══════════════════════════════════════════════════════════════════════════════
# MODO DE EXECUÇÃO
# ══════════════════════════════════════════════════════════════════════════════
# True  → desenvolvimento: log em nível DEBUG, erros detalhados
# False → produção: log em nível ERROR apenas, sem stack traces no terminal
MODO_DEV = True

# ══════════════════════════════════════════════════════════════════════════════
# APPDATA — pasta do usuário no sistema operacional
# ══════════════════════════════════════════════════════════════════════════════
# Windows: %APPDATA%\hen-nave
# Linux/Mac: ~/.hen-nave
if os.name == "nt":
    _PASTA_APPDATA_BASE = os.environ.get("APPDATA") or os.path.join(
        os.path.expanduser("~"), "AppData", "Roaming"
    )
    PASTA_APPDATA = os.path.join(_PASTA_APPDATA_BASE, "hen-nave")
else:
    PASTA_APPDATA = os.path.join(os.path.expanduser("~"), ".hen-nave")

# ══════════════════════════════════════════════════════════════════════════════
# APLICAÇÃO
# ══════════════════════════════════════════════════════════════════════════════
VERSAO_APP  = "v0.3.0"
TITULO_APP  = "hen-Nave"
TEMA_QT     = "Fusion"             # tema base do Qt

# Caminhos absolutos — independentes do CWD de execução
_PROJETO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASTA_MIDIAS = os.path.join(_PROJETO_DIR, "midias")
IMAGEM_ICO   = os.path.join(PASTA_MIDIAS, "icone.ico")
LOGO_SIMB    = os.path.join(PASTA_MIDIAS, "logo.png")
FONTE_PIXEL_ARQUIVO = os.path.join(
    _PROJETO_DIR, "assets", "fonts", "PressStart2P-Regular.ttf"
)
PASTA_FFMPEG = os.path.join(_PROJETO_DIR, "FFmpeg")
CAMINHOS_FFMPEG = (
    PASTA_FFMPEG,
    os.path.join(_PROJETO_DIR, "FFMPEG", "FFmpeg"),
    os.path.join(_PROJETO_DIR, "FFMPEG"),
)
PASTAS_RELATIVAS_FFMPEG = ("bin", "")
EXECUTAVEIS_FFMPEG = ("ffmpeg.exe", "ffmpeg")

# ══════════════════════════════════════════════════════════════════════════════
# FONTES
# ══════════════════════════════════════════════════════════════════════════════
FONTE_NOME_UI       = "Segoe UI"
FONTE_TAMANHO_BASE  = 10     # pontos — fonte padrão da QApplication

FONTE_TAMANHO_TITULO  = 13   # px (CSS/QSS)
FONTE_TAMANHO_INFO    = 12
FONTE_TAMANHO_LABEL   = 11
FONTE_TAMANHO_DETALHE = 10
FONTE_TAMANHO_SUTIL   = 9

# ══════════════════════════════════════════════════════════════════════════════
# JANELA PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════
LARGURA_PADRAO = 1280
ALTURA_PADRAO  = 800
LARGURA_MIN    = 1024
ALTURA_MIN     = 600
VERSAO_ESTADO_JANELA = 6
EXPLORER_MAX_ITEMS = 500
EXPLORER_MAX_SECONDS = 3.0
EXPLORER_MAX_DEPTH = 12
EXPLORER_MAX_LINES = 1200
EXPLORER_MAX_CHARS = 40000
EXPLORER_LARGURA_PADRAO = 1280
EXPLORER_ALTURA_PADRAO = 720
EXPLORER_LARGURA_MIN = 980
EXPLORER_ALTURA_MIN = 500
EXPLORER_LARGURA_LOCAIS = 190
EXPLORER_PREVIEW_TAMANHO = 240
EXPLORER_PREVIEW_ALTURA = 170
EXPLORER_PREVIEW_MAX_BYTES = 30 * 1024 * 1024
EXPLORER_PREVIEW_MAX_PIXELS = 40_000_000
EXPLORER_PREVIEW_MAX_ITEMS = 50_000
EXPLORER_PREVIEW_MAX_SECONDS = 8.0
EXPLORER_PREVIEW_DEBOUNCE_MS = 180
EXPLORER_ESPACAMENTO = 8
EXPLORER_MARGEM = 12
EXPLORER_TAMANHO_ICONE = 16
EXPLORER_LARGURA_COLUNA_TAMANHO = 100
EXPLORER_LARGURA_COLUNA_TIPO = 150
EXPLORER_LARGURA_COLUNA_DATA = 175
EXPLORER_CABECALHOS = ("Nome", "Tamanho", "Tipo", "Modificado em")
EXPLORER_FILTROS = (
    ("Todos os arquivos (*)", ("*",)),
    (
        "Imagens (*.png *.jpg *.jpeg *.gif *.bmp *.webp *.tif *.tiff)",
        ("*.png", "*.jpg", "*.jpeg", "*.gif", "*.bmp", "*.webp", "*.tif", "*.tiff"),
    ),
    (
        "Vídeos (*.mp4 *.mov *.mkv *.webm *.avi *.m4v)",
        ("*.mp4", "*.mov", "*.mkv", "*.webm", "*.avi", "*.m4v"),
    ),
    (
        "Áudio (*.mp3 *.wav *.flac *.aac *.ogg *.m4a)",
        ("*.mp3", "*.wav", "*.flac", "*.aac", "*.ogg", "*.m4a"),
    ),
)
EXPLORER_DEFAULT_IGNORED_NAMES = (
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "node_modules",
    ".idea",
)

# ══════════════════════════════════════════════════════════════════════════════
# ATALHOS
# ══════════════════════════════════════════════════════════════════════════════
ATALHOS = (
    {"id": "nova_aba", "categoria": "Abas", "atalho": "Ctrl+T", "descricao": "Abre uma nova aba."},
    {"id": "fechar_aba", "categoria": "Abas", "atalho": "Ctrl+W", "descricao": "Fecha a aba atual."},
    {"id": "endereco", "categoria": "Navegação", "atalho": "Ctrl+L", "descricao": "Foca a barra de endereço."},
    {"id": "inicio", "categoria": "Navegação", "atalho": "Alt+Home", "descricao": "Abre a página inicial."},
    {"id": "recarregar", "categoria": "Navegação", "atalho": "F5", "descricao": "Recarrega a página atual."},
    {"id": "historico", "categoria": "Navegação", "atalho": "Ctrl+H", "descricao": "Abre o histórico de navegação."},
    {"id": "favoritos", "categoria": "Navegação", "atalho": "Ctrl+Shift+O", "descricao": "Abre a lista de favoritos."},
    {"id": "favorito", "categoria": "Navegação", "atalho": "Ctrl+D", "descricao": "Adiciona ou remove a página dos favoritos."},
    {"id": "localizar", "categoria": "Página", "atalho": "Ctrl+F", "descricao": "Localiza texto na página atual."},
    {"id": "zoom_mais", "categoria": "Página", "atalho": "Ctrl+=", "descricao": "Aumenta o zoom da página."},
    {"id": "zoom_menos", "categoria": "Página", "atalho": "Ctrl+-", "descricao": "Diminui o zoom da página."},
    {"id": "zoom_reset", "categoria": "Página", "atalho": "Ctrl+0", "descricao": "Restaura o zoom padrão."},
    {"id": "captura", "categoria": "Página", "atalho": "Ctrl+Shift+S", "descricao": "Abre as opções de captura da página."},
    {"id": "nova_janela", "categoria": "Janelas", "atalho": "Ctrl+N", "descricao": "Abre uma nova janela normal."},
    {"id": "janela_anonima", "categoria": "Janelas", "atalho": "Ctrl+Shift+N", "descricao": "Abre uma nova janela anônima."},
    {"id": "bloqueador_site", "categoria": "Ferramentas", "atalho": "Ctrl+Shift+B", "descricao": "Ativa ou desativa o bloqueio neste site."},
    {"id": "anotacoes", "categoria": "Ferramentas", "atalho": "Ctrl+Shift+E", "descricao": "Mostra ou oculta as anotações do site."},
    {"id": "assistente_ia", "categoria": "Ferramentas", "atalho": "Ctrl+Shift+Y", "descricao": "Abre o assistente para resumir ou perguntar sobre a página atual."},
    {"id": "explorador", "categoria": "Ferramentas", "atalho": "Ctrl+Shift+F", "descricao": "Abre o Explorador local de pastas."},
    {"id": "tema_personalizado", "categoria": "Ferramentas", "atalho": "Ctrl+Shift+M", "descricao": "Abre a personalização do tema."},
    {"id": "atalhos", "categoria": "Ferramentas", "atalho": "F1", "descricao": "Abre esta lista de atalhos."},
    {"id": "appdata", "categoria": "Ferramentas", "atalho": "Ctrl+Shift+D", "descricao": "Abre a pasta de dados do hen-Nave."},
)
ATALHOS_POR_ID = {item["id"]: item for item in ATALHOS}


def atalho(identificador: str) -> str:
    """Obtém o atalho registrado na fonte única de definições."""
    return ATALHOS_POR_ID[identificador]["atalho"]

# ══════════════════════════════════════════════════════════════════════════════
# HEN-NAVE — valores de produto e navegação
# ══════════════════════════════════════════════════════════════════════════════
ESQUEMA_INTERNO = "hennave"
URL_BUSCA = "https://duckduckgo.com/"
CHAVE_BUSCADOR_PADRAO = "buscador_padrao"
BUSCADOR_PADRAO = "duckduckgo"
BUSCADORES_PESQUISA = {
    "duckduckgo": ("DuckDuckGo", URL_BUSCA),
    "google": ("Google", "https://www.google.com/search"),
    "bing": ("Bing", "https://www.bing.com/search"),
}
ARQUIVO_INICIO = "hen-nave-inicio.html"
ARQUIVO_INICIO_ANONIMO = "hen-nave-inicio-anonimo.html"
ARQUIVO_BANCO = "hen-nave.sqlite3"
ARQUIVO_LISTA_BLOQUEIO = "hen-nave-lista-bloqueio.txt"
ARQUIVO_EXPORTAR_ANOTACOES = "hen-nave-anotacoes.md"
ARQUIVO_LOCK = "hen-nave.lock"
NOME_PERFIL_WEB = "hen-nave"
CHAVE_BLOQUEADOR_ATIVO = "bloqueador_ativo"
CHAVE_URL_LISTA_BLOQUEIO = "lista_bloqueio_url"
CHAVE_ECONOMIA_DADOS = "economia_dados_ativa"
URL_LISTA_BLOQUEIO_PADRAO = ""
SEGUNDOS_DEDUP_HISTORICO = 5
LIMITE_RECENTES_INICIO = 8
LIMITE_HISTORICO_DIALOGO = 1000
LIMITE_LISTA_BLOQUEIO_BYTES = 5 * 1024 * 1024
TIMEOUT_LISTA_BLOQUEIO_S = 20
CAPTURA_ALTURA_MAXIMA_PX = 12000
CAPTURA_LARGURA_MAXIMA_PX = 4096
CAPTURA_INTERVALO_REPINTURA_MS = 120
CAPTURA_PASTA = "hen-Nave"
DEBOUNCE_ANOTACOES_MS = 800
LARGURA_DOCK_ANOTACOES = 360
LARGURA_DOCK_IA = 380
LIMITE_CARACTERES_PAGINA_IA_MINIMO = 1000
LIMITE_CARACTERES_PAGINA_IA = 12000
LIMITE_CARACTERES_PAGINA_IA_MAXIMO = 100000
ETAPA_LIMITE_CARACTERES_PAGINA_IA = 1000
TIMEOUT_REQUISICAO_IA_SEGUNDOS = 60
LIMITE_RESPOSTA_IA_BYTES = 8 * 1024 * 1024
LIMITE_HISTORICO_IA_MENSAGENS = 8
LIMITE_MENSAGEM_HISTORICO_IA_CARACTERES = 4000
LIMITE_TOKENS_RESPOSTA_IA = 1200
STATUS_CURTO_MS = 3000
STATUS_DOWNLOAD_INICIO_MS = 5000
STATUS_CARREGAMENTO_MS = 3500
STATUS_DOWNLOAD_MS = 8000
ZOOM_INICIAL = 1.0
ZOOM_MINIMO = 0.5
ZOOM_MAXIMO = 3.0
ZOOM_INCREMENTO = 1.15
LARGURA_ENDERECO_MINIMA = 280
ALTURA_BARRA_ENDERECO = 36
LARGURA_BARRA_CONTROLES_JANELA = 34
TAMANHO_BOTAO_CONTROLE_JANELA = 32
TAMANHO_ICONE_CONTROLE_JANELA = 15
LARGURA_DIALOGO_PADRAO = 760
ALTURA_DIALOGO_PADRAO = 540
LARGURA_DOCK_DOWNLOAD_VIDEO = 380
ATRASO_ANALISE_DOWNLOAD_VIDEO_MS = 650
ALTURA_PREVIEW_TRANSCRICAO_DOWNLOAD = 180
FORMATO_VIDEO_DOWNLOAD_PADRAO = "mp4"
FORMATOS_VIDEO_DOWNLOAD = ("mp4", "mkv", "mov", "avi", "flv", "wmv", "webm")
FORMATO_AUDIO_DOWNLOAD_PADRAO = "mp3"
FORMATOS_AUDIO_DOWNLOAD = ("mp3", "m4a", "wav", "flac", "opus")
QUALIDADE_AUDIO_KBPS_DOWNLOAD = "192"
IDIOMAS_LEGENDA_DOWNLOAD = ("pt", "pt-BR", "en", "en-US")
IDIOMA_TRANSCRICAO_DOWNLOAD = "pt"
MODELO_WHISPER_DOWNLOAD = "base"
ORGANIZAR_DOWNLOAD_POR_VIDEO_PADRAO = True
ROTULO_QUALIDADE_AUTOMATICA = "Melhor disponível"
COR_INCOGNITO = "#a78bfa"
COR_INCOGNITO_ESCURA = "#30234c"
COR_INICIO_FUNDO = "#111318"
COR_INICIO_CARTAO = "#1a1d25"
COR_INICIO_CARTAO_HOVER = "#232733"
COR_INICIO_CAMPO = "#20232c"
COR_INICIO_BORDA = "#303541"
COR_INICIO_TEXTO = "#f2f4f8"
COR_INICIO_SECUNDARIA = "#9ba3b4"
COR_INICIO_LINK = "#8db5ff"
CORES_DOMINIO = (
    "#ef6a6a", "#e6a44b", "#56b889", "#4fa8d8",
    "#8c7be8", "#d26ca7", "#6db6a4", "#c0a652",
)
TEXTO_AVISO_ANONIMO = (
    "A janela anônima não salva histórico, cookies nem a sessão de abas neste "
    "computador. Seus favoritos salvos continuam acessíveis e podem ser "
    "alterados. A navegação anônima não esconde sua atividade dos sites nem "
    "do provedor de internet."
)

def _estilo_navegador_extra():
    return f"""
QLineEdit#addressBar {{
    background: {COR_BG_CAMPO};
    color: {COR_TEXTO};
    border: 1px solid {COR_BORDA_CLARA};
    border-radius: 18px;
    padding: 5px 13px;
    min-height: {ALTURA_BARRA_ENDERECO}px;
    selection-background-color: {COR_ACENTO};
}}
QLineEdit#addressBar:focus {{ border-color: {COR_ACENTO_BORDA}; }}
QTabWidget::pane {{
    border-top: 1px solid {COR_BORDA};
    border-right: 1px solid {COR_BORDA};
    border-bottom: none;
    border-left: 1px solid {COR_BORDA};
}}
QTabBar::tab {{
    background: {COR_BG_SECUNDARIO};
    color: {COR_TEXTO_SECUNDARIO};
    padding: 8px 14px;
    border: 1px solid {COR_BORDA};
    min-width: 100px;
}}
QTabBar::tab:selected {{
    background: {COR_BG_APP};
    color: {COR_TEXTO};
    border-bottom: 2px solid {COR_ACENTO};
}}
QTabBar::tab:hover {{ background: {COR_BG_TERCIARIO}; }}
QToolButton#tabCloseButton {{
    color: {COR_TEXTO_SUTIL};
    background: transparent;
    border: none;
    padding: 0;
}}
QToolButton#tabCloseButton:hover {{
    color: {COR_PERIGO};
    background: {COR_BG_TERCIARIO};
    border: 1px solid {COR_PERIGO};
    border-radius: 4px;
}}
QToolButton#tabCloseButton, QToolButton#newTabButton,
QToolButton#footerActionButton {{
    min-width: 24px;
    max-width: 24px;
    min-height: 24px;
    max-height: 24px;
}}
QToolButton#newTabButton, QToolButton#footerActionButton {{
    background: transparent;
    border: none;
    padding: 0;
}}
QToolButton#newTabButton:hover, QToolButton#footerActionButton:hover {{
    background: {COR_BG_TERCIARIO};
    border-radius: 4px;
}}
QLabel#shortcutKey {{ color: {COR_ACENTO}; font-weight: bold; }}
QToolButton#favoriteButton {{
    background: transparent; border: none; padding: 0;
}}
QToolButton#favoriteButton:hover, QToolButton#toolsButton:hover {{
    background: {COR_BG_TERCIARIO}; border-radius: 4px;
}}
QWidget#findBar {{
    background: {COR_BG_SECUNDARIO};
    border-top: 1px solid {COR_BORDA};
    padding: 4px;
}}
QPushButton {{ padding: 5px 9px; }}
"""

def _estilo_navegador_anonimo():
    return f"""
QMainWindow[privateMode="true"] QTabBar::tab:selected {{
    border-bottom: 2px solid {COR_INCOGNITO};
}}
QMainWindow[privateMode="true"] QLineEdit#addressBar:focus {{
    border-color: {COR_INCOGNITO};
}}
QMainWindow[privateMode="true"] QToolButton#privateIndicator {{
    color: {COR_INCOGNITO};
    background: {COR_INCOGNITO_ESCURA};
    border-radius: 8px;
}}
"""

def _css_pagina_inicial():
    return f"""
:root {{
    color-scheme: dark;
    --bg: {COR_INICIO_FUNDO};
    --card: {COR_INICIO_CARTAO};
    --card-hover: {COR_INICIO_CARTAO_HOVER};
    --field: {COR_INICIO_CAMPO};
    --border: {COR_INICIO_BORDA};
    --text: {COR_INICIO_TEXTO};
    --muted: {COR_INICIO_SECUNDARIA};
    --link: {COR_INICIO_LINK};
    --accent: {COR_ACENTO};
    --private: {COR_INCOGNITO};
}}
* {{ box-sizing: border-box; }}
body {{
    margin: 0;
    min-height: 100vh;
    background: var(--bg);
    color: var(--text);
    font-family: "Segoe UI", Arial, sans-serif;
}}
main {{ width: min(920px, calc(100% - 48px)); margin: 0 auto; padding: 72px 0 64px; }}
.brand {{ text-align: center; margin-bottom: 30px; }}
.brand-mark {{
    width: 52px; height: 52px; margin: 0 auto 15px; border-radius: 17px;
    display: grid; place-items: center; color: white; font-weight: 800;
    font-size: 26px; background: linear-gradient(135deg, var(--accent), #63d7ce);
}}
.brand-logo {{
    display: block; width: 104px; height: 104px; margin: 0 auto 15px;
    padding: 8px; border-radius: 24px; background: #fff; object-fit: contain;
}}
h1 {{ margin: 0; font-size: 34px; letter-spacing: -1px; }}
.subtitle {{ color: var(--muted); margin: 9px 0 0; font-size: 14px; }}
.search {{ display: flex; gap: 10px; max-width: 680px; margin: 0 auto 48px; }}
.search input {{
    flex: 1; min-width: 0; height: 54px; border-radius: 16px;
    border: 1px solid var(--border); background: var(--field); color: var(--text);
    padding: 0 20px; font-size: 16px; outline: none;
}}
.search input:focus {{ border-color: var(--accent); }}
.search button {{
    border: 0; border-radius: 14px; background: var(--accent); color: white;
    padding: 0 21px; font-size: 15px; font-weight: 700; cursor: pointer;
}}
section {{ margin: 0 0 36px; }}
.section-title {{
    display: flex; align-items: center; justify-content: space-between;
    margin: 0 0 14px; color: var(--muted); font-size: 12px;
    font-weight: 700; letter-spacing: 1.2px; text-transform: uppercase;
}}
.grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(180px, 1fr)); gap: 12px; }}
.card {{
    min-width: 0; min-height: 78px; padding: 14px; display: flex; gap: 12px;
    align-items: center; text-decoration: none; color: var(--text);
    background: var(--card); border: 1px solid var(--border); border-radius: 14px;
    transition: background .15s ease, transform .15s ease;
}}
.card:hover {{ background: var(--card-hover); transform: translateY(-2px); }}
.letter {{
    flex: 0 0 40px; width: 40px; height: 40px; display: grid; place-items: center;
    position: relative; overflow: hidden;
    border-radius: 12px; color: white; font-size: 18px; font-weight: 800;
}}
.favicon {{
    position: absolute; inset: 0; width: 100%; height: 100%;
    padding: 5px; object-fit: contain; background: #fff;
}}
.card-copy {{ min-width: 0; }}
.name, .domain {{ display: block; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }}
.name {{ font-size: 14px; font-weight: 650; }}
.domain {{ margin-top: 4px; color: var(--muted); font-size: 12px; }}
.empty {{ color: var(--muted); background: var(--card); border: 1px dashed var(--border); border-radius: 14px; padding: 20px; font-size: 14px; }}
.private-notice {{
    margin: 24px auto 0; max-width: 680px; border: 1px solid var(--private);
    background: color-mix(in srgb, var(--private) 12%, var(--card));
    color: var(--text); border-radius: 14px; padding: 15px 18px; line-height: 1.55;
}}
.private-notice strong {{ color: var(--private); display: block; margin-bottom: 4px; }}
footer {{ margin-top: 44px; color: var(--muted); font-size: 12px; text-align: center; }}
@media (max-width: 600px) {{
    main {{ padding-top: 40px; }}
    .search {{ flex-direction: column; }}
    .search button {{ height: 48px; }}
    h1 {{ font-size: 29px; }}
}}
"""

# ══════════════════════════════════════════════════════════════════════════════
# CORES — paleta base (nomes semânticos)
# ══════════════════════════════════════════════════════════════════════════════
PRETO          = "#020202"
PRETO_FOSCO    = "#070706"
CINZA_ESCURO   = "#0F1210"
BRANCO         = "#EDEEF0"
AMARELO        = "#FFC107"
AMBAR          = "#E0A800"
COR_FAVORITO   = "#FFC857"
VERDE          = "#4ec994"
TURQUESA       = "#00C2A8"
AZUL_CLARO     = "#2196F3"
AZUL           = "#0057FF"
AZUL_ESCURO    = "#1FB8D0"
CORAL          = "#FF6B6B"
VERMELHO       = "#A10510"
LARANJA_ESCURO = "#9E3B02"

# ══════════════════════════════════════════════════════════════════════════════
# CORES — UI escuro (usadas nos estilos QSS abaixo)
# ══════════════════════════════════════════════════════════════════════════════
COR_BG_APP           = "#1a1a1a"   # fundo principal
COR_BG_SECUNDARIO    = "#0d1f25"   # menubar, toolbar, status bar
COR_BG_TERCIARIO     = "#2a2a2a"   # menus, inputs, cards
COR_BG_CAMPO         = "#1e1e1e"   # dialogs, list widgets
COR_BG_ESCURO        = "#222222"   # scrollbars, fundos muito escuros
COR_BORDA            = "#333333"   # bordas gerais
COR_BORDA_CLARA      = "#444444"   # bordas de inputs, handles
COR_TEXTO            = "#dddddd"   # texto principal
COR_TEXTO_SECUNDARIO = "#aaaaaa"   # labels secundários
COR_TEXTO_SUTIL      = "#777777"   # placeholders
COR_TEXTO_INATIVO    = "#666666"   # botões desabilitados
COR_ACENTO           = "#3a7bd5"   # cor de destaque principal
COR_ACENTO_HOVER     = "#2f6bc4"
COR_ACENTO_ATIVO     = "#3a5a8a"   # seleção / checked
COR_ACENTO_BORDA     = "#5a8aba"   # borda do item ativo
COR_SUCESSO          = "#22aa77"
COR_SUCESSO_HOVER    = "#22cc99"
COR_PERIGO           = "#a10510"

# ══════════════════════════════════════════════════════════════════════════════
# ESTILOS QSS — prontos para uso direto
# ══════════════════════════════════════════════════════════════════════════════

ESTILO_ESCURO_GLOBAL = f"""
QMainWindow, QWidget {{
    background: {COR_BG_APP};
    color: {COR_TEXTO};
    font-family: "{FONTE_NOME_UI}", Arial, sans-serif;
    font-size: {FONTE_TAMANHO_LABEL}px;
}}
QSplitter::handle {{ background: {COR_BORDA}; }}
QMenuBar {{
    background: {COR_BG_SECUNDARIO};
    color: {COR_TEXTO};
    border-bottom: 1px solid {COR_BORDA};
}}
QMenuBar::item:selected {{ background: {COR_ACENTO}; }}
QMenu {{
    background: {COR_BG_TERCIARIO};
    color: {COR_TEXTO};
    border: 1px solid {COR_BORDA_CLARA};
}}
QMenu::item:selected {{ background: {COR_ACENTO}; }}
QToolBar {{
    background: {COR_BG_SECUNDARIO};
    border-bottom: 1px solid {COR_BORDA};
    spacing: 4px;
    padding: 2px;
}}
QToolButton {{
    background: transparent;
    color: {COR_TEXTO};
    border: none;
    padding: 4px 8px;
    border-radius: 3px;
}}
QToolButton:hover   {{ background: #3a3a3a; }}
QToolButton:pressed {{ background: {COR_BG_TERCIARIO}; }}
QStatusBar {{
    background: {COR_BG_SECUNDARIO};
    color: {COR_TEXTO_SECUNDARIO};
    border: none;
    font-size: {FONTE_TAMANHO_DETALHE}px;
}}
QScrollBar:vertical {{
    background: {COR_BG_ESCURO}; width: 10px; border: none;
}}
QScrollBar::handle:vertical {{
    background: {COR_BORDA_CLARA}; border-radius: 5px; min-height: 20px;
}}
QScrollBar::add-line:vertical,
QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar:horizontal {{
    background: {COR_BG_ESCURO}; height: 10px; border: none;
}}
QScrollBar::handle:horizontal {{
    background: {COR_BORDA_CLARA}; border-radius: 5px; min-width: 20px;
}}
QScrollBar::add-line:horizontal,
QScrollBar::sub-line:horizontal {{ width: 0; }}
"""

ESTILO_DIALOGO_ESCURO = f"""
QDialog    {{ background: {COR_BG_CAMPO}; color: {COR_TEXTO}; }}
QLabel     {{ color: {COR_TEXTO_SECUNDARIO}; }}
QGroupBox  {{
    color: #bbbbbb;
    border: 1px solid {COR_BORDA};
    border-radius: 4px;
    margin-top: 8px;
    font-size: {FONTE_TAMANHO_LABEL}px;
}}
QGroupBox::title {{ subcontrol-origin: margin; left: 8px; padding: 0 4px; }}
QComboBox, QSpinBox, QLineEdit, QDoubleSpinBox {{
    background: {COR_BG_TERCIARIO};
    color: {COR_TEXTO};
    border: 1px solid {COR_BORDA_CLARA};
    border-radius: 3px;
    padding: 3px;
}}
"""

ESTILO_BTN_PRIMARIO = f"""
QPushButton {{
    background: {COR_ACENTO};
    color: #ffffff;
    border: none;
    padding: 8px 20px;
    border-radius: 4px;
    font-size: {FONTE_TAMANHO_INFO}px;
    font-weight: bold;
}}
QPushButton:hover    {{ background: {COR_ACENTO_HOVER}; }}
QPushButton:disabled {{ background: {COR_BG_TERCIARIO}; color: {COR_TEXTO_INATIVO}; }}
"""

ESTILO_BTN_CANCELAR = f"""
QPushButton {{
    background: {COR_BORDA_CLARA};
    color: {COR_TEXTO_SECUNDARIO};
    border: none;
    padding: 8px 16px;
    border-radius: 4px;
}}
QPushButton:hover {{ background: {COR_TEXTO_SUTIL}; }}
"""

ESTILO_LIST_WIDGET = f"""
QListWidget {{
    background: {COR_BG_APP};
    border: none;
    color: {COR_TEXTO};
}}
QListWidget::item {{ padding: 4px; border-bottom: 1px solid {COR_BORDA}; }}
QListWidget::item:selected {{ background: {COR_ACENTO_ATIVO}; }}
QListWidget::item:hover    {{ background: {COR_BG_TERCIARIO}; }}
"""

ESTILO_PROGRESSBAR = f"""
QProgressBar {{
    background: {COR_BG_TERCIARIO};
    border: 1px solid {COR_BORDA_CLARA};
    border-radius: 3px;
}}
QProgressBar::chunk {{
    background: {COR_ACENTO};
    border-radius: 2px;
}}
"""

ESTILO_NAVEGADOR_EXTRA = _estilo_navegador_extra()
ESTILO_NAVEGADOR_ANONIMO = _estilo_navegador_anonimo()
CSS_PAGINA_INICIAL = _css_pagina_inicial()

IDIOMA_UI = "pt-BR"
FORMATO_DATA_HISTORICO = "%d/%m/%Y %H:%M"
TEXTO_UI = {
    "browser_name": "hen-Nave",
    "main_tab": "Principal",
    "permission_request_title": "Permissão do site",
    "permission_request_message": (
        "O site {origin} quer usar seu {resource}. Deseja permitir?"
    ),
    "permission_microphone": "microfone",
    "permission_microphone_camera": "microfone e a câmera",
    "upload_files_title": "Selecionar arquivos para enviar",
    "upload_folder_title": "Selecionar uma pasta para enviar",
    "upload_all_files_filter": "Todos os arquivos (*)",
    "home_title": "Início",
    "brand_initial": "h",
    "home_subtitle": "hen! Onde Quer Navegar Hoje?",
    "home_search_placeholder": "Pesquisar ou digitar um endereço",
    "search": "Pesquisar",
    "search_suggestion_label": "Pesquisar",
    "suggestions_privacy_hint": (
        "As sugestões enviam o texto digitado ao buscador selecionado."
    ),
    "favorites": "Favoritos",
    "password_manager": "Senhas e logins",
    "password_manager_title": "Senhas salvas para este site",
    "password_site": "Site: {origin}",
    "password_https_required": (
        "Abra um site HTTPS para salvar ou preencher um login."
    ),
    "password_none": "Nenhum login salvo para este site.",
    "password_account": "Conta",
    "password_save_current": "Salvar login desta página",
    "password_save_title": "Salvar login",
    "password_save_not_now": "Agora não",
    "password_save_notice": (
        "A senha só será salva no cofre do sistema depois que você confirmar."
    ),
    "password_username": "E-mail ou usuário",
    "password_password": "Senha",
    "password_fill": "Preencher selecionado",
    "password_delete": "Excluir",
    "password_delete_title": "Excluir login salvo",
    "password_delete_confirm": (
        "Excluir o login {username} salvo para {origin}?"
    ),
    "password_page_changed": (
        "A página mudou de site. Reabra o gerenciador para continuar."
    ),
    "password_fields_missing": (
        "Não encontrei campos de e-mail/usuário e senha visíveis nesta página."
    ),
    "password_saved": "Login salvo no cofre seguro do sistema.",
    "favorites_empty": "Seus favoritos aparecerão aqui.",
    "recent": "Visitados recentemente",
    "recent_empty": "As páginas que você visitar aparecerão aqui.",
    "private_heading": "Navegação anônima",
    "home_footer": "Navegação simples e local",
    "new_tab": "Nova aba",
    "navigation_toolbar": "Navegação",
    "wait": "Aguarde...",
    "confirm": "Confirmar",
    "cancel": "Cancelar",
    "ok": "OK",
    "yes": "Sim",
    "no": "Não",
    "already_open_title": "Já está aberto",
    "already_open_message": "O aplicativo já está em execução.",
    "back": "Voltar",
    "forward": "Avançar",
    "reload": "Recarregar",
    "home": "Início",
    "new_tab_tooltip": "Nova aba",
    "keyboard_shortcuts": "Atalhos de teclado",
    "address_placeholder": "Pesquisar ou digitar um endereço",
    "favorite_add": "Salvar nos favoritos",
    "favorite_edit": "Editar favorito",
    "favorite_remove": "Remover dos favoritos",
    "private_short": "Anônima",
    "menu_tooltip": "Menu",
    "window_brand_tooltip": "Menu e configurações do hen-Nave",
    "open_current_in_system_browser": "Abrir página em navegador externo",
    "open_current_external_tooltip": (
        "No Windows abre no Microsoft Edge; em outros sistemas, no navegador "
        "padrão. Cookies e sessão não são compartilhados."
    ),
    "external_browser_private_title": "Abrir fora do modo anônimo?",
    "external_browser_private_message": (
        "O navegador do sistema não herda o modo anônimo do hen-Nave e pode "
        "salvar histórico, cookies e sessão. Continuar?"
    ),
    "external_browser_open_error_title": "Não foi possível abrir a página",
    "external_browser_open_error_message": (
        "Não foi possível iniciar o navegador externo. No Windows, verifique "
        "se o Microsoft Edge está disponível."
    ),
    "external_protocol_title": "Abrir aplicativo externo?",
    "external_protocol_message": (
        "Este link usa o protocolo {scheme} e será enviado ao aplicativo "
        "associado pelo sistema operacional. Confirme somente se você confia "
        "na origem do link.{private_note}"
    ),
    "external_protocol_private_note": (
        "O aplicativo externo não herda o modo anônimo do hen-Nave e pode "
        "guardar o link."
    ),
    "external_protocol_open_error_title": "Não foi possível abrir o aplicativo",
    "external_protocol_open_error_message": (
        "O sistema não conseguiu abrir o protocolo {scheme}. Verifique se há "
        "um aplicativo associado a esse tipo de link nas configurações do "
        "sistema operacional."
    ),
    "window_close": "Fechar janela",
    "window_maximize": "Maximizar janela",
    "window_restore": "Restaurar janela",
    "window_minimize": "Minimizar janela",
    "inspect_page": "Inspecionar DOM da página",
    "inspect_title": "Inspetor DOM da página",
    "inspect_notice": (
        "Inspeção manual. As edições são locais e temporárias; não alteram "
        "os arquivos do site."
    ),
    "inspect_refresh": "Atualizar DOM",
    "inspect_search_placeholder": "Buscar no DOM por tag, classe ou texto",
    "inspect_search_button": "Buscar",
    "inspect_select_element": "Selecionar elemento",
    "inspect_cancel_selection": "Cancelar seleção",
    "inspect_copy_text": "Copiar texto",
    "inspect_copy_markup": "Copiar marcação",
    "inspect_markup_heading": "HTML selecionado (valores de campos ocultos)",
    "inspect_no_page": "Abra uma página HTTP(S) para inspecionar.",
    "inspect_empty": "Selecione um elemento na árvore ou na página.",
    "inspect_edit_heading": "Experimento temporário",
    "inspect_text_label": "Texto do elemento",
    "inspect_apply_text": "Aplicar texto",
    "inspect_background_label": "Fundo",
    "inspect_foreground_label": "Texto",
    "inspect_apply_style": "Aplicar cores",
    "inspect_no_element": "Selecione um elemento primeiro.",
    "inspect_selection_armed": "Clique em um elemento da página para selecioná-lo.",
    "inspect_selected": "Elemento selecionado: {selector}",
    "inspect_search_empty": "Nenhum elemento corresponde à busca.",
    "inspect_edit_disabled_control": (
        "A edição de texto e cores não está disponível para campos de formulário."
    ),
    "inspect_invalid_color": "Informe cores válidas, por exemplo #334455.",
    "inspect_update_success": "Alteração temporária aplicada à página.",
    "inspect_update_error": "O elemento não está mais disponível na página.",
    "devtools_title": "DevTools do Chromium",
    "devtools_action": "Abrir DevTools do Chromium",
    "security_performance_menu": "Segurança e desempenho",
    "site_security_action": "Segurança do site",
    "site_security_title": "Diagnóstico de segurança do site",
    "site_security_notice": (
        "A análise do endereço é local. As verificações de rede só acontecem "
        "quando você clica e enviam uma requisição HEAD à raiz do mesmo site, "
        "sem cookies e sem seguir redirecionamentos."
    ),
    "url_safety_heading": "Sinais no endereço",
    "url_safety_site": "Domínio: {host}",
    "url_safety_local_only": (
        "Esta verificação é simples e local; não confirma a reputação do site."
    ),
    "site_network_report_heading": "Resultado da verificação solicitada",
    "check_security_headers": "Verificar cabeçalhos",
    "inspect_tls_certificate": "Ver certificado HTTPS",
    "site_security_invalid_url": "Abra um endereço HTTP(S) para continuar.",
    "site_security_checking": "Consultando somente o cabeçalho da página…",
    "site_security_root_only": (
        "Consulta HEAD à raiz do mesmo domínio; nenhum corpo de página foi baixado."
    ),
    "site_security_http_status": "Resposta HTTP: {status}",
    "site_security_request_error": "A consulta não foi concluída: {error}",
    "site_security_head_limit": (
        "A resposta HEAD pode diferir da página. “Não apareceu” é inconclusivo; "
        "o servidor pode não fornecer estes cabeçalhos nesse tipo de consulta."
    ),
    "site_certificate_root_only": (
        "Certificado observado na conexão HTTPS à raiz do mesmo domínio."
    ),
    "site_certificate_not_overridden": (
        "O hen-Nave não ignorou nem aceitou erros de certificado."
    ),
    "site_certificate_validated": (
        "A conexão TLS foi validada pelo Qt Network para esta consulta."
    ),
    "site_certificate_unavailable": (
        "Não foi possível obter os detalhes do certificado."
    ),
    "site_certificate_subject": "Titular (CN): {value}",
    "site_certificate_issuer": "Emissor (CN): {value}",
    "site_certificate_from": "Válido a partir de: {value}",
    "site_certificate_until": "Válido até: {value}",
    "unknown_site": "desconhecido",
    "site_privacy_action": "Privacidade do site",
    "site_privacy_title": "Privacidade deste site",
    "site_privacy_site": "Origem atual: {origin}",
    "site_permissions_heading": "Permissões desta origem",
    "site_permissions_refresh": "Atualizar permissões",
    "site_permissions_revoke": "Revogar permissões",
    "site_permissions_unavailable": (
        "Esta versão do QtWebEngine não permite consultar as permissões salvas."
    ),
    "site_permissions_empty": (
        "Nenhuma permissão conhecida está disponível para consulta."
    ),
    "site_permission_allowed": "permitida",
    "site_permission_denied": "negada",
    "site_permission_not_set": "sem decisão salva",
    "site_permissions_revoke_title": "Revogar permissões",
    "site_permissions_revoke_confirm": (
        "Redefinir as permissões conhecidas de {origin}? O site poderá pedir "
        "permissão novamente."
    ),
    "site_permissions_revoked": (
        "{count} decisão(ões) de permissão redefinida(s)."
    ),
    "site_data_scope_note": (
        "A limpeza afeta apenas os cookies e armazenamentos do domínio atual. "
        "O cache geral e dados de outros sites não serão apagados."
    ),
    "site_data_clear": "Limpar dados deste site",
    "site_data_clear_title": "Limpar dados do site",
    "site_data_clear_confirm": (
        "Apagar cookies e dados locais de {origin}? Isso pode encerrar sua "
        "sessão nesse site."
    ),
    "site_data_clear_unavailable": (
        "Não foi possível limpar os dados desta origem."
    ),
    "site_data_clearing": "Limpando os dados deste site…",
    "site_data_clear_done": (
        "Limpeza solicitada. {count} cookie(s) correspondente(s) enviado(s) "
        "para remoção; "
        "o armazenamento local foi limpo. Recarregue a página para concluir."
    ),
    "site_data_origin_changed": (
        "A página mudou de origem durante a limpeza. Os cookies correspondentes "
        "foram enviados para remoção, mas o armazenamento local pode não ter sido limpo."
    ),
    "ai_placeholder": "Assistente de página",
    "ai_title": "Assistente da página",
    "translate_page": "Traduzir página para português",
    "ai_settings": "Inteligência Artificial",
    "ai_settings_title": "Conexões de Inteligência Artificial",
    "ai_no_provider": "Nenhum provedor ativo. Use a engrenagem para configurar a IA.",
    "ai_model_unselected": "Nenhum modelo selecionado. Abra as configurações de IA, escolha um modelo e salve.",
    "ai_local_badge": "Local",
    "ai_cloud_badge": "Nuvem",
    "ai_ready": "Só lê a página após uma ação sua; preencher não envia o formulário.",
    "ai_extracting": "Lendo texto e campos visíveis da página atual…",
    "ai_translate_extracting": "Lendo o texto da página antes de traduzir…",
    "ai_translating": "Traduzindo a página para português…",
    "ai_translate_local_notice": "Traduzindo pelo modelo local; o texto não sai deste computador.",
    "ai_translate_prompt": (
        "Traduza o texto visível da página para português do Brasil. Detecte o idioma "
        "de origem, preserve títulos, parágrafos, listas, números e nomes próprios. "
        "Não resuma nem acrescente comentários; retorne somente a tradução."
    ),
    "ai_translation_done": "Tradução concluída.",
    "ai_response_placeholder": "A resposta aparecerá aqui em texto simples.",
    "ai_question_placeholder": "Pergunte algo sobre esta página",
    "ai_summarize": "Resumir página",
    "ai_send": "Enviar",
    "ai_cancel": "Cancelar",
    "ai_copy": "Copiar",
    "ai_clear": "Limpar",
    "ai_fill_response": "Preencher campo da página",
    "ai_fill_response_tooltip": "Escolha um campo para inserir a resposta. O formulário não será enviado.",
    "ai_send_comment": "Enviar comentário",
    "ai_send_comment_tooltip": "Escolha um botão de comentário e confirme antes de enviar.",
    "ai_fill_no_response": "Não há resposta da IA para preencher.",
    "ai_fill_scanning": "Procurando campos de texto visíveis…",
    "ai_fill_no_fields": "Não encontrei campos de texto editáveis visíveis nesta página.",
    "ai_fill_choose_title": "Escolher campo",
    "ai_fill_choose_label": "Em qual campo inserir a resposta?",
    "ai_fill_confirm_title": "Confirmar preenchimento",
    "ai_fill_confirm_message": (
        "Inserir a resposta da IA no campo “{label}”? O formulário não será "
        "enviado; revise o conteúdo na página."
    ),
    "ai_fill_cancelled": "Preenchimento cancelado.",
    "ai_fill_success": "Resposta inserida. Confira na página e envie manualmente, se quiser.",
    "ai_fill_stale": "O campo mudou ou não está mais disponível. Tente novamente.",
    "ai_fill_failed": "Não consegui acessar os campos desta página.",
    "ai_send_scanning": "Procurando ações de comentário próximas ao campo…",
    "ai_send_no_action": (
        "Não reconheci o campo ou botão de comentário. O texto continua no campo; "
        "envie manualmente."
    ),
    "ai_send_text_too_long": (
        "O comentário tem mais de 2.000 caracteres. O envio automático não foi "
        "acionado; revise e envie manualmente."
    ),
    "ai_send_choose_title": "Escolher ação de comentário",
    "ai_send_choose_label": "Qual botão deve enviar este comentário?",
    "ai_send_confirm_title": "Confirmar envio do comentário",
    "ai_send_confirm_message": (
        "Enviar o comentário do campo “{field}” em {host} pelo botão "
        "“{button}”?\n\nTexto que será enviado:\n{text}"
    ),
    "ai_send_cancelled": "Envio cancelado. O texto continua no campo.",
    "ai_sending": "Acionando o botão escolhido…",
    "ai_send_requested": "A ação foi acionada. Confira na página se o comentário apareceu.",
    "ai_send_failed": "O botão mudou ou não está mais disponível. O comentário não foi acionado.",
    "ai_truncated": "O texto da página foi cortado no limite configurado.",
    "ai_local_notice": "A solicitação vai para o serviço local configurado.",
    "ai_enter_question": "Digite uma pergunta sobre a página.",
    "ai_copied": "Resposta copiada.",
    "ai_cleared": "Conversa temporária limpa.",
    "ai_add": "Adicionar",
    "ai_edit": "Editar",
    "ai_remove": "Remover",
    "ai_activate": "Ativar selecionado",
    "ai_remove_title": "Remover conexão",
    "ai_remove_confirm": "Remover a conexão “{name}” e sua chave do keyring?",
    "ai_add_title": "Adicionar conexão de IA",
    "ai_edit_title": "Editar conexão de IA",
    "ai_name_label": "Nome",
    "ai_platform_label": "Provedor ou protocolo",
    "ai_base_url_label": "URL base",
    "ai_base_url_placeholder": "https://api.exemplo.com/v1",
    "ai_key_label": "Chave/token",
    "ai_key_placeholder": "Vazio mantém a chave já salva",
    "ai_key_saved_notice": "Chave registrada no cofre seguro do sistema; campo vazio mantém a chave.",
    "ai_key_not_saved": "Nenhuma chave registrada para esta conexão.",
    "ai_key_will_save": "A chave será guardada no cofre seguro do sistema ao salvar.",
    "ai_key_will_remove": "A chave guardada será removida ao salvar.",
    "ai_remove_key": "Remover a chave guardada",
    "ai_model_label": "Modelo",
    "ai_model_placeholder": "Busque, selecione ou informe um modelo",
    "ai_model_required": "Escolha um modelo antes de salvar. Se não aparecer, informe o identificador manualmente.",
    "ai_fetch_models": "Buscar modelos",
    "ai_test_connection": "Testar conexão",
    "ai_page_limit": "Máximo de texto da página",
    "ai_request_in_progress": "A solicitação anterior ainda está em andamento. Aguarde a resposta.",
    "ai_page_extract_failed": "Não consegui ler o texto desta página. Recarregue-a e tente novamente.",
    "ai_page_text_empty": "Não encontrei texto legível nesta página para enviar à IA.",
    "ai_default_ollama_name": "Ollama local",
    "ai_connecting": "Testando conexão…",
    "ai_models_found": "{count} modelo(s) encontrado(s).",
    "ai_models_empty": "A API respondeu, mas não listou modelos. Informe o identificador manualmente.",
    "ai_insecure_title": "Conexão sem TLS",
    "ai_insecure_key_warning": (
        "Esta URL usa HTTP. A chave será enviada sem criptografia para o destino "
        "local configurado. Continue somente se você confia nessa rede."
    ),
    "ai_cloud_consent_title": "Enviar texto para provedor externo?",
    "ai_cloud_consent_message": (
        "O texto visível da página e rótulos/tipos dos campos, sem os valores "
        "digitados, serão enviados ao serviço externo “{provider}”. Confira a "
        "política de dados desse serviço antes de continuar."
    ),
    "ai_private_cloud_consent_message": (
        "Esta janela é anônima. O texto visível da página e rótulos/tipos dos "
        "campos, sem os valores digitados, serão enviados ao serviço externo "
        "“{provider}”. A confirmação será solicitada em cada uso; confira a "
        "política de dados do serviço."
    ),
    "ai_consent_dismiss_checkbox": "Não mostrar novamente para esta conexão em janelas normais",
    "ai_cloud_service_required": "Cadastre e salve a chave nas configurações de IA antes de enviar.",
    "ai_no_page": "Não foi possível obter o texto da página atual.",
    "ai_cancelled": "Solicitação cancelada.",
    "ai_shortcut_description": "Abre o assistente para resumir ou perguntar sobre a página atual.",
    "ready": "Pronto",
    "history": "Histórico",
    "new_window": "Nova janela",
    "private_window": "Nova janela anônima",
    "find": "Localizar",
    "zoom_in": "Aumentar zoom",
    "zoom_out": "Diminuir zoom",
    "zoom_default": "Zoom padrão",
    "clear_history": "Limpar histórico",
    "about": "Sobre",
    "close_tab": "Fechar aba",
    "focus_address": "Focar endereço",
    "favorite_toggle": "Salvar ou editar favorito",
    "favorite_editor_save_title": "Salvar favorito",
    "favorite_editor_edit_title": "Editar favorito",
    "favorite_editor_save_button": "Salvar",
    "favorite_editor_name": "Nome",
    "favorite_editor_url": "Endereço",
    "favorite_editor_name_required": "Informe um nome para o favorito.",
    "favorite_editor_url_invalid": (
        "Informe um endereço válido começando com http:// ou https://."
    ),
    "find_placeholder": "Localizar nesta página",
    "previous": "Anterior",
    "next": "Próximo",
    "close": "Fechar",
    "private_suffix": " — Anônima",
    "load_success": "Concluído",
    "load_failure": "Não foi possível carregar a página",
    "loading_prefix": "Carregando…",
    "download_dialog": "Salvar download",
    "download_filter": "Todos os arquivos (*)",
    "download_default_name": "download",
    "download_started": "Baixando: {name}",
    "download_completed": "Download concluído: {name}",
    "download_cancelled": "Download cancelado",
    "download_failed": "O download falhou.",
    "browser_downloads_title": "Downloads",
    "browser_downloads_button": "Downloads",
    "close_side_panel": "Fechar painel",
    "browser_downloads_notice": "Os downloads comuns ficam salvos neste histórico.",
    "browser_downloads_private_notice": (
        "Downloads desta janela anônima aparecem somente durante esta sessão."
    ),
    "browser_downloads_empty": "Nenhum download para mostrar.",
    "browser_downloads_file": "Arquivo",
    "browser_downloads_status": "Estado",
    "browser_downloads_date": "Iniciado em",
    "browser_download_progress": (
        "Progresso do download: {received} de {total} bytes ({percent}%)."
    ),
    "browser_download_progress_unknown": (
        "O progresso ainda não está disponível."
    ),
    "browser_download_indicator_progress": (
        "{downloads_label} · {percent}%"
    ),
    "browser_download_indicator_partial": (
        "{downloads_label} · {percent}% conhecido · "
        "{unknown_count} sem tamanho"
    ),
    "browser_download_indicator_indeterminate": (
        "{downloads_label} · progresso em andamento · "
        "{unknown_count} sem tamanho"
    ),
    "browser_downloads_open": "Abrir arquivo",
    "browser_downloads_open_folder": "Abrir pasta",
    "browser_downloads_remove": "Remover da lista",
    "browser_download_state_active": "Em andamento",
    "browser_download_state_completed": "Concluído",
    "browser_download_state_cancelled": "Cancelado",
    "browser_download_state_interrupted": "Falhou",
    "browser_download_state_unknown": "Desconhecido",
    "browser_download_not_completed": "Este download ainda não foi concluído.",
    "browser_download_file_missing": "O arquivo não foi encontrado no local salvo.",
    "browser_download_folder_missing": "A pasta do download não foi encontrada.",
    "browser_download_open_failed": "Não foi possível abrir este local.",
    "browser_download_history_error_title": "Falha no histórico de downloads",
    "browser_download_history_error": (
        "Não foi possível salvar o download no histórico. "
        "O download foi cancelado.\n\nDetalhes: {error}"
    ),
    "favorite_added": "Favorito adicionado",
    "favorite_updated": "Favorito atualizado",
    "favorite_removed": "Favorito removido",
    "history_cleared": "Histórico removido",
    "about_title": "Sobre o hen-Nave",
    "about_message": "hen-Nave {version}\n\nNavegador desktop em Python, PySide6 e QtWebEngine.",
    "media_diagnostic": "Testar suporte a vídeo",
    "gpu_diagnostic": "Diagnóstico gráfico",
    "media_diagnostic_title": "Diagnóstico de mídia",
    "performance_panel_title": "Desempenho",
    "performance_panel_description": (
        "CPU e memória agregadas do hen-Nave + Chromium. A seção Rede mostra "
        "IPs locais e tráfego agregado de todas as interfaces da máquina; os "
        "dados não são enviados nem gravados. CPU/RAM atualiza a cada 3 segundos; "
        "o painel também mostra os tempos da sessão."
    ),
    "performance_cpu_label": "CPU total (hen-Nave + Chromium)",
    "performance_memory_label": "Memória RSS somada",
    "performance_processes_label": "Processos acompanhados",
    "performance_cpu_waiting": "Aguardando segunda amostra…",
    "performance_metrics_unavailable": "Indisponível",
    "performance_dependency_missing": (
        "Instale as dependências do requirements.txt para medir CPU e memória."
    ),
    "performance_network_title": "Rede da máquina",
    "performance_network_ip_label": "IP local",
    "performance_network_ip_not_found": "Nenhum IP local detectado",
    "performance_network_download_label": "Download atual",
    "performance_network_upload_label": "Upload atual",
    "performance_network_download_total": "Recebido nesta sessão",
    "performance_network_upload_total": "Enviado nesta sessão",
    "performance_network_waiting": "Aguardando próxima amostra…",
    "performance_network_unavailable": "Indisponível",
    "performance_network_note": (
        "Velocidades e totais incluem todas as interfaces da máquina, "
        "não apenas o navegador. O hen-Nave não consulta serviços externos "
        "nem grava esses dados."
    ),
    "performance_partial": "parcial",
    "performance_startup_value": "Janela exibida: {value}",
    "performance_not_measured": "não medido",
    "performance_navigation_title": "Carregamentos nesta sessão",
    "performance_navigation_empty": "Nenhum carregamento medido nesta sessão.",
    "performance_nav_local": "Locais",
    "performance_nav_web": "Web",
    "performance_nav_internal": "Internos",
    "performance_nav_success": "concluído",
    "performance_nav_failed": "falhou",
    "performance_nav_row": (
        "{label}: {count} | média {average} ms | "
        "último {last} ms ({result})"
    ),
    "performance_reset_navigation": "Zerar amostras de navegação",
    "performance_reset_navigation_tooltip": (
        "Limpa apenas as amostras locais desta sessão; não apaga histórico "
        "nem a medição de inicialização."
    ),
    "performance_gpu_state_label": "Estado gráfico",
    "performance_gpu_state_inconclusive": "Inconclusivo",
    "performance_gpu_state_renderer_reported": (
        "Renderer informado pelo WebGL; composição não confirmada"
    ),
    "performance_gpu_state_software_renderer": (
        "WebGL informa renderer de software"
    ),
    "performance_gpu_state_webgl_available": (
        "WebGL disponível; renderer não identificado"
    ),
    "performance_gpu_state_qt_backend_unsupported": (
        "Qt informa backend gráfico não suportado"
    ),
    "performance_gpu_state_qt_device_reported": (
        "Qt informou dispositivo gráfico; composição não confirmada"
    ),
    "performance_gpu_open": "Diagnosticar GPU",
    "performance_gpu_note": (
        "O QtWebEngine escolhe a aceleração automaticamente. O botão consulta "
        "WebGL/WebGPU na página ativa e mostra os dados gráficos do Qt. "
        "Disponibilidade de API não confirma aceleração do compositor."
    ),
    "performance_status_format": "CPU {cpu} | RAM {memory}",
    "performance_status_waiting": "CPU — | RAM —",
    "performance_status_unavailable": "CPU indisponível | RAM indisponível",
    "performance_status_tooltip": (
        "hen-Nave e processos Chromium; atualização a cada 3 segundos. "
        "RAM é a soma de RSS e pode contar páginas compartilhadas mais de uma vez."
    ),
    "gpu_report_state": "Estado: {state}",
    "gpu_report_webgl": "WebGL: {value}",
    "gpu_report_webgpu": "API WebGPU: {value}",
    "gpu_report_vendor": "Fornecedor WebGL: {value}",
    "gpu_report_renderer": "Renderer WebGL: {value}",
    "gpu_report_qt_title": "Contexto gráfico QtWebEngine:",
    "gpu_report_qt_empty": (
        "Nenhuma informação de contexto gráfico foi capturada nesta execução."
    ),
    "gpu_report_value_available": "Disponível",
    "gpu_report_value_unavailable": "Indisponível",
    "gpu_report_value_inconclusive": "Inconclusivo ou não consultado",
    "gpu_report_limits": (
        "A disponibilidade de WebGL/WebGPU não comprova aceleração do "
        "compositor. O navegador pode ocultar o renderer por privacidade. "
        "A consulta é local, não lê URL ou conteúdo e não altera flags."
    ),
    "performance_data_saver_note": (
        "Economia de dados na barra superior reduz algumas imagens, mídias e "
        "tráfego; isso pode ocultar conteúdo e não garante maior velocidade."
    ),
    "media_diagnostic_no_page": "Não há uma página ativa para consultar.",
    "media_diagnostic_result": (
        "Suporte informado pelo QtWebEngine:\n"
        "H.264 / MP4: {h264}\n"
        "AAC / MP4: {aac}\n"
        "VP9 / WebM: {vp9}\n"
        "AV1 / MP4: {av1}\n"
        "MediaSource: {media_source}\n"
        "H.264 em MediaSource: {mse_h264}\n\n"
        "O teste consulta apenas formatos anunciados pelo navegador; "
        "não lê nem envia o conteúdo da página."
    ),
    "confirm_clear_title": "Limpar histórico",
    "confirm_clear_message": "Remover todo o histórico salvo neste computador?",
    "history_search_label": "Pesquisar no histórico",
    "history_search_placeholder": "Título ou endereço",
    "history_open": "Abrir em nova aba",
    "history_remove": "Remover selecionado",
    "favorites_search_label": "Pesquisar nos favoritos",
    "favorites_search_placeholder": "Nome ou endereço",
    "favorites_bar_empty": "Nenhum favorito",
    "favorites_bar_more": "Abrir a lista completa de favoritos",
    "favorites_bar_scroll_hint": "Role horizontalmente para ver outros favoritos.",
    "favorite_options_tooltip": "Editar ou remover favorito",
    "favorite_edit_action": "Editar nome",
    "favorite_edit_title": "Editar nome do favorito",
    "favorite_edit_prompt": "Nome mostrado na barra de favoritos:",
    "favorite_remove_confirm_title": "Remover favorito",
    "favorite_remove_confirm_message": "Remover “{title}” dos favoritos?",
    "favorite_open": "Abrir em nova aba",
    "favorite_remove": "Remover favorito",
    "history_entry_format": "{title}\n{url}",
    "history_entry_date_format": "{entry}  ·  {date}",
    "favorite_entry_format": "{title}\n{url}",
    "settings_menu": "Configurações",
    "search_engine_menu": "Buscador padrão",
    "search_engine_invalid": "Mecanismo de pesquisa inválido: {engine}",
    "tools_menu": "Ferramentas",
    "explorer_action": "Explorador",
    "explorer_browse_dialog_title": "Escolher pasta raiz",
    "explorer_path_label": "Pasta raiz",
    "explorer_path_placeholder": "Cole o caminho de uma pasta",
    "explorer_open_root": "Abrir pasta",
    "explorer_browse": "Escolher...",
    "explorer_ignore_section": "Nomes ignorados ({count})",
    "explorer_add_ignore_placeholder": "Nome exato a ignorar",
    "explorer_add_ignore": "Ignorar nome",
    "explorer_show_ignored": "Mostrar ignorados",
    "explorer_remove_ignore": "Remover nome ignorado",
    "explorer_ignored_warning": "Ignorar apenas oculta nomes; não protege os arquivos.",
    "explorer_choose_root": "Escolha uma pasta para começar.",
    "explorer_loading": "Lendo pasta...",
    "explorer_empty_column": "Esta pasta está vazia.",
    "explorer_counts_unavailable": "Contagem indisponível",
    "explorer_open_folder": "Abrir pasta",
    "explorer_file": "Arquivo",
    "explorer_link": "Link (não seguido)",
    "explorer_blocked": "Sem permissão",
    "explorer_permission_error": "Sem permissão para listar esta pasta.",
    "explorer_ready": "Pasta carregada.",
    "explorer_folder_count": (
        "{folders} {folder_label} · {files} {file_label}"
    ),
    "explorer_many_items": "Muitos itens; a listagem foi limitada.",
    "explorer_scan_timeout": "Tempo máximo atingido; listagem parcial.",
    "explorer_path_outside_root": "Esse caminho está fora da pasta raiz escolhida.",
    "explorer_invalid_root": "Escolha uma pasta local válida.",
    "explorer_root_fixed": "Esta pasta está fixa neste modo de inspeção.",
    "explorer_invalid_ignore": "Digite apenas um nome, sem barras ou curingas.",
    "explorer_copy_tree": "Copiar documento",
    "explorer_save_tree": "Salvar .txt",
    "explorer_generating_tree": "Gerando documento...",
    "explorer_preview_placeholder": "O documento gerado aparecerá aqui.",
    "explorer_preview_title": "Documento da estrutura",
    "explorer_preview_chars": "{count} caracteres",
    "explorer_item_preview_title": "Prévia do item",
    "explorer_item_preview_placeholder": (
        "Clique uma vez em um arquivo para ver uma prévia."
    ),
    "explorer_item_preview_directory": (
        "Pasta selecionada: {name}\n{path}\n{details}\n"
        "Dê dois cliques para expandir."
    ),
    "explorer_item_preview_unavailable": (
        "Este item não pode ser pré-visualizado com segurança."
    ),
    "explorer_omitted": "... {count} itens omitidos",
    "explorer_omitted_at_least_one": "... pelo menos 1 item omitido",
    "explorer_omitted_at_least": "... pelo menos {count} itens omitidos",
    "explorer_tree_folder_count": " ({folders} pastas, {files} arquivos)",
    "explorer_ignore_settings_error": "Não foi possível salvar os nomes ignorados.",
    "explorer_settings_read_error": "Não foi possível ler os nomes ignorados; usando padrões.",
    "explorer_settings_write_error": "Não foi possível salvar os nomes ignorados.",
    "explorer_save_dialog_title": "Salvar estrutura do projeto",
    "explorer_save_error": "Não foi possível salvar o arquivo .txt.",
    "explorer_tree_copied": "Documento copiado para a área de transferência.",
    "explorer_tree_partial": "Documento parcial; os limites configurados foram atingidos.",
    "explorer_tree_ready": "Documento gerado.",
    "explorer_tree_saved": "Documento salvo.",
    "explorer_tree_name": "Projeto",
    "explorer_tree_contents": "Conteúdo direto",
    "explorer_folder_one": "pasta",
    "explorer_folder_many": "pastas",
    "explorer_file_one": "arquivo",
    "explorer_file_many": "arquivos",
    "file_preview_open_action": "Abrir prévia em nova aba",
    "file_preview_error": "Não foi possível abrir a prévia: {error}",
    "file_preview_unsupported": (
        "Não há prévia segura disponível para {name}. O arquivo não foi executado."
    ),
    "file_preview_text_truncated": (
        "Prévia limitada aos primeiros 2 MB para proteger o desempenho."
    ),
    "file_preview_compact_text_truncated": (
        "Prévia curta. Dê dois cliques para abrir o arquivo completo."
    ),
    "file_preview_compact_pdf": (
        "PDF selecionado. Dê dois cliques para abrir a prévia completa em uma aba."
    ),
    "file_preview_compact_audio": (
        "Áudio selecionado. Dê dois cliques para abrir e reproduzir em uma aba."
    ),
    "file_preview_compact_video": (
        "Vídeo selecionado. Dê dois cliques para abrir a prévia em uma aba."
    ),
    "file_preview_image_too_large": (
        "Esta imagem excede o limite seguro para pré-visualização."
    ),
    "file_preview_image_unreadable": "Não foi possível decodificar a imagem.",
    "file_preview_pdf_too_large": (
        "Este PDF excede o limite seguro para pré-visualização."
    ),
    "file_preview_pdf_unavailable": (
        "A visualização de PDF não está disponível nesta instalação."
    ),
    "file_preview_pdf_unreadable": "Não foi possível abrir este PDF.",
    "file_preview_media_unavailable": (
        "A reprodução de áudio e vídeo não está disponível nesta instalação."
    ),
    "file_preview_video_unavailable": (
        "A reprodução de vídeo não está disponível nesta instalação."
    ),
    "file_preview_play": "Reproduzir",
    "file_preview_pause": "Pausar",
    "file_preview_media_ready": (
        "Clique em Reproduzir. O suporte a formatos depende dos codecs do sistema."
    ),
    "file_preview_media_error": "Falha na reprodução: {error}",
    "explorer_column": "Conteúdo da pasta",
    "theme_menu": "Tema",
    "theme_custom": "Personalizado",
    "theme_customize": "Personalizar cores e fontes…",
    "theme_custom_title": "Personalizar tema",
    "theme_custom_description": (
        "Personalize cores, fontes, tamanhos, abas e divisórias."
    ),
    "theme_custom_colors": "Cores da interface",
    "theme_custom_fonts": "Fontes",
    "theme_custom_font_ui": "Fonte da interface",
    "theme_custom_font_content": "Fonte de campos e página inicial",
    "theme_custom_preview": "Prévia",
    "theme_custom_preview_button": "Botão de destaque",
    "theme_custom_save": "Salvar e continuar",
    "theme_custom_saved": "Alterações salvas e aplicadas.",
    "theme_color_background": "Plano de fundo",
    "theme_color_surface": "Barras e menus",
    "theme_color_surface_alt": "Painéis e realce",
    "theme_color_field": "Campos",
    "theme_color_border": "Bordas",
    "theme_color_border_strong": "Bordas fortes",
    "theme_color_text": "Texto principal",
    "theme_color_icon": "Ícones e símbolos",
    "theme_color_text_secondary": "Texto secundário",
    "theme_color_muted": "Texto discreto",
    "theme_color_accent": "Cor de destaque",
    "theme_color_accent_hover": "Destaque ao passar o mouse",
    "theme_color_accent_active": "Destaque pressionado",
    "theme_color_success": "Sucesso",
    "theme_color_danger": "Erro e fechar",
    "theme_color_private": "Modo anônimo",
    "theme_color_private_background": "Fundo do modo anônimo",
    "theme_layout_border_style": "Abas e divisórias",
    "theme_layout_border_solid": "Sólidas",
    "theme_layout_border_dotted": "Pontilhadas",
    "theme_layout_border_dashed": "Tracejadas",
    "theme_layout_border_dot-dash": "Traço e ponto",
    "theme_layout_border_dot-dot-dash": "Ponto, ponto e traço",
    "theme_layout_border_double": "Duplas",
    "theme_layout_border_groove": "Sulcadas",
    "theme_layout_border_ridge": "Salientes",
    "theme_layout_border_inset": "Rebaixadas",
    "theme_layout_border_outset": "Elevadas",
    "theme_layout_border_solid_dotted": "Pontilhada + base sólida",
    "theme_layout_border_help": (
        "Aplica-se às abas e às divisórias horizontais e verticais."
    ),
    "theme_custom_metrics": "Tamanhos da interface",
    "theme_custom_metrics_hint": (
        "Abas e faixa inferior acompanham a fonte; a largura da barra direita "
        "acompanha os ícones."
    ),
    "theme_custom_font_size": "Tamanho da fonte (px)",
    "theme_custom_tab_height": "Altura das abas (px)",
    "theme_custom_sidebar_icon_size": "Ícones da barra direita (px)",
    "theme_custom_footer_height": "Altura de favoritos e avisos (px)",
    "open_app_data": "Abrir pasta de dados",
    "app_data_opened": "Pasta de dados do hen-Nave aberta.",
    "app_data_open_error": "Não foi possível abrir a pasta de dados do hen-Nave.",
    "app_data_private_unavailable": (
        "A pasta de dados persistentes não fica disponível em janela anônima."
    ),
    "clear_cache": "Limpar cache",
    "cache_cleared": "Limpeza do cache iniciada. Cookies e histórico foram mantidos.",
    "cache_clear_error": "Não foi possível limpar o cache de navegação.",
    "capture_menu": "Captura",
    "capture_visible": "Parte visível",
    "capture_full_page": "Página inteira",
    "capture_pdf": "Salvar página como PDF",
    "capture_save_title": "Salvar captura",
    "capture_pdf_save_title": "Salvar página como PDF",
    "capture_image_filter": "Imagem PNG (*.png)",
    "capture_pdf_filter": "Arquivo PDF (*.pdf)",
    "capture_done_title": "Captura concluída",
    "capture_done_message": "Arquivo salvo em:\n{path}\n\nA imagem também foi copiada para a área de transferência.",
    "capture_pdf_done_message": "PDF salvo em:\n{path}",
    "capture_truncated_warning": "A captura atingiu o limite configurado; o conteúdo que excede o limite não foi incluído.",
    "capture_open_folder": "Abrir pasta",
    "capture_close": "Fechar",
    "capture_error_title": "Não foi possível capturar",
    "capture_error_message": "Não foi possível concluir a captura: {error}",
    "capture_busy": "Já existe uma captura em andamento.",
    "capture_started": "Preparando captura…",
    "blocker_name": "Bloqueador de anúncios",
    "data_saver_name": "Economia de dados",
    "data_saver_tooltip_off": (
        "Economia de dados desligada. Clique para bloquear imagens, vídeos/áudios "
        "diretos e pré-carregamentos; recarregue a página para aplicar."
    ),
    "data_saver_tooltip_on": (
        "Economia de dados ativa: bloqueia imagens, vídeos/áudios diretos e "
        "pré-carregamentos. Recarregue a página atual se for seguro."
    ),
    "blocker_settings": "Configurar bloqueador de anúncios",
    "blocker_toggle_site": "Desativar bloqueio neste site",
    "blocker_toggle_site_on": "Ativar bloqueio neste site",
    "blocker_toggle_no_site": "Alterar bloqueio do site",
    "blocker_tooltip_enabled": "Bloqueador ativo em {site}; {count} bloqueios. Clique para desativar neste site.",
    "blocker_tooltip_disabled": "Bloqueador desativado em {site}. Clique para ativar neste site.",
    "blocker_tooltip_no_site": "O bloqueador está ativo; abra um site HTTP(S) para ver a contagem.",
    "blocker_tooltip_globally_disabled": "O bloqueador está desligado nas configurações.",
    "blocker_global_disabled": "Ative o bloqueador nas configurações antes de alterar este site.",
    "blocker_site_enabled": "Bloqueio ativado para {site}.",
    "blocker_site_disabled": "Bloqueio desativado para {site}.",
    "blocker_settings_title": "Configurações do bloqueador de anúncios",
    "blocker_enabled_label": "Ativar o bloqueador de anúncios",
    "blocklist_url_label": "URL da lista pública (HTTPS)",
    "blocklist_url_placeholder": "Deixe vazio para usar somente a lista local",
    "blocklist_update_button": "Atualizar lista",
    "blocklist_save_button": "Salvar",
    "blocklist_status_ready": "Lista local: {count} domínios.",
    "blocklist_status_downloading": "Baixando a lista…",
    "blocklist_status_updated": "Lista atualizada: {count} domínios.",
    "blocklist_status_saved": "Configurações salvas.",
    "blocklist_status_url_required": "Informe uma URL HTTPS antes de atualizar.",
    "blocklist_status_url_invalid": "A URL da lista precisa usar HTTPS e ter um host válido.",
    "blocklist_status_download_error": "Não foi possível atualizar a lista. Verifique a conexão e tente novamente.",
    "blocklist_status_save_error": "A lista foi baixada, mas não pôde ser salva.",
    "blocklist_status_invalid": "A resposta não contém domínios válidos.",
    "blocklist_status_size_limit": "A lista excede o limite de tamanho permitido.",
    "blocklist_help": "A lista inicial é local. Nenhuma fonte pública vem configurada; confira a origem e a licença antes de usar uma URL.",
    "blocklist_confirm_title": "Atualizar lista de bloqueio",
    "blocklist_confirm_message": "Substituir a lista local pela lista baixada?",
    "notes_title": "Anotações por site",
    "notes_title_with_note": "Anotações por site (com nota)",
    "notes_group": "Anotações",
    "notes_search_placeholder": "Buscar em todas as anotações",
    "notes_editor_placeholder": "Escreva uma anotação para este site",
    "notes_open_site_hint": "Abra um site HTTP(S) para editar sua anotação.",
    "notes_indicator": "● Há uma anotação para este site",
    "notes_search_empty": "Nenhuma anotação encontrada.",
    "notes_search_result_format": "{host} — {preview}",
    "notes_export_button": "Exportar tudo em Markdown",
    "notes_export_title": "Exportar anotações",
    "notes_export_filter": "Markdown (*.md)",
    "notes_export_done_title": "Exportação concluída",
    "notes_export_done": "Anotações exportadas.",
    "notes_export_error": "Não foi possível exportar as anotações: {error}",
    "notes_private_unavailable": "Anotações ficam desativadas em janelas anônimas.",
    "notes_markdown_title": "# Anotações do hen-Nave",
    "notes_markdown_entry": "## {host}\n\n{text}",
    "notes_export_empty": "Ainda não há anotações para exportar.",
    "video_download_title": "Baixar vídeo",
    "video_download_button": "Baixar vídeo",
    "video_download_url_label": "Endereço do vídeo",
    "video_download_url_placeholder": "Cole um link HTTP(S) de vídeo",
    "video_download_analyze": "Analisar link",
    "video_download_info_waiting": "Analise o link para consultar título, canal, duração e qualidades.",
    "video_download_info_format": "Título: {title}\nCanal: {uploader}\nDuração: {duration}\nResolução detectada: {resolution}\nFormato de origem: {format}",
    "video_download_no_qualities": "Qualidades não informadas",
    "video_download_tasks_title": "O que você quer fazer?",
    "video_download_task_video": "Baixar vídeo",
    "video_download_task_audio": "Baixar áudio",
    "video_download_task_transcribe": "Criar transcrição",
    "video_download_task_srt": "Criar legenda SRT",
    "video_download_format_section": "Formatos e qualidade",
    "video_download_quality_label": "Qualidade máxima",
    "video_download_format_label": "Formato do arquivo",
    "video_download_audio_format_label": "Formato do áudio",
    "video_download_destination_label": "Salvar em",
    "video_download_destination_placeholder": "Pasta de destino",
    "video_download_choose_folder": "Escolher",
    "video_download_choose_folder_title": "Escolher pasta para o vídeo",
    "video_download_organize_label": "Organizar em uma pasta por vídeo",
    "video_download_organize_tooltip": "Cria uma subpasta com o título e o identificador do vídeo.",
    "video_download_start": "Iniciar tarefas selecionadas",
    "video_download_status_ready": "Cole ou use o endereço da aba e analise o vídeo.",
    "video_download_status_choose_task": "Marque pelo menos uma tarefa para iniciar.",
    "video_download_status_analyzing": "Consultando informações do vídeo…",
    "video_download_status_downloading": "Preparando as tarefas selecionadas…",
    "video_download_status_progress": "Baixando vídeo — {percent}%",
    "video_download_status_finalizing": "Finalizando o arquivo…",
    "video_download_transcribe_progress": "Baixando áudio para transcrição — {percent}%",
    "video_download_status_complete": "Tarefas concluídas.\nArquivos salvos em:\n{folder}",
    "video_download_status_error": "Não foi possível concluir: {error}",
    "video_download_status_invalid_url": "Informe um endereço HTTP ou HTTPS válido.",
    "video_download_status_analyze_first": "Analise o endereço atual antes de baixar.",
    "video_download_status_busy": "Aguarde a operação atual terminar.",
    "video_download_transcription_title": "Transcrição gerada",
    "video_download_transcription_placeholder": "O texto transcrito aparecerá aqui.",
    "video_download_transcription_saved": "Transcrição salva em {path}",
    "video_download_transcription_srt_saved": "Legenda SRT salva em {path}",
    "video_download_status_find_subtitles": "Procurando legendas disponíveis…",
    "video_download_status_transcribe_audio": "Baixando áudio para transcrição…",
    "video_download_status_load_whisper": "Carregando o modelo de transcrição…",
    "video_download_status_whisper": "Transcrevendo áudio…",
    "video_download_status_no_info": "Não foi possível obter informações desse endereço.",
    "video_download_status_quality_positive": "A qualidade máxima precisa ser positiva.",
    "video_download_status_yt_dlp_failed": "O yt-dlp não conseguiu concluir o download.",
    "video_download_status_no_tasks": "Escolha ao menos uma tarefa de mídia.",
    "video_download_status_transcript_empty": "Não foi encontrada legenda nem fala reconhecível para transcrever.",
    "video_download_status_srt_no_segments": "Não foi possível gerar SRT: a transcrição não retornou trechos com horários.",
    "video_download_not_reported": "—",
    "video_download_unknown_title": "Vídeo sem título",
    "video_download_unknown_channel": "Canal não informado",
    "video_download_ffmpeg_missing": (
        "FFmpeg não encontrado. Coloque ffmpeg.exe em {folder}, "
        "em {folder}/bin ou instale-o no PATH do sistema."
    ),
    "video_download_invalid_format": "O formato de vídeo escolhido não está disponível.",
    "video_download_invalid_operation": "Operação interna de vídeo desconhecida: {operation}",
    "video_download_playlist_unsupported": "Informe o link de um vídeo individual, não de uma playlist.",
    "video_download_yt_dlp_missing": (
        "A dependência yt-dlp não está instalada. Instale os pacotes de "
        "requirements.txt do hen-Nave."
    ),
    "video_download_whisper_missing": (
        "A transcrição automática precisa do pacote openai-whisper. "
        "Instale as dependências de requirements.txt do hen-Nave."
    ),
    "video_download_audio_error": "Não foi possível concluir o download de áudio.",
    "video_download_audio_format_error": "O formato de áudio escolhido não está disponível.",
    "video_download_audio_progress": "Baixando áudio — {percent}%",
    "video_download_transcription_failed": "Não foi possível baixar o áudio para transcrição.",
    "video_download_transcription_file_missing": "O áudio foi baixado, mas o arquivo não foi localizado.",
    "video_download_status_playlist": "Informe o link de um vídeo individual, não de uma playlist.",
}

EXPLORER_TEXTOS = {
    "title_open_file": "Abrir arquivo",
    "title_open_files": "Selecionar arquivos",
    "title_select_folder": "Selecionar pasta",
    "title_save_file": "Salvar arquivo",
    "title_manage": "Explorador de arquivos",
    "location": "Local:",
    "path_placeholder": "Digite ou cole um caminho e pressione Enter",
    "search_placeholder": "Pesquisar nesta pasta",
    "organize": "Organizar",
    "sort_name": "Nome",
    "sort_size": "Tamanho",
    "sort_type": "Tipo",
    "sort_modified": "Data de modificação",
    "sort_descending": "Ordem decrescente",
    "places": "Locais",
    "place_home": "Início",
    "place_desktop": "Área de Trabalho",
    "place_documents": "Documentos",
    "place_downloads": "Downloads",
    "place_pictures": "Imagens",
    "place_music": "Músicas",
    "place_videos": "Vídeos",
    "place_computer": "Este computador",
    "filename": "Nome:",
    "file_type": "Tipo de arquivo:",
    "show_hidden": "Mostrar itens ocultos",
    "open": "Abrir",
    "select_folder": "Selecionar pasta",
    "save": "Salvar",
    "cancel": "Cancelar",
    "close": "Fechar",
    "new_folder": "Nova pasta",
    "new_folder_title": "Criar pasta",
    "new_folder_prompt": "Nome da nova pasta:",
    "rename": "Renomear",
    "rename_title": "Renomear item",
    "rename_prompt": "Novo nome:",
    "copy_path": "Copiar caminho",
    "move_to_trash": "Mover para a Lixeira",
    "trash_confirm_title": "Mover para a Lixeira?",
    "trash_confirm_message": "O item selecionado será movido para a Lixeira do sistema.",
    "error_title": "Não foi possível concluir",
    "invalid_location": "Esse local não existe ou não pode ser acessado.",
    "invalid_name": "Informe um nome válido, sem separadores de pasta.",
    "empty_filename": "Informe o nome do arquivo.",
    "file_required": "Selecione um arquivo.",
    "save_folder_error": "O nome informado aponta para uma pasta, não para um arquivo.",
    "overwrite_title": "Substituir arquivo?",
    "overwrite_message": "Esse arquivo já existe. Deseja substituí-lo?",
    "new_folder_error": "Não foi possível criar a pasta.",
    "rename_error": "Não foi possível renomear o item.",
    "trash_error": "O sistema não conseguiu mover o item para a Lixeira.",
    "items_count": "{count} itens",
    "items_selected": "{count} selecionados",
    "ready": "Pronto",
    "tooltip_back": "Voltar",
    "tooltip_forward": "Avançar",
    "tooltip_up": "Subir uma pasta",
    "tooltip_home": "Ir para Início",
    "tooltip_refresh": "Atualizar",
    "tooltip_new_folder": "Criar uma pasta neste local",
    "preview_title": "Prévia e propriedades",
    "preview_empty": "Passe o mouse ou selecione um item para ver detalhes.",
    "preview_image_placeholder": "Prévia do item",
    "preview_loading": "Carregando prévia e propriedades...",
    "preview_kind_folder": "Pasta",
    "preview_kind_image": "Imagem",
    "preview_kind_video": "Vídeo",
    "preview_kind_file": "Arquivo",
    "preview_kind_unknown": "Item",
    "preview_folder_details": (
        "{name}\nPasta\nTamanho total: {size}\nArquivos: {files}\n"
        "Subpastas: {folders}\nModificado em: {modified}\n{path}"
    ),
    "preview_file_details": (
        "{name}\n{kind} • {file_type}\nTamanho: {size}\n"
        "Modificado em: {modified}\n{path}"
    ),
    "preview_selected_count": "{count} itens selecionados",
    "preview_partial": "Leitura parcial; alguns itens não foram incluídos.",
    "preview_unavailable": "Não há prévia disponível para este tipo de item.",
    "preview_image_too_large": "Imagem muito grande para gerar uma prévia segura.",
    "preview_image_unreadable": "Não foi possível ler esta imagem.",
    "preview_video_unavailable": "Não foi possível obter uma imagem deste vídeo.",
    "preview_link": "Prévia desativada para links simbólicos.",
}

TEXTO_UI.update({
    "hentube_home": "Início",
    "hentube_tab": "hen-Tube",
    "hentube_tab_tooltip": "Vídeos pessoais do hen-Tube",
    "hentube_toggle": "Ativar ou desativar o hen-Tube",
    "hentube_toggle_short": "Tube",
    "hentube_history": "Histórico",
    "hentube_subscriptions": "Inscrições",
    "hentube_favorites": "Favoritos",
    "hentube_settings": "Configurações",
    "hentube_toggle_sidebar": "Mostrar ou ocultar o painel hen-Tube",
    "hentube_search_placeholder": "Pesquisar vídeos ou canais",
    "hentube_search": "Pesquisar",
    "hentube_filter_all": "Todos",
    "hentube_filter_shorts": "Shorts prováveis",
    "hentube_filter_videos": "Vídeos normais",
    "hentube_last_watched": "Escolha um vídeo ou continue de onde parou",
    "hentube_continue": "Continuar assistindo",
    "hentube_favorite": "Favoritar",
    "hentube_remove_favorite": "Remover favorito",
    "hentube_subscribe": "Inscrever-se",
    "hentube_unsubscribe": "Inscrição ativa",
    "hentube_sponsorblock": "Pular patrocínios",
    "hentube_quality": "Qualidade",
    "hentube_default_quality": "Qualidade padrão",
    "hentube_no_login_note": (
        "O hen-Tube não usa cookies nem a conta do navegador. "
        "A reprodução e o histórico ficam separados."
    ),
    "hentube_side_home": (
        "Pesquise vídeos. O hen-Tube não abre o site do YouTube "
        "e não grava streams durante a reprodução."
    ),
    "hentube_shorts": "Shorts prováveis",
    "hentube_videos": "Vídeos normais",
    "hentube_load_more": "Carregar mais vídeos",
    "hentube_search_empty": "Digite o que deseja pesquisar.",
    "hentube_searching": "Buscando vídeos…",
    "hentube_no_results": "Nenhum vídeo encontrado.",
    "hentube_result_count": "{count} vídeos carregados.",
    "hentube_generic_error": "Não foi possível concluir a operação.",
    "hentube_recommendations_loading": "Carregando sugestões…",
    "hentube_recommendations": "Recomendações das suas inscrições e do último vídeo.",
    "hentube_discovery": "Sugestões para começar — pesquise para refinar.",
    "hentube_history_cleared": "Histórico do hen-Tube apagado.",
    "hentube_clear_history": "Limpar histórico",
    "hentube_update_button": "Copiar comando para atualizar yt-dlp",
    "hentube_update_command": (
        'python -m pip install -U "yt-dlp[default,curl-cffi]"'
    ),
    "hentube_update_copied": "Comando de atualização copiado.",
    "hentube_preparing_stream": "Preparando a reprodução…",
    "hentube_changing_quality": "Trocando a qualidade…",
    "hentube_playing": "Reproduzindo",
    "hentube_download": "Baixar",
    "hentube_resume_preview": "Último vídeo assistido",
    "hentube_player_unavailable": "O player não está disponível neste ambiente.",
})

from .temas import (
    CHAVE_BORDA_LAYOUT,
    CHAVE_BORDA_LAYOUT_LEGADA,
    CHAVES_CORES_PERSONALIZADAS,
    CHAVES_FONTES_PERSONALIZADAS,
    CHAVES_METRICAS_PERSONALIZADAS,
    CHAVES_OPCOES_PERSONALIZADAS,
    CHAVES_TEMA,
    CHAVE_TEMA_PERSONALIZADO,
    ESTILOS_BORDAS_LAYOUT,
    TEMAS,
    TEMA_PADRAO,
    TEMA_PERSONALIZADO,
)
