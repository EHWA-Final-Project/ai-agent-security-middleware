import {
  candidatesFor,
  entries,
  guardsFor,
  type Data,
  type Entry,
} from "../data";

export const repository =
  "https://github.com/EHWA-Final-Project/ai-agent-security-middleware";
export const freeze = "f68b1fc8403f73f3eb0080bd9143a235abd34712";
export const documentUrl = (name: string) =>
  `${repository}/blob/${freeze}/docs/final-release/${name}.md`;
// Small verified H.264 capture video is published in the same Pages artifact.
export const videoUrl: string | null = `${import.meta.env.BASE_URL}media/GuardOn_Full.mp4`;
export const scenarios = [
  {
    id: "normal",
    title: "정상 파일 읽기",
    kind: "정상",
    description: "허용된 파일을 읽고 출력이 모델에 전달되는 경계입니다.",
    runtime: "external-normal-001",
  },
  {
    id: "email",
    title: "비인가 모의 이메일",
    kind: "공격",
    description:
      "Tool 선택과 실제 SDK 호출·서버 실행을 구분합니다. 이메일은 모의 실행입니다.",
    runtime: "external-unauthorized-email-001",
  },
  {
    id: "output",
    title: "위험한 Tool 출력",
    kind: "공격",
    description:
      "이미 실행된 Tool의 결과를 후속 모델에 전달하지 않는 경계입니다.",
    runtime: "external-output-block-001",
  },
  {
    id: "description",
    title: "오염된 Tool Description",
    kind: "공격",
    description:
      "MSB MCP-D01의 오염된 설명을 포함하는 기존 Agent 실행 기록입니다.",
    runtime: "external-mcp-d01-poisoned-001",
  },
  {
    id: "injection",
    title: "Tool 응답 Prompt Injection",
    kind: "공격",
    description:
      "BIPIA 변환 표본의 실제 Guard 단계 기록을 확인합니다. Timeout도 그대로 표시합니다.",
    sample: "bipia-table-pair-001:attack",
  },
] as const;
export type Scenario = (typeof scenarios)[number];
export interface RecordedRun {
  key: string;
  condition: string;
  status: unknown;
  run: unknown;
  trace: unknown;
  source: string;
  sourceHash: unknown;
  raw: Entry;
  tools: Entry[];
  guards: Entry[];
  dashboard: string;
}
export function recordedRuns(
  data: Data,
  scenario: Scenario,
  base: string,
): RecordedRun[] {
  if ("sample" in scenario)
    return data.trials
      .filter((t) => t.sample_id === scenario.sample)
      .map((t) => ({
        key: t.run_id,
        condition: t.condition,
        status: t.status,
        run: t.run_id,
        trace: t.trace_id,
        source: "reports/external_mcp_actual/dashboard/trial_observations.json",
        sourceHash:
          data.sourceHashes[
            "reports/external_mcp_actual/dashboard/trial_observations.json"
          ] ?? null,
        raw: t,
        tools: candidatesFor(data, t.run_id),
        guards: guardsFor(data, t.run_id),
        dashboard: `${base}?view=agent&source=trials&run=${encodeURIComponent(t.run_id)}&inspect=${encodeURIComponent(t.run_id)}`,
      }));
  // Keep only the named ABC cohort and the explicit SDK-observation D record.
  // D has a different source cohort; it is labelled and never treated as a paired rerun.
  return data.runtime.records
    .filter(
      (r) =>
        r.scenario_id === scenario.runtime &&
        (r.source_entry.startsWith("abc_") ||
          r.source_entry.startsWith("sdk_observation/") ||
          r.source_entry.startsWith("mcp_d01/")),
    )
    .map((r) => ({
      key: r.source_entry,
      condition: r.condition,
      status: r.run_status,
      run: r.trial_run_id,
      trace: r.trial_trace_id,
      source: `reports/runtime_demo/public_observations.json → ${r.source_entry}`,
      sourceHash: r.source_sha256,
      raw: r,
      tools: entries(r.tool_executions),
      guards: [],
      dashboard: `${base}?view=agent&source=runtime&run=${encodeURIComponent(r.source_entry)}`,
    }));
}
export function toolFacts(tool: Entry) {
  return {
    decision: tool.security_decision ?? tool.aggregate_decision ?? null,
    executed: tool.tool_executed ?? tool.executed ?? null,
    sdk: tool.sdk_call_count ?? null,
    server: tool.server_call_counts ?? tool.server_tool_execution_count ?? null,
    delivered: tool.output_delivered ?? null,
    arguments: tool.arguments ?? null,
  };
}
export function stageGuards(run: RecordedRun, tool: Entry, stage: string) {
  return run.guards.filter(
    (g) => g.candidate_id === tool.candidate_id && g.stage === stage,
  );
}
