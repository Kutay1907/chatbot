# DPP & Wasabi Unified Platform

A unified mock platform demonstrating the integration of **Digital Product Passports (DPP)** and **Wasabi IoT asset management** with an AI agent powered by Gemini 2.5 Flash.

🔗 **Live Demo**: [https://unified-demo.vercel.app](https://unified-demo.vercel.app)

![Platform Screenshot](https://img.shields.io/badge/Status-Production-success)
![Python](https://img.shields.io/badge/Python-3.12-blue)
![Vercel](https://img.shields.io/badge/Deployed%20on-Vercel-black)

---

## 🌟 Features

### 🏭 Wasabi IoT Management
- **5000+ IoT Assets** across 3 customers (Berlin, Munich, Hamburg)
- Hierarchical asset tree: Plant → Device → Sensor
- Real-time sensor data visualization with Chart.js
- Hybrid search: Valkey KNN + RapidFuzz fuzzy matching
- Time-series charts with multiple time ranges

### 📋 Digital Product Passports (DPP)
- **~700 Manufacturing Records** across 2 manufacturers (COROB, LORTEK)
- Complete production traceability with route steps
- Quality metrics (CAM scores, anomaly detection)
- Sustainability data (energy, carbon footprint, water usage)
- Material lineage tracking (lot-to-product relationships)
- Compliance tracking (EU ESPR, REACH, ISO 9001)

### 🤖 AI Agent (Gemini 2.5 Flash)
- **5-Tool Architecture**:
  1. `discover_asset()` - Recursive entity discovery with hybrid scoring
  2. `query_structured()` - SQL analytics via Athena (mocked)
  3. `trace_lineage()` - Graph traversal for traceability
  4. `get_passport()` - Full DPP record retrieval
  5. `get_detail()` - Exact ID lookup

- **Agent Customization**:
  - Response style (Detailed / Concise / Technical)
  - Thinking level (Minimal → High)
  - Workflow visualization toggle
  - Auto-suggestions toggle

- **Enhanced Features**:
  - Real-time workflow visualization with AWS service mapping
  - Contextual follow-up suggestions
  - Feedback system (thumbs up/down, issue reporting)
  - Multi-turn conversation with session memory

---

## 🏗️ Architecture

### Frontend
- **Vanilla JavaScript** (no framework dependencies)
- **Chart.js 4** for data visualization
- **Material Icons** for UI elements
- **CSS Grid** responsive layout
- Dark theme with custom design system

### Backend (Python Serverless)
- **Vercel Serverless Functions** (Python 3.12)
- **3 API Endpoints**:
  - `/api/wasabi.py` - IoT asset operations
  - `/api/dpp.py` - DPP operations
  - `/api/chat.py` - AI agent with Gemini

### Data Layer
- **In-memory mock databases** (deterministic generation)
- **Mock embeddings** (trigram-based, 64-dim vectors)
- **RapidFuzz** for fuzzy string matching
- **Hybrid scoring**: 60% semantic + 40% fuzzy

### Real Production Architecture
This mock demonstrates the real AWS architecture:
- **Valkey 8.2 HNSW** for vector search
- **DynamoDB** for single-table design
- **Athena + S3 Parquet** for analytics
- **Neptune** for graph traversal
- **Bedrock Titan V2** for embeddings
- **Lambda** for semantic layer

---

## 🚀 Quick Start

### Prerequisites
- Python 3.12+
- Vercel CLI (optional, for deployment)
- Gemini API key

### Local Development

1. **Clone the repository**
```bash
git clone https://github.com/YOUR_USERNAME/unified-demo.git
cd unified-demo
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Set environment variable**
```bash
export GEMINI_API_KEY="your-gemini-api-key"
```

4. **Run locally with Vercel CLI**
```bash
vercel dev
```

5. **Open browser**
```
http://localhost:3000
```

### Deploy to Vercel

1. **Install Vercel CLI**
```bash
npm i -g vercel
```

2. **Deploy**
```bash
vercel --prod
```

3. **Set environment variable in Vercel**
   - Go to your project settings
   - Add `GEMINI_API_KEY` environment variable
   - Redeploy or wait for next deployment

---

## 📁 Project Structure

```
unified-demo/
├── api/                      # Python serverless functions
│   ├── wasabi.py            # Wasabi IoT API
│   ├── dpp.py               # DPP API
│   ├── chat.py              # AI agent API
│   └── db/                  # Data layer
│       ├── wasabi_db.py     # 5000 IoT assets
│       ├── dpp_db.py        # ~700 DPP records
│       └── shared.py        # Hybrid scoring
├── static/                   # Frontend assets
│   ├── wasabi.js            # Wasabi UI
│   ├── dpp.js               # DPP UI
│   ├── chat.js              # AI chat UI
│   ├── shared.js            # Common utilities
│   └── styles.css           # Dark theme styles
├── index.html               # Main entry point
├── requirements.txt         # Python dependencies
├── vercel.json             # Vercel configuration
└── README.md               # This file
```

---

## 🧪 Testing

### Wasabi Tests
1. Switch customer → `cust_70` (Berlin)
2. Search "cooling efficiency"
3. Click sensor → view chart
4. Change time range (today, last 24h, etc.)

### DPP Tests
1. Select manufacturer → COROB
2. Filter by anomalies
3. Click DPP record → view passport
4. Check route steps timeline
5. View lineage graph

### AI Agent Tests
1. "Show me oil temperature in Berlin"
2. "High energy cycles last month"
3. "Which products used LOT_X44?"
4. "Find DPP for paint mix"
5. Open agent config → change settings
6. Use feedback buttons after responses

---

## 🔧 Configuration

### Agent Customization
Users can configure the AI agent through the UI:
- **Response Style**: Controls verbosity and format
- **Thinking Level**: Maps to temperature (0.0 - 0.3)
- **Workflow Display**: Show/hide process flow
- **Auto-Suggestions**: Enable/disable follow-ups

### Environment Variables
- `GEMINI_API_KEY` (required) - Your Gemini API key

---

## 📊 Data Scale

- **5000 IoT Assets** (3 customers)
- **~700 DPP Records** (2 manufacturers)
- **64-dim embeddings** per entity
- **6 months** of production history
- **Mock time-series data** (10-min intervals)

---

## 🎨 Design System

### Colors
- Background: `#f5f5f5`
- Surface: `#ffffff`
- Wasabi (IoT): `#10b981` (emerald green)
- DPP: `#3b82f6` (blue)
- Shared: `#f59e0b` (amber)
- Agent: `#ec4899` (pink)

### Typography
- **Syne** - UI text
- **JetBrains Mono** - Code and technical data
- **Material Icons** - Icons

---

## 🔐 Security

- **Multi-tenant isolation** (customer ID validation)
- **XSS prevention** (no innerHTML with untrusted data)
- **CORS headers** configured
- **Input validation** on all API endpoints
- **No sensitive data** in mock (all generated)

---

## 📈 Performance Targets

| Metric | Target | Status |
|--------|--------|--------|
| Page load | < 2s | ✅ |
| Customer switch | < 500ms | ✅ |
| Search (5000 assets) | < 200ms | ✅ |
| DPP detail fetch | < 100ms | ✅ |
| Chart rendering | < 300ms | ✅ |

---

## 🛣️ Roadmap

### Stage 2 (AWS Production)
- [ ] Replace mock embeddings with Bedrock Titan V2
- [ ] Implement DynamoDB single-table design
- [ ] Add Valkey 8.2 for vector search
- [ ] Implement real Athena queries
- [ ] Add Neptune for lineage graph
- [ ] S3 for file storage with pre-signed URLs

### Stage 3 (Advanced Features)
- [ ] Real-time streaming with WebSockets
- [ ] Predictive maintenance models
- [ ] Anomaly detection with SageMaker
- [ ] Multi-language support
- [ ] Mobile app (React Native)
- [ ] 3D factory visualization

---

## 📚 Documentation

- **Architecture**: See `current_architecture.md`
- **Skills & Standards**: See `SKILLS.md`
- **Changelog**: See `CHANGELOG.md`
- **Architecture Diagram**: See `unified-architecture-diagram.html`

---

## 🤝 Contributing

This is a demonstration project. For production use:
1. Replace mock data with real data sources
2. Implement proper authentication (Cognito)
3. Add rate limiting and cost controls
4. Implement audit logging
5. Add comprehensive error handling
6. Write unit and integration tests

---

## 📝 License

MIT License - See LICENSE file for details

---

## 🙏 Acknowledgments

- **Gemini 2.5 Flash** by Google for AI capabilities
- **Chart.js** for data visualization
- **RapidFuzz** for fuzzy string matching
- **Vercel** for serverless hosting

---

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

---

**Built with ❤️ for industrial IoT and digital product passport demonstration**
