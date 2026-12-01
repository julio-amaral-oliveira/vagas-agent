from vagas_agent import processos

PS = """\
  101 Mon Nov 30 21:10:01 2026     node /x/.bin/playwright-mcp --extension
  102 Mon Nov 30 21:10:00 2026     npm exec @playwright/mcp@latest playwright-mcp --extension
  103 Tue Dec  1 09:42:38 2026     node /x/.bin/playwright-mcp --extension
  104 Tue Dec  1 09:42:38 2026     node /x/.bin/playwright-mcp
  105 Tue Dec  1 09:42:38 2026     grep playwright
"""


def test_conta_so_processos_node_em_modo_extensao():
    achados = processos.playwright_extensao(lambda: PS)
    assert [p["pid"] for p in achados] == [101, 103]
    assert achados[1]["inicio"] == "Tue Dec 1 09:42:38 2026"
