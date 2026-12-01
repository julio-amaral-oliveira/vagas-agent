from vagas_agent import dados

BASE = """Nome: Julio
Cidade: Campinas

## Respostas de formulário
- Inglês: avançado

## Perguntas pendentes
A skill acrescenta aqui.
"""


def test_acrescenta_no_fim_da_secao_certa(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(BASE)
    dados.acrescentar_na_secao(p, dados.SECAO_RESPOSTAS, "- Aviso prévio: 30 dias")
    texto = p.read_text()
    assert "- Inglês: avançado\n- Aviso prévio: 30 dias\n\n## Perguntas pendentes" in texto


def test_cria_secao_que_nao_existe(tmp_path):
    p = tmp_path / "d.md"
    p.write_text("Nome: Julio\n")
    dados.acrescentar_na_secao(p, dados.SECAO_PENDENTES, "- [42] Sabe Java? (Sim / Não)")
    assert p.read_text().endswith("## Perguntas pendentes\n- [42] Sabe Java? (Sim / Não)\n")


def test_ler(tmp_path):
    p = tmp_path / "d.md"
    p.write_text(BASE)
    assert "Campinas" in dados.ler(p)
