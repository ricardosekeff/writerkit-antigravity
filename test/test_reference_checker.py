import json
import os
import sys
import unittest
import urllib.error
from unittest.mock import MagicMock, patch

SCRIPTS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
if SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SCRIPTS_DIR)

import reference_checker  # noqa: E402


def _make_mock_response(status=200, payload=None):
    """Cria um mock de resposta compatível com gerenciador de contexto do urlopen."""
    resp = MagicMock()
    resp.status = status
    if payload is not None:
        raw = json.dumps(payload).encode("utf-8")
        resp.read.return_value = raw
    else:
        resp.read.return_value = b""
    resp.__enter__.return_value = resp
    resp.__exit__.return_value = False
    return resp


class TestBibtexParser(unittest.TestCase):
    def test_nested_braces_in_title(self):
        bib = r"""
@article{silva2025,
  author = {Silva, João},
  title = {Introdução ao {LaTeX} e {IA}},
  year = {2025}
}
"""
        entries = reference_checker.parse_bibtex_entries(bib)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["entry_type"], "article")
        self.assertEqual(entries[0]["ref_id"], "silva2025")
        self.assertEqual(entries[0]["fields"]["title"], "Introdução ao {LaTeX} e {IA}")
        self.assertEqual(entries[0]["fields"]["author"], "Silva, João")

    def test_quoted_values(self):
        bib = r"""
@inproceedings{souza2024,
  author = "Souza, Maria and Lima, Pedro",
  title = "Arquitetura de {LLM} em Produção",
  year = "2024"
}
"""
        entries = reference_checker.parse_bibtex_entries(bib)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["fields"]["title"], "Arquitetura de {LLM} em Produção")
        self.assertEqual(entries[0]["fields"]["author"], "Souza, Maria and Lima, Pedro")

    def test_at_symbol_inside_url(self):
        bib = r"""
@online{medium2025,
  author = {Autor Web},
  title = {Guia Prático de Python},
  url = {https://medium.com/@usuario/guia-pratico-python-12345}
}
"""
        entries = reference_checker.parse_bibtex_entries(bib)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["ref_id"], "medium2025")
        self.assertEqual(
            entries[0]["fields"]["url"],
            "https://medium.com/@usuario/guia-pratico-python-12345",
        )

    def test_ignores_comment_and_preamble(self):
        bib = r"""
@comment{Este comentário deve ser ignorado pelo parser}
@preamble{"\newcommand{\noopsort}[1]{}"}
@article{real2023,
  title = {Deep Learning Foundations},
  author = {Doe, Jane}
}
"""
        entries = reference_checker.parse_bibtex_entries(bib)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["ref_id"], "real2023")
        self.assertEqual(entries[0]["entry_type"], "article")


class TestCheckPaperExistence(unittest.TestCase):
    @patch("reference_checker.urllib.request.urlopen")
    def test_valid_doi_returns_true(self, mock_urlopen):
        mock_urlopen.return_value = _make_mock_response(status=200, payload={"status": "ok"})

        result = reference_checker.check_paper_existence(
            title="Attention Is All You Need",
            doi="https://doi.org/10.48550/arXiv.1706.03762",
        )
        self.assertTrue(result)
        called_req = mock_urlopen.call_args[0][0]
        self.assertIn("api.crossref.org/works/10.48550/arXiv.1706.03762", called_req.full_url)

    @patch("reference_checker.urllib.request.urlopen")
    def test_high_similarity_title_returns_true(self, mock_urlopen):
        payload = {
            "message": {
                "items": [
                    {"title": ["Attention Is All You Need"]},
                ]
            }
        }
        mock_urlopen.return_value = _make_mock_response(status=200, payload=payload)

        result = reference_checker.check_paper_existence(
            title="Attention is All You Need!",
            first_author="Vaswani",
        )
        self.assertTrue(result)

    @patch("reference_checker.urllib.request.urlopen")
    def test_hallucinated_title_with_irrelevant_crossref_returns_false(self, mock_urlopen):
        payload = {
            "message": {
                "items": [
                    {"title": ["A Survey of Agricultural Irrigation Systems in Northern Europe"]},
                    {"title": ["Thermodynamic Properties of Liquid Helium"]},
                ]
            }
        }
        mock_urlopen.return_value = _make_mock_response(status=200, payload=payload)

        result = reference_checker.check_paper_existence(
            title="Quantum Blockchain Neural Compilers for Martian Databases",
            first_author="Fictitious Author",
        )
        self.assertFalse(result)


class TestCheckUrlExistence(unittest.TestCase):
    @patch("reference_checker.urllib.request.urlopen")
    def test_head_200_returns_true(self, mock_urlopen):
        mock_urlopen.return_value = _make_mock_response(status=200)

        result = reference_checker.check_url_existence("https://docs.python.org/3/")
        self.assertTrue(result)
        self.assertEqual(mock_urlopen.call_count, 1)
        self.assertEqual(mock_urlopen.call_args[0][0].get_method(), "HEAD")

    @patch("reference_checker.urllib.request.urlopen")
    def test_head_405_falls_back_to_get_200(self, mock_urlopen):
        err_405 = urllib.error.HTTPError(
            url="https://example.com/resource",
            code=405,
            msg="Method Not Allowed",
            hdrs={},
            fp=None,
        )
        self.addCleanup(err_405.close)
        mock_urlopen.side_effect = [err_405, _make_mock_response(status=200)]

        result = reference_checker.check_url_existence("https://example.com/resource")
        self.assertTrue(result)
        self.assertEqual(mock_urlopen.call_count, 2)
        self.assertEqual(mock_urlopen.call_args_list[0][0][0].get_method(), "HEAD")
        self.assertEqual(mock_urlopen.call_args_list[1][0][0].get_method(), "GET")

    @patch("reference_checker.urllib.request.urlopen")
    def test_network_error_returns_false(self, mock_urlopen):
        mock_urlopen.side_effect = urllib.error.URLError("Name or service not known")

        result = reference_checker.check_url_existence("https://nonexistent.invalid/page")
        self.assertFalse(result)


class TestValidateBibtex(unittest.TestCase):
    @patch("reference_checker.urllib.request.urlopen")
    def test_combines_article_crossref_and_online_url(self, mock_urlopen):
        bib = r"""
@article{vaswani2017,
  author = {Vaswani, Ashish and Shazeer, Noam},
  title = {Attention Is All You Need},
  year = {2017}
}

@online{python_docs,
  author = {Python Software Foundation},
  title = {Python 3 Documentation},
  url = {https://docs.python.org/3/}
}

@article{fake2099,
  author = {Nobody, John},
  title = {Completely Hallucinated Paper Title XYZ 9999},
  year = {2099}
}
"""
        crossref_ok = _make_mock_response(
            status=200,
            payload={"message": {"items": [{"title": ["Attention Is All You Need"]}]}},
        )
        url_ok = _make_mock_response(status=200)
        crossref_irrelevant = _make_mock_response(
            status=200,
            payload={"message": {"items": [{"title": ["Unrelated Botany Study"]}]}},
        )

        mock_urlopen.side_effect = [crossref_ok, url_ok, crossref_irrelevant]

        results = reference_checker.validate_bibtex(bib)
        self.assertEqual(
            results,
            {
                "vaswani2017": "VERIFICADA_E_VALIDA",
                "python_docs": "VERIFICADA_E_VALIDA",
                "fake2099": "FALHA_NA_VERIFICACAO",
            },
        )


if __name__ == "__main__":
    unittest.main()
