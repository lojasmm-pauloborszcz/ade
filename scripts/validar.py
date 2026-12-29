#!/usr/bin/env python3
"""Valida o catálogo de skills. Só usa a biblioteca padrão (Python 3.11+)."""
import re
import sys
import tomllib
from pathlib import Path

NOME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
SISTEMAS = {"linux", "windows"}
CHAVES = {"schema", "sistemas", "dependencias", "programas"}
LIMITE = 1024 * 1024
LINK = re.compile(r"\]\(\s*<?([^)\s>]+)")


def cabecalho(texto):
    """Lê os campos simples (chave: valor em uma linha) do cabeçalho do SKILL.md."""
    m = re.match(r"---\n(.*?)\n---(\n|$)", texto, re.S)
    if not m:
        return None
    return dict(re.findall(r"^([\w-]+):[ \t]*(\S.*)$", m.group(1), re.M))


def lista_de_textos(valor):
    return isinstance(valor, list) and all(isinstance(v, str) and v for v in valor)


def validar_manifesto(dados):
    erros = [f"skill.toml: chave desconhecida: {c}" for c in sorted(dados.keys() - CHAVES)]
    if dados.get("schema") != 1:
        erros.append("skill.toml: schema deve ser 1")
    sistemas = dados.get("sistemas", [])
    if not lista_de_textos(sistemas) or not set(sistemas) <= SISTEMAS:
        erros.append("skill.toml: sistemas aceita apenas linux e windows")
    if not lista_de_textos(dados.get("dependencias", [])):
        erros.append("skill.toml: dependencias deve ser uma lista de nomes")
    programas = dados.get("programas", [])
    if not isinstance(programas, list) or not all(isinstance(p, dict) for p in programas):
        return erros + ["skill.toml: use [[programas]]"]
    for p in programas:
        nome = p.get("nome")
        if not isinstance(nome, str) or not nome:
            erros.append("skill.toml: programa sem nome")
        if p.keys() - {"nome", "comandos", "instalar"}:
            erros.append(f"skill.toml: chave desconhecida no programa {nome}")
        if not lista_de_textos(p.get("comandos")) or not p["comandos"]:
            erros.append(f"skill.toml: programa {nome} sem comandos")
        instalar = p.get("instalar")
        if not isinstance(instalar, dict) or not instalar or not instalar.keys() <= SISTEMAS \
                or not lista_de_textos(list(instalar.values())):
            erros.append(f"skill.toml: programa {nome} precisa de instalar.linux ou instalar.windows")
    return erros


def validar_skill(pasta):
    """Devolve (erros, dependências) de uma skill."""
    erros, deps = [], []
    if not NOME.fullmatch(pasta.name) or len(pasta.name) > 64:
        erros.append("nome da pasta inválido")
    manifesto = pasta / "skill.toml"
    if manifesto.is_file():
        try:
            dados = tomllib.loads(manifesto.read_text(encoding="utf-8"))
            novos = validar_manifesto(dados)
            erros += novos
            if lista_de_textos(dados.get("dependencias", [])):
                deps = dados.get("dependencias", [])
        except (tomllib.TOMLDecodeError, UnicodeDecodeError) as e:
            erros.append(f"skill.toml: {e}")

    principal = pasta / "SKILL.md"
    if not principal.is_file():
        return erros + ["SKILL.md ausente"], deps
    campos = cabecalho(principal.read_text(encoding="utf-8", errors="replace"))
    if campos is None:
        erros.append("SKILL.md sem cabeçalho")
    else:
        if campos.get("name") != pasta.name:
            erros.append("name do SKILL.md difere do nome da pasta")
        if not 1 <= len(campos.get("description", "")) <= 1024:
            erros.append("description deve ter de 1 a 1024 caracteres, em uma linha")

    permitidas = [pasta.resolve(), *((pasta.parent / d).resolve() for d in deps)]
    for arq in sorted(pasta.rglob("*")):
        rel = arq.relative_to(pasta).as_posix()
        if arq.is_symlink():
            erros.append(f"{rel}: link simbólico não é permitido")
            continue
        if not arq.is_file() or "__pycache__" in arq.parts:
            continue
        if arq.stat().st_size > LIMITE:
            erros.append(f"{rel}: maior que 1 MiB")
        conteudo = arq.read_bytes()
        if b"\0" not in conteudo and b"\r\n" in conteudo:
            erros.append(f"{rel}: use fim de linha LF")
        if arq.suffix == ".ps1" and not conteudo.isascii() and not conteudo.startswith(b"\xef\xbb\xbf"):
            erros.append(f"{rel}: acentos em .ps1 exigem UTF-8 com BOM no Windows PowerShell")
        if arq.suffix != ".md":
            continue
        texto = re.sub(r"```.*?```|`[^`\n]*`", "", conteudo.decode("utf-8", "replace"), flags=re.S)
        for alvo in LINK.findall(texto):
            if re.match(r"[a-z][a-z0-9+.-]*:|#", alvo, re.I):
                continue
            destino = (arq.parent / alvo.split("#")[0]).resolve()
            if not destino.exists():
                erros.append(f"{rel}: link quebrado: {alvo}")
            elif not any(destino.is_relative_to(p) for p in permitidas):
                erros.append(f"{rel}: link para fora da skill e das dependências: {alvo}")
    return erros, deps


def ciclos(grafo):
    """Devolve as skills que dependem de si mesmas, direta ou indiretamente."""
    def alcanca(inicio):
        vistos, fila = set(), list(grafo[inicio])
        while fila:
            atual = fila.pop()
            if atual not in vistos:
                vistos.add(atual)
                fila += grafo.get(atual, [])
        return vistos
    return [n for n in grafo if n in alcanca(n)]


def validar_catalogo(raiz):
    base = raiz / "skills"
    pastas = sorted(p for p in base.iterdir() if p.is_dir()) if base.is_dir() else []
    if not pastas:
        return ["nenhuma skill encontrada em skills/"], 0
    erros, grafo = [], {}
    for pasta in pastas:
        achados, grafo[pasta.name] = validar_skill(pasta)
        erros += [f"{pasta.name}: {e}" for e in achados]
    for nome, deps in grafo.items():
        erros += [f"{nome}: dependência inexistente: {d}" for d in deps if d not in grafo]
    erros += [f"{n}: dependência circular" for n in ciclos(grafo)]
    return erros, len(pastas)


def main():
    raiz = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parent.parent
    erros, total = validar_catalogo(raiz)
    for e in erros:
        print(f"Erro: {e}", file=sys.stderr)
    if not erros:
        print(f"Catálogo válido: {total} skills.")
    return 1 if erros else 0


if __name__ == "__main__":
    sys.exit(main())
