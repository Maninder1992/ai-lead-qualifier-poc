export interface Message {
  role: 'user' | 'assistant';
  content: string;
  timestamp: string;
}

export interface DialogueState {
  GREETING: 'greeting';
  BUSINESS_SEGMENT: 'business_segment';
  ANNUAL_USAGE: 'annual_usage';
  SQUARE_FOOTAGE: 'square_footage';
  CONTRACT_STATUS: 'contract_status';
  CONTRACT_EXPIRY: 'contract_expiry';
  BUILDING_AGE: 'building_age';
  CURRENT_PROVIDER: 'current_provider';
  QUALIFICATION: 'qualification';
  COMPLETED: 'completed';
}

export type DialogueStateValue = DialogueState[keyof DialogueState];

export interface LeadData {
  business_segment?: 'industrial' | 'commercial';
  annual_usage_mwh?: number;
  square_footage?: number;
  contract_status?: 'expiring' | 'fixed_term' | 'month_to_month' | 'no_current_provider';
  contract_expiry_months?: number;
  building_age_years?: number;
  has_current_provider?: boolean;
  company_name?: string;
  contact_name?: string;
  contact_email?: string;
}

export interface QualificationResult {
  priority_tier: 'tier_1' | 'tier_2' | 'tier_3';
  score: number;
  reasoning: string;
  lead_data: LeadData;
}

export interface ChatResponse {
  message: string;
  session_id: string;
  state: DialogueStateValue;
  is_completed: boolean;
  qualification_result?: QualificationResult;
}

export interface Conversation {
  session_id: string;
  current_state: DialogueStateValue;
  collected_data: LeadData;
  dialogue_history: Message[];
  is_completed: boolean;
  qualification_result?: QualificationResult;
  created_at: string;
  updated_at: string;
}

export interface Lead {
  id: number;
  business_segment?: string;
  annual_usage_mwh?: number;
  priority_tier?: string;
  qualification_score?: number;
  reasoning?: string;
  company_name?: string;
  contact_name?: string;
  created_at: string;
}
