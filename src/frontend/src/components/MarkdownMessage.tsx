"use client";

import Link from "next/link";
import React from "react";

interface MarkdownMessageProps {
  content: string;
  onCitationClick?: (docId: string) => void;
}

function renderInline(
  text: string,
  onCitationClick?: (docId: string) => void
): React.ReactNode[] {
  const tokenRegex =
    /(\[[^\]]+\]\((?:\/[^)\s]+|https?:\/\/[^)\s]+)\)|\*\*[^*]+\*\*|\*[^*]+\*|\[[A-Z0-9]+(?:-[A-Z0-9]+)+\])/g;
  const parts: React.ReactNode[] = [];
  let lastIdx = 0;
  let match: RegExpExecArray | null;
  let keyCounter = 0;

  while ((match = tokenRegex.exec(text)) !== null) {
    if (match.index > lastIdx) {
      parts.push(text.slice(lastIdx, match.index));
    }
    const token = match[0];
    keyCounter += 1;

    if (token.startsWith("[") && token.includes("](") && token.endsWith(")")) {
      const linkMatch = /^\[([^\]]+)\]\(([^)]+)\)$/.exec(token);
      if (linkMatch) {
        const label = linkMatch[1];
        const href = linkMatch[2];
        const linkCls =
          "inline-flex items-center gap-1 px-2.5 py-0.5 rounded-lg text-[12px] font-medium bg-slate-100/90 text-brand-700 border border-slate-200/80 hover:bg-brand-50 hover:border-brand-200 transition";
        if (href.startsWith("/")) {
          parts.push(
            <Link key={keyCounter} href={href} className={linkCls}>
              {label}
            </Link>
          );
        } else {
          parts.push(
            <a
              key={keyCounter}
              href={href}
              target="_blank"
              rel="noopener noreferrer"
              className={linkCls}
            >
              {label}
            </a>
          );
        }
      } else {
        parts.push(token);
      }
    } else if (token.startsWith("**") && token.endsWith("**")) {
      parts.push(
        <strong key={keyCounter} className="font-semibold text-ink-900">
          {token.slice(2, -2)}
        </strong>
      );
    } else if (token.startsWith("*") && token.endsWith("*")) {
      parts.push(
        <em key={keyCounter} className="italic text-ink-700">
          {token.slice(1, -1)}
        </em>
      );
    } else if (token.startsWith("[") && token.endsWith("]")) {
      const docId = token.slice(1, -1);
      parts.push(
        <button
          key={keyCounter}
          type="button"
          onClick={() => onCitationClick?.(docId)}
          className="inline-flex items-center mx-0.5 px-1.5 py-0.5 rounded-md text-[11px] font-semibold bg-brand-50 text-brand-600 border border-brand-100 hover:bg-brand-100 transition align-baseline"
          title={`Lihat bukti rujukan ${docId}`}
        >
          {docId}
        </button>
      );
    }

    lastIdx = tokenRegex.lastIndex;
  }

  if (lastIdx < text.length) {
    parts.push(text.slice(lastIdx));
  }
  return parts;
}

interface BulletNode {
  text: string;
  children: string[];
}

function renderBulletBlock(
  lines: string[],
  bIdx: number,
  onCitationClick?: (docId: string) => void
): React.ReactNode {
  const nodes: BulletNode[] = [];
  for (const rawLine of lines) {
    const isSubBullet = /^\s{2,}(?:\*|-)\s+/.test(rawLine);
    const cleaned = rawLine.trim().replace(/^(\*|-)\s+/, "");
    if (isSubBullet && nodes.length > 0) {
      nodes[nodes.length - 1].children.push(cleaned);
    } else {
      nodes.push({ text: cleaned, children: [] });
    }
  }

  return (
    <ul key={bIdx} className="list-disc pl-5 space-y-2 text-ink-700">
      {nodes.map((node, idx) => (
        <li key={idx}>
          <div>{renderInline(node.text, onCitationClick)}</div>
          {node.children.length > 0 && (
            <ul className="list-[circle] pl-5 mt-1.5 space-y-1 text-[12.5px] sm:text-[13px] text-ink-600">
              {node.children.map((child, cIdx) => (
                <li key={cIdx}>{renderInline(child, onCitationClick)}</li>
              ))}
            </ul>
          )}
        </li>
      ))}
    </ul>
  );
}

export default function MarkdownMessage({ content, onCitationClick }: MarkdownMessageProps) {
  const blocks = content.split(/\n{2,}/).filter((b) => b.trim().length > 0);

  return (
    <div className="space-y-2.5 text-[13.5px] sm:text-[14px] leading-relaxed text-ink-900">
      {blocks.map((block, bIdx) => {
        const lines = block.split("\n").map((l) => l.trimEnd());
        const isBlockquote = lines.every((l) => l.trim().startsWith(">"));
        const isOrdered = lines.every((l) => /^\d+\.\s+/.test(l.trim()));
        const isUnordered = lines.every((l) => /^(\*|-)\s+/.test(l.trim()));

        if (isBlockquote) {
          const quoteText = lines.map((l) => l.trim().replace(/^>\s?/, "")).join(" ");
          return (
            <blockquote
              key={bIdx}
              className="border-l-2 border-brand-300 pl-3 py-1 my-1 text-[12px] sm:text-[12.5px] leading-relaxed text-ink-600 bg-brand-50/40 rounded-r-xl"
            >
              {renderInline(quoteText, onCitationClick)}
            </blockquote>
          );
        }

        if (isOrdered) {
          return (
            <ol key={bIdx} className="list-decimal pl-5 space-y-1.5 text-ink-700">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInline(line.trim().replace(/^\d+\.\s+/, ""), onCitationClick)}</li>
              ))}
            </ol>
          );
        }

        if (isUnordered) {
          return renderBulletBlock(lines, bIdx, onCitationClick);
        }

        // Mixed block: e.g. heading/intro line followed by bullets, numbered lines, or sub-bullets
        const hasNestedList = lines.some(
          (l) => /^\d+\.\s+/.test(l.trim()) || /^(\*|-)\s+/.test(l.trim())
        );
        if (hasNestedList) {
          const elements: React.ReactNode[] = [];
          let olItems: string[] = [];
          let ulLines: string[] = [];

          const flushLists = (suffix: number) => {
            if (olItems.length > 0) {
              elements.push(
                <ol key={`ol-${bIdx}-${suffix}`} className="list-decimal pl-5 space-y-1.5 text-ink-700">
                  {olItems.map((it, i) => (
                    <li key={i}>{renderInline(it, onCitationClick)}</li>
                  ))}
                </ol>
              );
              olItems = [];
            }
            if (ulLines.length > 0) {
              elements.push(
                <React.Fragment key={`ul-${bIdx}-${suffix}`}>
                  {renderBulletBlock(ulLines, bIdx * 1000 + suffix, onCitationClick)}
                </React.Fragment>
              );
              ulLines = [];
            }
          };

          lines.forEach((rawLine, idx) => {
            const trimmed = rawLine.trim();
            if (/^\d+\.\s+/.test(trimmed)) {
              if (ulLines.length > 0) flushLists(idx);
              olItems.push(trimmed.replace(/^\d+\.\s+/, ""));
            } else if (/^(\*|-)\s+/.test(trimmed)) {
              if (olItems.length > 0) flushLists(idx);
              ulLines.push(rawLine);
            } else if (trimmed) {
              flushLists(idx);
              elements.push(
                <p key={`p-${bIdx}-${idx}`}>{renderInline(trimmed, onCitationClick)}</p>
              );
            }
          });
          flushLists(999);

          return (
            <div key={bIdx} className="space-y-2">
              {elements}
            </div>
          );
        }

        return (
          <p key={bIdx} className="whitespace-pre-line">
            {renderInline(block.trim(), onCitationClick)}
          </p>
        );
      })}
    </div>
  );
}
