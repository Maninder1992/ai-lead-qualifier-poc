-- Initialize database schema for ABC Energy Lead Qualifier

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Create indexes for performance
CREATE INDEX IF NOT EXISTS idx_conversations_session_id ON conversations(session_id);
CREATE INDEX IF NOT EXISTS idx_conversations_created_at ON conversations(created_at);
CREATE INDEX IF NOT EXISTS idx_conversations_is_completed ON conversations(is_completed);
CREATE INDEX IF NOT EXISTS idx_leads_created_at ON leads(created_at);
CREATE INDEX IF NOT EXISTS idx_leads_priority_tier ON leads(priority_tier);
CREATE INDEX IF NOT EXISTS idx_leads_business_segment ON leads(business_segment);

-- Create trigger for updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_conversations_updated_at BEFORE UPDATE
    ON conversations FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Insert sample data for testing (optional)
INSERT INTO leads (business_segment, annual_usage_mwh, priority_tier, qualification_score, reasoning, company_name, contact_name, created_at) VALUES
('industrial', 750, 'tier_1', 95, 'Industrial client with high usage (>500 MWh) and contract expiring in < 6 months', 'ABC Manufacturing', 'John Doe', CURRENT_TIMESTAMP - INTERVAL '1 day'),
('commercial', 75, 'tier_1', 90, 'Commercial client with moderate usage (>50 MWh) on month-to-month contract', 'XYZ Office Plaza', 'Jane Smith', CURRENT_TIMESTAMP - INTERVAL '2 days'),
('industrial', 350, 'tier_2', 75, 'Industrial client with moderate usage (100-500 MWh) and contract expiring in < 12 months, newer building', 'Industrial Solutions Inc', 'Bob Johnson', CURRENT_TIMESTAMP - INTERVAL '3 days')
ON CONFLICT DO NOTHING;
