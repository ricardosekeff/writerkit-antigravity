import { marked } from 'marked';
import DOMPurify from 'dompurify';

marked.setOptions({
  breaks: true,
  gfm: true,
});

/**
 * Converte texto Markdown em HTML seguro e bem formatado para leitura fácil.
 */
export function renderMarkdown(rawText) {
  const text = String(rawText || '').trim();
  if (!text) return '';
  const html = marked.parse(text);
  return DOMPurify.sanitize(html);
}

/**
 * Remove marcações Markdown cruas para prévia curta em balões sobre os personagens.
 */
export function stripMarkdownForBubble(rawText, maxLen = 46) {
  const plain = String(rawText || '')
    .replace(/```[\s\S]*?```/g, '[código]')
    .replace(/`([^`]+)`/g, '$1')
    .replace(/!\[([^\]]*)\]\([^)]+\)/g, '$1')
    .replace(/\[([^\]]+)\]\([^)]+\)/g, '$1')
    .replace(/^[ \t]*#{1,6}[ \t]+/gm, '')
    .replace(/^[ \t]*>[ \t]?/gm, '')
    .replace(/^[ \t]*[-*+][ \t]+/gm, '')
    .replace(/(\*\*|__|\*|_|~~)/g, '')
    .replace(/\s+/g, ' ')
    .trim();

  if (plain.length <= maxLen) return plain;
  return `${plain.slice(0, maxLen - 3).trimEnd()}...`;
}
