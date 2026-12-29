#!/usr/bin/env python3
"""Prepara, valida e publica a wiki do GitHub do projeto atual. Só usa a biblioteca padrão."""
import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

MARCADOR = "Wiki-Source"
ESTADO = "atualizar-wiki.json"
EXTENSOES = (".md", ".markdown")
RUIDO = re.compile(
    r"(^|/)(node_modules|vendor|dist|build)/|(^|/)(package-lock\.json|yarn\.lock|pnpm-lock\.yaml|"
    r"composer\.lock|bun\.lockb?|poetry\.lock|uv\.lock|go\.sum|Cargo\.lock)$|\.(min\.(js|css)|map)$"
)
SEGREDOS = [
    ("chave privada", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("token do GitHub", re.compile(r"\b(gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,})")),
    ("chave da AWS", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("token JWT", re.compile(r"\beyJ[\w-]{10,}\.eyJ[\w-]{10,}\.[\w-]{10,}")),
    ("credencial em URL", re.compile(r"\b[a-z][a-z0-9+.-]*://[^\s/:@<>{}$]+:[^\s/@<>{}$*]+@")),
    ("senha ou chave com valor", re.compile(
        r"\b[A-Z0-9_]*(?:PASSWORD|SECRET|TOKEN|API_KEY|APP_KEY)[ \t]*=[ \t]*[\"']?(?![<${*])[^\s\"'`|]{8,}")),
]


class Erro(Exception):
    pass


def git(*args, cwd=None, ok=False):
    """Executa git e devolve a saída. Com ok=True, devolve None em caso de falha."""
    ambiente = {**os.environ, "GIT_TERMINAL_PROMPT": "0", "LC_ALL": "C"}
    ambiente.setdefault("GIT_SSH_COMMAND", "ssh -o BatchMode=yes -o ConnectTimeout=15")
    r = subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=cwd, env=ambiente,
                       capture_output=True, stdin=subprocess.DEVNULL)
    if r.returncode:
        if ok:
            return None
        detalhe = ocultar(r.stderr.decode(errors="replace").strip() or r.stdout.decode(errors="replace").strip())
        raise Erro(f"git {args[0]} falhou: {detalhe}")
    return r.stdout.decode(errors="replace").strip("\n")


def ocultar(texto):
    return re.sub(r"(\w+://)[^/\s@]+@", r"\1", texto)


def localizar(args):
    """Identifica projeto, URL da wiki e pasta local."""
    raiz = git("rev-parse", "--show-toplevel", ok=True)
    if not raiz:
        raise Erro("execute dentro do repositório do projeto.")
    url = git("remote", "get-url", args.remoto, cwd=raiz, ok=True)
    if not url:
        raise Erro(f"o projeto não tem o remoto '{args.remoto}'.")
    base = re.sub(r"\.git$", "", url.rstrip("/"))
    if base.endswith(".wiki"):
        raise Erro("esta pasta já é a wiki. Execute na raiz do projeto.")
    partes = re.split(r"[/:]", base)
    dono, repo = partes[-2], partes[-1]
    m = re.search(r"(?:@|//)(?:[^/@]+@)?([^/:]+)", base)
    host = m.group(1) if m else "github.com"
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "wiki-github"
    pasta = Path(args.dir).expanduser().resolve() if args.dir else cache / host / dono / f"{repo}.wiki"
    return {"raiz": raiz, "url": base + ".wiki.git", "pasta": pasta, "repo": f"{dono}/{repo}",
            "web": f"https://{host}/{dono}/{repo}/wiki"}


def conferir_clone(p):
    pasta = p["pasta"]
    topo = git("rev-parse", "--show-toplevel", cwd=pasta, ok=True) if pasta.is_dir() else None
    if not topo or Path(topo).resolve() != pasta.resolve():
        raise Erro(f"{pasta} não é um clone da wiki. Execute 'preparar' primeiro.")
    remoto = git("remote", "get-url", "origin", cwd=pasta, ok=True) or ""
    if not re.sub(r"\.git$", "", remoto).lower().endswith(re.split(r"[/:]", p["repo"])[-1].lower() + ".wiki") \
            or p["repo"].split("/")[0].lower() not in remoto.lower():
        raise Erro(f"{pasta} aponta para {ocultar(remoto)}, que não é a wiki de {p['repo']}.")


def branch_wiki(pasta):
    b = git("symbolic-ref", "--short", "HEAD", cwd=pasta, ok=True)
    if not b:
        raise Erro(f"o clone em {pasta} não está em um branch.")
    return b


def preparar(args):
    p = localizar(args)
    raiz, pasta = p["raiz"], p["pasta"]

    if args.ref:
        ref = args.ref
    else:
        saida = git("ls-remote", "--symref", args.remoto, "HEAD", cwd=raiz)
        m = re.search(r"^ref: refs/heads/(\S+)\s+HEAD", saida, re.M)
        if not m:
            raise Erro("não foi possível descobrir o branch padrão. Informe --ref.")
        ref = f"{args.remoto}/{m.group(1)}"
        git("fetch", "--no-prune", "--no-tags", args.remoto,
            f"+refs/heads/{m.group(1)}:refs/remotes/{ref}", cwd=raiz)
    origem = git("rev-parse", "--verify", f"{ref}^{{commit}}", cwd=raiz)

    if pasta.exists() and any(pasta.iterdir()):
        conferir_clone(p)
        pendente = git("status", "--porcelain", cwd=pasta)
        if pendente:
            raise Erro(f"há alterações pendentes em {pasta}:\n{pendente}")
        b = branch_wiki(pasta)
        git("fetch", "origin", cwd=pasta)
        if git("rev-list", f"origin/{b}..HEAD", cwd=pasta):
            raise Erro(f"há commits não publicados em {pasta}. Revise e execute 'publicar'.")
        git("merge", "--ff-only", f"origin/{b}", cwd=pasta)
    else:
        pasta.parent.mkdir(parents=True, exist_ok=True)
        try:
            git("clone", p["url"], str(pasta))
        except Erro as e:
            raise Erro(f"wiki inexistente ou sem acesso.\n{e}\n"
                       f"Se ainda não existe, crie a primeira página em {p['web']}/_new\n"
                       "Se a opção não aparecer, ative Wikis nas configurações do repositório.")

    base, tipo = None, "completa"
    if args.desde:
        base, tipo = git("rev-parse", "--verify", f"{args.desde}^{{commit}}", cwd=raiz), "informada"
    else:
        marcas = git("log", f"--format=%(trailers:key={MARCADOR},valueonly)", cwd=pasta, ok=True) or ""
        marca = next((l.strip() for l in marcas.splitlines() if l.strip()), None)
        if marca and git("merge-base", "--is-ancestor", marca, origem, cwd=raiz, ok=True) is not None:
            base, tipo = marca, "marcador"
        else:
            data = git("log", "-1", "--format=%cI", cwd=pasta, ok=True)
            base = data and git("rev-list", "-1", f"--before={data}", origem, cwd=raiz)
            tipo = "data" if base else "completa"

    estado = Path(git("rev-parse", "--absolute-git-dir", cwd=pasta)) / ESTADO
    estado.write_text(json.dumps({"origem": origem}))

    paginas = sorted(f for f in git("ls-files", cwd=pasta).splitlines() if f.endswith(EXTENSOES))
    print(f"Projeto: {p['repo']}\nWiki:    {p['web']}\nPasta:   {pasta}")
    print(f"Origem:  {origem} ({ref})\nBase:    {base or '-'} ({tipo})")
    print(f"\nPáginas ({len(paginas)}): " + ", ".join(paginas))
    if not base:
        print("\nSem base de comparação. Compare a wiki inteira com o projeto.")
        return
    if base == origem:
        print("\nNenhum commit novo desde a base.")
        return
    commits = git("log", "--no-merges", "--date=short", "--format=%h %ad %s", f"{base}..{origem}", cwd=raiz).splitlines()
    listar("Commits", commits, args.limite)
    mudancas = git("diff", "--name-status", "-M", base, origem, cwd=raiz).splitlines()
    uteis = [m for m in mudancas if not RUIDO.search(m.split("\t")[-1])]
    listar("Arquivos alterados", uteis, args.limite)
    if len(uteis) < len(mudancas):
        print(f"({len(mudancas) - len(uteis)} arquivos gerados ou de lock omitidos)")


def listar(titulo, linhas, limite):
    print(f"\n{titulo} ({len(linhas)}):")
    print("\n".join(linhas[:limite]))
    if len(linhas) > limite:
        print(f"... mais {len(linhas) - limite}. Use --limite ou git para ver o restante.")


# --- validação ---------------------------------------------------------------

def chave(nome):
    return re.sub(r"[\s-]+", "-", nome.strip()).lower()


def sem_codigo(texto):
    """Apaga código e comentários mantendo a numeração das linhas."""
    apagar = lambda m: "\n" * m.group(0).count("\n")
    texto = re.sub(r"^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?(?:^ {0,3}\1[`~]*[ \t]*$|\Z)", apagar, texto, flags=re.S | re.M)
    texto = re.sub(r"<!--.*?-->", apagar, texto, flags=re.S)
    return re.sub(r"(`+)(?!`)[^\n]*?(?<!`)\1(?!`)", "", texto)


def ancoras(texto):
    saida, vistos = set(), {}
    limpo = re.sub(r"^ {0,3}(```|~~~).*?^ {0,3}\1", "", texto, flags=re.S | re.M)
    for t in re.findall(r"^ {0,3}#{1,6}[ \t]+(.+?)[ \t]*#*[ \t]*$", limpo, re.M):
        t = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", t)
        s = re.sub(r"[^\w\- ]", "", t.lower()).replace(" ", "-")
        n = vistos.get(s, 0)
        vistos[s] = n + 1
        saida.add(f"{s}-{n}" if n else s)
    return saida | {a.lower() for a in re.findall(r"<[^>]+\b(?:id|name)=[\"']([^\"']+)", texto)}


def problemas(arquivos, ler, web):
    """Devolve {(página, mensagem): linha} para um conjunto de arquivos."""
    textos = {f: ler(f) for f in arquivos if f.endswith(EXTENSOES)}
    paginas = {chave(Path(f).stem): f for f in textos}
    todos = set(arquivos)
    achados = {}

    def conferir(pag, linha, alvo, imagem, wiki=False):
        alvo = alvo.strip()
        if alvo.lower().startswith(web.lower()):
            alvo = alvo[len(web):].lstrip("/") or "Home"
        if re.match(r"[a-z][a-z0-9+.-]*:|//|/", alvo, re.I) or not alvo:
            return
        caminho, _, ancora = alvo.partition("#")
        caminho = unquote(caminho.split("?")[0])
        caminho = re.sub(r"^\./", "", caminho)
        if imagem or (Path(caminho).suffix and caminho in todos and not caminho.endswith(EXTENSOES)):
            junto = os.path.normpath(os.path.join(os.path.dirname(pag), caminho))
            if caminho not in todos and junto not in todos:
                achados.setdefault((pag, f"imagem inexistente: {caminho}"), linha)
            return
        if caminho.endswith(EXTENSOES) and not wiki:
            achados.setdefault((pag, f"link com extensão, abre o arquivo bruto: {caminho}"), linha)
            caminho = str(Path(caminho).with_suffix(""))
        destino = pag if not caminho else paginas.get(chave(os.path.basename(caminho)))
        if not destino:
            if not caminho.startswith("_"):
                achados.setdefault((pag, f"link para página inexistente: {caminho}"), linha)
        elif ancora and unquote(ancora).lower() not in ancoras(textos[destino]):
            achados.setdefault((pag, f"âncora inexistente: {alvo}"), linha)

    for pag, texto in textos.items():
        limpo = sem_codigo(texto)
        for m in re.finditer(r"(!?)\[(?:[^\[\]]|!?\[[^\]]*\]\([^)]*\))*\]\(\s*(<[^>]+>|[^\s)]+)", limpo):
            conferir(pag, limpo.count("\n", 0, m.start()) + 1, m.group(2).strip("<>"), bool(m.group(1)))
        for m in re.finditer(r"\[!\[[^\]]*\]\(\s*([^\s)]+)", limpo):
            conferir(pag, limpo.count("\n", 0, m.start()) + 1, m.group(1), True)
        for m in re.finditer(r"<(img|video|source|a)\b[^>]*?\b(?:src|href)=[\"']([^\"']+)", limpo, re.I):
            conferir(pag, limpo.count("\n", 0, m.start()) + 1, m.group(2), m.group(1).lower() != "a")
        for m in re.finditer(r"\[\[([^\]\n]+)\]\]", limpo):
            alvo = m.group(1).split("|")[-1].strip()
            midia = bool(re.search(r"\.(png|jpe?g|gif|svg|webp|mp4)$", m.group(1).split("|")[0], re.I))
            conferir(pag, limpo.count("\n", 0, m.start()) + 1, m.group(1).split("|")[0] if midia else alvo, midia, True)
        h1 = re.match(r"\s*#[ \t]+(.+)", texto)
        if h1 and chave(h1.group(1)) == chave(Path(pag).stem):
            achados.setdefault((pag, "H1 repete o título da página"), 1)

    lateral = next((f for f in textos if Path(f).stem == "_Sidebar"), None)
    if lateral:
        conteudo = chave(unquote(textos[lateral]))
        for c, f in paginas.items():
            if not Path(f).name.startswith("_") and c != "home" and not re.search(
                    rf"(?<![\w-]){re.escape(c)}(?![\w-])", conteudo):
                achados.setdefault((f, "página fora do _Sidebar"), 1)
    return achados


def validar(p):
    """Compara os problemas atuais com os da versão já publicada."""
    pasta = p["pasta"]
    atuais = [f for f in git("ls-files", "-co", "--exclude-standard", cwd=pasta).splitlines() if (pasta / f).is_file()]
    agora = problemas(atuais, lambda f: (pasta / f).read_text(encoding="utf-8", errors="replace"), p["web"])
    ref = f"origin/{branch_wiki(pasta)}"
    publicados = (git("ls-tree", "-r", "--name-only", ref, cwd=pasta, ok=True) or "").splitlines()
    antes = problemas(publicados, lambda f: git("show", f"{ref}:{f}", cwd=pasta), p["web"])
    novos = {k: v for k, v in agora.items() if k not in antes}
    antigos = {k: v for k, v in agora.items() if k in antes}

    linhas = [(f, n, l) for f in atuais if f.endswith(EXTENSOES)
              for n, l in enumerate((pasta / f).read_text(encoding="utf-8", errors="replace").splitlines(), 1)]
    existentes = {l for f in publicados if f.endswith(EXTENSOES)
                  for l in git("show", f"{ref}:{f}", cwd=pasta).splitlines()}
    for f, n, l in linhas:
        if l not in existentes:
            for nome, padrao in SEGREDOS:
                if padrao.search(l):
                    novos[(f, f"possível {nome} (linha {n})")] = n
    for titulo, grupo in (("Problemas novos", novos), ("Avisos já existentes na wiki", antigos)):
        if grupo:
            print(f"{titulo} ({len(grupo)}):")
            for (f, msg), n in sorted(grupo.items()):
                print(f"  {f}:{n}: {msg}")
    if not novos:
        print("Validação: nenhum problema novo.")
    return not novos


def verificar(args):
    p = localizar(args)
    conferir_clone(p)
    return 0 if validar(p) else 1


def publicar(args):
    p = localizar(args)
    conferir_clone(p)
    pasta = p["pasta"]
    b = branch_wiki(pasta)
    estado = Path(git("rev-parse", "--absolute-git-dir", cwd=pasta)) / ESTADO
    if not estado.exists():
        raise Erro("execute 'preparar' antes de publicar.")
    origem = json.loads(estado.read_text())["origem"]

    pendente = git("status", "--porcelain", "-uall", cwd=pasta)
    a_frente = git("rev-list", f"origin/{b}..HEAD", cwd=pasta)
    if not pendente and not a_frente:
        print("Nada para publicar.")
        return 0
    if not validar(p):
        raise Erro("corrija os problemas novos antes de publicar.")

    publicadas = git("ls-tree", "-r", "--name-only", f"origin/{b}", cwd=pasta).splitlines()
    removidas = [f for f in publicadas if f.endswith(EXTENSOES) and not (pasta / f).exists()]
    if removidas and not args.permitir_remocao:
        raise Erro("páginas removidas ou renomeadas: " + ", ".join(removidas) + ". Use --permitir-remocao se foi pedido.")

    print(f"\nAlterações em {p['web']}:")
    print("\n".join(filter(None, [git("log", "--oneline", f"origin/{b}..HEAD", cwd=pasta), pendente])))
    if args.simular:
        print("\nSimulação: nada foi enviado.")
        return 0
    if pendente:
        if not args.mensagem:
            raise Erro("informe a mensagem com -m.")
        git("add", "-A", cwd=pasta)
        git("commit", "-m", args.mensagem, "-m", f"{MARCADOR}: {origem}", cwd=pasta)
    try:
        git("push", "origin", f"HEAD:refs/heads/{b}", cwd=pasta)
    except Erro as e:
        raise Erro(f"{e}\nO commit está salvo em {pasta}, mas não foi publicado.")
    print(f"\nPublicado: {git('rev-parse', '--short', 'HEAD', cwd=pasta)} em {p['web']}")
    return 0


def main():
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--dir", help="clone existente da wiki")
    comum.add_argument("--remoto", default="origin", help="remoto do projeto (padrão: origin)")
    a = argparse.ArgumentParser(description=__doc__)
    s = a.add_subparsers(dest="comando", required=True)
    c = s.add_parser("preparar", parents=[comum], help="atualiza o clone e lista o que mudou")
    c.add_argument("--ref", help="referência documentada (padrão: branch padrão do remoto)")
    c.add_argument("--desde", help="início do intervalo")
    c.add_argument("--limite", type=int, default=150, help="máximo de linhas por lista")
    c.set_defaults(func=preparar)
    c = s.add_parser("verificar", parents=[comum], help="valida links, imagens, menu e segredos")
    c.set_defaults(func=verificar)
    c = s.add_parser("publicar", parents=[comum], help="valida, cria o commit e envia")
    c.add_argument("-m", "--mensagem")
    c.add_argument("--simular", action="store_true", help="mostra o que seria enviado")
    c.add_argument("--permitir-remocao", action="store_true")
    c.set_defaults(func=publicar)
    args = a.parse_args()
    try:
        return args.func(args) or 0
    except Erro as e:
        print(f"Erro: {e}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
