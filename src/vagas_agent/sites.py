from __future__ import annotations

from urllib.parse import urlparse

# Sites onde o agente pode preencher formulários. Fora deles não digita nada.
# Cada site precisa de um arquivo em skills/vagas/sites/<nome>.md.
LISTA_FECHADA: dict[str, tuple[str, ...]] = {
    "linkedin": ("linkedin.com",),
    "greenhouse": ("greenhouse.io",),
    "lever": ("jobs.lever.co",),
    "ashby": ("jobs.ashbyhq.com",),
    "workable": ("apply.workable.com",),
    "teamtailor": ("teamtailor.com",),
    "smartrecruiters": ("jobs.smartrecruiters.com",),
    "recruitee": ("recruitee.com",),
    "breezy": ("breezy.hr",),
    "bamboohr": ("bamboohr.com",),
}


def site_de(url: str) -> str | None:
    host = (urlparse(url).hostname or "").casefold()
    if not host:
        return None
    for nome, dominios in LISTA_FECHADA.items():
        if any(host == d or host.endswith("." + d) for d in dominios):
            return nome
    return None
