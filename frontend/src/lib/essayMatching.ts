/**
 * Essay reuse matching: which of the student's existing essays could be
 * adapted for each college's essay prompts. Rule-based and instant (no AI):
 * prompts and materials are sorted into broad categories (personal
 * statement, why this school, why this major, greatest challenge,
 * community, identity, extracurricular) by keyword, and materials are
 * matched to prompts in the same or a closely related category.
 *
 * A prompt that fits no category is "other" and is never matched: forcing
 * a match for a one-of-a-kind prompt would just be a wrong match.
 */
import { newId, nowIso, type Workspace } from "./store";
import type { EssayMatch, EssayPrompt, Requirement, StudentMaterial } from "./types";

const PHRASES: Record<string, string[]> = {
  personal_statement: [
    "personal statement", "personal essay", "tell us about yourself", "tell your story",
    "who you are", "your story", "common app essay", "main essay", "primary essay",
  ],
  why_school: [
    "why do you want to attend", "why do you want to come", "why us", "why our", "why here",
    "why this school", "why this college", "why this university", "what draws you to",
    "why you chose", "why are you interested in attending",
  ],
  why_major: [
    "why this major", "why do you want to study", "why are you interested in studying",
    "academic interest", "intended major", "field of study", "course of study",
    "program of study", "area of study", "career goals", "choice of major", "choice of your major",
  ],
  greatest_challenge: [
    "greatest challenge", "biggest challenge", "greatest obstacle", "biggest obstacle",
    "difficult time", "hard time", "tough time", "learned from failure",
  ],
  community: ["group you belong to", "contribute to our campus", "diverse perspectives", "sense of belonging"],
  identity: ["your identity", "shaped who you are", "background has shaped"],
  extracurricular: ["extracurricular activity", "meaningful experience", "leadership role", "outside the classroom"],
};

// Word stems (a stand-in for real stemming: "struggl" hits "struggled").
const STEMS: Record<string, string[]> = {
  personal_statement: ["personal", "yourself", "narrat"],
  why_school: ["attend", "enroll", "matricul"],
  why_major: ["major", "disciplin", "profession", "academic", "coursework", "curriculum", "studying"],
  greatest_challenge: [
    "challeng", "obstacl", "setback", "overcom", "overcame", "fail", "advers", "struggl",
    "hardship", "resilien", "persever", "difficult",
  ],
  community: ["communit", "diversit", "belong"],
  identity: ["identit", "heritage", "upbringing"],
  extracurricular: ["extracurricular", "activit", "leadership", "club", "team", "sport", "hobby"],
};

const ORDER = Object.keys(PHRASES);
const CLOSE_FRACTION = 0.9;

const RELATED: Record<string, string[]> = {
  personal_statement: ["greatest_challenge", "identity"],
  why_school: ["why_major"],
  identity: ["personal_statement", "community"],
  community: ["identity"],
};

const LABELS: Record<string, string> = {
  personal_statement: "personal statement",
  why_school: "why-this-school",
  why_major: "why-this-major",
  greatest_challenge: "greatest-challenge",
  community: "community",
  identity: "identity",
  extracurricular: "extracurricular",
};

const STOPWORDS = new Set([
  "the", "and", "or", "of", "to", "in", "on", "for", "your", "you", "is", "are", "what", "how",
  "why", "that", "this", "with", "about", "from", "have", "will", "would", "that's", "into", "than",
]);

function significantWords(text: string): Set<string> {
  const words = text.toLowerCase().match(/[a-z]{4,}/g) ?? [];
  return new Set(words.filter((w) => !STOPWORDS.has(w)));
}

export function classifyEssayCategory(text: string | null | undefined): string {
  if (!text) return "other";
  const lowered = text.toLowerCase();
  for (const category of ORDER) {
    if (PHRASES[category].some((p) => lowered.includes(p))) return category;
  }
  const words = [...significantWords(text)];
  let best: string | null = null;
  let bestOverlap = 0;
  for (const category of ORDER) {
    const overlap = STEMS[category].filter((stem) => words.some((w) => w.includes(stem))).length;
    if (overlap > bestOverlap) {
      best = category;
      bestOverlap = overlap;
    }
  }
  return best ?? "other";
}

function materialText(m: StudentMaterial): string {
  return [m.title, m.topic, m.partialText].filter(Boolean).join(" ");
}

export function classifyMaterialCategory(m: StudentMaterial): string {
  const category = classifyEssayCategory(materialText(m));
  if (category !== "other") return category;
  if (m.type === "CommonApp") return "personal_statement";
  if (m.type === "ActivityDescription") return "extracurricular";
  return "other";
}

export function parseWordLimit(text: string): number | null {
  const match = /(\d{2,4})\s*-?\s*word/i.exec(text);
  return match ? Number(match[1]) : null;
}

function scoreAndThemes(promptText: string, matText: string, baseline: number) {
  const m = significantWords(matText);
  const shared = [...significantWords(promptText)].filter((w) => m.has(w)).sort();
  return { score: Math.min(95, baseline + shared.length * 7), themes: shared.slice(0, 5) };
}

interface Candidate {
  requirement: Requirement;
  promptId: string;
  material: StudentMaterial;
  score: number;
  themes: string[];
  label: string;
  related: boolean;
}

/** Rebuilds essay prompts (one per essay requirement) and essay matches in
 * place. Ids stay stable across reruns: prompts by requirement, matches by
 * (prompt, material). */
export function recomputeEssayMatches(ws: Workspace): void {
  const collegeIds = new Set(ws.colleges.map((c) => c.id));
  const essayReqs = ws.requirements.filter((r) => r.type === "essay" && collegeIds.has(r.collegeId));

  const promptByRequirement = new Map<string, EssayPrompt>();
  for (const p of ws.essayPrompts) if (p.requirementId) promptByRequirement.set(p.requirementId, p);
  const existingMatchId = new Map(ws.essayMatches.map((m) => [`${m.promptId}|${m.materialId}`, m.id]));

  const materialsByCategory = new Map<string, StudentMaterial[]>();
  for (const m of ws.materials) {
    const c = classifyMaterialCategory(m);
    if (c === "other") continue;
    materialsByCategory.set(c, [...(materialsByCategory.get(c) ?? []), m]);
  }

  // Upsert one prompt per essay requirement.
  const categoryByReq = new Map<string, string>();
  for (const r of essayReqs) {
    const category = classifyEssayCategory(r.description);
    categoryByReq.set(r.id, category);
    const fields = {
      collegeId: r.collegeId,
      text: r.description,
      wordLimit: parseWordLimit(r.description),
      required: r.required,
      category,
      requirementId: r.id,
    };
    const existing = promptByRequirement.get(r.id);
    if (existing) Object.assign(existing, fields);
    else {
      const prompt: EssayPrompt = { id: newId(), ...fields };
      ws.essayPrompts.push(prompt);
      promptByRequirement.set(r.id, prompt);
    }
  }
  ws.essayPrompts = ws.essayPrompts.filter((p) => collegeIds.has(p.collegeId));

  const candidates = new Map<string, Candidate>();
  for (const r of essayReqs) {
    const category = categoryByReq.get(r.id)!;
    const promptId = promptByRequirement.get(r.id)?.id;
    if (category === "other" || !promptId) continue;
    const tiers: [string, boolean][] = [[category, false], ...(RELATED[category] ?? []).map((c): [string, boolean] => [c, true])];
    for (const [matchCategory, related] of tiers) {
      const pool = materialsByCategory.get(matchCategory);
      if (!pool?.length) continue;
      let best: { material: StudentMaterial; score: number; themes: string[] } | null = null;
      for (const material of pool) {
        const { score, themes } = scoreAndThemes(r.description, materialText(material), related ? 45 : 60);
        if (!best || score > best.score) best = { material, score, themes };
      }
      if (!best) continue;
      candidates.set(`${promptId}|${best.material.id}`, {
        requirement: r,
        promptId,
        material: best.material,
        score: best.score,
        themes: best.themes,
        label: LABELS[matchCategory] ?? matchCategory,
        related,
      });
    }
  }

  // A material with several related (not exact) matches keeps only its best,
  // plus a second one if it's nearly as good.
  const dropped = new Set<string>();
  const relatedByMaterial = new Map<string, Candidate[]>();
  for (const c of candidates.values())
    if (c.related) relatedByMaterial.set(c.material.id, [...(relatedByMaterial.get(c.material.id) ?? []), c]);
  for (const list of relatedByMaterial.values()) {
    list.sort((a, b) => b.score - a.score);
    list.forEach((c, i) => {
      const closeSecond = i === 1 && c.score >= list[0].score * CLOSE_FRACTION;
      if (i > 0 && !closeSecond) dropped.add(`${c.promptId}|${c.material.id}`);
    });
  }

  // One match per (material, college): the best one.
  const bestByMaterialCollege = new Map<string, [string, number]>();
  for (const [key, c] of candidates) {
    if (dropped.has(key)) continue;
    const mc = `${c.material.id}|${c.requirement.collegeId}`;
    const current = bestByMaterialCollege.get(mc);
    if (!current || c.score > current[1]) bestByMaterialCollege.set(mc, [key, c.score]);
  }
  const kept = new Set([...bestByMaterialCollege.values()].map(([k]) => k));

  // Each prompt keeps its best material, plus a close second.
  const byPrompt = new Map<string, Candidate[]>();
  for (const key of kept) {
    const c = candidates.get(key)!;
    byPrompt.set(c.promptId, [...(byPrompt.get(c.promptId) ?? []), c]);
  }
  for (const [promptId, list] of byPrompt) {
    list.sort((a, b) => b.score - a.score);
    list.forEach((c, i) => {
      const closeSecond = i === 1 && c.score >= list[0].score * CLOSE_FRACTION;
      if (i > 0 && !closeSecond) kept.delete(`${promptId}|${c.material.id}`);
    });
  }

  const matches: EssayMatch[] = [];
  for (const [key, c] of candidates) {
    if (!kept.has(key)) continue;
    const lead = c.related ? "Both touch on" : "Both are";
    const suffix = c.related ? "themes" : "essays";
    const reasoning =
      `${lead} ${c.label} ${suffix}` + (c.themes.length ? `, sharing themes like ${c.themes.join(", ")}.` : ".");
    matches.push({
      id: existingMatchId.get(key) ?? newId(),
      promptId: c.promptId,
      collegeId: c.requirement.collegeId,
      materialId: c.material.id,
      matchScore: c.score,
      sharedThemes: c.themes,
      recommendation: c.score >= 70 ? "adapt" : "new",
      reasoning,
      computedAt: nowIso(),
    });
  }
  ws.essayMatches = matches;
}
