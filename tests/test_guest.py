from pathlib import Path

from vagas_agent import guest

FIX = Path(__file__).parent / "fixtures"


def test_parse_cards():
    cards = guest.parse_cards((FIX / "guest_search.html").read_text())
    assert [c["id"] for c in cards] == ["4435268612", "4482122809"]
    assert cards[1]["title"] == "AI Engineer & LLM"
    assert cards[1]["company"] == "Nortal"
    assert cards[0]["date"] == "1 day ago"


def test_parse_detalhe():
    d = guest.parse_detalhe((FIX / "guest_detail.html").read_text())
    assert d["desc"] == "Você irá construir agentes com LangGraph."
    assert d["criteria"] == {"Seniority level": "Mid-Senior level"}


def test_buscar_pagina_ate_vazio_e_deduplica():
    pagina = (FIX / "guest_search.html").read_text()
    chamadas = []

    def fake_fetch(url):
        chamadas.append(url)
        return pagina if "start=0" in url else ""

    vagas = guest.buscar(["AI Engineer", "LLM Engineer"], pages=3, fetch=fake_fetch, pausa=0)
    assert len(vagas) == 2
    assert len(chamadas) == 4  # duas palavras-chave x (página 0 + página vazia)
    assert "f_TPR=r604800" in chamadas[0]
    assert vagas[0]["query"] == "AI Engineer @ Brazil"


def test_buscar_para_a_palavra_chave_no_erro():
    def fake_fetch(url):
        raise OSError("HTTP 429")

    assert guest.buscar(["AI Engineer"], fetch=fake_fetch, pausa=0) == []
