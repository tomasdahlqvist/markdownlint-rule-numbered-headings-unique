"use strict";

const preNum = /^(?<prefix>.*\D)?(?<num>\d+)$/u;
// Trailing custom heading ID, e.g. "{#my-id}" or "{#my-id .class}"
const headingId = /\{#(?<id>[^\s}]+)[^}]*\}$/u;

// GitHub-style heading ID, same algorithm as markdownlint's MD051
const slugify = (text) => text
  .toLowerCase()
  .replace(/[^\p{Letter}\p{Mark}\p{Number}\p{Connector_Punctuation}\- ]/gu, "")
  .replace(/ /gu, "-");

// A heading is identified by its custom ID, or else by the ID generated from its text
const headingKey = (inline) => {
  const content = inline.content.trim();
  const idMatch = headingId.exec(content);
  return idMatch ?
    {key: idMatch.groups.id, text: idMatch.groups.id, content, endOffset: idMatch.index + 2 + idMatch.groups.id.length} :
    {key: slugify(content), text: content, content, endOffset: content.length};
};

const addLine = (map, key, entry) => {
  let entries = map.get(key);
  if (entries === undefined) {
    entries = [entry];
    map.set(key, entries);
  } else {
    entries.push(entry);
  }
};

const problemMap = (tokens) => {
  const seen = new Map();
  const last = new Map();

  tokens.forEach((token, idx) => {
    if (token.type === "heading_open") {
      const inline = tokens[idx + 1];
      if (inline && inline.type === "inline") {
        const {key, text, content, endOffset} = headingKey(inline);
        const match = preNum.exec(key);
        if (match) {
          const prefix = match.groups.prefix || "";
          const number = parseInt(match.groups.num, 10);
          last.set(prefix, Math.max(last.get(prefix) || 0, number));
          addLine(seen, key, {lineNumber: token.lineNumber, text, content, endOffset});
        }
      }
    }
  });
  return {seen, last};
}

/** @type import("markdownlint").Rule */
const rule = {
  names: ["numbered-headings-unique"],
  description: "Headings ending in a number must be unique in the document",
  tags: ["headings", "headers", "numbers", "unique"],
  function(params, onError) {
    // Track seen heading IDs: key -> [{lineNumber, text}]
    const {seen, last} = problemMap(params.tokens);
    
    // Report all duplicates (all but the first occurrence)
    for (const [key, entries] of seen.entries()) {
      if (entries.length > 1) {
        const match = preNum.exec(key);
        const prefix = match.groups.prefix || "";
        const oldNum = match.groups.num;
        entries.slice(1).forEach(({lineNumber, text, content, endOffset}) => {
          const num = last.get(prefix) + 1;
          last.set(prefix, num);
          const fullLine = params.lines[lineNumber - 1];
          const contentStart = fullLine.lastIndexOf(content);
          const numberStartColumn = contentStart + endOffset - oldNum.length + 1;
          onError({
            lineNumber,
            detail: `Heading number "${text}" is not unique in the document.`,
            fixInfo: (text.endsWith(oldNum) && (contentStart >= 0)) ? {
              editColumn: numberStartColumn,
              deleteCount: oldNum.length,
              insertText: num.toString().padStart(oldNum.length, "0"),
            } : undefined,
          });
        });
      }
    }
  }
};

module.exports = [rule];
