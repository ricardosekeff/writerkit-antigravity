import re
import urllib.request
import urllib.error
import urllib.parse
import json
from typing import Dict

# SCRIPT DE VALIDAÇÃO DE REFERÊNCIAS (Reference Checker)
# Objetivo: Garantir a veracidade de artigos citados no livro, prevenindo alucinações da IA.

def check_paper_existence(title: str, first_author: str = "") -> bool:
    base_url = "https://api.crossref.org/works?"
    query_params = {"query.title": title, "rows": 3}
    if first_author:
        query_params["query.author"] = first_author
        
    url = base_url + urllib.parse.urlencode(query_params)
    
    try:
        req = urllib.request.Request(url, headers={'User-Agent': 'WriterKit-Antigravity/1.0'})
        with urllib.request.urlopen(req) as response:
            if response.status == 200:
                data = json.loads(response.read().decode())
                items = data.get("message", {}).get("items", [])
                if items:
                    return True
                return False
    except urllib.error.URLError as e:
        print(f"Erro ao acessar CrossRef: {e}")
        return False

def validate_bibtex(bibtex_content: str) -> Dict[str, str]:
    results = {}
    entries = bibtex_content.split("@")
    for entry in entries[1:]:
        title_match = re.search(r'title\s*=\s*[{"]([^}"]+)[}"]', entry, re.IGNORECASE)
        author_match = re.search(r'author\s*=\s*[{"]([^}"]+)[}"]', entry, re.IGNORECASE)
        id_match = re.search(r'^[^\{]+\{([^,]+),', entry)
        
        if title_match and id_match:
            ref_id = id_match.group(1).strip()
            title = title_match.group(1).strip()
            author = author_match.group(1).split(' and ')[0].strip() if author_match else ""
            
            print(f"Verificando referência [{ref_id}]: {title}...")
            is_valid = check_paper_existence(title, author)
            results[ref_id] = "VERIFICADA_E_VALIDA" if is_valid else "FALHA_NA_VERIFICACAO"
            
    return results

if __name__ == "__main__":
    import sys
    import os
    import glob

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
            with open(bibtex_path, 'r', encoding='utf-8') as f:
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

