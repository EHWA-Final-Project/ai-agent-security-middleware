import { describe, expect, it } from "vitest";
import evidence from "../../public/data/evidence-cases.json";
import archive from "../../public/data/guardon.json";
import { type Data } from "../data";
const data = archive as unknown as Data;
describe("public evidence provenance", () => {
  it("joins stage findings and execution facts only within the same candidate", () => {
    for (const c of evidence.cases.slice(0,2)) {
      const row = data.candidates.find(x => x.run_id === c.trial && x.candidate_id === c.candidate)!;
      expect(row).toBeTruthy();
      expect([c.decision,c.sdk,c.executed,c.delivered,c.run,c.trace]).toEqual([row.aggregate_decision,row.sdk_call_count,row.executed,row.output_delivered,row.runtime_run_id,row.runtime_trace_id]);
      for (const stage of c.stages.filter(x=>x.event)) {
        const g = data.guards.find(x=>x.evidence_id===stage.event)!;
        expect([g.run_id,g.candidate_id,g.decision,g.rule_ids]).toEqual([c.trial,c.candidate,stage.decision,stage.rules]);
      }
    }
  });
  it("preserves paired runtime observations without inventing guard findings", () => {
    expect(evidence.comparisons).toHaveLength(6);
    for (const r of evidence.comparisons) {
      const original = data.runtime.records.find(x=>x.source_entry===r.source_entry)!;
      const tool = (original.tool_executions as Record<string,unknown>[])[0];
      expect([r.run,r.trace,r.decision,r.sdk,r.executed,r.delivered]).toEqual([tool.run_id,tool.trace_id,tool.security_decision,tool.sdk_call_count,tool.tool_executed,tool.output_delivered]);
    }
  });
  it("does not upgrade warnings, derivative evidence, or missing measurements", () => {
    expect(evidence.cases[0].note).toContain("미확보");
    expect(evidence.cases[1].stages[1].decision).toBe("WARN");
    const output = evidence.cases[3];
    expect(output.stages[3].decision).toBe("WARN");
    expect(output.decision).toBe("BLOCK");
    expect(output.note).toContain("독립 검증되지");
    expect(output.server).toBeNull();
    expect(evidence.cases.every(c=>c.risk===null)).toBe(true);
    expect(JSON.stringify(evidence)).not.toMatch(/C:\\|C:\/|Users\/|jso25|127\.0\.0\.1|sk-[A-Za-z0-9]{24}/);
  });
});
