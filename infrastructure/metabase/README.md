# Metabase BI Integration

This directory contains Metabase dashboard configurations, alerts, and related resources for the SmartBiz v2 analytics platform.

## Directory Structure

```
infrastructure/metabase/
├── dashboards/           # Dashboard configuration JSON files
│   ├── sales.json       # Sales analytics dashboard
│   ├── inventory.json   # Inventory management dashboard
│   ├── financial.json   # Financial analytics dashboard
│   ├── customers.json   # Customer analytics dashboard
│   └── executive.json   # Executive summary dashboard
├── alerts/              # Alert configuration YAML files
│   ├── low-stock-alert.yaml
│   ├── daily-summary.yaml
│   └── revenue-target.yaml
└── README.md           # This file
```

## Setup Instructions

### 1. Start Metabase

Metabase is included in the Docker Compose configuration. Start it with:

```bash
docker-compose up -d metabase
```

### 2. Initial Configuration

1. Access Metabase at `http://localhost:3001`
2. Complete the setup wizard:
   - Create admin user
   - Connect to the SmartBiz database
   - Configure email settings (optional)

### 3. Enable Embedding

1. Go to **Settings** > **Administration** > **Embedding**
2. Enable embedding
3. Generate and copy the embedding secret key
4. Add the key to your `.env` file:
   ```
   METABASE_EMBEDDING_KEY=your_secret_key_here
   ```

### 4. Create Dashboards

Use the provided JSON configurations to create dashboards:

1. Go to **+ New** > **Question** or **Dashboard**
2. Build visualizations based on the queries in the JSON files
3. Configure parameters as specified
4. Save and note the dashboard IDs

### 5. Update Dashboard IDs

Update `frontend/lib/metabase/embedding.ts` with the correct dashboard IDs:

```typescript
export const DASHBOARD_IDS = {
  sales: 1,        // Replace with actual ID
  inventory: 2,    // Replace with actual ID
  financial: 3,    // Replace with actual ID
  customers: 4,    // Replace with actual ID
  executive: 5,    // Replace with actual ID
} as const;
```

## Dashboard Configurations

### Sales Analytics (`sales.json`)

Key metrics:
- Daily/Weekly/Monthly sales trends
- Sales by payment method
- Top selling products
- Sales by hour
- Revenue vs targets

### Inventory Analytics (`inventory.json`)

Key metrics:
- Stock levels by category
- Low stock alerts
- Stock turnover rates
- Inventory value tracking
- Reorder recommendations

### Financial Analytics (`financial.json`)

Key metrics:
- Cash flow (income vs expenses)
- Account balances
- Expense breakdown
- Profit/Loss trends
- Receivables aging

### Customer Analytics (`customers.json`)

Key metrics:
- Customer acquisition trends
- Top customers by revenue
- Credit status distribution
- Retention metrics

### Executive Summary (`executive.json`)

Key metrics:
- KPI summary (single page)
- Revenue, profit, customers
- Inventory health score
- Trend indicators

## Alerts Configuration

### Low Stock Alert

Triggers when any product falls below the reorder threshold.

**Notification channels:**
- Email
- Slack webhook

**Schedule:** Hourly during business hours

### Daily Sales Summary

Sends a daily email summary at 8:00 AM.

**Includes:**
- Revenue totals
- Transaction counts
- Top products
- Payment breakdown

### Revenue Target Achievement

Celebrates when weekly revenue targets are met.

**Notification channels:**
- Email
- Slack webhook
- Custom webhook

**Features:**
- Multiple milestone levels (90%, 100%, 125%, 150%)
- Confetti animation in-app

## Database Views

The following SQL views are created for Metabase queries:

| View Name | Purpose |
|-----------|---------|
| `v_daily_sales` | Aggregated daily sales data |
| `v_inventory_health` | Current inventory status |
| `v_customer_metrics` | Customer analytics |
| `v_cash_flow` | Financial movements |
| `v_product_performance` | Product sales metrics |
| `v_hourly_sales` | Sales by hour |
| `v_receivables_aging` | Aged receivables |

These views are created by the migration at:
`backend/migrations/versions/001_create_analytics_views.py`

## Security

### Multi-Tenant Isolation

All dashboards include tenant_id parameter filtering:

```json
{
  "params": {
    "tenant_id": "{{tenant_id}}"
  }
}
```

### JWT Embedding

Embed URLs are signed with JWT tokens:

```typescript
{
  resource: { dashboard: <id> },
  params: {
    tenant_id: <current_tenant>,
    date_range: "last_30_days"
  },
  exp: <timestamp + 10min>
}
```

### Token Expiration

Embed tokens expire after 10 minutes and are automatically refreshed.

## API Endpoints

Analytics API endpoints are available at:

| Endpoint | Description |
|----------|-------------|
| `GET /api/v1/analytics/summary` | Quick KPIs summary |
| `GET /api/v1/analytics/sales/trends` | Sales trend data |
| `GET /api/v1/analytics/inventory/health` | Inventory health |
| `GET /api/v1/analytics/embed/{dashboard_id}` | Signed embed URL |
| `GET /api/v1/analytics/dashboards` | List available dashboards |

## Environment Variables

Required environment variables:

```env
# Metabase Configuration
METABASE_URL=http://localhost:3001
METABASE_EMBEDDING_KEY=<generate_with_openssl>
METABASE_ENCRYPTION_KEY=<generate_with_openssl>
```

Generate keys:
```bash
openssl rand -hex 32  # For embedding key
openssl rand -base64 32  # For encryption key
```

## Troubleshooting

### Metabase won't start

1. Check logs: `docker-compose logs metabase`
2. Verify database connection
3. Check encryption key is set

### Embedding not working

1. Verify embedding is enabled in Metabase settings
2. Check embedding secret key matches
3. Verify JWT token generation

### Dashboard showing no data

1. Verify database views exist
2. Check tenant_id parameter is being passed
3. Verify data exists in source tables

## Resources

- [Metabase Documentation](https://www.metabase.com/docs/)
- [Metabase Embedding Guide](https://www.metabase.com/docs/latest/embedding/start.html)
- [JWT Signing](https://jwt.io/)
