import { describe, expect, it } from "vitest";
import { classifyEssayCategory, classifyMaterialCategory, recomputeEssayMatches } from "../essayMatching";
import { emptyWorkspace } from "../store";
import type { Requirement, StudentMaterial } from "../types";

const material = (m: Partial<StudentMaterial>): StudentMaterial => ({
  id: m.title ?? "m",
  title: "",
  type: "Supplemental",
  topic: null,
  description: null,
  partialText: null,
  completionPercentage: 0,
  wordCount: null,
  themes: [],
  status: "NotStarted",
  createdAt: null,
  updatedAt: null,
  ...m,
});

describe("classification", () => {
  it.each([
    ["Common App Essay: Personal Statement. Tell your story in 650 words.", "personal_statement"],
    ["Why are you interested in studying your intended major at our school?", "why_major"],
    ["Describe a challenge or setback you had to overcome.", "greatest_challenge"],
    ["Describe a time you struggled with something difficult and how you grew from it.", "greatest_challenge"],
    ["If you could have any roommate, real or fictional, who would it be?", "other"],
    ["What is your favorite ice cream flavor and why?", "other"],
    ["", "other"],
  ])("%s -> %s", (text, category) => {
    expect(classifyEssayCategory(text)).toBe(category);
  });

  it("uses a material's text first and its type only as a fallback", () => {
    expect(classifyMaterialCategory(material({ title: "My essay", type: "CommonApp" }))).toBe("personal_statement");
    expect(
      classifyMaterialCategory(material({ title: "Overcoming stage fright", topic: "A challenge I overcame before a debate final" }))
    ).toBe("greatest_challenge");
    expect(classifyMaterialCategory(material({ title: "Robotics captain", type: "ActivityDescription" }))).toBe("extracurricular");
    expect(classifyMaterialCategory(material({ title: "Fun facts about me", topic: "Favorite snacks and a weird talent" }))).toBe("other");
  });
});

describe("matching", () => {
  const req = (id: string, collegeId: string, description: string): Requirement => ({
    id,
    collegeId,
    type: "essay",
    description,
    required: true,
    status: "NotStarted",
    completionPercentage: 0,
    deadline: null,
    dependencies: [],
    category: null,
    confidence: "high",
    needsVerification: false,
    sourceIds: [],
    studentNotes: null,
  });

  it("builds prompts and matches, and keeps ids stable on rerun", () => {
    const ws = emptyWorkspace();
    ws.colleges = [{ id: "a" }, { id: "b" }] as never;
    ws.requirements = [
      req("r1", "a", "Describe a challenge you overcame. 250 words."),
      req("r2", "b", "Tell us about a setback and what you learned from failure."),
      req("r3", "b", "Who would be your ideal roommate?"),
    ];
    ws.materials = [material({ id: "m1", title: "Overcoming a setback", topic: "challenge" })];
    recomputeEssayMatches(ws);
    expect(ws.essayPrompts).toHaveLength(3);
    expect(ws.essayPrompts.find((p) => p.requirementId === "r1")?.wordLimit).toBe(250);
    expect(ws.essayMatches.map((m) => m.collegeId).sort()).toEqual(["a", "b"]);

    const ids = ws.essayMatches.map((m) => m.id).sort();
    recomputeEssayMatches(ws);
    expect(ws.essayMatches.map((m) => m.id).sort()).toEqual(ids);
  });
});
