"""
Verificação e aplicação de atualizações do MCP, a partir do GitHub.

Duas peças, decididas em 27/10/2026 (Marcos, Guilherme e Fabio):

  AVISAR   — ao iniciar, compara a versão local com a última tag publicada e
             deixa um aviso pendente, anexado à primeira resposta da sessão.
  ATUALIZAR — `gc_atualizar` baixa a versão nova e aplica, sob confirmação.

Por que NÃO atualiza sozinho: o código se trocaria na máquina do cliente sem
ninguém olhar, então qualquer coisa publicada por engano chegaria a todos de
imediato. Avisar + um comando dá o mesmo resultado com uma conferência no meio.
"""

from __future__ import annotations

import io
import re
import shutil
import tarfile
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import httpx

REPO = "QuestorSistemas/mcp-gestao-contabil"

# A versão é lida do pyproject publicado, via raw.githubusercontent, e NÃO da
# API do GitHub: a API sem autenticação permite 60 requisições por hora e por
# IP — num escritório atrás de um NAT, os clientes estourariam isso entre si
# (visto na prática em 27/10/2026, com o limite já zerado). O raw é CDN e não
# tem esse teto. A API fica de reserva, para o caso de o pyproject mudar de
# forma.
RAW_PYPROJECT = f"https://raw.githubusercontent.com/{REPO}/main/pyproject.toml"
API_TAGS = f"https://api.github.com/repos/{REPO}/tags"
# O tarball vem pelo codeload (sem rate limit), não pela API.
TARBALL = "https://github.com/{repo}/archive/refs/tags/{tag}.tar.gz"
RAIZ = Path(__file__).parent

# Nunca sobrescrever: é configuração e credencial do cliente.
PRESERVAR = {".env", "token.json", "credentials.json", ".claude"}

_TIMEOUT = 6.0
_cache: dict = {"quando": None, "versao": None}
_CACHE_TTL = timedelta(hours=6)

# Preenchido pela verificação de início; a primeira resposta da sessão o consome.
aviso_pendente: str | None = None


def _normalizar(v: str) -> tuple:
    """'v0.3.1-beta' -> (0, 3, 1). Sufixo textual não entra na comparação."""
    limpo = str(v).lstrip("vV").split("-")[0]
    partes = []
    for p in limpo.split("."):
        try:
            partes.append(int(p))
        except ValueError:
            partes.append(0)
    while len(partes) < 3:
        partes.append(0)
    return tuple(partes[:3])


def e_mais_nova(publicada: str, local: str) -> bool:
    return _normalizar(publicada) > _normalizar(local)


async def versao_publicada(forcar: bool = False) -> str | None:
    """Última tag do repositório, ou None se não der para consultar."""
    agora = datetime.now()
    if not forcar and _cache["quando"] and agora - _cache["quando"] < _CACHE_TTL:
        return _cache["versao"]

    versao = None
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as http:
            resp = await http.get(RAW_PYPROJECT)
            if resp.status_code == 200:
                m = re.search(r'^version\s*=\s*"([^"]+)"', resp.text, re.MULTILINE)
                if m:
                    versao = m.group(1)

            if versao is None:
                # Reserva: a API de tags. Pode responder 403 por limite de taxa.
                resp = await http.get(API_TAGS, headers={"Accept": "application/vnd.github+json"})
                if resp.status_code == 200:
                    tags = resp.json()
                    if tags:
                        versao = tags[0].get("name")
    except Exception:
        # Sem internet, repositório privado ou GitHub fora: silêncio, nunca erro.
        return None

    if versao is None:
        return None

    _cache.update({"quando": agora, "versao": versao})
    return versao


# ---------------------------------------------------------------------------
# Migração para a versão JavaScript (0.4.3 em diante)
#
# A versão JS virou a base única (25/11/2026). Ela é publicada como .mcpb no
# release do GitHub e anunciada em versao.json na raiz do repositório. Esta
# versão Python é a última: quando o versao.json existir, gc_atualizar oferece
# a migração em vez da atualização de arquivos.
# ---------------------------------------------------------------------------

RAW_VERSAO_JS = f"https://raw.githubusercontent.com/{REPO}/main/versao.json"
MCPB_URL = "https://github.com/{repo}/releases/download/{tag}/{arquivo}"


async def versao_js() -> dict | None:
    """{'versao', 'tag', 'mcpb'} da versão JS publicada, ou None (ainda não publicada / sem internet)."""
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT, follow_redirects=True) as http:
            resp = await http.get(RAW_VERSAO_JS)
        if resp.status_code != 200:
            return None
        dados = resp.json()
        versao = str(dados.get("versao") or "")
        if not versao:
            return None
        return {"versao": versao, "tag": dados.get("tag") or f"v{versao}",
                "mcpb": dados.get("mcpb") or f"questor-gestao-contabil-{versao}.mcpb"}
    except Exception:
        return None


def _pasta_js() -> Path:
    """Mesma pasta que o instalar.cmd / instalar.sh da versão JS usam."""
    import os
    import sys
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
        return base / "Questor" / "gestao-contabil-mcp"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Application Support" / "Questor" / "gestao-contabil-mcp"
    base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "questor" / "gestao-contabil-mcp"


def _node() -> tuple[str | None, str]:
    """Caminho do node (>= 18) ou (None, motivo)."""
    import subprocess
    node = shutil.which("node")
    if not node:
        return None, "Node.js não encontrado"
    try:
        v = subprocess.run([node, "-p", "process.versions.node"], capture_output=True, text=True, timeout=20).stdout.strip()
        if int(v.split(".")[0]) < 18:
            return None, f"Node.js {v} é antigo (precisa 18 ou mais novo)"
    except Exception as e:
        return None, f"não deu para checar o Node.js ({e})"
    return node, ""


def _tirar_senhas_do_env_antigo() -> None:
    """Depois de migrar, a senha não fica mais em texto na pasta da versão Python."""
    env = RAIZ / ".env"
    if not env.exists():
        return
    linhas = env.read_text(encoding="utf-8").splitlines()
    novas = [l for l in linhas if not re.match(r"\s*GC_(CONN_\w+_)?PASSWORD\s*=", l)]
    if len(novas) != len(linhas):
        novas.insert(0, f"# Senha removida na migração para a versão JS ({_pasta_js()}).")
        env.write_text("\n".join(novas) + "\n", encoding="utf-8")


async def migrar(versao_local: str, js: dict, confirmar: bool = False) -> dict:
    """Troca esta instalação Python pela versão JS, aproveitando o .env."""
    import subprocess
    import zipfile

    destino = _pasta_js()
    node, motivo = _node()
    if not node:
        return {
            "ok": False, "migracao_disponivel": True, "versao_nova": js["versao"],
            "erro": f"{motivo}: a versão nova roda em Node.js.",
            "o_que_fazer": [
                "Claude Desktop: baixe e abra o arquivo .mcpb do GitHub da Questor (usa o Node do próprio app).",
                "Claude Code / Codex: instale o Node.js LTS (https://nodejs.org) e rode gc_atualizar de novo.",
            ],
        }
    if not confirmar:
        return {
            "ok": True, "atualizado": False, "previa": True, "migracao": True,
            "versao_local": versao_local, "versao_nova": js["versao"],
            "o_que_vai_acontecer": [
                f"baixar {js['mcpb']} do release {js['tag']} em github.com/{REPO}",
                f"instalar a versão nova em {destino}",
                "levar o endereço, o usuário e a senha deste .env (a senha vai cifrada no Windows)",
                "trocar o registro 'gestao-contabil' no Claude Code, no Codex e no Claude Desktop para a versão nova",
                f"tirar a senha em texto do .env desta pasta ({RAIZ}); o resto fica como está",
                "é preciso fechar e abrir o Claude / Codex depois",
            ],
            "para_confirmar": "chame de novo com confirmar=True",
        }

    url = MCPB_URL.format(repo=REPO, tag=js["tag"], arquivo=js["mcpb"])
    try:
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as http:
            resp = await http.get(url)
        if resp.status_code != 200:
            return {"ok": False, "erro": f"Não deu para baixar {js['mcpb']} (HTTP {resp.status_code}). Nada foi alterado."}
        with zipfile.ZipFile(io.BytesIO(resp.content)) as z:
            if "instalar.js" not in z.namelist() or "server/index.js" not in z.namelist():
                return {"ok": False, "erro": "O pacote baixado não tem o instalador. Nada foi alterado."}
            destino.mkdir(parents=True, exist_ok=True)
            z.extractall(destino)
        if (RAIZ / ".env").exists() and not (destino / ".env").exists():
            shutil.copy2(RAIZ / ".env", destino / ".env")
        r = subprocess.run([node, str(destino / "instalar.js"), "--migrar"], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=180)
    except Exception as e:
        return {"ok": False, "erro": f"Falha na migração: {e}"}

    saida = (r.stdout + r.stderr).strip().splitlines()
    if r.returncode != 0:
        return {"ok": False, "erro": "O instalador da versão nova falhou.", "saida": saida[-15:]}
    _tirar_senhas_do_env_antigo()
    return {
        "ok": True, "atualizado": True, "migracao": True, "de": versao_local, "para": js["versao"],
        "instalado_em": str(destino), "saida": saida[-12:],
        "proximo_passo": "Feche e abra o Claude / Codex para carregar a versão nova.",
    }


async def verificar(versao_local: str) -> dict:
    """Compara local com publicada. Não levanta exceção."""
    js = await versao_js()
    if js and e_mais_nova(js["versao"], versao_local):
        return {
            "verificado": True, "versao_local": versao_local, "versao_publicada": js["versao"],
            "atualizacao_disponivel": True, "migracao_disponivel": True,
            "como_atualizar": "use a ferramenta gc_atualizar (migra para a versão nova)",
        }
    publicada = await versao_publicada()
    if publicada is None:
        return {"verificado": False, "motivo": "não foi possível consultar o GitHub", "versao_local": versao_local}

    nova = e_mais_nova(publicada, versao_local)
    return {
        "verificado": True,
        "versao_local": versao_local,
        "versao_publicada": publicada,
        "atualizacao_disponivel": nova,
        "como_atualizar": "use a ferramenta gc_atualizar" if nova else None,
    }


async def preparar_aviso(versao_local: str) -> None:
    """Chamada no início. Deixa o aviso pronto para a primeira resposta."""
    global aviso_pendente
    r = await verificar(versao_local)
    if r.get("atualizacao_disponivel"):
        aviso_pendente = (
            f"\n\n---\n📦 Saiu a versão {r['versao_publicada']} do MCP Gestão Contábil "
            f"(você está na {versao_local}). Para atualizar, use a ferramenta `gc_atualizar`."
        )


def consumir_aviso() -> str:
    """Devolve o aviso uma única vez por sessão."""
    global aviso_pendente
    if not aviso_pendente:
        return ""
    texto, aviso_pendente = aviso_pendente, None
    return texto


async def aplicar(versao_local: str, confirmar: bool = False) -> dict:
    """
    Baixa a última versão publicada e aplica sobre esta instalação.

    A origem é fixa no código (REPO) — não aceita URL de fora, para que uma
    chamada não consiga apontar a atualização para outro lugar.
    """
    js = await versao_js()
    if js and e_mais_nova(js["versao"], versao_local):
        return await migrar(versao_local, js, confirmar)

    r = await verificar(versao_local)
    if not r.get("verificado"):
        return {"ok": False, "erro": f"Não deu para consultar o GitHub ({r.get('motivo')}). Tente mais tarde."}

    publicada = r["versao_publicada"]
    if not r["atualizacao_disponivel"]:
        return {"ok": True, "atualizado": False, "mensagem": f"Já está na versão mais nova ({versao_local})."}

    if not confirmar:
        return {
            "ok": True,
            "atualizado": False,
            "previa": True,
            "versao_local": versao_local,
            "versao_publicada": publicada,
            "o_que_vai_acontecer": [
                f"baixar {publicada} de github.com/{REPO}",
                f"substituir os arquivos em {RAIZ}",
                f"preservar sem tocar: {', '.join(sorted(PRESERVAR))}",
                "guardar a versão atual numa pasta de backup ao lado",
                "é preciso reiniciar o Claude depois",
            ],
            "para_confirmar": "chame de novo com confirmar=True",
        }

    # A versão vem do pyproject ("0.3.1-beta"), mas a tag no GitHub leva o
    # prefixo ("v0.3.1-beta"). Tenta a forma com "v" primeiro e cai para a sem,
    # para não depender de quem criou a tag ter seguido a convenção.
    candidatas = [publicada] if publicada.startswith(("v", "V")) else [f"v{publicada}", publicada]
    dados = None
    ultimo_status = None
    try:
        async with httpx.AsyncClient(timeout=120.0, follow_redirects=True) as http:
            for tag in candidatas:
                resp = await http.get(TARBALL.format(repo=REPO, tag=tag))
                ultimo_status = resp.status_code
                if resp.status_code == 200:
                    dados = resp.content
                    break
    except Exception as e:
        return {"ok": False, "erro": f"Falha ao baixar: {e}"}

    if dados is None:
        return {
            "ok": False,
            "erro": f"Não achei a tag da versão {publicada} no GitHub (tentei {', '.join(candidatas)}; "
                    f"último HTTP {ultimo_status}). A versão foi publicada sem tag?",
        }

    temp = Path(tempfile.mkdtemp(prefix="gc-mcp-update-"))
    try:
        with tarfile.open(fileobj=io.BytesIO(dados), mode="r:gz") as tar:
            tar.extractall(temp)
        # O tarball do GitHub vem dentro de uma pasta única.
        internas = [p for p in temp.iterdir() if p.is_dir()]
        if len(internas) != 1:
            return {"ok": False, "erro": "Formato inesperado do pacote baixado."}
        origem = internas[0]

        backup = RAIZ.parent / f"{RAIZ.name}.backup-{datetime.now():%Y%m%d-%H%M%S}"
        shutil.copytree(RAIZ, backup, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".git"))

        copiados = 0
        for item in origem.rglob("*"):
            if item.is_dir():
                continue
            rel = item.relative_to(origem)
            if rel.parts[0] in PRESERVAR:
                continue
            destino = RAIZ / rel
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(item, destino)
            copiados += 1

        return {
            "ok": True,
            "atualizado": True,
            "de": versao_local,
            "para": publicada,
            "arquivos": copiados,
            "backup": str(backup),
            "proximo_passo": "Reinicie o Claude Code / Claude Desktop para carregar a versão nova.",
        }
    except Exception as e:
        return {"ok": False, "erro": f"Falha ao aplicar: {e}"}
    finally:
        shutil.rmtree(temp, ignore_errors=True)
