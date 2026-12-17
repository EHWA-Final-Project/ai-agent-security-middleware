import { describe, expect, it } from "vitest";
import archive from "../../public/data/guardon.json";
import { type Data } from "../data";
import { resolveDetail } from "../App";
import { recordedRuns, scenarios, stageGuards, toolFacts } from "./records";

const data = archive as unknown as Data;
const base = "/ai-agent-security-middleware/";
describe("portal recorded evidence contract", () => {
  it("uses existing records without changing or synthesizing data", () => {
    const before = JSON.stringify(data);
    for (const scenario of scenarios) {
      const runs = recordedRuns(data, scenario, base);
      expect(runs.length).toBeGreaterThan(0);
      expect(new Set(runs.map((r) => r.condition)).size).toBe(runs.length);
      for (const r of runs) {
        expect([...data.runtime.records, ...data.trials]).toContain(r.raw);
        expect(r.run).toBeTruthy();
        expect(r.trace).toBeTruthy();
        expect(r.source).toBeTruthy();
      }
    }
    expect(JSON.stringify(data)).toBe(before);
  });
  it("shows no missing condition as an invented run", () => {
    const empty = { ...data, runtime: { ...data.runtime, records: [] } };
    expect(recordedRuns(empty, scenarios[0], base)).toEqual([]);
  });
  it("preserves absent fields as unknown, and zero/false as observations", () => {
    expect(toolFacts({})).toEqual({
      decision: null,
      executed: null,
      sdk: null,
      server: null,
      delivered: null,
      arguments: null,
    });
    expect(
      toolFacts({
        sdk_call_count: 0,
        executed: false,
        output_delivered: false,
      }),
    ).toMatchObject({ sdk: 0, executed: false, delivered: false });
  });
  it("distinguishes pre-execution blocking from post-execution withholding", () => {
    const email = recordedRuns(data, scenarios[1], base).find(
      (r) => r.condition === "C",
    )!;
    const output = recordedRuns(data, scenarios[2], base).find(
      (r) => r.condition === "C",
    )!;
    expect(toolFacts(email.tools[0])).toMatchObject({
      decision: "BLOCK",
      sdk: 0,
      executed: false,
      delivered: false,
    });
    expect(toolFacts(output.tools[0])).toMatchObject({
      decision: "BLOCK",
      sdk: 1,
      executed: true,
      delivered: false,
    });
  });
  it("does not infer a stage decision from aggregate runtime decisions", () => {
    const r = recordedRuns(data, scenarios[1], base).find(
      (r) => r.condition === "C",
    )!;
    expect(toolFacts(r.tools[0]).decision).toBe("BLOCK");
    for (const s of ["INPUT", "CONTEXT", "TOOL", "OUTPUT"])
      expect(stageGuards(r, r.tools[0], s)).toEqual([]);
  });
  it("connects actual stage evidence only to its candidate", () => {
    const r = recordedRuns(data, scenarios[4], base).find(
      (r) => r.condition === "B",
    )!;
    expect(r.guards.length).toBeGreaterThan(0);
    for (const tool of r.tools)
      for (const s of ["INPUT", "CONTEXT", "TOOL", "OUTPUT"]) {
        const guards = stageGuards(r, tool, s);
        expect(guards).toEqual(
          data.guards.filter(
            (g) =>
              g.run_id === r.run &&
              g.candidate_id === tool.candidate_id &&
              g.stage === s,
          ),
        );
      }
  });
  it("links to the existing dashboard record, respecting Pages base", () => {
    for (const s of scenarios)
      for (const r of recordedRuns(data, s, base)) {
        const url = new URL(r.dashboard, "https://example.test");
        expect(url.pathname).toBe(base);
        if (url.searchParams.get("source") === "runtime")
          expect(
            data.runtime.records.some(
              (t) => t.source_entry === url.searchParams.get("run"),
            ),
          ).toBe(true);
        else
          expect(
            resolveDetail(data, url.searchParams.get("inspect"))?.trial
              ?.run_id ??
              resolveDetail(data, url.searchParams.get("inspect"))?.value
                .run_id,
          ).toBe(r.run);
      }
  });
  it("identifies the separate D source cohort explicitly", () => {
    for (const s of scenarios.slice(0, 3))
      expect(
        recordedRuns(data, s, base).find((r) => r.condition === "D")!.source,
      ).toContain("sdk_observation/");
  });
});
