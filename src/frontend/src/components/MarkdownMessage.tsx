"use client";

import React from "react";

interface MarkdownMessageProps {
  content: string;
  onCitationClick?: (docId: string) => void;
}

function renderInline(
  text: string,
  onCitationClick?: (docId: string) => void
): React.ReactNode[] {
  const tokenRegex = /(\*\*[^*]+\*\*|\*[^*]+\*|\[[A-Z0-9]+(?:-[A-Z0-9]+)+\])/g;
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

    if (token.startsWith("**") && token.endsWith("**")) {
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

export default function MarkdownMessage({ content, onCitationClick }: MarkdownMessageProps) {
  const blocks = content.split(/\n{2,}/).filter((b) => b.trim().length > 0);

  return (
    <div className="space-y-2.5 text-[13.5px] sm:text-[14px] leading-relaxed text-ink-900">
      {blocks.map((block, bIdx) => {
        const lines = block.split("\n").map((l) => l.trimEnd());
        const isOrdered = lines.every((l) => /^\d+\.\s+/.test(l.trim()));
        const isUnordered = lines.every((l) => /^(\*|-)\s+/.test(l.trim()));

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
          return (
            <ul key={bIdx} className="list-disc pl-5 space-y-1.5 text-ink-700">
              {lines.map((line, lIdx) => (
                <li key={lIdx}>{renderInline(line.trim().replace(/^(\*|-)\s+/, ""), onCitationClick)}</li>
              ))}
            </ul>
          );
        }

        // Mixed block: e.g. intro line followed by numbered lines inside same block
        const hasNestedList = lines.some((l) => /^\d+\.\s+/.test(l.trim()) || /^(\*|-)\s+/.test(l.trim()));
        if (hasNestedList) {
          const elements: React.ReactNode[] = [];
          let olItems: string[] = [];
          let ulItems: string[] = [];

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
            if (ulItems.length > 0) {
              elements.push(
                <ul key={`ul-${bIdx}-${suffix}`} className="list-disc pl-5 space-y-1.5 text-ink-700">
                  {ulItems.map((it, i) => (
                    <li key={i}>{renderInline(it, onCitationClick)}</li>
                  ))}
                </ul>
              );
              ulItems = [];
            }
          };

          lines.forEach((line, idx) => {
            const trimmed = line.trim();
            if (/^\d+\.\s+/.test(trimmed)) {
              if (ulItems.length > 0) flushLists(idx);
              olItems.push(trimmed.replace(/^\d+\.\s+/, ""));
            } else if (/^(\*|-)\s+/.test(trimmed)) {
              if (olItems.length > 0) flushLists(idx);
              ulItems.push(trimmed.replace(/^(\*|-)\s+/, ""));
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
