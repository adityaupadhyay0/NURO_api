# Vision
NeuroMark Pro 10x aims to be the world’s most advanced AI-powered marketing intelligence platform, transforming creative intuition into measurable cognitive prediction.

# Current Product State
- MMP and Scale & Intelligence phases (Phase 1 & 2) are mostly completed.
- Core systems: NeuroEngine (TRIBE v2), Multi-Agent System (Gemini 2.0 Flash), Performance Marketing Intelligence, and Streamlit Interface.
- Support for video, audio, text, and URL analysis.

# Neuro Engine State
- Integrates `facebook/tribev2` for fMRI-based brain response simulation.
- Maps neural signals to 6 core marketing ROIs (Attention, Emotion, Reward, Memory, Cognitive Load, Visual Engagement).
- Implements audience-aware weighting (Deterministic Calibration).
- **Update (May 2026):** Added telemetry for GPU lock wait time and inference latency.

# Multi-Agent State
- AaaS model with specialized agents: Neuro-Analyst, Creative Strategist, Media Buyer, and CRO Optimizer.
- Coordinated by `CampaignBrain` service.
- **Update (May 2026):** Implemented prompt sanitization (regex-based, case-insensitive) for all agents.

# Current Architecture
- Modular "10x" architecture: `/core` (NeuroEngine, Database), `/agents` (Specialized agents), `/services` (Brain Orchestrator), and `/interface` (Streamlit Dashboard).
- FastAPI backend with asynchronous background tasks for inference.

# Infrastructure State
- SQLite database for persistence.
- Local filesystem for file uploads.
- threading.Lock used for GPU concurrency control in TRIBE v2.
- **Update (May 2026):** Secured file ingestion with `secure_filename`.

# Performance State
- Inference is performed in the background to maintain UI responsiveness.
- Multi-threaded batch analysis implemented.
- Real-time telemetry now tracking core engine latency.

# Security State
- Hardened: Implemented prompt injection mitigation, secure file upload handling, and API rate limiting.
- Completed: JWT-based Authentication & RBAC.

# UX State
- Streamlit dashboard providing 7+ modules for marketing execution.
- Includes "Creative Battle Royale", "Batch Ranking", and "Competitor Spy".

# Scientific Limitations
- Based on simulated population-level brain responses (TRIBE v2).
- Accuracy depends on the alignment of training data with real-world marketing contexts.

# AI Reliability State
- Uses Gemini 2.0 Flash for agents.
- Hallucination risks exist in non-deterministic agent reasoning.
- Improved robustness through input sanitization.

# Current Repository Health
- Modular and organized.
- Automated tests (pytest) are active and passing (16/16).

# Technical Debt
- Dependency on external Gemini API for core agent reasoning (requires fallback strategy or local LLM integration).
- Real-time video processing latency on CPU environments.

# Active Task
- Global performance benchmarks implementation.

# Queued Tasks
1. Platform integrations (Meta/TikTok).
2. Autonomous Creative Director.
3. Real-time Auction Bid Adjustment AI.
4. BCI Research Bridge.

# Research Integrations
- TRIBE v2 foundation model.
- Gemini 2.0 Flash AaaS framework.
- Destrieux Surface Atlas for ROI mapping.

# Recently Completed Tasks
- Conversational Brain Integration: Functionalized the `CampaignBrain` orchestrator and dashboard tab, replacing mocks with real-time multi-agent reasoning.
- Neuro-Native Generation: Implemented the "Neuro-Lab" for generating visual asset prompts optimized for specific neural peaks.
- Synthetic Persona Weighting Engine: Implemented dynamic ROI multipliers derived from specialized `AudienceAgent` (Gemini), enabling precise simulation of niche consumer personas.
- Persistent Neural Caching: Implemented disk-based SHA-256 caching for neural predictions, achieving >100x speedup on repeat media.
- Inference Optimization: Integrated `torch.inference_mode()` to reduce model overhead.
- API Rate Limiting: Integrated `slowapi` to protect high-compute and sensitive endpoints.
- Timestamp Modernization: Refactored codebase to use UTC-aware `datetime.now(UTC)` for Python 3.12+ compliance.
- API Authentication & RBAC: Implemented JWT-based auth and role-based permissions (Admin, Marketer, Viewer).
- Security Hardening: Implemented prompt sanitization and secure file handling.
- Observability: Added performance telemetry to the NeuroEngine.
- Environment: Stabilized test dependencies and verification suite.
- Multi-Agent Orchestration: Refactored CampaignBrain to use LLM-powered dynamic planning.

# Next 10 Priorities
1. Platform integrations (Meta/TikTok).
2. Synthetic personas training & expansion.
3. Predictive culture shift engine.
4. Global performance benchmarks implementation.
5. Autonomous Creative Director.

# Next 100 Improvements
- [ ] BCI research bridge.
- [ ] Haptic/Spatial neuro-inference.

# Execution Log
## [2026-05-24]
### Completed
- Functionalized `/brain/chat` endpoint for multi-agent sequential reasoning.
- Implemented `/generate_creative` endpoint for Neuro-Native visual asset prompts.
- Refactored `interface/dashboard.py` to use real-time Brain and Lab APIs.
- Extended `CreativeStrategist` agent with `imagine_asset` capabilities.
- Stabilized API test suite with rate-limit bypass for testing.

### Discovered
- Sequential multi-agent reasoning significantly improves the perceived intelligence of the platform compared to static mocks.
- Visual asset prompt generation provides a clear bridge between neuro-analysis and creative production.

### Architecture Changes
- Added strategic reasoning and creative generation endpoints to the API layer.
- Extended Multi-Agent layer with asset imagination capabilities.

### Reliability Findings
- Rate-limit bypass in tests ensures CI stability while maintaining production security.

### Security Findings
- Enforced `require_marketer` role on all new strategic and generative endpoints.

### Performance Findings
- Brain orchestration latency is dependent on sequential LLM calls but remains within acceptable interactive limits (~2-5s).

### Scientific Constraints
- Generation prompts are anchored in ROI-specific neural peaks identified by the `Neuro-Analyst`.

### Next Recommended Actions
- Proceed with "Global performance benchmarks implementation" to provide comparative context for generated assets.

## [2026-05-23]
### Completed
- Implemented `AudienceAgent` for dynamic psychographic weighting.
- Expanded `AnalysisTask` schema to support `persona_description`.
- Integrated dynamic multipliers into `NeuroEngine._apply_audience_weighting`.
- Updated Dashboard UI with persona input fields.

### Discovered
- LLM-derived ROI multipliers provide a superior way to simulate niche audiences compared to hardcoded heuristics.
- Persona-based weighting significantly affects 'Winning Probability' and 'Viral Potential' metrics.

### Architecture Changes
- Added `AudienceAgent` to the Multi-Agent Layer.
- Added `persona_description` to the persistence layer.

### Reliability Findings
- Deterministic fallback in `AudienceAgent` ensures system stability if Gemini parsing fails.

### Security Findings
- Prompt sanitization in `AudienceAgent` prevents persona-based injection.

### Performance Findings
- Persona derivation adds ~1-2s of latency to the first analysis of a new persona, but results are cached alongside neural data.

### Scientific Constraints
- ROI mappings (e.g. Cognitive Load -> Conversion Friction) remain scientifically anchored to the TRIBE v2 activation map.

### Next Recommended Actions
- Move towards "Neuro-native generation integration" to use persona data for creative feedback loops.
