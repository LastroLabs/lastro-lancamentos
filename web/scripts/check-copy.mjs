/** Finds literal user-facing text in TSX without treating JavaScript syntax as JSX. */
import { readFileSync } from "node:fs";
import ts from "typescript";

const textAttributes = new Set(["aria-label", "aria-description", "title", "alt", "placeholder"]);
const hasLetters = /[A-Za-zÀ-ÿ]/;

function staticText(node) {
  if (ts.isStringLiteral(node) || ts.isNoSubstitutionTemplateLiteral(node)) return node.text;
  if (ts.isTemplateExpression(node)) {
    return [node.head.text, ...node.templateSpans.map((span) => span.literal.text)].join(" ");
  }
  return "";
}

function literals(path) {
  const source = ts.createSourceFile(path, readFileSync(path, "utf8"), ts.ScriptTarget.Latest, true, ts.ScriptKind.TSX);
  const found = [];
  function visit(node) {
    if (ts.isJsxText(node)) {
      const text = node.getText(source).trim();
      if (hasLetters.test(text)) found.push(text);
    } else if (ts.isJsxAttribute(node) && textAttributes.has(node.name.text)) {
      const initializer = node.initializer;
      const text =
        initializer &&
        (ts.isStringLiteral(initializer)
          ? initializer.text
          : ts.isJsxExpression(initializer) && initializer.expression
            ? staticText(initializer.expression)
            : "");
      if (text && hasLetters.test(text)) found.push(text);
    } else if (ts.isJsxExpression(node) && !ts.isJsxAttribute(node.parent) && node.expression) {
      const text = staticText(node.expression);
      if (hasLetters.test(text)) found.push(text);
    }
    ts.forEachChild(node, visit);
  }
  visit(source);
  return found;
}

const paths = process.argv.slice(2);
const offenders = Object.fromEntries(paths.map((path) => [path, literals(path)]).filter(([, found]) => found.length));
console.log(JSON.stringify(offenders));
