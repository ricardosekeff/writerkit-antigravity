"""Realistic Demo Mode simulator exercising all Visual WriterKit choreography rules."""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from typing import Any, Dict, Optional

from book_store import ArchivedBookReadOnlyError, BookNotFoundError, BookStore
from events import EventBus
from orchestrator import (
    build_default_custom_template,
    build_initial_memory,
    build_main_tex_from_template,
    extract_latex_dna_from_files,
    load_template_from_local_path,
    stage_template_in_project,
)


def _escape_latex(text: str) -> str:
    replacements = {
        "\\": r"\textbackslash{}",
        "&": r"\&",
        "%": r"\%",
        "$": r"\$",
        "#": r"\#",
        "_": r"\_",
        "{": r"\{",
        "}": r"\}",
    }
    out = text
    for old, new in replacements.items():
        out = out.replace(old, new)
    return out


class DemoSimulator:
    """Drives a full editorial workflow with realistic waits, desk visits, boss waving, and LaTeX output."""

    def __init__(
        self,
        event_bus: EventBus,
        book_store: BookStore,
        delay_scale: float = 1.0,
    ) -> None:
        self.event_bus = event_bus
        self.book_store = book_store
        self.delay_scale = max(0.0, delay_scale)

    async def _pause(self, seconds: float) -> None:
        if self.delay_scale > 0 and seconds > 0:
            await asyncio.sleep(seconds * self.delay_scale)

    async def run_demo_workflow(
        self,
        topic: Optional[str] = None,
        config: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Run the complete demo choreography and deliver a real LaTeX .zip on the Boss's desk."""
        self.event_bus.clear_audit_timeline()
        cfg = config or {}
        book_topic = (str(cfg.get("bookTitle") or topic or "Arquitetura de Sistemas Agênticos em Python")).strip()
        book_title = book_topic if len(book_topic) <= 72 else f"{book_topic[:69]}..."

        project_dir = self.book_store.init_project_workspace(book_title)
        demo_template_local_path = str(cfg.get("templatePath") or "").strip() or None
        demo_template_info: Dict[str, Any] = {}

        await self.event_bus.set_agent_state(
            "boss", "WORKING_AT_DESK", f"Recebendo pedido: {book_title}"
        )
        await self._pause(0.6)

        # 1. Boss talks to setup & handles template (existing vs create from scratch with preview)
        template_mode = str(cfg.get("templateMode") or "create").strip().lower()
        demo_mem = build_initial_memory(book_title, book_topic, config=cfg)
        demo_template_files: Dict[str, str] = {}
        if template_mode == "existing":
            raw_up = cfg.get("templateFiles")
            if isinstance(raw_up, dict):
                demo_template_files.update({k: v for k, v in raw_up.items() if isinstance(v, str)})
            if not demo_template_files and cfg.get("templatePath"):
                demo_template_files.update(load_template_from_local_path(str(cfg["templatePath"])))

        await self.event_bus.send_agent_message(
            "boss",
            "setup",
            (
                "Crie um template LaTeX do zero e configure os pilares."
                if template_mode == "create"
                else "Extraia o DNA do template enviado e configure os pilares."
            ),
            f"Olá Setup! Recebemos o pedido do livro '{book_title}' (modo template: {template_mode}).",
        )
        await self.event_bus.set_agent_state(
            "setup", "WORKING_AT_DESK", "Preparando template LaTeX e pilares editoriais"
        )
        await self._pause(0.9)

        if template_mode == "create":
            demo_template_files = build_default_custom_template(book_title, demo_mem)
            demo_template_info = stage_template_in_project(project_dir, demo_template_files)
            dna = demo_template_info["dna"]
            await self.event_bus.send_agent_message(
                "setup",
                "boss",
                "Template LaTeX criado do zero pronto para aprovação!",
                "Setup criou `main.tex` e `configs/writerkit-style.sty` com cores, macros e `listings` configurados.",
            )
            await self.event_bus.set_agent_state("setup", "IDLE_AT_DESK", "")
            await self._pause(0.6)

            await self.event_bus.ask_user(
                question=(
                    f"### 🎨 Template LaTeX criado do zero para **{book_title}**\n\n"
                    "Clique em **👁️ Visualizar Template Criado** abaixo para inspecionar os arquivos gerados "
                    "e confirme se você aceita este template."
                ),
                context="Confirmação de Template (Fase I — WriterKit)",
                template_preview={
                    "title": f"Template LaTeX — {book_title}",
                    "files": [
                        {"path": k, "content": v}
                        for k, v in sorted(demo_template_files.items())
                    ],
                    "dna": dna,
                },
            )
        else:
            if demo_template_files:
                demo_template_info = stage_template_in_project(
                    project_dir, demo_template_files, template_local_path=demo_template_local_path
                )
            await self.event_bus.send_agent_message(
                "setup",
                "boss",
                f"DNA do template importado ({len(demo_template_files)} arquivo(s)) extraído!",
                "Setup analisou os arquivos do template enviado pelo autor e gravou o DNA em memory.json.",
            )
            await self.event_bus.set_agent_state("setup", "IDLE_AT_DESK", "")
            await self._pause(0.6)

        await self.event_bus.send_agent_message(
            "boss",
            "planning",
            "Elabore uma ementa enxuta de 3 capítulos.",
            f"Planejamento, prepare a estrutura didática de 3 capítulos para '{book_title}' alinhada com o Setup.",
        )
        await self.event_bus.set_agent_state(
            "planning", "WORKING_AT_DESK", "Estruturando ementa de 3 capítulos"
        )
        await self._pause(1.1)

        # 2. REAL WAITING SCENARIO:
        # drafting leaves its desk to talk to code, while planning goes to talk to drafting
        # forcing planning to wait at drafting's desk until drafting returns!
        await self.event_bus.set_agent_state(
            "code", "WORKING_AT_DESK", "Preparando snippets de exemplo"
        )
        await self.event_bus.send_agent_message(
            "drafting",
            "code",
            "Vamos alinhar os exemplos Python do Capítulo 1?",
            "Redação foi até a mesa de Código para alinhar os blocos de código que entrarão no Capítulo 1.",
        )
        await self._pause(0.5)

        await self.event_bus.send_agent_message(
            "planning",
            "drafting",
            "Trouxe o esboço dos 3 capítulos para alinharmos.",
            "Planejamento foi até a mesa de Redação (que está falando com Código) e aguarda o retorno para repassar a ementa.",
        )
        await self._pause(1.4)

        await self.event_bus.send_agent_message(
            "code",
            "drafting",
            "Combinado! Exemplos testados e prontos.",
            "Código confirmou os exemplos de orquestração em Python e devolveu para Redação retornar à sua mesa.",
        )
        await self.event_bus.set_agent_state("code", "IDLE_AT_DESK", "")
        await self._pause(0.9)

        await self.event_bus.send_agent_message(
            "drafting",
            "planning",
            "Voltei! Ementa recebida e alinhada.",
            "Redação retornou à mesa, recebeu o alinhamento de Planejamento e confirmou a divisão dos 3 capítulos.",
        )
        await self._pause(0.8)

        # 3. Planning delivers syllabus to Boss -> Boss waves to user (BOSS_ASK_USER)
        syllabus_summary = (
            "Cap. 1: Fundamentos e Pilares da Arquitetura Agêntica; "
            "Cap. 2: Orquestração, Memória e Ferramentas em Python; "
            "Cap. 3: Validação, Revisão Contínua e Publicação LaTeX."
        )
        await self.event_bus.send_agent_message(
            "planning",
            "boss",
            "Ementa de 3 capítulos pronta para aprovação.",
            f"Planejamento entregou a ementa ao Chefe: {syllabus_summary}",
        )
        await self.event_bus.set_agent_state("planning", "IDLE_AT_DESK", "")
        await self._pause(0.7)

        demo_syllabus_md = (
            f"### Ementa Completa — {book_title}\n\n"
            "1. **Capítulo 1 — Fundamentos e Pilares da Arquitetura Agêntica**\n"
            "   - Objetivos: compreender papéis, memória estruturada e orquestração.\n"
            "2. **Capítulo 2 — Orquestração, Memória e Ferramentas em Python**\n"
            "   - Objetivos: implementar exemplos validados em Python com mapeamento `literate`.\n"
            "3. **Capítulo 3 — Validação, Revisão Contínua e Publicação LaTeX**\n"
            "   - Objetivos: aplicar checklist oficial, `reference_checker.py` e empacotamento."
        )
        user_reply = await self.event_bus.ask_user(
            question=(
                f"{demo_syllabus_md}\n\n"
                "**Você aprova esta ementa ou gostaria de incluir algum ajuste?**"
            ),
            context=syllabus_summary,
            inspection={
                "title": f"📑 Ementário Completo — {book_title}",
                "kind": "syllabus",
                "markdown": demo_syllabus_md,
            },
        )

        await self.event_bus.system_notice(
            f"Chefe recebeu sua resposta: \"{user_reply}\". Iniciando produção dos capítulos!",
            level="info",
        )
        await self._pause(0.6)

        # 4. Boss coordinates drafting, code, integration, review, validation, publication
        await self.event_bus.send_agent_message(
            "boss",
            "drafting",
            "Ementa aprovada! Redija os 3 capítulos.",
            f"Usuário aprovou a ementa com observação: '{user_reply}'. Redija os capítulos com clareza didática.",
        )
        await self.event_bus.set_agent_state(
            "drafting", "WORKING_AT_DESK", "Redigindo capítulos em LaTeX"
        )
        await self._pause(0.9)

        await self.event_bus.send_agent_message(
            "boss",
            "code",
            "Implemente os exemplos práticos de código.",
            f"Produza listagens limpas e comentadas considerando: '{user_reply}'.",
        )
        await self.event_bus.set_agent_state(
            "code", "WORKING_AT_DESK", "Escrevendo exemplos de código"
        )
        await self._pause(1.2)

        await self.event_bus.send_agent_message(
            "drafting",
            "integration",
            "Rascunhos dos capítulos prontos para integração.",
            "Redação entregou os arquivos chapters/cap01.tex, cap02.tex e cap03.tex para Integração.",
        )
        await self.event_bus.set_agent_state("drafting", "IDLE_AT_DESK", "")
        await self._pause(0.8)

        await self.event_bus.send_agent_message(
            "code",
            "integration",
            "Snippets Python validados enviados.",
            "Código entregou os exemplos formatados para inserção nos capítulos.",
        )
        await self.event_bus.set_agent_state("code", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "integration", "WORKING_AT_DESK", "Integrando narrativa e código"
        )
        await self._pause(1.1)

        await self.event_bus.send_agent_message(
            "integration",
            "review",
            "Manuscrito integrado pronto para revisão.",
            "Integração consolidou os capítulos e encaminhou para Revisão editorial e técnica.",
        )
        await self.event_bus.set_agent_state("integration", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "review", "WORKING_AT_DESK", "Revisando rigor técnico e fluidez"
        )
        await self._pause(1.1)

        await self.event_bus.send_agent_message(
            "review",
            "validation",
            "Revisão ok! Validar compilação e referências.",
            "Revisão aprovou a fluidez didática e encaminhou para Validação de referências e sintaxe LaTeX.",
        )
        await self.event_bus.set_agent_state("review", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "validation", "WORKING_AT_DESK", "Validando LaTeX e bibliografia"
        )
        await self.event_bus.send_agent_thought(
            "validation",
            "🔍 Executando reference_checker.py e verificando ambientes \\begin/\\end...",
            kind="tool_call",
        )
        await self._pause(0.8)

        # Demonstra 1 ciclo de auto-correção (1/3): validation -> revision -> validation
        await self.event_bus.send_agent_message(
            "validation",
            "revision",
            "Auto-correção 1/3: ajustar citação no Cap. 2.",
            "Validação detectou uma citação sem ano no Capítulo 2 e acionou o loop de auto-correção (ciclo 1/3).",
        )
        await self.event_bus.set_agent_state("validation", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "revision", "WORKING_AT_DESK", "Auto-correção 1/3 em chapters/cap02.tex"
        )
        await self.event_bus.send_agent_thought(
            "revision",
            "🛠️ Corrigindo referência BibTeX e balanceando ambientes LaTeX (ciclo 1/3)...",
            kind="thought",
        )
        await self._pause(0.9)

        await self.event_bus.send_agent_message(
            "revision",
            "validation",
            "Correção 1/3 aplicada! Pode revalidar.",
            "Refinamento corrigiu a referência e devolveu para nova passagem da Validação.",
        )
        await self.event_bus.set_agent_state("revision", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "validation", "WORKING_AT_DESK", "Revalidando após auto-correção 1/3"
        )
        await self.event_bus.send_agent_thought(
            "validation",
            "✅ Revalidação concluída: 100% das referências e ambientes LaTeX aprovados!",
            kind="thought",
        )
        await self._pause(0.8)

        await self.event_bus.send_agent_message(
            "validation",
            "publication",
            "Tudo validado! Pode gerar o pacote final.",
            "Validação confirmou sintaxe LaTeX, referências BibTeX e consistência do memory.json.",
        )
        await self.event_bus.set_agent_state("validation", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "publication", "WORKING_AT_DESK", "Empacotando projeto LaTeX (.zip)"
        )
        await self._pause(1.0)

        # 5. Build real compilable LaTeX project and deliver to Boss's desk
        files_dict = self._build_demo_latex_project(
            book_title, user_reply, template_info=demo_template_info
        )
        book = self.book_store.create_book_package(
            title=book_title,
            summary=f"Livro completo em LaTeX (3 capítulos). Nota de aprovação: {user_reply[:80]}",
            files_dict=files_dict,
            project_dir=project_dir,
        )

        await self.event_bus.send_agent_message(
            "publication",
            "boss",
            "Livro finalizado e entregue na sua mesa!",
            f"Publicação empacotou '{book_title}' ({book['bookId']}.zip) com main.tex, capítulos, memory.json e references.bib.",
        )
        await self.event_bus.set_agent_state("publication", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state("boss", "IDLE_AT_DESK", "")

        await self.event_bus.emit({"type": "BOOK_READY", "book": book})
        return book

    async def handle_demo_feedback(
        self, book_id: str, comment: str
    ) -> Optional[Dict[str, Any]]:
        """Process user feedback on the active desk book: boss -> review -> revision -> publication."""
        try:
            desk_book = self.book_store.assert_feedback_allowed(book_id)
        except (ArchivedBookReadOnlyError, BookNotFoundError) as exc:
            await self.event_bus.system_notice(str(exc), level="warning")
            return None

        await self.event_bus.set_agent_state(
            "boss", "WORKING_AT_DESK", "Coordenando ajustes solicitados"
        )
        await self._pause(0.5)

        await self.event_bus.send_agent_message(
            "boss",
            "review",
            "O usuário pediu ajustes no livro da mesa.",
            f"Feedback recebido para '{desk_book['title']}': {comment}",
        )
        await self.event_bus.set_agent_state(
            "review", "WORKING_AT_DESK", "Analisando comentário do usuário"
        )
        await self._pause(1.0)

        await self.event_bus.send_agent_message(
            "review",
            "revision",
            "Aplique o ajuste solicitado no Capítulo 1.",
            f"Revisão mapeou o pedido do usuário ('{comment}') e encaminhou diretrizes para Refinamento.",
        )
        await self.event_bus.set_agent_state("review", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "revision", "WORKING_AT_DESK", "Incorporando feedback no LaTeX"
        )
        await self._pause(1.1)

        await self.event_bus.send_agent_message(
            "revision",
            "publication",
            "Texto revisado pronto para nova edição.",
            "Refinamento incorporou o comentário do usuário em chapters/cap01.tex e atualizou memory/memory.json.",
        )
        await self.event_bus.set_agent_state("revision", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state(
            "publication", "WORKING_AT_DESK", "Gerando nova versão do pacote"
        )
        await self._pause(1.0)

        files_dict = self.book_store.read_desk_book_files()
        next_version = int(desk_book.get("version", 1)) + 1

        cap01 = files_dict.get("chapters/cap01.tex", "\\chapter{Fundamentos}\n")
        cap01 += (
            f"\n\\section{{Revisão v{next_version} — Feedback do Autor}}\n"
            f"Ajuste incorporado conforme solicitação: \\textit{{{_escape_latex(comment)}}}.\n"
        )
        files_dict["chapters/cap01.tex"] = cap01

        try:
            memory_data = json.loads(files_dict.get("memory/memory.json", "{}"))
        except json.JSONDecodeError:
            memory_data = build_initial_memory(desk_book["title"], desk_book["title"])
        dlog = memory_data.get("decision_log")
        if not isinstance(dlog, list):
            dlog = []
        dlog.append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "phase": f"User Feedback Revision (v{next_version})",
                "status": "COMPLETED",
                "notes": f"Feedback aplicado: {comment}",
            }
        )
        memory_data["decision_log"] = dlog
        if isinstance(memory_data.get("project"), dict):
            memory_data["project"]["status"] = f"Revisado (v{next_version})"
        files_dict["memory/memory.json"] = json.dumps(
            memory_data, ensure_ascii=False, indent=2
        )

        updated_book = self.book_store.create_book_package(
            title=desk_book["title"],
            summary=f"Versão v{next_version} revisada com feedback: {comment[:90]}",
            files_dict=files_dict,
            book_id=book_id,
            version=next_version,
        )

        await self.event_bus.send_agent_message(
            "publication",
            "boss",
            f"Nova versão v{next_version} entregue na mesa!",
            f"Publicação atualizou o pacote {book_id}.zip para a versão v{next_version} incorporando o feedback.",
        )
        await self.event_bus.set_agent_state("publication", "IDLE_AT_DESK", "")
        await self.event_bus.set_agent_state("boss", "IDLE_AT_DESK", "")

        await self.event_bus.emit({"type": "BOOK_READY", "book": updated_book})
        return updated_book

    def _build_demo_latex_project(
        self,
        title: str,
        user_approval: str,
        template_info: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, str]:
        safe_title = _escape_latex(title)
        safe_note = _escape_latex(user_approval)
        chapter_files = ["chapters/cap01.tex", "chapters/cap02.tex", "chapters/cap03.tex"]

        tpl_main = (template_info or {}).get("main_tex_content")
        if tpl_main:
            main_tex = build_main_tex_from_template(
                tpl_main,
                title=title,
                chapter_files=chapter_files,
                bib_file="references.bib",
            )
        else:
            main_tex = (
                "\\documentclass[12pt,a4paper]{book}\n"
                "\\usepackage[utf8]{inputenc}\n"
                "\\usepackage[T1]{fontenc}\n"
                "\\usepackage[brazil]{babel}\n"
                "\\usepackage{listings}\n"
                "\\usepackage{hyperref}\n"
                f"\\title{{{safe_title}}}\n"
                "\\author{Editora Visual WriterKit}\n"
                "\\date{\\today}\n"
                "\\begin{document}\n"
                "\\maketitle\n"
                "\\tableofcontents\n"
                "\\input{chapters/cap01}\n"
                "\\input{chapters/cap02}\n"
                "\\input{chapters/cap03}\n"
                "\\bibliographystyle{plain}\n"
                "\\bibliography{references}\n"
                "\\end{document}\n"
            )

        cap01_tex = (
            "\\chapter{Fundamentos e Pilares Editoriais}\n"
            "Este capítulo apresenta os fundamentos da arquitetura multiagente aplicada "
            "à autoria técnica estruturada com WriterKit \\cite{writerkit2026}.\n\n"
            "\\section{Diretriz de Aprovação do Autor}\n"
            f"A ementa foi aprovada com a seguinte observação: \\textit{{{safe_note}}}.\n"
        )

        cap02_tex = (
            "\\chapter{Orquestração e Exemplos em Python}\n"
            "A coordenação entre agentes especialistas garante separação clara de responsabilidades.\n\n"
            "\\begin{lstlisting}[language=Python]\n"
            "async def dispatch(agent, task):\n"
            "    return await agent.execute(task)\n"
            "\\end{lstlisting}\n"
        )

        cap03_tex = (
            "\\chapter{Validação, Revisão e Publicação}\n"
            "Todo manuscrito passa por revisão técnica, validação de referências BibTeX "
            "e empacotamento final pronto para compilação em LaTeX.\n"
        )

        demo_memory = build_initial_memory(title, title)
        demo_memory["project"]["status"] = "Concluído (Modo Demo)"
        demo_memory["chapters"] = [
            {"number": 1, "title": "Fundamentos e Pilares Editoriais", "status": "Published", "validation": "Approved"},
            {"number": 2, "title": "Orquestração e Exemplos em Python", "status": "Published", "validation": "Approved"},
            {"number": 3, "title": "Validação, Revisão e Publicação", "status": "Published", "validation": "Approved"},
        ]
        demo_memory["decision_log"].append(
            {
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "phase": "User Approval Gate",
                "status": "APPROVED",
                "notes": f"Aprovação do autor: {user_approval}",
            }
        )
        memory_json = json.dumps(demo_memory, ensure_ascii=False, indent=2)

        references_bib = (
            "@book{writerkit2026,\n"
            f"  title = {{{title}}},\n"
            "  author = {Equipe Editorial Visual WriterKit},\n"
            "  year = {2026},\n"
            "  publisher = {WriterKit Press}\n"
            "}\n"
        )

        return {
            "main.tex": main_tex,
            "chapters/cap01.tex": cap01_tex,
            "chapters/cap02.tex": cap02_tex,
            "chapters/cap03.tex": cap03_tex,
            "memory/memory.json": memory_json,
            "references.bib": references_bib,
        }
