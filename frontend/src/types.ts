// types.ts — Shared TypeScript interfaces for CI/CD Healing Agent dashboard

export type BugType =
  | "LINTING"
  | "SYNTAX"
  | "IMPORT"
  | "TYPE_ERROR"
  | "LOGIC"
  | "INDENTATION";

export type FixStatus = "Applied" | "Escalated" | "Failed";

export type CIStatus = "PASSED" | "FAILED" | "CLEAN";

export interface Failure {
  file:             string;
  line:             number;
  bug_type:         BugType;
  original_message: string;
  fix_description:  string;
  commit_message:   string;
  status:           FixStatus;
  timestamp_iso:    string;
  confidence?:      number;
  diff?:            string;
  rule?:            string;
  dashboard_text?:  string;
}

export interface CIRun {
  iteration:     number;
  status:        string;
  timestamp_iso: string;
  summary:       string;
  logs_link:     string;
}

export interface Score {
  base:               number;
  speed_bonus:        number;
  efficiency_penalty: number;
  final:              number;
}

export interface RunResults {
  run_id:                  string;
  repository_url:          string;
  team_name:               string;
  team_leader:             string;
  branch_name:             string;
  start_time_iso:          string;
  end_time_iso:            string;
  total_time_seconds:      number;
  total_failures_detected: number;
  total_fixes_applied:     number;
  failures:                Failure[];
  ci_runs:                 CIRun[];
  score:                   Score;
  final_ci_status:         CIStatus;
  schema_version?:         string;
}

export interface LogEntry {
  step:      number;
  total:     number;
  message:   string;
  status:    "running" | "done" | "error";
  timestamp: string;
}
