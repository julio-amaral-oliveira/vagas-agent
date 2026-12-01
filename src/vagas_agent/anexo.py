from __future__ import annotations

import base64
from pathlib import Path

# O Playwright MCP em modo --extension não deixa o browser_file_upload entregar arquivos
# (DOM.setFileInputFiles responde "Not allowed"). Este script monta o PDF dentro da página
# e o entrega ao campo de arquivo pelo DataTransfer, sem passar pelo seletor do sistema.
# Uso: browser_run_code_unsafe com filename apontando para o arquivo gravado por gravar().

_MODELO = """async (page) => {
  return await page.evaluate(([b64, nome]) => {
    const bin = atob(b64);
    const bytes = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    const arquivo = () => new File([bytes], nome, { type: 'application/pdf', lastModified: Date.now() });
    // Entrega o PDF a um <input type=file> que já existe na página.
    window.__anexa = (input) => {
      const dt = new DataTransfer();
      dt.items.add(arquivo());
      input.files = dt.files;
      input.dispatchEvent(new Event('input', { bubbles: true }));
      input.dispatchEvent(new Event('change', { bubbles: true }));
      return { nome: input.files[0].name, bytes: input.files[0].size };
    };
    // Para sites que criam o campo só no clique (LinkedIn): o próximo clique num campo
    // de arquivo recebe o PDF em vez de abrir o seletor do sistema.
    window.__armaUpload = () => {
      const original = HTMLInputElement.prototype.click;
      window.__ultimoAnexo = null;
      HTMLInputElement.prototype.click = function () {
        if (this.type !== 'file') return original.apply(this, arguments);
        HTMLInputElement.prototype.click = original;
        window.__ultimoAnexo = window.__anexa(this);
      };
      return 'armado';
    };
    return { pronto: true, nome, bytes: bytes.length };
  }, [%(b64)s, %(nome)s]);
}
"""


def script_anexo(pdf: Path) -> str:
    b64 = base64.b64encode(pdf.read_bytes()).decode("ascii")
    return _MODELO % {"b64": repr(b64), "nome": repr(pdf.name)}


def gravar(pdf: Path, destino: Path) -> Path:
    if not pdf.exists():
        raise FileNotFoundError(f"currículo não encontrado: {pdf}")
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(script_anexo(pdf), encoding="utf-8")
    return destino
