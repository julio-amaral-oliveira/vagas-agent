from vagas_agent.importar import importar_markdown
from vagas_agent.tracker import Tracker

ANTIGO = """\
| id | link | company | title | mode | location | salary | score | status | reason | seen | applied |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 111 | https://www.linkedin.com/jobs/view/111/ | Avenue Code | Senior AI Engineer | remote | Brazil | - | 75 | pending | | 2026-10-25 | |
| 222 | https://www.linkedin.com/jobs/view/222/ | Sora Union | AI Engineer | remote | Brazil | - | ~55 | rejected | core-gate (PyTorch) | 2026-10-25 | |
| 333 | https://www.linkedin.com/jobs/view/333/ | Open Earth | Data Engineer | remote | Brazil | - | - | rejected | A9 | 2026-10-25 | |
"""


def test_importa_e_mapeia_status(cfg):
    tr = Tracker(cfg.tracker_db)
    assert importar_markdown(ANTIGO, tr) == 3
    por_id = {r["id"]: r for r in tr.listar()}
    assert por_id["111"]["status"] == "na_fila"
    assert por_id["111"]["nota"] == 75
    assert por_id["222"]["status"] == "rejeitada"
    assert por_id["222"]["nota"] == 55
    assert por_id["222"]["motivo"] == "core-gate (PyTorch)"
    assert por_id["333"]["nota"] is None
    assert por_id["111"]["vista_em"] == "2026-10-25"
