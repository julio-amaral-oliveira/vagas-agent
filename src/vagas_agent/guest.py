from __future__ import annotations

import html
import re
import sys
import time
import urllib.parse
import urllib.request
from collections.abc import Callable

BASE = "https://www.linkedin.com/jobs-guest/jobs/api/seeMoreJobPostings/search"
DETALHE = "https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{}"
UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")


def fetch(url: str) -> str:
    req = urllib.request.Request(url, headers={
        "User-Agent": UA, "Accept": "text/html,application/xhtml+xml",
        "Accept-Language": "pt-BR,pt;q=0.9,en;q=0.8"})
    with urllib.request.urlopen(req, timeout=25) as r:
        return r.read().decode("utf-8", "replace")


def _limpar(s: str) -> str:
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"\s+", " ", html.unescape(s)).strip()
    return re.sub(r"\s+([.,;:!?])", r"\1", s)


def _pegar(padrao: str, texto: str) -> str:
    m = re.search(padrao, texto, re.S)
    return _limpar(m.group(1)) if m else ""


def parse_cards(pagina: str) -> list[dict]:
    cards = []
    for pedaco in pagina.split('data-entity-urn="urn:li:jobPosting:')[1:]:
        m = re.match(r"(\d+)", pedaco)
        if not m:
            continue
        cards.append({
            "id": m.group(1),
            "title": _pegar(r"<h3[^>]*>(.*?)</h3>", pedaco),
            "company": _pegar(r"<h4[^>]*>(.*?)</h4>", pedaco),
            "location": _pegar(r"job-search-card__location[^>]*>(.*?)</span>", pedaco),
            "date": _pegar(r"<time[^>]*>(.*?)</time>", pedaco),
        })
    return cards


def parse_detalhe(pagina: str) -> dict:
    criterios = re.findall(
        r"description__job-criteria-subheader[^>]*>(.*?)</h3>.*?"
        r"description__job-criteria-text[^>]*>(.*?)</span>", pagina, re.S)
    return {
        "title": _pegar(r'class="topcard__title[^"]*">(.*?)</h2>', pagina),
        "company": _pegar(r"topcard__org-name-link[^>]*>(.*?)</a>", pagina),
        "location": _pegar(r"topcard__flavor--bullet[^>]*>(.*?)</span>", pagina),
        "desc": _pegar(r"show-more-less-html__markup[^>]*>(.*?)</div>", pagina),
        "criteria": {_limpar(k): _limpar(v) for k, v in criterios},
    }


def buscar(keywords: list[str], location: str = "Brazil", f_tpr: str | None = "r604800",
           pages: int = 3, fetch: Callable[[str], str] = fetch, pausa: float = 0.7) -> list[dict]:
    vagas: dict[str, dict] = {}
    for kw in keywords:
        for pagina in range(pages):
            params = {"keywords": kw, "location": location, "start": pagina * 10}
            if f_tpr:
                params["f_TPR"] = f_tpr
            try:
                cards = parse_cards(fetch(f"{BASE}?{urllib.parse.urlencode(params)}"))
            except Exception as e:  # 429 e afins: para esta palavra-chave e segue
                print(f"erro {kw} página {pagina}: {e}", file=sys.stderr)
                break
            for c in cards:
                c["query"] = f"{kw} @ {location}"
                vagas.setdefault(c["id"], c)
            if not cards:
                break
            time.sleep(pausa)
    return list(vagas.values())


def detalhe(job_id: str, fetch: Callable[[str], str] = fetch) -> dict:
    return {"id": job_id, **parse_detalhe(fetch(DETALHE.format(job_id)))}
