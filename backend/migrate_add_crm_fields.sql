-- Migration script to add CRM integration fields to user_settings table
-- Run this SQL script directly in your PostgreSQL database

-- Add new CRM fields
ALTER TABLE user_settings 
ADD COLUMN IF NOT EXISTS crm_type VARCHAR;

ALTER TABLE user_settings 
ADD COLUMN IF NOT EXISTS crm_api_key VARCHAR;

ALTER TABLE user_settings 
ADD COLUMN IF NOT EXISTS crm_connected BOOLEAN DEFAULT FALSE;

-- Remove old crm_endpoint column if it exists
ALTER TABLE user_settings 
DROP COLUMN IF EXISTS crm_endpoint;

-- Verify the changes
SELECT column_name, data_type, is_nullable, column_default
FROM information_schema.columns
WHERE table_name = 'user_settings'
ORDER BY ordinal_position;
