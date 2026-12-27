import { describe, expect, test } from "bun:test";

import { distinctForms, forms, phraseKeyPattern, tokens } from "../src/domain/coverage";
import { glossaryLines, matchingEntries, NO_GLOSSARY_TERMS, replaceWhole } from "../src/domain/glossary";
import { normalize } from "../src/domain/normalize";
import { applyDirection, isDestination, parseJsonList, renderTemplate } from "../src/domain/template";
import golden from "./golden.json";

describe("parity with the Python domain", () => {
  test("normalize", () => {
    for (const [input, expected] of golden.normalize as [string, string][]) expect(normalize(input)).toBe(expected);
  });

  test("tokens", () => {
    for (const [input, expected] of golden.tokens as [string, string[]][]) expect(tokens(input)).toEqual(expected);
  });

  test("forms and distinct forms", () => {
    for (const [word, expected] of golden.forms as [string, string[]][]) expect(forms(word)).toEqual(expected);
    const words = (golden.tokens as [string, string[]][]).flatMap(([, list]) => list);
    expect(distinctForms(words)).toEqual(golden.distinct);
  });

  test("phrase pattern", () => {
    for (const [phrase, expected] of golden.pattern as [string, string][]) expect(phraseKeyPattern(normalize(phrase))).toBe(expected);
  });

  test("direction marks per destination", () => {
    const source = "‏فقرة أولى\n\nفقرة تانية  \n \n⁧تالتة⁩";
    for (const [destination, expected] of Object.entries(golden.direction)) {
      expect(isDestination(destination)).toBe(true);
      if (isDestination(destination)) expect(applyDirection(source, destination)).toBe(expected);
    }
  });

  test("json list and templates", () => {
    expect(parseJsonList('noise ["a", " b ", "", 3] tail')).toEqual(golden.json_list);
    expect(renderTemplate("hi {{ name }} / {{items}}", { name: "x", items: ["a", "b"] })).toBe(golden.render);
    expect(() => renderTemplate("{{missing}}", {})).toThrow();
  });
});

describe("glossary and spelling steps", () => {
  const entries = [
    { term: "on-premises", say: "على سيرفرات الشركة", sense: "not a website", aliases: ["on-prem"] },
    { term: "cloud", say: "الكلاود", sense: "", aliases: [] },
  ];

  test("lists only the terms found as whole words, with aliases", () => {
    const found = matchingEntries("Run it On-Prem, not in a cloudy way", entries);
    expect(glossaryLines(found)).toBe("on-premises -> على سيرفرات الشركة (not a website)");
    expect(glossaryLines(matchingEntries("nothing here", entries))).toBe(NO_GLOSSARY_TERMS);
  });

  test("replaces whole words only and counts them", () => {
    expect(replaceWhole("علشان كده وعلشانك", "علشان", "عشان")).toEqual({ text: "عشان كده وعلشانك", count: 1 });
    expect(replaceWhole("on‑premises", "‑", "-")).toEqual({ text: "on-premises", count: 1 });
  });
});
