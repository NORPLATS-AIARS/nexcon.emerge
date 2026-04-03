# nexcon-emerge AI - Complete Platform PRD

## Overview
A self-hosted, Emergent-like AI app builder platform with code generation, live preview, multiple generation modes, and payment integration.

## What's Been Built

### Core Platform ✅
- JWT Authentication (login, register, logout)
- Project management with 8 templates
- 3-panel Builder: AI Chat | Code Editor | Live Preview
- File management (create/rename/delete)
- Version history (save/restore)
- Custom system prompts per project

### Templates ✅ (8 Total)
1. Blank Project
2. Todo App
3. Dashboard
4. Landing Page
5. Calculator
6. Chat Interface
7. Mobile App (React Native)
8. E-Commerce Store

### Generation Modes ✅
1. **Standard** - 1 credit, basic code generation
2. **E2 Agent** - 2-10 credits, autonomous multi-step execution with Ultra Thinking
3. **Mobile App** - 3 credits, React Native generation

### E2 Autonomous Agent ✅
- Ultra Thinking - deep reasoning before execution
- Multi-iteration autonomous execution (up to 5 iterations)
- Auto-complete detection
- Progress tracking and credit usage

### Mobile App Development ✅
- React Native code generation
- StyleSheet styling
- Package.json with dependencies
- Ready for Expo

### Analytics & Credits ✅
- Analytics dashboard (projects, generations, daily chart)
- Credits system with 3 packages:
  - Starter: 50 credits / $5
  - Pro: 100 credits / $10
  - Enterprise: 250 credits / $25
- Stripe checkout integration

### Custom Agents ✅
- Create custom AI agents
- Define system prompts
- Save and reuse

### Additional Features ✅
- Fork projects
- Export code
- Version restore
- Settings modal

## Deployment

### Docker Compose
```bash
docker-compose up -d
```

### One-Command Install
```bash
chmod +x install.sh && ./install.sh
```

### Environment Variables
```env
JWT_SECRET=your-secret-key
ADMIN_EMAIL=admin@nexcon.ai
ADMIN_PASSWORD=admin123
EMERGENT_LLM_KEY=your-key
STRIPE_API_KEY=sk_test_emergent
```

## Test Credentials
- Email: admin@nexcon.ai
- Password: admin123
- Credits: 1092

## API Endpoints

### Auth
- POST /api/auth/register
- POST /api/auth/login
- POST /api/auth/logout
- GET /api/auth/me

### Projects
- GET/POST /api/projects
- GET/PUT/DELETE /api/projects/{id}
- POST /api/projects/{id}/fork

### Files
- POST /api/projects/{id}/files
- PUT/DELETE /api/projects/{id}/files/{path}
- POST /api/projects/{id}/files/{path}/rename

### Versions
- GET/POST /api/projects/{id}/versions
- POST /api/projects/{id}/versions/{v}/restore

### Generation
- POST /api/generate (Standard)
- POST /api/e2/execute (E2 Agent)
- POST /api/e2/think (Ultra Thinking)
- POST /api/generate/mobile (Mobile App)
- GET /api/preview/{id}

### Credits & Payments
- GET /api/credits
- GET /api/credits/packages
- POST /api/credits/checkout
- GET /api/credits/status/{session_id}
- POST /api/webhook/stripe

### Custom Agents
- GET/POST /api/agents
- DELETE /api/agents/{id}

### Analytics
- GET /api/analytics

### Templates
- GET /api/templates

## Remaining (Future Phases)

### GitHub Integration
- Needs GITHUB_CLIENT_ID and GITHUB_CLIENT_SECRET
- Endpoints ready: /api/github/auth-url, /api/github/callback

### 1M Context Window
- Depends on LLM provider limits
- Would require chunking/streaming

### Private Hosting
- Use self-hosted deployment
- Configure environment variables

## Success Metrics
- 8 templates available
- 3 generation modes working
- E2 Agent with Ultra Thinking
- Mobile app generation
- Stripe checkout ready
- 96%+ backend test success rate
