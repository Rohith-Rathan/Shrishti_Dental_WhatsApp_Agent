/** Wire types mirroring specs/001-whatsapp-dental-agent/contracts/openapi.yaml. */

export type Route =
  | 'campaign_interested'
  | 'campaign_not_interested'
  | 'campaign_followup'
  | 'campaign_comparison'
  | 'clinic_question'
  | 'medical_advice'
  | 'emergency'
  | 'booking_request'
  | 'greeting'
  | 'out_of_scope';

export type ErrorCode =
  | 'INVALID_REQUEST'
  | 'VALIDATION_ERROR'
  | 'NOT_FOUND'
  | 'CAMPAIGN_NOT_FOUND'
  | 'METHOD_NOT_ALLOWED'
  | 'SESSION_EXPIRED'
  | 'CAMPAIGN_NOT_SENT'
  | 'ALREADY_RESPONDED'
  | 'CAMPAIGN_MISMATCH'
  | 'PAYLOAD_TOO_LARGE'
  | 'RATE_LIMITED'
  | 'INTERNAL_ERROR'
  | 'SERVICE_UNAVAILABLE'
  | 'NETWORK_ERROR'
  | 'TIMEOUT';

export interface ErrorDetail {
  field: string;
  issue: string;
}

export interface ErrorResponse {
  error: { code: ErrorCode; message: string; request_id: string; details?: ErrorDetail[] };
}

export type ButtonId = 'interested' | 'not_interested';
export type ActionType = 'campaign_interested' | 'campaign_not_interested';

export interface ReplyButton {
  id: ButtonId;
  label: string;
  action: ActionType;
}

/** data-model.md CampaignAction.type / .campaign_id / .message_id */
export interface CampaignAction {
  type: ActionType;
  campaign_id: string;
  message_id: string;
}

export interface MessageCampaign {
  id: string;
  title: string;
  is_demo: true;
  buttons: ReplyButton[];
}

export interface Message {
  id: string;
  role: 'patient' | 'clinic';
  kind: 'text' | 'campaign' | 'campaign_reply';
  text: string;
  created_at: string;
  client_message_id?: string | null;
  campaign?: MessageCampaign | null;
}

export interface Reply {
  id: string;
  role: 'clinic';
  kind: 'text';
  text: string;
  created_at: string;
  source: 'llm' | 'template' | 'fallback';
  campaign_id: string | null;
}

export interface ChatRequest {
  session_id: string;
  message?: string;
  action?: CampaignAction;
  client_message_id?: string;
}

export interface ChatResponse {
  session_id: string;
  user_message: Message;
  reply: Reply;
  route: Route;
  active_campaign_id: string | null;
  campaign_states: Record<string, 'sent' | 'interested' | 'declined'>;
  session_created: boolean;
}

export interface CampaignSummary {
  id: string;
  title: string;
  type: string;
  status: string;
  message_text: string;
  validity: { start: string | null; end: string | null; display: string | null };
  buttons: ReplyButton[];
  is_demo: true;
}

export interface CampaignListResponse {
  data_status: string;
  disclaimer: string;
  campaigns: CampaignSummary[];
}

export interface SendCampaignResponse {
  session_id: string;
  message: Message;
  active_campaign_id: string;
  session_created: boolean;
}

export interface OpeningHours {
  day: string;
  closed: boolean;
  open: string | null;
  close: string | null;
}

export interface ClinicProfile {
  name: string;
  taglines: string[];
  founded: number | null;
  doctor: { name: string; role: string };
  address: string;
  phones: string[];
  whatsapp: string;
  timezone: string;
  hours: OpeningHours[];
  service_categories: { name: string; treatments: string[] }[];
  booking_methods: string[];
  website_highlights: string[];
}

export interface HealthResponse {
  status: 'ok' | 'degraded';
  version: string;
  environment: string;
  knowledge: { clinic_loaded: boolean; campaign_count: number; data_status: string };
  llm: { provider: 'anthropic' | 'fake'; model: string; configured: boolean };
  session_store: { type: 'in_memory'; active_sessions: number; ttl_minutes: number };
  time: string;
}
