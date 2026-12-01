import pytest
from vagas_agent.sites import LISTA_FECHADA, site_de


@pytest.mark.parametrize("url,site", [
    ("https://www.linkedin.com/jobs/view/123/", "linkedin"),
    ("https://br.linkedin.com/jobs/view/123/", "linkedin"),
    ("https://boards.greenhouse.io/acme/jobs/1", "greenhouse"),
    ("https://job-boards.greenhouse.io/acme/jobs/1", "greenhouse"),
    ("https://jobs.lever.co/acme/abc", "lever"),
    ("https://jobs.ashbyhq.com/acme/abc", "ashby"),
    ("https://apply.workable.com/acme/j/ABC/", "workable"),
    ("https://acme.teamtailor.com/jobs/1", "teamtailor"),
])
def test_site_conhecido(url, site):
    assert site_de(url) == site


@pytest.mark.parametrize("url", [
    "https://acme.gupy.io/jobs/1",
    "https://evil-linkedin.com/jobs/1",
    "https://linkedin.com.evil.io/x",
    "https://acme.com/careers?gh_jid=1",
    "nao e url",
])
def test_fora_da_lista(url):
    assert site_de(url) is None


def test_lista_tem_linkedin():
    assert "linkedin" in LISTA_FECHADA
