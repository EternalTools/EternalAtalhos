# SPDX-License-Identifier: MIT
"""EternalAtalhos - abre programas com combinações de teclas (por exemplo Ctrl + Alt + A).

Da família EternalTools. Fica perto do relógio do Windows (na bandeja) enquanto está ligado; os atalhos funcionam em
qualquer lugar, mesmo com outro programa na frente.

Como funciona por dentro:
- Os atalhos são registrados no próprio Windows com RegisterHotKey (user32), numa linha de execução (thread) só para
  isso, que fica esperando a mensagem WM_HOTKEY. Não há "espião" de teclado: o Windows só avisa quando a combinação
  registrada é apertada, e combinações que outro programa já usa são recusadas (aparece "Em uso por outro programa").
- O programa é aberto com os.startfile (o mesmo que dar dois cliques): serve para .exe, atalhos .lnk, .bat, pastas,
  documentos e endereços de sites.
- As associações ficam em %APPDATA%\\EternalAtalhos\\atalhos.json.
- Também aparecem na lista as teclas gravadas em atalhos .lnk da Área de Trabalho e do Menu Iniciar (as que o próprio
  Windows obedece, como o Ctrl + Alt + E do EternalTools). Dá para trocar ou remover: a tecla fica em 2 bytes do .lnk.

Uso:
    pythonw EternalAtalhos.py              abre a janela
    pythonw EternalAtalhos.py --bandeja    liga escondido perto do relógio (é assim que ele abre junto com o Windows)
"""
from __future__ import annotations

import copy
import ctypes
import getpass
import json
import html
import os
import re
import subprocess
import sys
import threading
import traceback
import uuid
from pathlib import Path

from PySide6.QtCore import QEvent, QPointF, QRectF, Qt, QThread, QTimer, QUrl, Signal, qVersion
from PySide6.QtGui import QAction, QColor, QDesktopServices, QIcon, QLinearGradient, QPainter, QPainterPath, QPen, \
    QPixmap, QPolygonF
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QCheckBox, QComboBox, QFileDialog, QFormLayout, QGroupBox,
                               QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMenu, QMessageBox, QPushButton,
                               QSystemTrayIcon, QTabWidget, QToolButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout,
                               QWidget)
import EternalAtalhos_idioma as idioma
from EternalAtalhos_idioma import _t

NOME = "EternalAtalhos"
VERSAO = "1.2"
WINDOWS = sys.platform == "win32"

# Modificadores do RegisterHotKey
MOD_ALT, MOD_CONTROL, MOD_SHIFT, MOD_WIN, MOD_NOREPEAT = 0x1, 0x2, 0x4, 0x8, 0x4000
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
ERRO_JA_REGISTRADO = 1409  # ERROR_HOTKEY_ALREADY_REGISTERED

# Teclas que são só modificadores (apertadas sozinhas ainda não formam um atalho)
VK_MODIFICADORES = {0x10, 0x11, 0x12, 0x5B, 0x5C, 0xA0, 0xA1, 0xA2, 0xA3, 0xA4, 0xA5}
# Teclas que podem ser atalho sem Ctrl/Alt/Win: F13 a F24 e as teclas de mídia/navegador/aplicativos
VK_LIVRES = set(range(0x7C, 0x88)) | set(range(0xA6, 0xB8))

_NOMES_TECLAS = {
    0x08: "Backspace", 0x09: "Tab", 0x0D: "Enter", 0x13: "Pause", 0x14: "Caps Lock", 0x1B: "Esc", 0x20: _t("Espaço"),
    0x21: "Page Up", 0x22: "Page Down", 0x23: "End", 0x24: "Home", 0x25: "←", 0x26: "↑", 0x27: "→", 0x28: "↓",
    0x2C: "Print Screen", 0x2D: "Insert", 0x2E: "Delete", 0x5D: "Menu",
    0x6A: "Num *", 0x6B: "Num +", 0x6C: "Num Enter", 0x6D: "Num -", 0x6E: "Num ,", 0x6F: "Num /",
    0x90: "Num Lock", 0x91: "Scroll Lock",
    0xA6: _t("Voltar (navegador)"), 0xA7: _t("Avançar (navegador)"), 0xA8: _t("Atualizar (navegador)"), 0xA9: _t("Parar (navegador)"),
    0xAA: _t("Pesquisar"), 0xAB: _t("Favoritos"), 0xAC: _t("Página inicial"), 0xAD: _t("Mudo"), 0xAE: "Volume -", 0xAF: "Volume +",
    0xB0: _t("Próxima faixa"), 0xB1: _t("Faixa anterior"), 0xB2: _t("Parar mídia"), 0xB3: "Play/Pause", 0xB4: "E-mail",
    0xB5: _t("Mídia"), 0xB6: _t("Aplicativo 1"), 0xB7: _t("Aplicativo 2"), 0xC2: "Num .",
}
# Se o Windows não disser qual caractere a tecla digita, estes são os do teclado americano
_OEM_PADRAO = {0xBA: ";", 0xBB: "=", 0xBC: ",", 0xBD: "-", 0xBE: ".", 0xBF: "/", 0xC0: "`", 0xC1: "/",
               0xDB: "[", 0xDC: "\\", 0xDD: "]", 0xDE: "'", 0xE2: "\\"}


# ----------------------------------------------------------------------------------------------------------------------
# Windows (user32) - tudo protegido para o arquivo também abrir fora do Windows (testes)
# ----------------------------------------------------------------------------------------------------------------------
if WINDOWS:
    from ctypes import wintypes

    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _kernel32 = ctypes.WinDLL("kernel32")
    _user32.RegisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int, wintypes.UINT, wintypes.UINT]
    _user32.RegisterHotKey.restype = wintypes.BOOL
    _user32.UnregisterHotKey.argtypes = [wintypes.HWND, ctypes.c_int]
    _user32.GetMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT]
    _user32.GetMessageW.restype = ctypes.c_int
    _user32.PeekMessageW.argtypes = [ctypes.POINTER(wintypes.MSG), wintypes.HWND, wintypes.UINT, wintypes.UINT,
                                     wintypes.UINT]
    _user32.PostThreadMessageW.argtypes = [wintypes.DWORD, wintypes.UINT, wintypes.WPARAM, wintypes.LPARAM]
    _user32.GetKeyState.argtypes = [ctypes.c_int]
    _user32.GetKeyState.restype = ctypes.c_short
    _user32.MapVirtualKeyW.argtypes = [wintypes.UINT, wintypes.UINT]
    _user32.MapVirtualKeyW.restype = wintypes.UINT
    _user32.GetKeyboardLayout.argtypes = [wintypes.DWORD]
    _user32.GetKeyboardLayout.restype = ctypes.c_void_p
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.c_void_p]
    _user32.GetWindowThreadProcessId.restype = wintypes.DWORD
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.ToUnicodeEx.argtypes = [wintypes.UINT, wintypes.UINT, ctypes.c_void_p, wintypes.LPWSTR, ctypes.c_int,
                                    wintypes.UINT, ctypes.c_void_p]
    _user32.ToUnicodeEx.restype = ctypes.c_int
    _kernel32.GetCurrentThreadId.restype = wintypes.DWORD


def nome_tecla(vk: int) -> str:
    """Nome curto de uma tecla (código virtual do Windows), do jeito que aparece no teclado."""
    if 0x41 <= vk <= 0x5A or 0x30 <= vk <= 0x39:
        return chr(vk)
    if 0x60 <= vk <= 0x69:
        return f"Num {vk - 0x60}"
    if 0x70 <= vk <= 0x87:
        return f"F{vk - 0x6F}"
    if vk in _NOMES_TECLAS:
        return _NOMES_TECLAS[vk]
    if WINDOWS:
        car = _user32.MapVirtualKeyW(vk, 2) & 0xFFFF  # MAPVK_VK_TO_CHAR: o caractere desta tecla no teclado atual
        if car and chr(car).isprintable() and not chr(car).isspace():
            return chr(car).upper()
    return _OEM_PADRAO.get(vk, _t("Tecla {vk:#04x}", vk=vk))


def texto_atalho(mods: int, vk: int) -> str:
    """'Ctrl + Alt + A'. Sem tecla final (só modificadores apertados) termina em '…'."""
    partes = [n for bit, n in ((MOD_CONTROL, "Ctrl"), (MOD_ALT, "Alt"), (MOD_SHIFT, "Shift"), (MOD_WIN, "Win"))
              if mods & bit]
    partes.append(nome_tecla(vk) if vk else "…")
    return " + ".join(partes)


def problema_teclas(mods: int, vk: int) -> str:
    """Por que esta combinação não serve como atalho ('' se serve)."""
    if not vk:
        return _t("Faltam as teclas")
    if not mods & (MOD_CONTROL | MOD_ALT | MOD_WIN) and vk not in VK_LIVRES:
        return _t("Use Ctrl, Alt ou Win junto")
    return ""


def caractere_altgr(mods: int, vk: int) -> str:
    """No teclado brasileiro (ABNT2) Ctrl + Alt é o mesmo que AltGr: Ctrl + Alt + Q digita '/', Ctrl + Alt + E digita '°'...
    Devolve o caractere que a combinação digita no teclado atual ('' se não digita nada)."""
    if not WINDOWS or not vk or mods & MOD_WIN or (mods & (MOD_CONTROL | MOD_ALT)) != (MOD_CONTROL | MOD_ALT):
        return ""
    estado = (ctypes.c_ubyte * 256)()
    estado[0x11] = estado[0x12] = 0x80  # Ctrl e Alt apertados
    if mods & MOD_SHIFT:
        estado[0x10] = 0x80
    tid = _user32.GetWindowThreadProcessId(_user32.GetForegroundWindow(), None)
    layout = _user32.GetKeyboardLayout(tid)
    buf = ctypes.create_unicode_buffer(8)
    # flag 4: não mexe no estado do teclado (acentos pendentes) - Windows 10 1607 em diante
    n = _user32.ToUnicodeEx(vk, _user32.MapVirtualKeyW(vk, 0), ctypes.byref(estado), buf, 8, 4, layout)
    car = buf.value[:abs(n)] if n else ""
    return car if car and car.isprintable() and not car.isspace() else ""


def modificadores_apertados() -> int:
    """Quais modificadores estão apertados agora (perguntando ao Windows; o Qt confunde AltGr e Win)."""
    if not WINDOWS:
        return 0
    m = 0
    for vk, bit in ((0x11, MOD_CONTROL), (0x12, MOD_ALT), (0x10, MOD_SHIFT), (0x5B, MOD_WIN), (0x5C, MOD_WIN)):
        if _user32.GetKeyState(vk) & 0x8000:
            m |= bit
    return m


# ----------------------------------------------------------------------------------------------------------------------
# Associações (atalho -> programa) e configuração
# ----------------------------------------------------------------------------------------------------------------------
def pasta_config() -> Path:
    if os.environ.get("ETERNALATALHOS_PASTA"):
        return Path(os.environ["ETERNALATALHOS_PASTA"])
    base = os.environ.get("APPDATA") or str(Path.home() / ".config")
    return Path(base) / NOME


def nova_associacao() -> dict:
    return {"id": uuid.uuid4().hex[:12], "mods": 0, "vk": 0, "programa": "", "argumentos": ""}


def carregar_config() -> tuple[dict, str]:
    """Lê atalhos.json. Devolve (config, aviso). Arquivo estragado é guardado como .quebrado e começa do zero."""
    arq = pasta_config() / "atalhos.json"
    vazia = {"atalhos": [], "avisou_bandeja": False, "ultima_pasta": ""}
    if not arq.exists():
        return vazia, ""
    try:
        with open(arq, encoding="utf-8") as f:
            dados = json.load(f)
        atalhos = []
        for a in dados.get("atalhos", []):
            b = nova_associacao()
            b.update({k: a[k] for k in b if k in a})
            b["mods"], b["vk"] = int(b["mods"]) & 0xF, int(b["vk"]) & 0xFF
            atalhos.append(b)
        return {**vazia, **dados, "atalhos": atalhos}, ""
    except (OSError, ValueError, TypeError, AttributeError) as e:
        quebrado = arq.with_suffix(".json.quebrado")
        try:
            os.replace(arq, quebrado)
        except OSError:
            pass
        return vazia, _t("O arquivo de atalhos estava estragado e foi guardado como {name}.\n({e})", name=quebrado.name, e=e)


def salvar_config(config: dict) -> None:
    """Grava num arquivo temporário e só depois troca, para nunca deixar o atalhos.json pela metade."""
    pasta = pasta_config()
    pasta.mkdir(parents=True, exist_ok=True)
    tmp = pasta / "atalhos.json.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)
    os.replace(tmp, pasta / "atalhos.json")


def caminho_programa(a: dict) -> str:
    return os.path.expandvars(a.get("programa", "").strip().strip('"'))


def nome_programa(a: dict) -> str:
    """Nome curto para a lista: 'vlc' para C:\\...\\vlc.exe, o endereço inteiro para sites."""
    p = caminho_programa(a)
    if not p:
        return _t("(nenhum)")
    if "://" in p or not os.path.isabs(p):
        return p
    nome = os.path.basename(p.rstrip("\\/")) or p
    raiz, ext = os.path.splitext(nome)
    return raiz if ext.lower() in (".exe", ".lnk", ".bat", ".cmd", ".url", ".com") else nome


def problemas(lista: list[dict]) -> dict[str, str]:
    """id -> o que falta em cada associação ('' quando está tudo certo)."""
    vistos: dict[tuple[int, int], str] = {}
    saida = {}
    for a in lista:
        p = problema_teclas(a["mods"], a["vk"])
        if not p and eh_do_windows(a) and a["mods"] & MOD_WIN:
            p = _t("Atalho do Windows não aceita Win")
        if not p and not caminho_programa(a):
            p = _t("Falta o programa")
        if not p:
            chave = (a["mods"], a["vk"])
            if chave in vistos:
                p = _t("Repetido")
                saida[vistos[chave]] = saida[vistos[chave]] or _t("Repetido")
            vistos[chave] = a["id"]
        saida[a["id"]] = p
    return saida


def abrir_programa(a: dict) -> None:
    """Abre o programa como se fosse com dois cliques. Levanta exceção com a explicação se não der."""
    prog = caminho_programa(a)
    args = a.get("argumentos", "").strip()
    if not prog:
        raise ValueError(_t("Nenhum programa escolhido para este atalho."))
    url = "://" in prog
    if not url and os.path.isabs(prog) and not os.path.exists(prog):
        raise FileNotFoundError(_t("Não achei o programa:\n{prog}", prog=prog))
    pasta = None if url or not os.path.isabs(prog) or os.path.isdir(prog) else os.path.dirname(prog)
    if WINDOWS:
        os.startfile(prog, "open", args, pasta)  # mesma coisa que dois cliques (exe, lnk, pasta, site...)
    else:
        subprocess.Popen(["xdg-open", prog])


# ----------------------------------------------------------------------------------------------------------------------
# Teclas de atalho dos atalhos .lnk do Windows (Propriedades ▸ "Tecla de atalho")
# ----------------------------------------------------------------------------------------------------------------------
# O Explorer registra sozinho a tecla de todo atalho .lnk que está na Área de Trabalho ou no Menu Iniciar (é assim que
# o Ctrl + Alt + E abre o EternalTools). Essas teclas não aparecem em lugar nenhum do Windows; aqui elas entram na lista.
# A tecla fica no cabeçalho do .lnk (formato MS-SHLLINK), no campo HotKey (2 bytes no deslocamento 0x40):
# byte baixo = tecla (código virtual), byte alto = HOTKEYF_SHIFT 1, HOTKEYF_CONTROL 2, HOTKEYF_ALT 4.
LNK_CLSID = bytes.fromhex("0114020000000000c000000000000046")  # {00021401-0000-0000-C000-000000000046}
_HK_PARA_MOD = ((0x1, MOD_SHIFT), (0x2, MOD_CONTROL), (0x4, MOD_ALT))

# Pastas onde o Explorer procura (Known Folders): Área de Trabalho (só a raiz) e Menu Iniciar (com subpastas)
_PASTAS_CONHECIDAS = (("B4BFCC3A-DB2C-424C-B029-7FE99A87C641", False),  # Área de Trabalho
                      ("C4AA340D-F20F-4863-AFEF-F87EF2E6BA25", False),  # Área de Trabalho pública
                      ("625B53C3-AB48-4EC1-BA1F-A1EF4146FC19", True),  # Menu Iniciar
                      ("A4115719-D62E-491D-AA7C-E74B8BE3B067", True))  # Menu Iniciar de todos os usuários


def _pasta_conhecida(guid: str) -> str | None:
    """Caminho de uma pasta do Windows (segue a Área de Trabalho do OneDrive, se for o caso)."""
    class GUID(ctypes.Structure):
        _fields_ = [("Data1", ctypes.c_ulong), ("Data2", ctypes.c_ushort), ("Data3", ctypes.c_ushort),
                    ("Data4", ctypes.c_ubyte * 8)]
    g = GUID.from_buffer_copy(uuid.UUID(guid).bytes_le)
    caminho = ctypes.c_wchar_p()
    shell32, ole32 = ctypes.windll.shell32, ctypes.windll.ole32
    shell32.SHGetKnownFolderPath.argtypes = [ctypes.POINTER(GUID), ctypes.c_ulong, ctypes.c_void_p,
                                             ctypes.POINTER(ctypes.c_wchar_p)]
    shell32.SHGetKnownFolderPath.restype = ctypes.c_long
    ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    if shell32.SHGetKnownFolderPath(ctypes.byref(g), 0, None, ctypes.byref(caminho)) != 0:
        return None
    try:
        return caminho.value
    finally:
        ole32.CoTaskMemFree(ctypes.cast(caminho, ctypes.c_void_p))


def pastas_de_atalhos() -> list[tuple[Path, bool]]:
    """(pasta, olhar subpastas) onde ficam os .lnk cuja tecla o Windows obedece."""
    if os.environ.get("ETERNALATALHOS_PASTAS_LNK"):  # testes
        return [(Path(p), True) for p in os.environ["ETERNALATALHOS_PASTAS_LNK"].split(os.pathsep) if p]
    if not WINDOWS:
        return []
    saida = []
    for guid, subpastas in _PASTAS_CONHECIDAS:
        try:
            p = _pasta_conhecida(guid)
        except OSError:
            p = None
        if p and os.path.isdir(p):
            saida.append((Path(p), subpastas))
    return saida


def ler_tecla_lnk(caminho: str | Path) -> tuple[int, int] | None:
    """(mods, vk) da tecla de atalho do .lnk; None se não é um .lnk válido. (0, 0) = sem tecla."""
    try:
        with open(caminho, "rb") as f:
            cab = f.read(0x4C)
    except OSError:
        return None
    if len(cab) < 0x4C or cab[:4] != b"\x4c\x00\x00\x00" or cab[4:20] != LNK_CLSID:
        return None
    vk, hk = cab[0x40], cab[0x41]
    return sum(m for bit, m in _HK_PARA_MOD if hk & bit), vk


def gravar_tecla_lnk(caminho: str | Path, mods: int, vk: int) -> None:
    """Troca (ou apaga, com vk = 0) a tecla de atalho do .lnk. Só mexe nesses 2 bytes."""
    if ler_tecla_lnk(caminho) is None:
        raise ValueError(_t("Não parece um atalho do Windows:\n{caminho}", caminho=caminho))
    hk = sum(bit for bit, m in _HK_PARA_MOD if mods & m) if vk else 0
    with open(caminho, "r+b") as f:
        f.seek(0x40)
        f.write(bytes([vk & 0xFF if vk else 0, hk]))
    if WINDOWS:  # avisa o Explorer que o atalho mudou
        shell32 = ctypes.windll.shell32
        shell32.SHChangeNotify.argtypes = [ctypes.c_long, ctypes.c_uint, ctypes.c_wchar_p, ctypes.c_void_p]
        shell32.SHChangeNotify(0x00002000, 0x0005, str(caminho), None)  # SHCNE_UPDATEITEM, SHCNF_PATHW


def escanear_atalhos_windows(limite: int = 20000) -> list[dict]:
    """Todos os .lnk da Área de Trabalho e do Menu Iniciar que têm tecla de atalho, como associações tipo 'windows'."""
    vistos, saida, contados = set(), [], 0
    for pasta, subpastas in pastas_de_atalhos():
        andar = os.walk(pasta, onerror=lambda _e: None) if subpastas else [(str(pasta), [], os.listdir(pasta))]
        for raiz, _dirs, arquivos in andar:
            for nome in arquivos:
                if not nome.lower().endswith(".lnk"):
                    continue
                contados += 1
                if contados > limite:
                    return saida
                caminho = os.path.join(raiz, nome)
                chave = os.path.normcase(os.path.abspath(caminho))
                if chave in vistos:
                    continue
                vistos.add(chave)
                tecla = ler_tecla_lnk(caminho)
                if tecla and tecla[1]:
                    saida.append({"id": "lnk:" + chave, "tipo": "windows", "lnk": caminho, "mods": tecla[0],
                                  "vk": tecla[1], "programa": caminho, "argumentos": ""})
    saida.sort(key=lambda a: os.path.basename(a["lnk"]).lower())
    return saida


def eh_do_windows(a: dict) -> bool:
    return a.get("tipo") == "windows"


def combinacao_livre(mods: int, vk: int) -> bool | None:
    """Testa se ninguém está usando a combinação (registra e solta na hora). None fora do Windows."""
    if not WINDOWS:
        return None
    if _user32.RegisterHotKey(None, 0xBFF0, mods | MOD_NOREPEAT, vk):
        _user32.UnregisterHotKey(None, 0xBFF0)
        return True
    return False


def reiniciar_explorer() -> None:
    """Fecha e abre de novo o Explorer (Área de Trabalho e barra de tarefas): é quando ele relê as teclas dos .lnk."""
    sem_janela = 0x08000000  # CREATE_NO_WINDOW
    subprocess.run(["taskkill", "/f", "/im", "explorer.exe"], capture_output=True, creationflags=sem_janela)
    subprocess.Popen([os.path.join(os.environ.get("WINDIR", r"C:\Windows"), "explorer.exe")])


# Abrir junto com o Windows (chave Run do usuário)
CHAVE_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"


def comando_inicio() -> str:
    if getattr(sys, "frozen", False):
        return f'"{sys.executable}" --bandeja'
    py = Path(sys.executable)
    if py.with_name("pythonw.exe").exists():
        py = py.with_name("pythonw.exe")  # sem janela preta
    return f'"{py}" "{Path(__file__).resolve()}" --bandeja'


def inicia_com_windows() -> bool:
    if not WINDOWS:
        return False
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_RUN) as k:
            winreg.QueryValueEx(k, NOME)
        return True
    except OSError:
        return False


def definir_inicio_com_windows(ligar: bool) -> None:
    if not WINDOWS:
        return
    import winreg
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, CHAVE_RUN, 0, winreg.KEY_SET_VALUE) as k:
        if ligar:
            winreg.SetValueEx(k, NOME, 0, winreg.REG_SZ, comando_inicio())
        else:
            try:
                winreg.DeleteValue(k, NOME)
            except FileNotFoundError:
                pass


# ----------------------------------------------------------------------------------------------------------------------
# Ouvinte dos atalhos (thread com fila de mensagens do Windows)
# ----------------------------------------------------------------------------------------------------------------------
class OuvinteAtalhos(QThread):
    """Registra os atalhos no Windows e avisa (sinal acionado) quando um deles é apertado.
    Os atalhos ficam presos a esta thread: para mudar, para-se esta e liga-se outra."""
    registrados = Signal(dict)  # id -> "" (ligado) ou o motivo de não ter ligado
    acionado = Signal(str)  # id da associação

    def __init__(self, lista: list[dict]):
        super().__init__()
        self._lista = [(a["id"], a["mods"], a["vk"]) for a in lista]
        self._tid = 0
        self._pronta = threading.Event()

    def run(self):
        if not WINDOWS:
            self._pronta.set()
            self.registrados.emit({aid: _t("Só funciona no Windows") for aid, _, _ in self._lista})
            return
        msg = wintypes.MSG()
        _user32.PeekMessageW(ctypes.byref(msg), None, 0, 0, 0)  # cria a fila de mensagens desta thread
        self._tid = _kernel32.GetCurrentThreadId()
        resultado, por_numero = {}, {}
        for n, (aid, mods, vk) in enumerate(self._lista, start=1):
            if _user32.RegisterHotKey(None, n, mods | MOD_NOREPEAT, vk):
                resultado[aid], por_numero[n] = "", aid
            else:
                erro = ctypes.get_last_error()
                resultado[aid] = _t("Em uso por outro programa") if erro == ERRO_JA_REGISTRADO else _t("Erro do Windows {erro}", erro=erro)
        self._pronta.set()
        self.registrados.emit(resultado)
        while _user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
            if msg.message == WM_HOTKEY and msg.wParam in por_numero:
                self.acionado.emit(por_numero[msg.wParam])
        for n in por_numero:
            _user32.UnregisterHotKey(None, n)

    def parar(self):
        if not self.isRunning():
            return
        self._pronta.wait(5)
        if WINDOWS and self._tid:
            _user32.PostThreadMessageW(self._tid, WM_QUIT, 0, 0)
        self.wait(5000)


# ----------------------------------------------------------------------------------------------------------------------
# Interface
# ----------------------------------------------------------------------------------------------------------------------
def desenhar_icone(tam: int = 64) -> QPixmap:
    """Uma tecla com um raio laranja (apertou, abriu)."""
    pm = QPixmap(tam, tam)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    s = tam / 64
    corpo = QPainterPath()
    corpo.addRoundedRect(QRectF(3 * s, 5 * s, 58 * s, 55 * s), 10 * s, 10 * s)
    p.fillPath(corpo, QColor("#3b4150"))
    topo = QPainterPath()
    topo.addRoundedRect(QRectF(9 * s, 8 * s, 46 * s, 42 * s), 7 * s, 7 * s)
    g = QLinearGradient(0, 8 * s, 0, 50 * s)
    g.setColorAt(0, QColor("#fbfbfb"))
    g.setColorAt(1, QColor("#d5d8de"))
    p.fillPath(topo, g)
    raio = QPolygonF([QPointF(x * s, y * s) for x, y in
                      ((36, 11), (20, 31), (30, 31), (25, 47), (43, 25), (33, 25), (39, 11))])
    p.setPen(QPen(QColor("#a84300"), 1.6 * s))
    p.setBrush(QColor("#f28c1e"))
    p.drawPolygon(raio)
    p.end()
    return pm


def icone_app() -> QIcon:
    ic = QIcon()
    for t in (16, 20, 24, 32, 48, 64, 128, 256):
        ic.addPixmap(desenhar_icone(t))
    return ic


# ---------- textos minimos (igual em todos os apps EternalTools): rotulo curto na tela, detalhe no hover
def ui_dica(texto):
    """Tooltip que quebra linha: o Qt so quebra texto rico."""
    t = texto or ""
    if not t or re.search(r"<(b|br|i|span|p|h\d|a|div|qt|table)\b", t):
        return t
    return "<qt>%s</qt>" % html.escape(t, quote=False).replace("\n", "<br>")


def ui_curto(w, texto, detalhe=""):
    """Texto curto no widget; o texto completo vai para o hover e para o leitor de tela."""
    (w.setTitle if hasattr(w, "setTitle") else w.setText)(texto)
    w.setToolTip(ui_dica(detalhe))
    w.setAccessibleName(re.sub(r"<[^>]+>", " ", detalhe).strip() if detalhe else "")
    return w


def ui_rotulo(texto, detalhe=""):
    """Rotulo de formulario (QLabel) curto, com o completo no hover."""
    return ui_curto(QLabel(), texto, detalhe)


def ui_opcao(cb, texto, dado=None, detalhe=""):
    """Item curto num QComboBox, com o completo no hover do item."""
    cb.addItem(texto, dado)
    if detalhe:
        cb.setItemData(cb.count() - 1, ui_dica(detalhe), Qt.ItemDataRole.ToolTipRole)


def ui_info(detalhe):
    """O lugar de um paragrafo de explicacao: so um "i" com o texto no hover."""
    lb = ui_curto(QLabel(), "ⓘ", detalhe)
    lb.setStyleSheet("color:#9aa0b4;")
    return lb


class CampoTeclas(QLineEdit):
    """Campo onde se aperta a combinação. Backspace, Delete ou Esc (sozinhos) apagam."""
    mudou = Signal(int, int)  # mods, vk
    foco = Signal(bool)  # ganhou/perdeu o foco (os atalhos param enquanto se grava um novo)

    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setPlaceholderText(_t("aperte as teclas"))
        self.mods = self.vk = 0

    def definir(self, mods: int, vk: int):
        self.mods, self.vk = mods, vk
        self.setText(texto_atalho(mods, vk) if vk else "")

    def _vk(self, e) -> int:
        if WINDOWS and e.nativeVirtualKey():
            return e.nativeVirtualKey()
        k = e.key()  # fora do Windows (testes): letras, números e F1-F24
        if ord("A") <= k <= ord("Z") or ord("0") <= k <= ord("9"):
            return k
        if Qt.Key.Key_F1.value <= k <= Qt.Key.Key_F24.value:
            return 0x70 + k - Qt.Key.Key_F1.value
        mods = {Qt.Key.Key_Control.value: 0x11, Qt.Key.Key_Alt.value: 0x12, Qt.Key.Key_Shift.value: 0x10,
                Qt.Key.Key_Meta.value: 0x5B, Qt.Key.Key_Backspace.value: 0x08, Qt.Key.Key_Escape.value: 0x1B}
        return mods.get(k, 0)

    def _mods(self, e) -> int:
        if WINDOWS:
            return modificadores_apertados()
        m, q = 0, e.modifiers()
        for flag, bit in ((Qt.ControlModifier, MOD_CONTROL), (Qt.AltModifier, MOD_ALT),
                          (Qt.ShiftModifier, MOD_SHIFT), (Qt.MetaModifier, MOD_WIN)):
            if q & flag:
                m |= bit
        return m

    def event(self, e):
        t = e.type()
        if t == QEvent.ShortcutOverride:  # não deixa Ctrl+Tab etc. irem para a janela
            e.accept()
            return True
        if t == QEvent.KeyPress:
            vk, mods = self._vk(e), self._mods(e)
            if vk in VK_MODIFICADORES or not vk:
                if mods:
                    self.setText(texto_atalho(mods, 0))  # mostra "Ctrl + Alt + …" enquanto aperta
            elif not mods and vk in (0x08, 0x2E, 0x1B):
                self.definir(0, 0)
                self.mudou.emit(0, 0)
            else:
                self.definir(mods, vk)
                self.mudou.emit(mods, vk)
            return True
        if t == QEvent.KeyRelease:
            self.setText(texto_atalho(self.mods, self.vk) if self.vk else "")
            return True
        if t == QEvent.FocusIn:
            self.foco.emit(True)
        elif t == QEvent.FocusOut:
            self.setText(texto_atalho(self.mods, self.vk) if self.vk else "")
            self.foco.emit(False)
        return super().event(e)


CORES_SITUACAO = {_t("Ligado"): "#1a7f37", _t("Do Windows"): "#1f5fa8", _t("Pausado"): "#777777",
                  _t("Falta aplicar"): "#777777"}


class Janela(QWidget):
    def __init__(self, config: dict, aviso_config: str = ""):
        super().__init__()
        self.config = config
        # o que está valendo: as associações do EternalAtalhos + as teclas dos atalhos .lnk do Windows
        self.salvos: list[dict] = copy.deepcopy(config["atalhos"]) + escanear_atalhos_windows()
        self.edicao: list[dict] = copy.deepcopy(self.salvos)  # o que está na tela (vale depois do Aplicar)
        self.situacao: dict[str, str] = {}
        self.ouvinte: OuvinteAtalhos | None = None
        self.pausado = False  # pelo menu da bandeja
        self.gravando = False  # campo de teclas com foco
        self._carregando = False

        self.setWindowTitle(NOME)
        self.setWindowIcon(icone_app())
        self.setAcceptDrops(True)
        self.resize(450, 620)

        abas = QTabWidget()
        abas.addTab(self._aba_atalhos(), _t("Atalhos"))
        abas.addTab(self._aba_opcoes(), _t("Opções"))

        self.b_ok, self.b_cancelar, self.b_aplicar = QPushButton("OK"), QPushButton(_t("Cancelar")), QPushButton(_t("Aplicar"))
        self.b_ok.setDefault(True)
        self.b_ok.clicked.connect(self.ok)
        self.b_cancelar.clicked.connect(self.cancelar)
        self.b_aplicar.clicked.connect(self.aplicar)
        rodape = QHBoxLayout()
        rodape.addStretch()
        for b in (self.b_ok, self.b_cancelar, self.b_aplicar):
            b.setMinimumWidth(80)
            rodape.addWidget(b)

        raiz = QVBoxLayout(self)
        raiz.addWidget(abas)
        raiz.addLayout(rodape)

        self._bandeja()
        self.atualizar_lista()
        self.religar()
        if aviso_config:
            QMessageBox.warning(self, NOME, aviso_config)

    # ---- montagem -----------------------------------------------------------------------------------------------
    def _aba_atalhos(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)

        grupo = QGroupBox(_t("Associações"))
        g = QVBoxLayout(grupo)
        self.lista = QTreeWidget()
        self.lista.setHeaderLabels([_t("Teclas"), _t("Abre"), _t("Situação")])
        self.lista.setRootIsDecorated(False)
        self.lista.setUniformRowHeights(True)
        self.lista.setSelectionMode(QAbstractItemView.SingleSelection)
        h = self.lista.header()
        h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        h.setSectionResizeMode(1, QHeaderView.Stretch)
        h.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.lista.currentItemChanged.connect(self.selecionou)
        self.lista.itemDoubleClicked.connect(lambda *_: self.testar())
        g.addWidget(self.lista)
        botoes = QHBoxLayout()
        self.b_nova, self.b_remover, self.b_testar = QPushButton(_t("Nova")), QPushButton(_t("Remover")), QPushButton(_t("Testar"))
        self.b_nova.clicked.connect(self.nova)
        self.b_remover.clicked.connect(self.remover)
        self.b_testar.clicked.connect(self.testar)
        for b in (self.b_nova, self.b_remover, self.b_testar):
            botoes.addWidget(b)
        botoes.addStretch()
        botoes.addWidget(ui_info(
            _t("Clique em Nova, depois no campo Teclas, e aperte a combinação (por exemplo Ctrl + Alt + A). "
            "Escolha o programa. Backspace apaga as teclas. Também dá para arrastar um programa para cá.\n\n"
            "“Do Windows” = tecla gravada num atalho da Área de Trabalho ou do Menu Iniciar. Dá para trocar ou "
            "remover.\n\n"
            "As mudanças valem depois de OK ou Aplicar. Fechando a janela, o EternalAtalhos continua ligado perto "
            "do relógio.")))
        g.addLayout(botoes)
        lay.addWidget(grupo, 1)

        form = QFormLayout()
        form.setContentsMargins(8, 6, 8, 0)
        self.campo_teclas = CampoTeclas()
        self.campo_teclas.mudou.connect(self.teclas_mudaram)
        self.campo_teclas.foco.connect(self.gravando_teclas)
        form.addRow(_t("&Teclas:"), self.campo_teclas)
        self.aviso = QLabel()
        self.aviso.setWordWrap(True)
        self.aviso.setStyleSheet("color: #b35900;")
        self.aviso.hide()
        form.addRow("", self.aviso)
        linha = QHBoxLayout()
        self.campo_programa = QLineEdit()
        self.campo_programa.setPlaceholderText(_t("programa, pasta ou site"))
        self.campo_programa.textEdited.connect(lambda t: self.campo_editado("programa", t))
        procurar = QToolButton()
        procurar.setText("…")
        procurar.setToolTip(_t("Procurar o programa"))
        procurar.clicked.connect(self.procurar)
        linha.addWidget(self.campo_programa)
        linha.addWidget(procurar)
        rotulo = QLabel(_t("&Programa:"))
        rotulo.setBuddy(self.campo_programa)
        form.addRow(rotulo, linha)
        self.campo_args = QLineEdit()
        self.campo_args.setPlaceholderText(_t("(opcional)"))
        self.campo_args.textEdited.connect(lambda t: self.campo_editado("argumentos", t))
        form.addRow(_t("&Argumentos:"), self.campo_args)
        for campo in (self.campo_programa, self.campo_args):
            campo.setAcceptDrops(False)  # arquivo arrastado vai para a janela (que põe o caminho certo)
        self.b_procurar = procurar
        self.dica_windows = ui_curto(QLabel(""), _t("ⓘ Do Windows"), _t("Atalho do Windows: a tecla fica gravada no próprio atalho (.lnk) e funciona "
                                   "mesmo com o EternalAtalhos desligado. Remover só apaga a tecla, não o atalho."))
        self.dica_windows.setWordWrap(True)
        self.dica_windows.setStyleSheet("color: #1f5fa8;")
        self.dica_windows.hide()
        form.addRow("", self.dica_windows)
        lay.addLayout(form)

        return w

    def _aba_opcoes(self) -> QWidget:
        w = QWidget()
        lay = QVBoxLayout(w)
        g1 = ui_curto(QGroupBox(""), _t("Início"), _t("Ao ligar o computador"))
        l1 = QVBoxLayout(g1)
        self.chk_inicio = ui_curto(QCheckBox(""), _t("Abrir com o Windows"), _t("Abrir o EternalAtalhos junto com o Windows\n(escondido, perto do relógio)"))
        self.chk_inicio.setChecked(inicia_com_windows())
        self.chk_inicio.setEnabled(WINDOWS)
        self.chk_inicio.toggled.connect(self.mudou_inicio)
        l1.addWidget(self.chk_inicio)
        lay.addWidget(g1)

        g2 = ui_curto(QGroupBox(""), _t("Arquivo"), _t("Onde ficam as associações"))
        l2 = QVBoxLayout(g2)
        caminho = ui_curto(QLabel(), "atalhos.json", str(pasta_config() / "atalhos.json"))
        caminho.setWordWrap(True)
        caminho.setTextInteractionFlags(Qt.TextSelectableByMouse)
        l2.addWidget(caminho)
        b = ui_curto(QPushButton(""), _t("Pasta"), _t("Abrir a pasta"))
        b.clicked.connect(self.abrir_pasta_config)
        l2.addWidget(b, 0, Qt.AlignLeft)
        lay.addWidget(g2)

        g3 = QGroupBox(_t("Desligar"))
        l3 = QVBoxLayout(g3)
        sair = ui_curto(QPushButton(""), _t("Desligar e sair"), _t("Desligar os atalhos e sair"))
        sair.setToolTip(_t("Os atalhos só funcionam com o EternalAtalhos ligado."))
        sair.clicked.connect(self.sair)
        l3.addWidget(sair, 0, Qt.AlignLeft)
        lay.addWidget(g3)

        g4 = QGroupBox("Idioma / Language")
        l4 = QVBoxLayout(g4)
        l4.addWidget(self._seletor_de_idioma(), 0, Qt.AlignLeft)
        lay.addWidget(g4)
        lay.addStretch()
        sobre = QLabel(f"{NOME} {VERSAO}")
        sobre.setStyleSheet("color: #777;")
        lay.addWidget(sobre)
        return w

    def _seletor_de_idioma(self):
        """A caixa do idioma. O EternalAtalhos não fecha com a janela (fica perto do relógio): ele sai de verdade e a
        main() o abre de novo, já com o canal de "só um por vez" solto."""
        caixa = QComboBox()
        for codigo, nome in idioma.IDIOMAS:
            caixa.addItem(nome, codigo)
        caixa.setCurrentIndex(idioma.CODIGOS.index(idioma.atual()))
        caixa.setAccessibleName("Idioma / Language")

        def fechar():
            if self.edicao != self.salvos:
                r = QMessageBox.question(self, NOME, _t("Aplicar as mudanças antes de fechar?"),
                                         QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
                if r == QMessageBox.Cancel or (r == QMessageBox.Yes and not self.aplicar()):
                    return
            self.reabrir_ao_sair = True
            self.sair()
        caixa.activated.connect(lambda i: idioma.trocar(self, caixa.itemData(i), fechar=fechar)
                                if caixa.itemData(i) != (idioma.escolhido() or idioma.atual()) else None)
        return caixa

    def _bandeja(self):
        self.bandeja = QSystemTrayIcon(icone_app(), self)
        menu = QMenu()
        abrir = QAction(_t("Abrir o EternalAtalhos"), menu)
        abrir.triggered.connect(self.mostrar)
        f = abrir.font()
        f.setBold(True)
        abrir.setFont(f)
        self.acao_pausar = QAction(_t("Pausar os atalhos"), menu, checkable=True)
        self.acao_pausar.toggled.connect(self.pausar)
        sair = QAction(_t("Sair"), menu)
        sair.triggered.connect(self.sair)
        menu.addAction(abrir)
        menu.addAction(self.acao_pausar)
        menu.addSeparator()
        menu.addAction(sair)
        self._menu_bandeja = menu  # guarda referência (senão o Python apaga o menu)
        self.bandeja.setContextMenu(menu)
        self.bandeja.activated.connect(
            lambda motivo: self.mostrar() if motivo in (QSystemTrayIcon.Trigger, QSystemTrayIcon.DoubleClick) else None)
        self.bandeja.show()

    # ---- lista --------------------------------------------------------------------------------------------------
    def _situacao(self, a: dict, probs: dict[str, str], salvos: dict[str, dict]) -> str:
        if probs.get(a["id"]):
            return probs[a["id"]]
        if salvos.get(a["id"]) != a:
            return _t("Falta aplicar")
        if eh_do_windows(a):
            car = caractere_altgr(a["mods"], a["vk"])
            return _t("Do Windows (sem “{car}”)", car=car) if car else _t("Do Windows")
        if self.pausado:
            return _t("Pausado")
        prog = caminho_programa(a)
        if os.path.isabs(prog) and "://" not in prog and not os.path.exists(prog):
            return _t("Programa não encontrado")
        s = self.situacao.get(a["id"])
        if s is None:
            return ""
        if s == "":
            car = caractere_altgr(a["mods"], a["vk"])
            return _t("Ligado (sem “{car}”)", car=car) if car else _t("Ligado")
        return s

    def atualizar_lista(self):
        probs = problemas(self.edicao)
        salvos = {a["id"]: a for a in self.salvos}
        atual = self.lista.currentIndex().row()
        self._carregando = True
        self.lista.clear()
        for a in self.edicao:
            sit = self._situacao(a, probs, salvos)
            item = QTreeWidgetItem([texto_atalho(a["mods"], a["vk"]) if a["vk"] else _t("(sem teclas)"),
                                    nome_programa(a), sit])
            item.setToolTip(1, caminho_programa(a))
            item.setToolTip(2, sit)
            item.setForeground(2, QColor(CORES_SITUACAO.get(sit.split(" (")[0], "#c0392b")))
            self.lista.addTopLevelItem(item)
        self._carregando = False
        if self.edicao:
            self.lista.setCurrentItem(self.lista.topLevelItem(min(max(atual, 0), len(self.edicao) - 1)))
        self.selecionou()
        self.b_aplicar.setEnabled(self.edicao != self.salvos)
        self._dica_bandeja()

    def _dica_bandeja(self):
        ligados = sum(1 for s in self.situacao.values() if s == "")
        self.bandeja.setToolTip(_t("{NOME} — pausado", NOME=NOME) if self.pausado else _t("{NOME} — {ligados} atalho(s) ligado(s)", NOME=NOME, ligados=ligados))

    def _linha(self) -> int:
        i = self.lista.currentIndex().row()
        return i if 0 <= i < len(self.edicao) else -1

    def _atualizar_linha(self, i: int):
        """Atualiza só a linha i (sem refazer a lista, para não tirar o foco do campo que está sendo digitado)."""
        probs = problemas(self.edicao)
        salvos = {a["id"]: a for a in self.salvos}
        for j, a in enumerate(self.edicao):  # a situação de outras linhas pode mudar (ex.: "Repetido")
            item = self.lista.topLevelItem(j)
            sit = self._situacao(a, probs, salvos)
            if j == i:
                item.setText(0, texto_atalho(a["mods"], a["vk"]) if a["vk"] else _t("(sem teclas)"))
                item.setText(1, nome_programa(a))
                item.setToolTip(1, caminho_programa(a))
            item.setText(2, sit)
            item.setToolTip(2, sit)
            item.setForeground(2, QColor(CORES_SITUACAO.get(sit.split(" (")[0], "#c0392b")))
        self.b_aplicar.setEnabled(self.edicao != self.salvos)
        self._mostrar_aviso()

    def selecionou(self, *_):
        if self._carregando:
            return
        i = self._linha()
        a = self.edicao[i] if i >= 0 else nova_associacao()
        windows = eh_do_windows(a)
        self.campo_teclas.setEnabled(i >= 0)
        self.campo_programa.setEnabled(i >= 0)
        self.campo_programa.setReadOnly(windows)  # o atalho do Windows é o próprio .lnk
        self.b_procurar.setEnabled(i >= 0 and not windows)
        self.campo_args.setEnabled(i >= 0 and not windows)
        self.dica_windows.setVisible(windows)
        self.b_remover.setEnabled(i >= 0)
        self.b_remover.setText(_t("Remover tecla") if windows else _t("Remover"))
        self.b_testar.setEnabled(i >= 0)
        self.campo_teclas.definir(a["mods"], a["vk"])
        self.campo_programa.setText(a["programa"])
        self.campo_args.setText(a["argumentos"])
        self._mostrar_aviso()

    def _mostrar_aviso(self):
        i = self._linha()
        texto = curto = ""
        if i >= 0:
            a = self.edicao[i]
            p = problema_teclas(a["mods"], a["vk"])
            car = caractere_altgr(a["mods"], a["vk"])
            if a["vk"] and p:
                texto = p + _t(" (por exemplo Ctrl + Alt + A).")
                curto = "⚠ " + p
            elif car:
                texto = (_t("Atenção: no seu teclado {texto_atalho} é o AltGr, que digita "
                            "“{car}”. Com este atalho ligado você não vai conseguir digitar "
                            "“{car}”.", texto_atalho=texto_atalho(a['mods'], a['vk']), car=car))
                curto = _t("⚠ Bloqueia “{car}”", car=car)
        ui_curto(self.aviso, curto, texto)
        self.aviso.setVisible(bool(texto))

    # ---- edição -------------------------------------------------------------------------------------------------
    def nova(self):
        self.edicao.append(nova_associacao())
        self.atualizar_lista()
        self.lista.setCurrentItem(self.lista.topLevelItem(len(self.edicao) - 1))
        self.campo_teclas.setFocus()

    def remover(self):
        i = self._linha()
        if i >= 0:
            del self.edicao[i]
            self.atualizar_lista()

    def teclas_mudaram(self, mods: int, vk: int):
        i = self._linha()
        if i >= 0:
            self.edicao[i]["mods"], self.edicao[i]["vk"] = mods, vk
            self._atualizar_linha(i)

    def campo_editado(self, chave: str, texto: str):
        i = self._linha()
        if i >= 0:
            self.edicao[i][chave] = texto
            self._atualizar_linha(i)

    def procurar(self):
        i = self._linha()
        if i < 0:
            return
        inicio = os.path.dirname(caminho_programa(self.edicao[i])) or self.config.get("ultima_pasta") or \
            os.environ.get("ProgramFiles", str(Path.home()))
        arq, _ = QFileDialog.getOpenFileName(
            self, _t("Escolha o programa"), inicio,
            _t("Programas e atalhos (*.exe *.lnk *.bat *.cmd *.url);;Todos os arquivos (*.*)"),
            options=QFileDialog.Option.DontResolveSymlinks)  # mantém o .lnk (com os ajustes dele) em vez do programa
        if arq:
            self._definir_programa(i, arq)

    def _definir_programa(self, i: int, caminho: str):
        caminho = os.path.normpath(caminho)
        self.edicao[i]["programa"] = caminho
        self.config["ultima_pasta"] = os.path.dirname(caminho)
        self.campo_programa.setText(caminho)
        self._atualizar_linha(i)

    def testar(self):
        i = self._linha()
        if i >= 0:
            try:
                abrir_programa(self.edicao[i])
            except Exception as e:
                QMessageBox.warning(self, NOME, _t("Não consegui abrir.\n\n{e}", e=e))

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls() and any(u.isLocalFile() for u in e.mimeData().urls()):
            e.acceptProposedAction()

    def dropEvent(self, e):
        arquivos = [u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()]
        for n, arq in enumerate(arquivos):
            i = self._linha()
            # o primeiro vai para a associação selecionada se ela ainda não tem programa; os outros viram novas
            if n > 0 or i < 0 or self.edicao[i]["programa"].strip():
                self.edicao.append(nova_associacao())
                self.atualizar_lista()
                i = len(self.edicao) - 1
                self.lista.setCurrentItem(self.lista.topLevelItem(i))
            self._definir_programa(i, arq)
        self.campo_teclas.setFocus()

    # ---- aplicar / ok / cancelar --------------------------------------------------------------------------------
    def aplicar(self) -> bool:
        # linhas novas deixadas em branco somem sem reclamar
        self.edicao = [a for a in self.edicao
                       if eh_do_windows(a) or a["vk"] or a["mods"] or caminho_programa(a) or a["argumentos"]]
        probs = {aid: p for aid, p in problemas(self.edicao).items() if p}
        if probs:
            self.atualizar_lista()
            linhas = [f"• {texto_atalho(a['mods'], a['vk']) if a['vk'] else nome_programa(a)}: {probs[a['id']]}"
                      for a in self.edicao if a["id"] in probs]
            QMessageBox.warning(self, NOME, _t("Arrume estas associações antes:\n\n") + "\n".join(linhas))
            return False
        erros, mudados = self._gravar_lnks()
        proprios = [a for a in self.edicao if not eh_do_windows(a)]
        self.config["atalhos"] = copy.deepcopy(proprios)
        try:
            salvar_config(self.config)
        except OSError as e:
            QMessageBox.critical(self, NOME, _t("Não consegui salvar as associações.\n\n{e}", e=e))
            return False
        self.salvos = copy.deepcopy(proprios) + escanear_atalhos_windows()  # relê os .lnk como ficaram
        self.edicao = copy.deepcopy(self.salvos)
        self.religar()
        self.atualizar_lista()
        if erros:
            QMessageBox.warning(self, NOME, _t("Não consegui mudar estes atalhos do Windows:\n\n") + "\n\n".join(erros))
        if mudados:
            QTimer.singleShot(1500, lambda: self._conferir_explorer(mudados))
        return True

    def _gravar_lnks(self) -> tuple[list[str], list[dict]]:
        """Grava nos .lnk as teclas trocadas ou removidas. Devolve (erros, o que mudou)."""
        erros, mudados = [], []
        atuais = {a["id"]: a for a in self.edicao}
        for antes in (a for a in self.salvos if eh_do_windows(a)):
            depois = atuais.get(antes["id"])
            novo = (depois["mods"], depois["vk"]) if depois else (0, 0)
            if novo == (antes["mods"], antes["vk"]):
                continue
            nome = nome_programa(antes)
            try:
                gravar_tecla_lnk(antes["lnk"], *novo)
                mudados.append({"nome": nome, "antes": (antes["mods"], antes["vk"]), "depois": novo if novo[1] else None})
            except PermissionError:
                erros.append(_t("• {nome}: o Windows não deixou (atalho de todos os usuários). "
                                "Abra o EternalAtalhos como administrador ou mude pelas "
                                "Propriedades do atalho.\n  {lnk}", nome=nome, lnk=antes['lnk']))
            except (OSError, ValueError) as e:
                erros.append(f"• {nome}: {e}")
        return erros, mudados

    def _conferir_explorer(self, mudados: list[dict], ja_reiniciou: bool = False):
        """O Explorer às vezes só larga/pega a tecla nova de um .lnk quando reinicia. Confere e oferece reiniciar."""
        proprias = {(a["mods"], a["vk"]) for a in self.salvos if not eh_do_windows(a)}
        pendentes = []
        for m in mudados:
            antes, depois = m["antes"], m["depois"]
            if antes != depois and antes not in proprias and combinacao_livre(*antes) is False:
                pendentes.append(_t("• {texto_atalho} ainda abre “{nome}”", texto_atalho=texto_atalho(*antes), nome=m['nome']))
            if depois and combinacao_livre(*depois) is True:
                pendentes.append(_t("• {texto_atalho} ainda não abre “{nome}”", texto_atalho=texto_atalho(*depois), nome=m['nome']))
        if not pendentes:
            return
        if ja_reiniciou:
            QMessageBox.information(self, NOME, _t("O Windows ainda não pegou a mudança:\n\n") + "\n".join(pendentes) +
                                    _t("\n\nSaia da conta e entre de novo (ou reinicie o computador)."))
            return
        r = QMessageBox.question(
            self, NOME, _t("O Windows só relê as teclas dos atalhos quando o Explorer (Área de Trabalho e barra de "
            "tarefas) reinicia:\n\n") + "\n".join(pendentes) + _t("\n\nReiniciar o Explorer agora? A barra de tarefas "
            "some por alguns segundos e as janelas de pastas abertas fecham."))
        if r == QMessageBox.Yes:
            reiniciar_explorer()
            QTimer.singleShot(5000, lambda: (self.religar(), self._conferir_explorer(mudados, True)))

    def ok(self):
        if self.aplicar():
            self.esconder()

    def cancelar(self):
        self.edicao = copy.deepcopy(self.salvos)
        self.atualizar_lista()
        self.esconder()

    def closeEvent(self, e):
        e.ignore()
        if self.edicao != self.salvos:
            r = QMessageBox.question(self, NOME, _t("Aplicar as mudanças antes de fechar?"),
                                     QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
            if r == QMessageBox.Cancel or (r == QMessageBox.Yes and not self.aplicar()):
                return
            if r == QMessageBox.No:
                self.edicao = copy.deepcopy(self.salvos)
                self.atualizar_lista()
        self.esconder()

    def esconder(self):
        self.hide()
        if not self.config.get("avisou_bandeja"):
            self.bandeja.showMessage(NOME, _t("Continuo ligado aqui perto do relógio. Os atalhos continuam funcionando."),
                                     icone_app(), 5000)
            self.config["avisou_bandeja"] = True
            try:
                salvar_config({**self.config, "atalhos": [a for a in self.salvos if not eh_do_windows(a)]})
            except OSError:
                pass

    def mostrar(self):
        if self.edicao == self.salvos and not self.isVisible():  # atalhos .lnk podem ter mudado por fora
            self.salvos = [a for a in self.salvos if not eh_do_windows(a)] + escanear_atalhos_windows()
            self.edicao = copy.deepcopy(self.salvos)
            self.atualizar_lista()
        self.showNormal()
        self.raise_()
        self.activateWindow()

    # ---- atalhos ligados ----------------------------------------------------------------------------------------
    def religar(self):
        """Para o ouvinte atual e liga outro com o que está salvo (se não estiver pausado nem gravando teclas).
        Os atalhos do Windows (.lnk) ficam de fora: quem cuida deles é o próprio Explorer."""
        if self.ouvinte:
            self.ouvinte.parar()
            self.ouvinte = None
        proprios = [a for a in self.salvos if not eh_do_windows(a)]
        if not proprios:
            self.situacao = {}
        if self.pausado or self.gravando or not proprios:
            return
        self.ouvinte = OuvinteAtalhos(proprios)
        self.ouvinte.registrados.connect(self.foram_registrados)
        self.ouvinte.acionado.connect(self.acionado)
        self.ouvinte.start()

    def foram_registrados(self, resultado: dict):
        self.situacao = resultado
        if self.lista.topLevelItemCount() == len(self.edicao):
            self._atualizar_linha(-1)  # só a coluna Situação (não tira o foco de quem está digitando)
        else:
            self.atualizar_lista()
        self._dica_bandeja()

    def gravando_teclas(self, sim: bool):
        """Enquanto o campo Teclas tem foco os atalhos param; senão apertar um que já existe abriria o programa."""
        self.gravando = sim
        self.religar()

    def pausar(self, sim: bool):
        self.pausado = sim
        self.religar()
        self.atualizar_lista()

    def acionado(self, aid: str):
        a = next((x for x in self.salvos if x["id"] == aid), None)
        if a is None:
            return
        try:
            abrir_programa(a)
        except Exception as e:
            self.bandeja.showMessage(_t("{NOME}: não consegui abrir", NOME=NOME), str(e), QSystemTrayIcon.Warning, 6000)

    # ---- opções -------------------------------------------------------------------------------------------------
    def mudou_inicio(self, ligar: bool):
        try:
            definir_inicio_com_windows(ligar)
        except OSError as e:
            QMessageBox.warning(self, NOME, _t("Não consegui mudar esta opção.\n\n{e}", e=e))
            self.chk_inicio.blockSignals(True)
            self.chk_inicio.setChecked(inicia_com_windows())
            self.chk_inicio.blockSignals(False)

    def abrir_pasta_config(self):
        pasta_config().mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(pasta_config())))

    def sair(self):
        if self.ouvinte:
            self.ouvinte.parar()
        self.bandeja.hide()
        QApplication.quit()


# ----------------------------------------------------------------------------------------------------------------------
def _registrar_erros():
    """pythonw não tem janela preta: erros inesperados vão para erros.log e aparecem numa caixa de mensagem."""
    def gancho(tipo, valor, tb):
        texto = "".join(traceback.format_exception(tipo, valor, tb))
        try:
            pasta_config().mkdir(parents=True, exist_ok=True)
            with open(pasta_config() / "erros.log", "a", encoding="utf-8") as f:
                f.write(texto + "\n")
        except OSError:
            pass
        if QApplication.instance():
            QMessageBox.critical(None, NOME, _t("Deu um erro inesperado:\n\n{valor}\n\n(detalhes em "
                                                "erros.log)", valor=valor))
    sys.excepthook = gancho


def main(argv: list[str]) -> int:
    _registrar_erros()
    if WINDOWS:  # ícone próprio na barra de tarefas (senão aparece o do Python)
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(f"EternalTools.{NOME}")
        except (AttributeError, OSError):
            pass
    app = QApplication(argv)
    app.setApplicationName(NOME)
    app.setQuitOnLastWindowClosed(False)
    app.setWindowIcon(icone_app())

    if "--autoteste" in argv:  # usado pelo Gerar_EXE.bat para conferir o .exe
        destino = argv[argv.index("--autoteste") + 1] if len(argv) > argv.index("--autoteste") + 1 else None
        os.environ["ETERNALATALHOS_PASTA"] = str(Path(os.environ.get("TEMP", "/tmp")) / "EternalAtalhos-autoteste")
        Janela({"atalhos": [], "avisou_bandeja": True, "ultima_pasta": ""}).bandeja.hide()
        texto = f"{NOME} {VERSAO}: OK (Qt {qVersion()})"
        if destino:
            Path(destino).write_text(texto + "\n", encoding="utf-8")
        return 0

    escondido = "--bandeja" in argv
    # Só um EternalAtalhos ligado por vez (dois brigariam pelos mesmos atalhos): o segundo só mostra o primeiro
    nome_canal = f"{NOME}-{getpass.getuser()}"
    sock = QLocalSocket()
    sock.connectToServer(nome_canal)
    if sock.waitForConnected(500):
        sock.write(b"bandeja" if escondido else b"mostrar")
        sock.flush()
        sock.waitForBytesWritten(1000)
        return 0
    QLocalServer.removeServer(nome_canal)
    servidor = QLocalServer()
    servidor.listen(nome_canal)

    config, aviso = carregar_config()
    if WINDOWS and inicia_com_windows():
        try:  # mantém o "abrir com o Windows" apontando para esta versão (se a pasta mudou)
            definir_inicio_com_windows(True)
        except OSError:
            pass
    janela = Janela(config, aviso)

    def chegou_conexao():
        c = servidor.nextPendingConnection()
        c.waitForReadyRead(500)
        if bytes(c.readAll()) != b"bandeja":
            janela.mostrar()
        c.disconnectFromServer()
    servidor.newConnection.connect(chegou_conexao)

    if not escondido or not QSystemTrayIcon.isSystemTrayAvailable():
        janela.show()
    codigo = app.exec()
    if getattr(janela, "reabrir_ao_sair", False):
        servidor.close()                         # senão o novo acharia este ainda ligado e só o mostraria
        idioma.reabrir()
    return codigo


if __name__ == "__main__":
    sys.exit(main(sys.argv))
