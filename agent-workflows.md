# Agent Workflows: NeuroMark Pro 10x

## Campaign Optimization Workflow
1. **User Goal:** User enters a goal (e.g., "Optimize my ad for Gen Z").
2. **Neuro-Analyst:** Processes raw neuro-metrics and identifies "Attention Gaps".
3. **Creative Strategist:** Receives gaps and develops specific hooks and creative angles.
4. **Media Buyer:** Suggests platform-specific funnel structures based on the strategy.
5. **Orchestrator:** Summarizes agent outputs into a unified marketing plan for the user.

## Synthetic Persona Weighting Workflow
1. **Persona Entry:** User describes a specific niche persona (e.g., "Skeptical luxury watch enthusiast").
2. **Audience Agent:** Analyzes the persona's psychographics and generates a set of ROI multipliers (Attention, Emotion, Reward, etc.).
3. **NeuroEngine:** Applies these dynamic multipliers to the raw TRIBE v2 activations to calibrate marketing KPIs specifically for that persona.
4. **Calibration:** The system provides a "Persona Match Score" reflected in the Winning Probability.

## Neuro-Native Generation Workflow
1. **Input:** User provides a neuro-optimized hook (manually or via the Hook Generator).
2. **Creative Strategist:** The `imagine_asset` method processes the hook and audience context.
3. **Parameter Generation:** Gemini generates specific visual production parameters: Cinematic Style, Lighting, Composition, and a Visual Metaphor.
4. **AI Prompt Generation:** A structured prompt for Midjourney or Flux is created to facilitate direct asset production.
5. **Output:** Parameters and prompts are displayed in the "Neuro-Lab" dashboard tab.

## Dynamic Selection
- Work in progress: Implementing logic to select agents based on keywords in the user's goal (e.g., "competitor" triggers the Spy module and Neuro-Analyst).
