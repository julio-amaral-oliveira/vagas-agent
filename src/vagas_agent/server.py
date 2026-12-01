from __future__ import annotations

import datetime as dt

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from fastmcp.skills.provider import SkillsDirectoryProvider

from vagas_agent import anexo, dados, guest, processos, respostas
from vagas_agent.config import REPO, Config, carregar
from vagas_agent.sites import site_de
from vagas_agent.tracker import Tracker, hash_conteudo

SKILLS_DIR = REPO / "skills"


def criar_servidor(cfg: Config) -> FastMCP:
    mcp = FastMCP("vagas", instructions=(
        "Estado e regras do vagas-agent. O fluxo está na skill 'vagas': leia o SKILL.md antes de usar."))
    # Serve skills/vagas por Skills over MCP (SEP-2640); o provedor registra a extensão sozinho.
    mcp.add_provider(SkillsDirectoryProvider([SKILLS_DIR]))
    tracker = Tracker(cfg.tracker_db)

    @mcp.tool
    def configuracao() -> dict:
        """Configuração da rodada e caminhos do currículo."""
        pdf, tex = cfg.resume_pdf, cfg.resume_tex
        desatualizado = pdf.exists() and tex.exists() and tex.stat().st_mtime > pdf.stat().st_mtime
        return {"ensaios_por_rodada": cfg.ensaios_por_rodada, "resume_pdf": str(pdf),
                "resume_tex": str(tex), "resume_pdf_desatualizado": desatualizado}

    @mcp.tool
    def preparar_anexo() -> dict:
        """Grava o script que anexa o resume.pdf no navegador (para browser_run_code_unsafe)."""
        try:
            caminho = anexo.gravar(cfg.resume_pdf, cfg.dados_dir / "anexo-curriculo.js")
        except FileNotFoundError as e:
            raise ToolError(str(e)) from e
        return {"script": str(caminho), "arquivo": cfg.resume_pdf.name,
                "bytes": cfg.resume_pdf.stat().st_size}

    @mcp.tool
    def vagas_vistas(ids: list[str]) -> list[str]:
        """Dos ids informados, devolve os que já estão no tracker (filtro A1)."""
        return tracker.vistas(ids)

    @mcp.tool
    def checar_duplicata(titulo: str, empresa: str, descricao: str) -> str | None:
        """Id de uma vaga já vista com o mesmo conteúdo, ou nada (filtro A1)."""
        return tracker.id_por_hash(hash_conteudo(titulo, empresa, descricao))

    def _registrar(id: str, link: str, status: str, empresa: str = "", titulo: str = "",
                   modo: str = "", local: str = "", salario: str = "", nota: int | None = None,
                   motivo: str = "", descricao: str = "", site_candidatura: str = "") -> None:
        tracker.registrar({
            "id": id, "link": link, "status": status, "empresa": empresa, "titulo": titulo,
            "modo": modo, "local": local, "salario": salario, "nota": nota, "motivo": motivo,
            "hash_conteudo": hash_conteudo(titulo, empresa, descricao) if descricao else "",
            "site_candidatura": site_candidatura,
        })

    @mcp.tool
    def registrar_vaga(id: str, link: str, status: str, empresa: str = "", titulo: str = "",
                       modo: str = "", local: str = "", salario: str = "", nota: int | None = None,
                       motivo: str = "", descricao: str = "", site_candidatura: str = "") -> str:
        """Cria ou atualiza a linha da vaga no tracker."""
        try:
            _registrar(id, link, status, empresa, titulo, modo, local, salario, nota, motivo,
                       descricao, site_candidatura)
        except ValueError as e:
            raise ToolError(str(e)) from e
        return f"vaga {id} registrada como {status}"

    @mcp.tool
    def registrar_vagas(vagas: list[dict]) -> dict:
        """Registra várias vagas de uma vez. Devolve as registradas e os erros por id.

        Cada item: id, link e status obrigatórios (status: rejeitada, na_fila, manual...);
        opcionais empresa, titulo, modo, local, salario, nota, motivo, descricao, site_candidatura.
        motivo guarda a evidência da nota ou o código da rejeição; descricao só gera o hash do A1.
        """
        ok, erros = [], {}
        for v in vagas:
            try:
                _registrar(**v)
                ok.append(v["id"])
            except (TypeError, ValueError, KeyError) as e:
                erros[str(v.get("id", "?"))] = str(e)
        return {"registradas": ok, "erros": erros}

    @mcp.tool
    def atualizar_vaga(id: str, status: str, motivo: str = "") -> str:
        """Muda o status de uma vaga."""
        try:
            tracker.atualizar(id, status, motivo)
        except (ValueError, KeyError) as e:
            raise ToolError(str(e)) from e
        return f"vaga {id} agora está {status}"

    @mcp.tool
    def listar_vagas(status: str | None = None) -> list[dict]:
        """Vagas do tracker, opcionalmente filtradas por status."""
        try:
            return tracker.listar(status)
        except ValueError as e:
            raise ToolError(str(e)) from e

    @mcp.tool
    def checar_site(url: str) -> dict:
        """Diz se o link de candidatura está na lista fechada."""
        site = site_de(url)
        return {"site": site, "permitido": site is not None}

    @mcp.tool
    def ler_dados_pessoais() -> str:
        """Conteúdo completo dos Dados pessoais."""
        return dados.ler(cfg.dados_pessoais)

    @mcp.tool
    def salvar_resposta_padrao(pergunta: str, resposta: str) -> str:
        """Acrescenta uma resposta padrão em 'Respostas de formulário' dos Dados pessoais."""
        dados.acrescentar_na_secao(cfg.dados_pessoais, dados.SECAO_RESPOSTAS, f"- {pergunta}: {resposta}")
        return "resposta salva nos Dados pessoais"

    @mcp.tool
    def registrar_pergunta_pendente(vaga_id: str, pergunta: str, opcoes: list[str] = []) -> str:
        """Acrescenta uma pergunta sem resposta em 'Perguntas pendentes' dos Dados pessoais."""
        sufixo = f" ({' / '.join(opcoes)})" if opcoes else ""
        dados.acrescentar_na_secao(cfg.dados_pessoais, dados.SECAO_PENDENTES, f"- [{vaga_id}] {pergunta}{sufixo}")
        return "pergunta registrada"

    @mcp.tool
    def salvar_ensaio(vaga_id: str, url: str, campos: list[dict]) -> str:
        """Grava o arquivo de respostas do ensaio e marca a vaga como ensaiada."""
        site = site_de(url)
        if site is None:
            raise ToolError(f"{url} está fora da lista fechada; marque a vaga como manual")
        try:
            arq = respostas.ArquivoRespostas(
                vaga_id=vaga_id, url=url, site=site,
                campos=[respostas.Campo(**c) for c in campos])
            tracker.atualizar(vaga_id, "ensaiada")
        except (TypeError, ValueError, KeyError) as e:
            raise ToolError(str(e)) from e
        respostas.salvar(cfg.respostas_dir, arq)
        return respostas.como_tabela(arq)

    @mcp.tool
    def ver_ensaio(vaga_id: str) -> str:
        """Tabela numerada do arquivo de respostas da vaga."""
        try:
            return respostas.como_tabela(respostas.ler(cfg.respostas_dir, vaga_id))
        except FileNotFoundError as e:
            raise ToolError(f"vaga {vaga_id} não tem ensaio") from e

    @mcp.tool
    def corrigir_campo(vaga_id: str, numero: int, valor: str) -> str:
        """Troca o valor do campo número N do arquivo de respostas. Desfaz a aprovação."""
        try:
            arq = respostas.corrigir(cfg.respostas_dir, vaga_id, numero, valor)
            tracker.atualizar(vaga_id, "ensaiada")
        except (FileNotFoundError, IndexError, KeyError) as e:
            raise ToolError(str(e)) from e
        return respostas.como_tabela(arq)

    @mcp.tool
    def aprovar_ensaio(vaga_id: str) -> str:
        """Aprova o arquivo de respostas. Só chame quando o Julio aprovar na revisão."""
        try:
            respostas.aprovar(cfg.respostas_dir, vaga_id)
            tracker.atualizar(vaga_id, "aprovada")
        except (FileNotFoundError, ValueError, KeyError) as e:
            raise ToolError(str(e)) from e
        return f"vaga {vaga_id} aprovada para envio"

    @mcp.tool
    def conferir_formulario(vaga_id: str, rotulos_na_tela: list[str]) -> dict:
        """Compara os rótulos do formulário na tela com o arquivo aprovado. Só envie com pode_enviar."""
        try:
            arq = respostas.ler(cfg.respostas_dir, vaga_id)
        except FileNotFoundError as e:
            raise ToolError(f"vaga {vaga_id} não tem ensaio") from e
        if not arq.aprovado:
            raise ToolError(f"o arquivo de respostas da vaga {vaga_id} não foi aprovado")
        diff = respostas.comparar(arq, rotulos_na_tela)
        return {"pode_enviar": not diff["novos"], **diff}

    @mcp.tool
    def registrar_envio(vaga_id: str, confirmado: bool) -> str:
        """Registra o envio: enviada se a confirmação apareceu, incerta se não."""
        status = "enviada" if confirmado else "incerta"
        try:
            tracker.atualizar(vaga_id, status)
        except KeyError as e:
            raise ToolError(str(e)) from e
        return f"vaga {vaga_id} {status}"

    @mcp.tool
    def buscar_guest(keywords: list[str], location: str = "Brazil", f_tpr: str = "r604800",
                     pages: int = 3) -> list[dict]:
        """Busca pública do LinkedIn (plano B). Só honra f_TPR; filtre remoto e senioridade depois."""
        return guest.buscar(keywords, location, f_tpr, pages)

    @mcp.tool
    def checar_playwright() -> dict:
        """Processos do Playwright MCP --extension. Mais de um trava a extensão: pare e avise."""
        lista = processos.playwright_extensao()
        return {"processos": lista, "ok": len(lista) <= 1}

    @mcp.tool
    def salvar_relatorio(markdown: str) -> str:
        """Grava o relatório da rodada em dados/relatorios/<data>.md. Rodada do mesmo dia vai no fim."""
        cfg.relatorios_dir.mkdir(parents=True, exist_ok=True)
        destino = cfg.relatorios_dir / f"{dt.date.today().isoformat()}.md"
        if destino.exists() and destino.read_text().strip():
            markdown = destino.read_text().rstrip() + "\n\n---\n\n" + markdown
        destino.write_text(markdown)
        return str(destino)

    return mcp


def main() -> None:
    criar_servidor(carregar()).run()
