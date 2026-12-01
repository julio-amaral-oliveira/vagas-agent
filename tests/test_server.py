import asyncio

import pytest
from fastmcp import Client
from fastmcp.exceptions import ToolError

from vagas_agent.server import criar_servidor


def chamar(mcp, nome, args=None):
    async def _go():
        async with Client(mcp) as c:
            return (await c.call_tool(nome, args or {})).data
    return asyncio.run(_go())


@pytest.fixture
def mcp(cfg):
    cfg.dados_pessoais.write_text("Nome: Julio\n\n## Respostas de formulário\n- Inglês: avançado\n")
    return criar_servidor(cfg)


def test_checar_site(mcp):
    assert chamar(mcp, "checar_site", {"url": "https://jobs.lever.co/a/1"}) == {"site": "lever", "permitido": True}
    assert chamar(mcp, "checar_site", {"url": "https://a.gupy.io/1"}) == {"site": None, "permitido": False}


def test_registrar_e_vistas(mcp):
    chamar(mcp, "registrar_vaga", {"id": "1", "link": "https://www.linkedin.com/jobs/view/1/",
                                   "status": "na_fila", "titulo": "AI Engineer", "empresa": "Acme",
                                   "descricao": "construir agentes", "nota": 70})
    assert chamar(mcp, "vagas_vistas", {"ids": ["1", "2"]}) == ["1"]
    assert chamar(mcp, "checar_duplicata", {"titulo": "ai engineer", "empresa": "ACME",
                                            "descricao": "construir  agentes"}) == "1"


def test_fluxo_ensaio_revisao_envio(mcp):
    chamar(mcp, "registrar_vaga", {"id": "7", "link": "https://www.linkedin.com/jobs/view/7/", "status": "na_fila"})
    tabela = chamar(mcp, "salvar_ensaio", {"vaga_id": "7", "url": "https://jobs.lever.co/a/7", "campos": [
        {"rotulo": "Nome", "valor": "Julio", "origem": "dados"},
        {"rotulo": "Sabe Java?", "valor": None, "origem": "sem_resposta", "opcoes": ["Sim", "Não"]},
    ]})
    assert "**sem resposta**" in tabela
    assert chamar(mcp, "listar_vagas", {"status": "ensaiada"})[0]["id"] == "7"

    with pytest.raises(ToolError, match="Sabe Java"):
        chamar(mcp, "aprovar_ensaio", {"vaga_id": "7"})

    chamar(mcp, "corrigir_campo", {"vaga_id": "7", "numero": 2, "valor": "Não"})
    chamar(mcp, "aprovar_ensaio", {"vaga_id": "7"})
    assert chamar(mcp, "listar_vagas", {"status": "aprovada"})[0]["id"] == "7"

    novo = chamar(mcp, "conferir_formulario", {"vaga_id": "7", "rotulos_na_tela": ["Nome", "Sabe Java?", "CPF"]})
    assert novo == {"pode_enviar": False, "novos": ["CPF"], "faltando": []}

    ok = chamar(mcp, "conferir_formulario", {"vaga_id": "7", "rotulos_na_tela": ["Nome *", "Sabe Java?"]})
    assert ok["pode_enviar"] is True

    chamar(mcp, "registrar_envio", {"vaga_id": "7", "confirmado": True})
    assert chamar(mcp, "listar_vagas", {"status": "enviada"})[0]["id"] == "7"


def test_ensaio_fora_da_lista_fechada_e_recusado(mcp):
    chamar(mcp, "registrar_vaga", {"id": "8", "link": "https://www.linkedin.com/jobs/view/8/", "status": "na_fila"})
    with pytest.raises(ToolError, match="lista fechada"):
        chamar(mcp, "salvar_ensaio", {"vaga_id": "8", "url": "https://a.gupy.io/8", "campos": []})


def test_conferir_sem_aprovacao_e_recusado(mcp):
    chamar(mcp, "registrar_vaga", {"id": "9", "link": "https://www.linkedin.com/jobs/view/9/", "status": "na_fila"})
    chamar(mcp, "salvar_ensaio", {"vaga_id": "9", "url": "https://jobs.lever.co/a/9",
                                  "campos": [{"rotulo": "Nome", "valor": "Julio", "origem": "dados"}]})
    with pytest.raises(ToolError, match="não foi aprovado"):
        chamar(mcp, "conferir_formulario", {"vaga_id": "9", "rotulos_na_tela": ["Nome"]})


def test_resposta_padrao_e_pergunta_pendente(mcp, cfg):
    chamar(mcp, "salvar_resposta_padrao", {"pergunta": "Aviso prévio", "resposta": "30 dias"})
    chamar(mcp, "registrar_pergunta_pendente", {"vaga_id": "7", "pergunta": "Sabe Java?", "opcoes": ["Sim", "Não"]})
    texto = chamar(mcp, "ler_dados_pessoais")
    assert "- Aviso prévio: 30 dias" in texto
    assert "- [7] Sabe Java? (Sim / Não)" in texto


def test_configuracao(mcp):
    conf = chamar(mcp, "configuracao")
    assert conf["ensaios_por_rodada"] == 5


def test_preparar_anexo(mcp, cfg):
    with pytest.raises(ToolError):
        chamar(mcp, "preparar_anexo")
    cfg.resume_pdf.write_bytes(b"%PDF-1.5")
    r = chamar(mcp, "preparar_anexo")
    assert r["bytes"] == 8 and r["arquivo"] == "resume.pdf"
    assert "window.__anexa" in (cfg.dados_dir / "anexo-curriculo.js").read_text()


def test_servidor_expoe_a_skill_vagas(mcp):
    async def _go():
        async with Client(mcp) as c:
            recursos = await c.list_resources()
            return [str(r.uri) for r in recursos]
    uris = asyncio.run(_go())
    assert any("vagas" in u and "SKILL.md" in u for u in uris)


def test_skills_list_devolve_vagas(mcp):
    from fastmcp.skills.client import SkillsClientExtension

    async def _go():
        async with Client(mcp, extensions=[SkillsClientExtension()]) as c:
            return [s.frontmatter.name for s in await c.list_skills()]
    assert "vagas" in asyncio.run(_go())


def test_registrar_vagas_em_lote(mcp):
    r = chamar(mcp, "registrar_vagas", {"vagas": [
        {"id": "20", "link": "https://www.linkedin.com/jobs/view/20/", "status": "rejeitada", "motivo": "A5"},
        {"id": "21", "link": "https://www.linkedin.com/jobs/view/21/", "status": "na_fila", "nota": 70},
        {"id": "22", "link": "https://www.linkedin.com/jobs/view/22/", "status": "inventado"},
    ]})
    assert r["registradas"] == ["20", "21"]
    assert "22" in r["erros"]
    assert chamar(mcp, "vagas_vistas", {"ids": ["20", "21", "22"]}) == ["20", "21"]


def test_relatorio_do_mesmo_dia_vai_no_fim(mcp):
    caminho = chamar(mcp, "salvar_relatorio", {"markdown": "# Rodada 1"})
    chamar(mcp, "salvar_relatorio", {"markdown": "# Rodada 2"})
    texto = open(caminho).read()
    assert texto.index("# Rodada 1") < texto.index("# Rodada 2")
