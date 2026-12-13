// Small, safe renderer for doc passages: builds React elements, never innerHTML.
// Handles the MkDocs flavour used by indexed docs: `/// tip` admonitions,
// `//// tab | X` blocks (first tab kept), `{* file *}` / `{!file!}` includes.

function sourceBase(sourceUrl) {
  // https://github.com/o/r/blob/<sha>/docs/en/docs/x.md -> https://github.com/o/r/blob/<sha>/
  const match = sourceUrl?.match(/^(https:\/\/github\.com\/[^/]+\/[^/]+\/blob\/[^/]+\/)/);
  return match ? match[1] : null;
}

function cleanText(text) {
  return text
    .replace(/<\/?[a-zA-Z][^>]*>/g, '')
    .replace(/(\]\([^)]*\))\{[^}]*\}/g, '$1');
}

function inline(text, keyBase) {
  const out = [];
  const pattern = /(`[^`]+`)|\[([^\]]+)\]\(([^)\s]+)\)|\*\*([^*]+)\*\*|\*([^*\s][^*]*)\*/g;
  let last = 0;
  let match;
  let i = 0;
  while ((match = pattern.exec(text))) {
    if (match.index > last) out.push(text.slice(last, match.index));
    const key = `${keyBase}-${i++}`;
    if (match[1]) out.push(<code key={key}>{match[1].slice(1, -1)}</code>);
    else if (match[2]) {
      const href = /^https?:\/\//.test(match[3]) ? match[3] : null;
      out.push(href ? <a key={key} href={href} target="_blank" rel="noopener noreferrer">{match[2].replace(/`/g, "")}</a> : <span key={key}>{match[2].replace(/`/g, "")}</span>);
    } else if (match[4]) out.push(<strong key={key}>{match[4]}</strong>);
    else if (match[5]) out.push(<em key={key}>{match[5]}</em>);
    last = pattern.lastIndex;
  }
  if (last < text.length) out.push(text.slice(last));
  return out;
}

function includeLink(line, base) {
  const match = line.match(/^\s*\{[*!]\s*(\S+)/);
  const path = match?.[1].replace(/!$/, '').replace(/^(\.\.\/)+/, '');
  if (!path) return null;
  return { path, href: base ? base + path : null };
}

function parseBlocks(lines, base) {
  const blocks = [];
  let i = 0;
  while (i < lines.length) {
    const line = lines[i];
    if (!line.trim()) { i++; continue; }

    if (line.startsWith('```')) {
      const body = [];
      i++;
      while (i < lines.length && !lines[i].startsWith('```')) body.push(lines[i++]);
      i++;
      blocks.push({ type: 'code', text: body.join('\n') });
      continue;
    }

    const tab = line.match(/^(\/{4,})\s*tab\s*\|\s*(.*)$/);
    if (tab) {
      // Keep the first tab of a run; skip the rest.
      const fence = tab[1];
      const body = [];
      i++;
      while (i < lines.length && lines[i].trim() !== fence) body.push(lines[i++]);
      i++;
      const seenTab = blocks.at(-1)?.type === 'tab';
      if (!seenTab) blocks.push({ type: 'tab', label: tab[2].trim(), children: parseBlocks(body, base) });
      continue;
    }

    const adm = line.match(/^(\/{3})\s*(\w+)\s*(.*)$/);
    if (adm) {
      const body = [];
      i++;
      while (i < lines.length && lines[i].trim() !== '///') body.push(lines[i++]);
      i++;
      blocks.push({ type: 'callout', kind: adm[2].toLowerCase(), title: adm[3].replace(/^\|\s*/, ''), children: parseBlocks(body, base) });
      continue;
    }

    if (/^\s*\{[*!]/.test(line)) {
      const inc = includeLink(line, base);
      if (inc) blocks.push({ type: 'include', ...inc });
      i++;
      continue;
    }

    const heading = line.match(/^(#{1,6})\s+(.*)$/);
    if (heading) { blocks.push({ type: 'heading', text: heading[2] }); i++; continue; }

    if (/^\s*([-*]|\d+\.)\s+/.test(line)) {
      const ordered = /^\s*\d+\./.test(line);
      const items = [];
      while (i < lines.length && /^\s*([-*]|\d+\.)\s+/.test(lines[i])) {
        items.push(lines[i].replace(/^\s*([-*]|\d+\.)\s+/, ''));
        i++;
      }
      blocks.push({ type: 'list', ordered, items });
      continue;
    }

    const para = [];
    while (i < lines.length && lines[i].trim() && !/^(```|\/{3,}|#{1,6}\s|\s*\{[*!]|\s*([-*]|\d+\.)\s)/.test(lines[i])) {
      para.push(lines[i++].trim());
    }
    if (para.length) blocks.push({ type: 'p', text: para.join(' ') });
    else i++;
  }
  return blocks;
}

function renderBlocks(blocks, keyBase = 'b') {
  return blocks.map((block, index) => {
    const key = `${keyBase}-${index}`;
    switch (block.type) {
      case 'code':
        return <pre key={key} className="md-code"><code>{block.text}</code></pre>;
      case 'callout':
        return (
          <aside key={key} className={`md-callout md-callout-${block.kind}`}>
            <span className="md-callout-title">{block.title || block.kind}</span>
            {renderBlocks(block.children, key)}
          </aside>
        );
      case 'tab':
        return (
          <div key={key} className="md-tab">
            <span className="md-tab-label">{block.label}</span>
            {renderBlocks(block.children, key)}
          </div>
        );
      case 'include':
        return (
          <p key={key} className="md-include">
            Example code:{' '}
            {block.href ? <a href={block.href} target="_blank" rel="noopener noreferrer">{block.path}</a> : <code>{block.path}</code>}
          </p>
        );
      case 'heading':
        return <h4 key={key}>{inline(block.text, key)}</h4>;
      case 'list': {
        const Tag = block.ordered ? 'ol' : 'ul';
        return <Tag key={key}>{block.items.map((item, n) => <li key={n}>{inline(item, `${key}-${n}`)}</li>)}</Tag>;
      }
      default:
        return <p key={key}>{inline(block.text, key)}</p>;
    }
  });
}

export function stripHeadingPath(content, headingPath) {
  const head = (headingPath || []).join(' > ');
  if (head && content.startsWith(head)) return content.slice(head.length).trimStart();
  return content;
}

export default function DocMarkdown({ content, sourceUrl }) {
  const blocks = parseBlocks(cleanText(content).split('\n'), sourceBase(sourceUrl));
  return <div className="md-body">{renderBlocks(blocks)}</div>;
}
