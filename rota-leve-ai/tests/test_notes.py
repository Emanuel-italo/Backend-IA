import json
from pathlib import Path

import pytest

from app.notes import NotaInvalida, load_notes, parse_note

ROOT = Path(__file__).resolve().parent.parent

NOTA = """---
perfis: [idoso, gestante]
palavras_chave: elevador quebrado
fonte: Orientação do grupo
---
# Elevador parado

Procure um funcionário
da estação.

## Relacionados

- [[outra]] — motivo
- [[terceira|apelido]]
"""


def escrever(pasta: Path, nome: str, texto: str) -> Path:
    p = pasta / nome
    p.write_text(texto, encoding="utf-8")
    return p


def test_nota_vira_trecho_com_links(tmp_path):
    t = parse_note(escrever(tmp_path, "kb-elevador.md", NOTA))
    assert t == {
        "id": "kb-elevador",
        "titulo": "Elevador parado",
        "perfis": ["idoso", "gestante"],
        "palavras_chave": "elevador quebrado",
        "texto": "Procure um funcionário da estação.",
        "fonte": "Orientação do grupo",
        "relacionados": ["outra", "terceira"],
    }


def test_nota_sem_campo_obrigatorio_e_recusada(tmp_path):
    with pytest.raises(NotaInvalida, match="fonte"):
        parse_note(escrever(tmp_path, "x.md", NOTA.replace("fonte: Orientação do grupo\n", "")))


def test_link_no_meio_do_texto_e_recusado(tmp_path):
    with pytest.raises(NotaInvalida, match="Relacionados"):
        parse_note(escrever(tmp_path, "x.md", NOTA.replace("da estação.", "da [[estacao]].")))


def test_link_para_nota_inexistente_e_recusado(tmp_path):
    escrever(tmp_path, "a.md", NOTA)
    with pytest.raises(NotaInvalida, match="não existe"):
        load_notes(tmp_path)


def test_json_da_base_esta_em_dia_com_as_notas():
    # se falhar: rode `python scripts/build_kb.py` depois de editar conhecimento/*.md
    gerado = load_notes(ROOT / "conhecimento")
    atual = json.loads((ROOT / "data" / "base_conhecimento.json").read_text(encoding="utf-8"))["trechos"]
    assert gerado == atual
