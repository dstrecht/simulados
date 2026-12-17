"""Verificação offline do site publicado (só leitura, sem rede, só biblioteca padrão).

Roda com `python -m unittest discover -s tests -v` (ou pytest, se instalado). Confere o que a geração em
StrechtSimulados/engajamento_udemy/site_seo.py entrega: links internos, sitemap, JSON, JSON-LD e o CNAME.
Falha aqui se corrige no gerador, não no HTML.
"""
import json
import re
import unittest
from pathlib import Path
from urllib.parse import unquote, urlsplit

RAIZ = Path(__file__).resolve().parent.parent
BASE = "https://strechtsimulados.com.br/"
DOMINIO = "strechtsimulados.com.br"
PAGINAS = sorted(p for p in RAIZ.rglob("*.html") if ".git" not in p.parts and "pagefind" not in p.parts)
ATRIBUTO = re.compile(r'(?:href|src)="([^"]+)"')


def _alvo_local(url):
    """Caminho no disco para uma URL do próprio site, ou None se for externa/dinâmica."""
    if "'" in url or "+" in url or url.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
        return None
    partes = urlsplit(url)
    if partes.netloc and partes.netloc != DOMINIO:
        return None
    if not partes.netloc and not partes.path.startswith("/"):
        return None  # relativo: o gerador só usa endereço absoluto
    caminho = unquote(partes.path).lstrip("/")
    return RAIZ / caminho / "index.html" if caminho == "" or caminho.endswith("/") else RAIZ / caminho


def _existe(alvo):
    return alvo.is_file() or (alvo / "index.html").is_file()


class Site(unittest.TestCase):
    def test_tem_paginas(self):
        self.assertTrue((RAIZ / "index.html").is_file())
        self.assertGreater(len(PAGINAS), 50)

    def test_cname(self):
        self.assertEqual((RAIZ / "CNAME").read_text(encoding="utf-8").strip(), DOMINIO)

    def test_links_internos(self):
        quebrados = set()
        for pagina in PAGINAS:
            for url in ATRIBUTO.findall(pagina.read_text(encoding="utf-8")):
                alvo = _alvo_local(url)
                if alvo is not None and not _existe(alvo):
                    quebrados.add(f"{pagina.relative_to(RAIZ).as_posix()} -> {url}")
        self.assertFalse(quebrados, "\n" + "\n".join(sorted(quebrados)))

    def test_sitemap(self):
        texto = (RAIZ / "sitemap.xml").read_text(encoding="utf-8")
        locs = re.findall(r"<(?:image:)?loc>([^<]+)</(?:image:)?loc>", texto)
        self.assertTrue(locs)
        fora = [u for u in locs if not u.startswith(BASE) or not _existe(_alvo_local(u))]
        self.assertFalse(fora, "\n" + "\n".join(fora))

    def test_json(self):
        for nome in ("busca.json", ".lastmod.json", ".materiais.json", ".publicado.json"):
            with self.subTest(nome=nome):
                json.loads((RAIZ / nome).read_text(encoding="utf-8"))

    def test_json_ld(self):
        ruins = []
        for pagina in PAGINAS:
            for bloco in re.findall(r'<script type="application/ld\+json">(.*?)</script>',
                                    pagina.read_text(encoding="utf-8"), re.S):
                try:
                    json.loads(bloco)
                except ValueError:
                    ruins.append(pagina.relative_to(RAIZ).as_posix())
        self.assertFalse(ruins, "\n" + "\n".join(ruins))


if __name__ == "__main__":
    unittest.main()
