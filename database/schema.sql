BEGIN;

CREATE TABLE IF NOT EXISTS infrastructure_assets (
    id BIGSERIAL PRIMARY KEY,
    hostname VARCHAR(255) NOT NULL,
    provider VARCHAR(50) NOT NULL,
    region VARCHAR(100),
    asset_type VARCHAR(100) NOT NULL,
    environment VARCHAR(50) NOT NULL,
    status VARCHAR(30) DEFAULT 'active',
    created_at TIMESTAMPTZ DEFAULT NOW(),
    updated_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (hostname, provider, environment)
);

CREATE TABLE IF NOT EXISTS network_subnets (
    id BIGSERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL,
    cidr CIDR NOT NULL,
    environment VARCHAR(50) NOT NULL,
    region VARCHAR(100),
    created_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (cidr, environment)
);

CREATE TABLE IF NOT EXISTS ip_addresses (
    id BIGSERIAL PRIMARY KEY,
    address INET NOT NULL,
    asset_id BIGINT REFERENCES infrastructure_assets(id),
    subnet_id BIGINT REFERENCES network_subnets(id),
    status VARCHAR(30) DEFAULT 'assigned',
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS validation_events (
    id BIGSERIAL PRIMARY KEY,
    asset_id BIGINT REFERENCES infrastructure_assets(id),
    ip_address_id BIGINT REFERENCES ip_addresses(id),
    issue_type VARCHAR(100) NOT NULL,
    severity VARCHAR(20) NOT NULL
        CHECK (severity IN ('low','medium','high','critical')),
    description TEXT NOT NULL,
    resolved BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS discovery_runs (
    id BIGSERIAL PRIMARY KEY,
    source VARCHAR(100) NOT NULL,
    status VARCHAR(30) NOT NULL,
    records_discovered INTEGER DEFAULT 0,
    records_failed INTEGER DEFAULT 0,
    started_at TIMESTAMPTZ DEFAULT NOW(),
    completed_at TIMESTAMPTZ
);

CREATE INDEX IF NOT EXISTS idx_assets_hostname
ON infrastructure_assets(hostname);

CREATE INDEX IF NOT EXISTS idx_ip_address
ON ip_addresses(address);

CREATE INDEX IF NOT EXISTS idx_ip_asset
ON ip_addresses(asset_id);

CREATE INDEX IF NOT EXISTS idx_validation_severity
ON validation_events(severity, resolved);

COMMIT;
