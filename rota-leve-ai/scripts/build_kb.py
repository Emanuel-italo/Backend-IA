"""Gera data/base_conhecimento.json a partir das notas em conhecimento/.

    python scripts/build_kb.py          # gera o JSON
    python scripts/build_kb.py --check  # só confere se o JSON está atualizado (usado no CI)

Edite as notas (.md), não o JSON.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.notes import NotaInvalida, load_notes  # noqa: E402

NOTAS = ROOT / "conhecimento"
SAIDA = ROOT / "data" / "base_conhecimento.json"
AVISO = ("Base de conhecimento RESUMIDA para fins acadêmicos, escrita pelo grupo a partir das fontes indicadas "
         "em cada trecho. Antes de uso real, cada trecho deve ser conferido na fonte oficial e revisado por "
         "especialista em acessibilidade.")
GERADO = "Arquivo gerado por scripts/build_kb.py a partir de conhecimento/*.md. Não edite à mão."


def render() -> str:
    base = {"_aviso": AVISO, "_gerado": GERADO, "trechos": load_notes(NOTAS)}
    return json.dumps(base, ensure_ascii=False, indent=2) + "\n"


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        novo = render()
    except NotaInvalida as exc:
        print(f"Erro nas notas: {exc}")
        return 1
    # o git no windows pode trocar \n por \r\n no checkout
    atual = SAIDA.read_text(encoding="utf-8").replace("\r\n", "\n") if SAIDA.exists() else ""
    if "--check" in sys.argv:
        if novo != atual:
            print("data/base_conhecimento.json está desatualizado. Rode: python scripts/build_kb.py")
            return 1
        print("Base de conhecimento em dia com as notas.")
        return 0
    SAIDA.write_text(novo, encoding="utf-8", newline="\n")
    n = novo.count('"id":')
    print(f"{n} trechos gravados em {SAIDA.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
