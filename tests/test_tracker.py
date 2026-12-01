import datetime as dt

import pytest
from vagas_agent.tracker import Tracker, hash_conteudo


@pytest.fixture
def tr(cfg):
    return Tracker(cfg.tracker_db)


def vaga(**kw):
    base = {"id": "1", "link": "https://www.linkedin.com/jobs/view/1/", "status": "na_fila",
            "empresa": "Acme", "titulo": "AI Engineer", "nota": 70}
    base.update(kw)
    return base


def test_registrar_e_listar(tr):
    tr.registrar(vaga())
    [row] = tr.listar()
    assert row["empresa"] == "Acme"
    assert row["vista_em"] == dt.date.today().isoformat()


def test_vistas_devolve_so_conhecidas(tr):
    tr.registrar(vaga(id="1"))
    assert tr.vistas(["1", "2"]) == ["1"]


def test_registrar_de_novo_preserva_vista_em(tr):
    tr.registrar(vaga())
    tr._con.execute("UPDATE vagas SET vista_em='2026-01-01'")
    tr.registrar(vaga(nota=80))
    [row] = tr.listar()
    assert row["nota"] == 80
    assert row["vista_em"] == "2026-01-01"


def test_status_invalido(tr):
    with pytest.raises(ValueError):
        tr.registrar(vaga(status="pending"))


def test_atualizar_enviada_grava_data(tr):
    tr.registrar(vaga())
    tr.atualizar("1", "enviada")
    [row] = tr.listar("enviada")
    assert row["enviada_em"] == dt.date.today().isoformat()


def test_atualizar_vaga_inexistente(tr):
    with pytest.raises(KeyError):
        tr.atualizar("999", "manual")


def test_hash_ignora_caixa_e_espacos():
    a = hash_conteudo("AI Engineer", "AI/R", "Construir   agentes " + "x" * 400)
    b = hash_conteudo("ai engineer", "ai/r", "construir agentes " + "x" * 400 + "diferente no fim")
    assert a == b


def test_id_por_hash(tr):
    h = hash_conteudo("t", "e", "d")
    tr.registrar(vaga(hash_conteudo=h))
    assert tr.id_por_hash(h) == "1"
    assert tr.id_por_hash("outro") is None
