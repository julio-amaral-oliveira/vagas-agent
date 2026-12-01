import pytest
from vagas_agent.config import REPO, carregar


def test_padroes(tmp_path):
    cfg = carregar({}, env_file=tmp_path / "nao-existe.env")
    assert cfg.ensaios_por_rodada == 5
    assert cfg.dados_dir == REPO / "dados"
    assert cfg.tracker_db == REPO / "dados" / "tracker.db"
    assert cfg.respostas_dir == REPO / "dados" / "respostas"


def test_ambiente_vence_env_file(tmp_path):
    env_file = tmp_path / ".env"
    env_file.write_text("VAGAS_ENSAIOS_POR_RODADA=8\n")
    assert carregar({}, env_file=env_file).ensaios_por_rodada == 8
    assert carregar({"VAGAS_ENSAIOS_POR_RODADA": "2"}, env_file=env_file).ensaios_por_rodada == 2


def test_dados_dir_customizado(tmp_path):
    cfg = carregar({"VAGAS_DADOS_DIR": str(tmp_path)}, env_file=tmp_path / "x.env")
    assert cfg.dados_pessoais == tmp_path / "dados-pessoais.md"


def test_ensaios_invalido(tmp_path):
    with pytest.raises(ValueError):
        carregar({"VAGAS_ENSAIOS_POR_RODADA": "0"}, env_file=tmp_path / "x.env")
