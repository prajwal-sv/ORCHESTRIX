
export type TaskStatus =
    | 'pending'
    | 'assigned'
    | 'in_progress'
    | 'completed'
    | 'failed'
    | 'cancelled';

export type ExecutionStatus = 'pending' | 'running' | 'completed' | 'failed' | 'cancelled';

export type StageStatus =
    | 'pending'
    | 'running'
    | 'completed'
    | 'failed'
    | 'skipped'
    | 'cancelled';

export type FileChangeStatus =
    | 'unchanged'
    | 'proposed'
    | 'pending_approval'
    | 'approved'
    | 'applied'
    | 'rejected'
    | 'conflict'
    | 'failed';

export interface ChatRequest {
    message: string;
    project_memory?: string;
    conversation_id?: string;
    execution_id?: string;
    timeout_seconds?: number;
    max_retries?: number;
}

export interface AgentExecutionResult {
    success: boolean;
    task_id?: string;
    agent_id: string;
    agent_name?: string;
    status: TaskStatus;
    result?: string;
    error?: string;
}

export interface ParsedOutputInfo {
    agent_id: string;
    output_type: 'explanation' | 'code' | 'file_proposal' | 'report' | 'unknown';
    summary: string;
    file_path: string | null;
    content: string;
    language: string | null;
    validation_status: 'valid' | 'warning' | 'invalid';
    warnings: string[];
}

export interface WorkflowStageInfo {
    stage_id: string;
    agent_id: string;
    task_description: string;
    depends_on: string[];
    critical: boolean;
    max_retries: number;
    attempts: number;
    status: StageStatus;
    output: string | null;
    error: string | null;
    started_at: string | null;
    completed_at: string | null;
}

export interface WorkflowInfo {
    workflow_id: string;
    request: string;
    status: ExecutionStatus;
    cancelled: boolean;
    completed_stages: string[];
    failed_stages: string[];
    skipped_stages: string[];
    cancelled_stages: string[];
    stages?: WorkflowStageInfo[];
    started_at?: string | null;
    completed_at?: string | null;
    current_agent_id?: string | null;
}

export interface ChatResponse {
    success: boolean;
    execution_id: string;
    parent_task_id: string | null;
    status: ExecutionStatus;
    selected_agents: string[];
    final_output: string;
    agent_results: AgentExecutionResult[];
    parsed_outputs: ParsedOutputInfo[];
    workflow_report: WorkflowInfo | null;
    error: string | null;
}

export interface AgentInfo {
    agent_id: string;
    agent_name: string;
    role: string;
    description: string;
    is_active: boolean;
}

export interface TaskCreateRequest {
    description: string;
    agent_id: string;
    project_memory?: string;
    task_memory?: string;
    timeout_seconds?: number;
}

export interface TaskInfo {
    task_id: string;
    description: string;
    status: TaskStatus;
    assigned_agent_id: string | null;
    result: string | null;
    error: string | null;
    created_at: string;
    updated_at: string;
}

export interface FileChangeInfo {
    change_id: string;
    file_path: string;
    description: string;
    status: FileChangeStatus;
    proposed_content: string | null;
    history?: Array<Record<string, string>>;
}

export interface ExecutionProgress extends WorkflowInfo {
    current_agent_id: string | null;
}

export interface ApprovalResponse {
    success: boolean;
    change_id: string;
    status: FileChangeStatus;
    message: string;
}

export interface BackendHealth {
    application: string;
    status: 'running' | 'degraded' | 'offline';
    ollama_connected: boolean;
    ollama_model: string;
    ollama_url: string;
    registered_agents: number;
}

export interface ApiError {
    message: string;
    statusCode?: number;
    detail?: string;
}
