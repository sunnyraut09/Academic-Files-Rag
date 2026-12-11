import { Fragment } from "react";

/**
 * Render inline formatting (**bold**, *italic*, `code`) safely as React nodes.
 */
function renderInline(text) {
  if (!text) return null;

  const tokenRegex = /(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)/g;
  const parts = text.split(tokenRegex);

  return parts.map((part, index) => {
    if (!part) return null;

    if (part.startsWith("`") && part.endsWith("`") && part.length >= 2) {
      return (
        <code key={index} className="md-inline-code">
          {part.slice(1, -1)}
        </code>
      );
    }

    if (part.startsWith("**") && part.endsWith("**") && part.length >= 4) {
      return <strong key={index}>{part.slice(2, -2)}</strong>;
    }

    if (part.startsWith("*") && part.endsWith("*") && part.length >= 2) {
      return <em key={index}>{part.slice(1, -1)}</em>;
    }

    return <Fragment key={index}>{part}</Fragment>;
  });
}

function splitTableRow(line) {
  let row = line.trim();
  if (row.startsWith("|")) row = row.slice(1);
  if (row.endsWith("|")) row = row.slice(0, -1);
  return row.split("|").map((cell) => cell.trim());
}

function parseTableAlignments(separatorLine) {
  if (!separatorLine || !separatorLine.includes("|")) return null;
  const cells = splitTableRow(separatorLine);
  if (cells.length === 0) return null;

  const alignments = [];
  for (const cell of cells) {
    if (!/^:?-{2,}:?$/.test(cell)) {
      return null;
    }
    if (cell.startsWith(":") && cell.endsWith(":")) {
      alignments.push("center");
    } else if (cell.endsWith(":")) {
      alignments.push("right");
    } else {
      alignments.push("left");
    }
  }
  return alignments;
}

/**
 * Lightweight, dependency-free structured Markdown renderer tailored for
 * Gemini RAG outputs (headings, numbered lists, bullet lists, tables,
 * code fences, blockquotes, and paragraphs).
 */
export function MarkdownRenderer({ content }) {
  if (!content) return null;

  const lines = content.replace(/\r\n/g, "\n").split("\n");
  const blocks = [];
  let i = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i += 1;
      continue;
    }

    // Fenced code block
    if (trimmed.startsWith("```")) {
      const lang = trimmed.slice(3).trim();
      const codeLines = [];
      i += 1;
      while (i < lines.length && !lines[i].trim().startsWith("```")) {
        codeLines.push(lines[i]);
        i += 1;
      }
      i += 1;
      blocks.push({
        type: "code",
        lang,
        text: codeLines.join("\n"),
      });
      continue;
    }

    // Headings (# .. ####)
    const headingMatch = trimmed.match(/^(#{1,4})\s+(.+)$/);
    if (headingMatch) {
      blocks.push({
        type: "heading",
        level: headingMatch[1].length,
        text: headingMatch[2],
      });
      i += 1;
      continue;
    }

    // Blockquote
    if (trimmed.startsWith(">")) {
      const quoteLines = [];
      while (i < lines.length && lines[i].trim().startsWith(">")) {
        quoteLines.push(lines[i].trim().replace(/^>\s?/, ""));
        i += 1;
      }
      blocks.push({
        type: "blockquote",
        text: quoteLines.join(" "),
      });
      continue;
    }

    // Ordered list (1. item)
    if (/^\d+[.)]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length) {
        const cur = lines[i].trim();
        const match = cur.match(/^\d+[.)]\s+(.+)$/);
        if (match) {
          items.push(match[1]);
          i += 1;
        } else if (
          cur &&
          !cur.startsWith("#") &&
          !/^[-*•]\s+/.test(cur) &&
          !cur.startsWith("```") &&
          items.length > 0 &&
          /^\s{2,}/.test(lines[i])
        ) {
          items[items.length - 1] += " " + cur;
          i += 1;
        } else {
          break;
        }
      }
      blocks.push({ type: "ol", items });
      continue;
    }

    // Unordered list (- item or * item)
    if (/^[-*•]\s+/.test(trimmed)) {
      const items = [];
      while (i < lines.length) {
        const cur = lines[i].trim();
        const match = cur.match(/^[-*•]\s+(.+)$/);
        if (match) {
          items.push(match[1]);
          i += 1;
        } else if (
          cur &&
          !cur.startsWith("#") &&
          !/^\d+[.)]\s+/.test(cur) &&
          !cur.startsWith("```") &&
          items.length > 0 &&
          /^\s{2,}/.test(lines[i])
        ) {
          items[items.length - 1] += " " + cur;
          i += 1;
        } else {
          break;
        }
      }
      blocks.push({ type: "ul", items });
      continue;
    }

    // Horizontal rule
    if (/^(-{3,}|\*{3,})$/.test(trimmed)) {
      blocks.push({ type: "hr" });
      i += 1;
      continue;
    }

    // Markdown table (header row + separator row)
    if (
      trimmed.includes("|") &&
      i + 1 < lines.length &&
      parseTableAlignments(lines[i + 1].trim())
    ) {
      const headers = splitTableRow(trimmed);
      const alignments = parseTableAlignments(lines[i + 1].trim());
      i += 2;
      const rows = [];
      while (i < lines.length) {
        const rowLine = lines[i].trim();
        if (
          !rowLine ||
          !rowLine.includes("|") ||
          rowLine.startsWith("#") ||
          rowLine.startsWith("```")
        ) {
          break;
        }
        rows.push(splitTableRow(rowLine));
        i += 1;
      }
      blocks.push({
        type: "table",
        headers,
        alignments,
        rows,
      });
      continue;
    }

    // Paragraph (collect consecutive plain lines)
    const paraLines = [];
    while (i < lines.length) {
      const cur = lines[i].trim();
      if (
        !cur ||
        cur.startsWith("#") ||
        cur.startsWith("```") ||
        cur.startsWith(">") ||
        /^\d+[.)]\s+/.test(cur) ||
        /^[-*•]\s+/.test(cur) ||
        /^(-{3,}|\*{3,})$/.test(cur) ||
        (cur.includes("|") &&
          i + 1 < lines.length &&
          parseTableAlignments(lines[i + 1].trim()))
      ) {
        break;
      }
      paraLines.push(cur);
      i += 1;
    }
    blocks.push({ type: "paragraph", text: paraLines.join(" ") });
  }

  return (
    <div className="md-content">
      {blocks.map((block, index) => {
        switch (block.type) {
          case "heading": {
            const Tag =
              block.level <= 2 ? "h3" : block.level === 3 ? "h4" : "h5";
            return (
              <Tag key={index} className={`md-h md-h-${block.level}`}>
                {renderInline(block.text)}
              </Tag>
            );
          }
          case "code":
            return (
              <pre key={index} className="md-code-block">
                <code>{block.text}</code>
              </pre>
            );
          case "blockquote":
            return (
              <blockquote key={index} className="md-blockquote">
                {renderInline(block.text)}
              </blockquote>
            );
          case "ol":
            return (
              <ol key={index} className="md-list md-ol">
                {block.items.map((item, idx) => (
                  <li key={idx}>{renderInline(item)}</li>
                ))}
              </ol>
            );
          case "ul":
            return (
              <ul key={index} className="md-list md-ul">
                {block.items.map((item, idx) => (
                  <li key={idx}>{renderInline(item)}</li>
                ))}
              </ul>
            );
          case "hr":
            return <hr key={index} className="md-hr" />;
          case "table":
            return (
              <div key={index} className="md-table-wrap">
                <table className="md-table">
                  <thead>
                    <tr>
                      {block.headers.map((header, colIdx) => (
                        <th
                          key={colIdx}
                          style={{
                            textAlign: block.alignments[colIdx] || "left",
                          }}
                        >
                          {renderInline(header)}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {block.rows.map((row, rowIdx) => (
                      <tr key={rowIdx}>
                        {block.headers.map((_, colIdx) => (
                          <td
                            key={colIdx}
                            style={{
                              textAlign: block.alignments[colIdx] || "left",
                            }}
                          >
                            {renderInline(row[colIdx] || "")}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            );
          default:
            return (
              <p key={index} className="md-p">
                {renderInline(block.text)}
              </p>
            );
        }
      })}
    </div>
  );
}

