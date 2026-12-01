import pytest
from vagas_agent.config import Config


@pytest.fixture
def cfg(tmp_path):
    (tmp_path / "respostas").mkdir()
    (tmp_path / "relatorios").mkdir()
    return Config(dados_dir=tmp_path, ensaios_por_rodada=5)
