import difflib
import json
import re
import urllib.error
import urllib.parse
import urllib.request
from typing import Any, Dict, List, Tuple

# SCRIPT DE VALIDAÇÃO DE REFERÊNCIAS (Reference Checker)
# Objetivo: Garantir a veracidade de artigos e fontes citados no livro, prevenindo alucinações da IA.

USER_AGENT = "WriterKit-Antigravity/1.0"
REQUEST_TIMEOUT = 10
TITLE_SIMILARITY_THRESHOLD = 0.75
NON_ENTRY_TYPES = {"comment", "preamble", "string"}
ACADEMIC_ENTRY_TYPES = {"article", "inproceedings", "conference"}
WEB_ENTRY_TYPES = {"online", "misc"}


def _clean_braces(text: str) -> str:
    """Remove chaves BibTeX e normaliza espaços extras."""
    cleaned = text.replace("{", "").replace("}", "")
    return re.sub(r"\s+", " ", cleaned).strip()


def normalize_title(text: str) -> str:
    """Normaliza um título para comparação de similaridade (lowercase, sem chaves/pontuação/espaços extras)."""
    without_braces = text.replace("{", "").replace("}", "")
    lowered = without_braces.lower()
    without_punct = re.sub(r"[^\w\s]", " ", lowered)
    return re.sub(r"\s+", " ", without_punct).strip()


def _extract_balanced_braces(text: str, start_idx: int) -> Tuple[str, int]:
    """Extrai conteúdo entre chaves balanceadas {...} a partir de start_idx."""
    depth = 0
    i = start_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start_idx + 1 : i], i + 1
        i += 1
    return text[start_idx + 1 :], n


def _extract_quoted_value(text: str, start_idx: int) -> Tuple[str, int]:
    """Extrai conteúdo entre aspas \"...\" a partir de start_idx, respeitando chaves aninhadas."""
    depth = 0
    i = start_idx + 1
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == "\\" and i + 1 < n:
            i += 2
            continue
        if ch == "{":
            depth += 1
        elif ch == "}" and depth > 0:
            depth -= 1
        elif ch == '"' and depth == 0:
            return text[start_idx + 1 : i], i + 1
        i += 1
    return text[start_idx + 1 :], n


def _parse_entry_fields(body: str) -> Dict[str, str]:
    """Faz o parse dos pares chave=valor dentro do corpo de uma entrada BibTeX."""
    fields: Dict[str, str] = {}
    i = 0
    n = len(body)

    while i < n:
        # Pula espaços e vírgulas separadoras
        while i < n and body[i] in " \t\r\n,":
            i += 1
        if i >= n:
            break

        # Lê nome do campo
        key_start = i
        while i < n and (body[i].isalnum() or body[i] in "_-"):
            i += 1
        field_name = body[key_start:i].strip().lower()
        if not field_name:
            i += 1
            continue

        # Pula espaços até '='
        while i < n and body[i] in " \t\r\n":
            i += 1
        if i >= n or body[i] != "=":
            # Campo malformado; avança até a próxima vírgula
            while i < n and body[i] != ",":
                i += 1
            continue
        i += 1  # consome '='

        # Lê o valor (suportando concatenação com '#')
        parts: List[str] = []
        while True:
            while i < n and body[i] in " \t\r\n":
                i += 1
            if i >= n:
                break

            if body[i] == "{":
                part, i = _extract_balanced_braces(body, i)
                parts.append(part)
            elif body[i] == '"':
                part, i = _extract_quoted_value(body, i)
                parts.append(part)
            else:
                val_start = i
                while i < n and body[i] not in ",#\r\n":
                    i += 1
                parts.append(body[val_start:i].strip())

            while i < n and body[i] in " \t\r\n":
                i += 1
            if i < n and body[i] == "#":
                i += 1
                continue
            break

        raw_value = "".join(parts)
        fields[field_name] = re.sub(r"\s+", " ", raw_value).strip()

    return fields


def parse_bibtex_entries(bibtex_content: str) -> List[Dict[str, Any]]:
    """Parser BibTeX robusto com suporte a chaves aninhadas, aspas e múltiplos tipos de entrada."""
    entries: List[Dict[str, Any]] = []
    i = 0
    n = len(bibtex_content)

    while i < n:
        ch = bibtex_content[i]

        # Ignora comentários de linha fora de entradas
        if ch == "%":
            newline_idx = bibtex_content.find("\n", i)
            i = n if newline_idx == -1 else newline_idx + 1
            continue

        if ch != "@":
            i += 1
            continue

        i += 1  # consome '@'
        while i < n and bibtex_content[i] in " \t\r\n":
            i += 1

        type_start = i
        while i < n and (bibtex_content[i].isalnum() or bibtex_content[i] in "_-"):
            i += 1
        entry_type = bibtex_content[type_start:i].strip().lower()

        while i < n and bibtex_content[i] in " \t\r\n":
            i += 1
        if not entry_type or i >= n or bibtex_content[i] not in "{(":
            continue

        open_delim = bibtex_content[i]
        close_delim = "}" if open_delim == "{" else ")"
        body_start = i + 1
        depth = 1
        in_quotes = False
        i += 1

        while i < n and depth > 0:
            c = bibtex_content[i]
            if c == "\\" and i + 1 < n:
                i += 2
                continue
            if c == '"' and depth == 1:
                in_quotes = not in_quotes
            elif not in_quotes:
                if c == open_delim:
                    depth += 1
                elif c == close_delim:
                    depth -= 1
                    if depth == 0:
                        break
            i += 1

        body = bibtex_content[body_start:i]
        i += 1  # consome delimitador de fechamento

        if entry_type in NON_ENTRY_TYPES:
            continue

        comma_idx = body.find(",")
        if comma_idx == -1:
            ref_id = body.strip()
            fields: Dict[str, str] = {}
        else:
            ref_id = body[:comma_idx].strip()
            fields = _parse_entry_fields(body[comma_idx + 1 :])

        if ref_id:
            entries.append(
                {
                    "entry_type": entry_type,
                    "ref_id": ref_id,
                    "fields": fields,
                }
            )

    return entries


def _clean_doi(doi: str) -> str:
    """Remove prefixos comuns de DOI (ex.: https://doi.org/ ou doi:)."""
    cleaned = _clean_braces(doi).strip()
    cleaned = re.sub(r"^https?://(dx\.)?doi\.org/", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"^doi:\s*", "", cleaned, flags=re.IGNORECASE)
    return cleaned.strip()


def check_paper_existence(title: str, first_author: str = "", doi: str = "") -> bool:
    """Valida a existência de um trabalho acadêmico via CrossRef (por DOI ou busca de título/autor)."""
    headers = {"User-Agent": USER_AGENT}

    # 1. Validação direta por DOI, quando disponível
    if doi and doi.strip():
        clean_doi = _clean_doi(doi)
        if not clean_doi:
            return False
        encoded_doi = urllib.parse.quote(clean_doi, safe="/")
        doi_url = f"https://api.crossref.org/works/{encoded_doi}"
        try:
            req = urllib.request.Request(doi_url, headers=headers)
            with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
                return response.status == 200
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            print(f"Erro ao validar DOI na CrossRef ({clean_doi}): {e}")
            return False

    # 2. Busca por título (e autor opcional) com verificação de similaridade
    clean_query_title = _clean_braces(title)
    norm_query = normalize_title(clean_query_title)
    if not norm_query:
        return False

    base_url = "https://api.crossref.org/works?"
    query_params: Dict[str, Any] = {"query.title": clean_query_title, "rows": 5}
    clean_author = _clean_braces(first_author)
    if clean_author:
        query_params["query.author"] = clean_author

    url = base_url + urllib.parse.urlencode(query_params)

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
            if response.status != 200:
                return False
            data = json.loads(response.read().decode("utf-8"))
            items = data.get("message", {}).get("items", [])
            for item in items:
                item_titles = item.get("title", [])
                if isinstance(item_titles, str):
                    item_titles = [item_titles]
                for candidate_title in item_titles:
                    norm_candidate = normalize_title(candidate_title)
                    if not norm_candidate:
                        continue
                    similarity = difflib.SequenceMatcher(
                        None, norm_query, norm_candidate
                    ).ratio()
                    if similarity >= TITLE_SIMILARITY_THRESHOLD:
                        return True
            return False
    except (urllib.error.URLError, TimeoutError, OSError, ValueError) as e:
        print(f"Erro ao acessar CrossRef: {e}")
        return False


def check_url_existence(url: str) -> bool:
    """Valida a existência de uma URL via HTTP HEAD (com fallback para GET em caso de HTTP 405)."""
    clean_url = _clean_braces(url).strip()
    parsed = urllib.parse.urlparse(clean_url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        return False

    headers = {"User-Agent": USER_AGENT}

    try:
        req = urllib.request.Request(clean_url, headers=headers, method="HEAD")
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as response:
            return 200 <= response.status < 400
    except urllib.error.HTTPError as e:
        if e.code == 405:
            try:
                req_get = urllib.request.Request(clean_url, headers=headers, method="GET")
                with urllib.request.urlopen(req_get, timeout=REQUEST_TIMEOUT) as response:
                    return 200 <= response.status < 400
            except (urllib.error.URLError, TimeoutError, OSError) as get_err:
                print(f"Erro ao validar URL via GET ({clean_url}): {get_err}")
                return False
        print(f"Erro HTTP ao validar URL ({clean_url}): {e}")
        return False
    except (urllib.error.URLError, TimeoutError, OSError) as e:
        print(f"Erro ao validar URL ({clean_url}): {e}")
        return False


def validate_bibtex(bibtex_content: str) -> Dict[str, str]:
    """Valida todas as entradas BibTeX e retorna o mapa {ref_id: status}."""
    results: Dict[str, str] = {}
    entries = parse_bibtex_entries(bibtex_content)

    for entry in entries:
        entry_type = entry["entry_type"]
        ref_id = entry["ref_id"]
        fields = entry["fields"]

        title = fields.get("title", "").strip()
        author_field = fields.get("author", "").strip()
        first_author = (
            re.split(r"\s+and\s+", author_field, maxsplit=1, flags=re.IGNORECASE)[0].strip()
            if author_field
            else ""
        )
        doi = fields.get("doi", "").strip()
        url = fields.get("url", "").strip()

        if not (title or doi or url):
            continue

        label = _clean_braces(title) if title else (doi or url)
        print(f"Verificando referência [{ref_id}] (@{entry_type}): {label}...")

        if doi:
            is_valid = check_paper_existence(title, first_author, doi=doi)
        elif url and (entry_type in WEB_ENTRY_TYPES or entry_type not in ACADEMIC_ENTRY_TYPES):
            is_valid = check_url_existence(url)
        elif title:
            is_valid = check_paper_existence(title, first_author)
        else:
            is_valid = False

        results[ref_id] = "VERIFICADA_E_VALIDA" if is_valid else "FALHA_NA_VERIFICACAO"

    return results


if __name__ == "__main__":
    import glob
    import os
    import sys

    bibtex_path = None
    if len(sys.argv) >= 2:
        bibtex_path = sys.argv[1]
    else:
        # Tenta encontrar arquivos .bib no diretório atual ou subdiretórios
        bib_files = glob.glob("*.bib") + glob.glob("chapters/*.bib") + glob.glob("configs/*.bib")
        if bib_files:
            bibtex_path = bib_files[0]
            print(f"Nenhum arquivo especificado. Usando o primeiro encontrado: {bibtex_path}")
        else:
            print("Nenhum arquivo .bib encontrado.")
            sys.exit(0)  # Retorna sucesso se não houver referências a verificar

    if bibtex_path and os.path.exists(bibtex_path):
        try:
            with open(bibtex_path, "r", encoding="utf-8") as f:
                content = f.read()
            results = validate_bibtex(content)
            print("\nResultados da Validação:")
            print(json.dumps(results, indent=2))

            any_failed = any(status == "FALHA_NA_VERIFICACAO" for status in results.values())
            if any_failed:
                print("\nAlerta: Algumas referências falharam na verificação!")
                sys.exit(1)
            else:
                print("\nSucesso: Todas as referências foram validadas com sucesso.")
                sys.exit(0)
        except Exception as e:
            print(f"Erro ao ler o arquivo {bibtex_path}: {e}")
            sys.exit(1)
    else:
        print(f"Arquivo não encontrado: {bibtex_path}")
        sys.exit(1)
