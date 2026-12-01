import pytest
from vagas_agent import respostas as r


def arquivo():
    return r.ArquivoRespostas(
        vaga_id="42", url="https://jobs.lever.co/acme/1", site="lever",
        campos=[
            r.Campo("Nome completo", "Julio", "dados"),
            r.Campo("Pretensão salarial", "14000", "dados"),
            r.Campo("Por que a Acme?", "Porque ...", "redigido"),
            r.Campo("Aceita trabalhar com Java?", None, "sem_resposta", ["Sim", "Não"]),
        ],
    )


def test_salvar_e_ler(cfg):
    r.salvar(cfg.respostas_dir, arquivo())
    lido = r.ler(cfg.respostas_dir, "42")
    assert lido.campos[1].valor == "14000"
    assert lido.campos[3].opcoes == ["Sim", "Não"]
    assert lido.aprovado is False


def test_corrigir_desaprova_e_marca_origem(cfg):
    arq = arquivo()
    arq.aprovado = True
    r.salvar(cfg.respostas_dir, arq)
    novo = r.corrigir(cfg.respostas_dir, "42", 2, "15000")
    assert novo.campos[1].valor == "15000"
    assert novo.campos[1].origem == "corrigido"
    assert novo.aprovado is False


def test_corrigir_numero_invalido(cfg):
    r.salvar(cfg.respostas_dir, arquivo())
    with pytest.raises(IndexError):
        r.corrigir(cfg.respostas_dir, "42", 9, "x")


def test_aprovar_exige_todos_os_valores(cfg):
    r.salvar(cfg.respostas_dir, arquivo())
    with pytest.raises(ValueError, match="Aceita trabalhar com Java"):
        r.aprovar(cfg.respostas_dir, "42")
    r.corrigir(cfg.respostas_dir, "42", 4, "Não")
    assert r.aprovar(cfg.respostas_dir, "42").aprovado is True


def test_comparar_ignora_acento_caixa_e_asterisco():
    resultado = r.comparar(arquivo(), [
        "nome completo *", "PRETENSAO SALARIAL", "Por que a Acme?",
        "Aceita trabalhar com Java?", "Link do GitHub",
    ])
    assert resultado == {"novos": ["Link do GitHub"], "faltando": []}


def test_comparar_detecta_campo_que_sumiu():
    resultado = r.comparar(arquivo(), ["Nome completo", "Pretensão salarial", "Por que a Acme?"])
    assert resultado["faltando"] == ["Aceita trabalhar com Java?"]


def test_como_tabela_numera_e_marca_sem_resposta():
    tabela = r.como_tabela(arquivo())
    assert "| 2 | Pretensão salarial | 14000 | dados |" in tabela
    assert "| 4 | Aceita trabalhar com Java? | **sem resposta** (Sim / Não) | sem_resposta |" in tabela
