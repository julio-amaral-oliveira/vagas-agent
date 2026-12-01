import base64
import shutil
import subprocess

import pytest

from vagas_agent import anexo


def test_script_leva_o_pdf_e_os_ajudantes(tmp_path):
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"%PDF-1.5 teste")
    js = anexo.script_anexo(pdf)
    assert base64.b64encode(b"%PDF-1.5 teste").decode() in js
    assert "'resume.pdf'" in js
    assert "window.__anexa" in js and "window.__armaUpload" in js


def test_gravar_sem_pdf_falha(tmp_path):
    with pytest.raises(FileNotFoundError):
        anexo.gravar(tmp_path / "nao-existe.pdf", tmp_path / "s.js")


@pytest.mark.skipif(shutil.which("node") is None, reason="node ausente")
def test_script_e_javascript_valido(tmp_path):
    pdf = tmp_path / "resume.pdf"
    pdf.write_bytes(b"%PDF")
    destino = anexo.gravar(pdf, tmp_path / "s.js")
    codigo = f"new Function('return (' + require('fs').readFileSync({str(destino)!r}, 'utf8') + ')')"
    subprocess.run(["node", "-e", codigo], check=True)
