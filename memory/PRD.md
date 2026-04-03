# nexcon-emerge AI - Product Requirements Document

## Overview
A self-hosted, multi-agent AI execution platform that accepts natural language tasks, decomposes them into executable steps via intelligent agents, and provides real-time observability.

## Architecture

### Backend (FastAPI + MongoDB)
- **API Gateway**: FastAPI server on port 8001
- **Database**: MongoDB for tasks, steps, users, memory
- **Authentication**: JWT with httpOnly cookies
- **LLM Integration**: Emergent integrations library with GPT-5.2

### Agent System
1. **Planner Agent**: Decomposes tasks into executable steps
2. **Executor Agent**: Executes each step using tools
3. **Critic Agent**: Reviews and scores outputs
4. **Memory Agent**: Stores task context

### Frontend (React + Tailwind)
- **Theme**: Futuristic Neon Blue (#00E5FF) on dark (#050510)
- **Fonts**: Unbounded (headings), Chivo (UI), JetBrains Mono (logs)
- **Components**: Login, Register, Dashboard with Control Room Grid

## User Personas
1. **Developers**: Execute code tasks, automation scripts
2. **Operators**: Monitor agent activity, review task history
3. **Admins**: Manage users and system configuration

## Core Requirements (Static)
- [x] JWT Authentication (login, register, logout)
- [x] Task submission via natural language
- [x] Multi-agent orchestration (Plan → Execute → Review)
- [x] Real-time WebSocket updates
- [x] Task timeline with execution steps
- [x] Agent status monitoring
- [x] Execution logs viewer
- [x] Task history management

## What's Been Implemented (2026-04-03)
### Backend
- Complete FastAPI server with CORS
- JWT authentication with httpOnly cookies
- MongoDB models for users, tasks, steps, memory
- Agent orchestrator with Planner, Executor, Critic, Memory
- LLM integration via Emergent integrations (GPT-5.2)
- WebSocket for real-time task updates
- Admin seeding on startup

### Frontend
- Futuristic Neon Blue dark theme
- Login/Register pages with terminal aesthetic
- Dashboard with Control Room Grid layout
- Task input panel
- Task history with status indicators
- Execution timeline with step visualization
- Agent status panel (4 agents)
- Real-time execution logs viewer
- WebSocket integration for live updates

## Prioritized Backlog

### P0 (Critical - Next)
- [ ] Docker Compose setup for self-hosting
- [ ] Tool runtime layer (shell, python, file execution)
- [ ] Sandboxed execution environment

### P1 (High Priority)
- [ ] Redis integration for task queue
- [ ] Worker pool with RQ
- [ ] Rate limiting middleware
- [ ] Password reset flow
- [ ] Email notifications

### P2 (Medium Priority)
- [ ] Vector memory with embeddings
- [ ] Multi-agent collaboration
- [ ] Task retry logic
- [ ] Export task results
- [ ] Dark/Light theme toggle

### P3 (Future)
- [ ] Plugin marketplace
- [ ] Multi-tenant SaaS mode
- [ ] Kubernetes deployment
- [ ] Billing system
- [ ] Ollama Cloud integration (when user has API key)

## Next Tasks
1. Create Docker Compose configuration
2. Implement tool runtime layer for actual code execution
3. Add Redis for task queue management
4. Create VPS install script for one-command deployment
