"""Lê as notas da pasta conhecimento/ (formato Obsidian/Foam) e monta os trechos do RAG.

Formato de cada nota (o nome do arquivo é o id do trecho):

    ---
    perfis: [cadeirante, idoso]
    palavras_chave: elevador quebrado estação
    fonte: Lei nº ...
    ---
    # Título do trecho

    Texto que vai para o LLM.

    ## Relacionados

    - [[outra-nota]] — por que estão ligadas

Os [[links]] da seção "Relacionados" viram o campo "relacionados" do trecho,
usado pelo Retriever.expand() para trazer contexto ligado.
"""
from __future__ import annotations

import re
from pathlib import Path

LINK = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
SECAO_RELACIONADOS = re.compile(r"^##\s+Relacionados\s*$", re.MULTILINE | re.IGNORECASE)
CAMPOS_OBRIGATORIOS = ("perfis", "palavras_chave", "fonte")
IGNORADOS = {"readme.md"}


class NotaInvalida(ValueError):
    pass


def _frontmatter(texto: str, nome: str) -> tuple[dict, str]:
    if not texto.startswith("---\n"):
        raise NotaInvalida(f"{nome}: falta o bloco --- no início")
    fim = texto.find("\n---\n", 4)
    if fim == -1:
        raise NotaInvalida(f"{nome}: bloco --- não foi fechado")
    meta = {}
    for linha in texto[4:fim].splitlines():
        if not linha.strip():
            continue
        chave, sep, valor = linha.partition(":")
        if not sep:
            raise NotaInvalida(f"{nome}: linha sem 'chave: valor' no bloco ---: {linha!r}")
        valor = valor.strip()
        if valor.startswith("[") and valor.endswith("]"):
            valor = [v.strip() for v in valor[1:-1].split(",") if v.strip()]
        meta[chave.strip()] = valor
    return meta, texto[fim + 5:]


def parse_note(path: Path) -> dict:
    nome = path.name
    meta, corpo = _frontmatter(path.read_text(encoding="utf-8").replace("\r\n", "\n"), nome)
    faltando = [c for c in CAMPOS_OBRIGATORIOS if not meta.get(c)]
    if faltando:
        raise NotaInvalida(f"{nome}: faltam os campos {faltando}")
    if isinstance(meta["perfis"], str):
        meta["perfis"] = [meta["perfis"]]

    partes = SECAO_RELACIONADOS.split(corpo, maxsplit=1)
    principal, relacionados = partes[0], (partes[1] if len(partes) > 1 else "")

    linhas = principal.strip().splitlines()
    if not linhas or not linhas[0].startswith("# "):
        raise NotaInvalida(f"{nome}: a primeira linha depois do --- deve ser o título '# ...'")
    titulo = linhas[0][2:].strip()
    texto = " ".join(" ".join(linhas[1:]).split())
    if not texto:
        raise NotaInvalida(f"{nome}: nota sem texto")
    if "[[" in texto:
        raise NotaInvalida(f"{nome}: coloque os [[links]] na seção '## Relacionados', não no texto")

    rel = list(dict.fromkeys(m.strip() for m in LINK.findall(relacionados)))
    return {
        "id": path.stem,
        "titulo": titulo,
        "perfis": meta["perfis"],
        "palavras_chave": meta["palavras_chave"],
        "texto": texto,
        "fonte": meta["fonte"],
        "relacionados": rel,
    }


def load_notes(pasta: Path) -> list[dict]:
    notas = [parse_note(p) for p in sorted(pasta.glob("*.md")) if p.name.lower() not in IGNORADOS]
    if not notas:
        raise NotaInvalida(f"nenhuma nota em {pasta}")
    ids = {n["id"] for n in notas}
    for n in notas:
        quebrados = [r for r in n["relacionados"] if r not in ids]
        if quebrados:
            raise NotaInvalida(f"{n['id']}.md: link para nota que não existe: {quebrados}")
        if n["id"] in n["relacionados"]:
            raise NotaInvalida(f"{n['id']}.md: a nota não pode linkar para ela mesma")
    return notas
