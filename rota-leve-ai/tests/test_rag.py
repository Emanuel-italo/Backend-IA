from app.models import Profile


def test_pergunta_sobre_elevador_encontra_o_trecho_de_elevador(retriever):
    hits = retriever.search("o elevador da estação está quebrado, o que eu faço?", Profile.CADEIRANTE, k=2)
    assert hits and hits[0].chunk.id == "kb-elevador-fora"


def test_pergunta_fora_do_tema_nao_encontra_nada(retriever):
    assert retriever.search("qual a cotação do dólar hoje?", Profile.GESTANTE) == []


def test_expansao_traz_trecho_ligado_pelo_link(retriever):
    hits = retriever.search("o elevador da estação está quebrado, o que eu faço?", Profile.CADEIRANTE, k=1)
    expandido = retriever.expand(hits, Profile.CADEIRANTE, limit=1)
    assert [h.chunk.id for h in expandido] == ["kb-elevador-fora", "kb-sem-rota-acessivel"]
    assert expandido[1].via == "kb-elevador-fora"
    assert expandido[1].score < expandido[0].score


def test_expansao_respeita_o_perfil(retriever):
    # kb-escadas-gestante está ligado ao elevador, mas só serve para gestante
    hits = retriever.search("o elevador da estação está quebrado, o que eu faço?", Profile.IDOSO, k=1)
    ids = [h.chunk.id for h in retriever.expand(hits, Profile.IDOSO, limit=5)]
    assert "kb-escadas-gestante" not in ids
    assert len(ids) == len(set(ids))


def test_expansao_desligada_nao_muda_nada(retriever):
    hits = retriever.search("o elevador da estação está quebrado", Profile.IDOSO, k=2)
    assert retriever.expand(hits, Profile.IDOSO, limit=0) == hits
    assert retriever.expand([], Profile.IDOSO, limit=1) == []
