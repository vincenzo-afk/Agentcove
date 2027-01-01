# Fyndagent — Build a Comprehensive AI Model Benchmarking, Evaluation and Comparison Platform

You are working on my existing Fyndagent repository:

https://github.com/vincenzo-afk/Fyndagent

I want to introduce a major new feature: a comprehensive **AI Model Benchmarking and Comparison Platform**.

The objective is to let users discover AI models across different categories, inspect their benchmark performance, compare multiple models, understand their strengths and weaknesses, and evaluate which model is best for a particular use case.

This must be a real, data-driven benchmarking platform, not a static collection of benchmark scores or a simple model comparison table.

Before implementation, inspect the complete existing repository. Understand its current model catalogue, database, API architecture, ingestion pipelines, frontend, authentication, search, resource schemas and existing comparison functionality.

Reuse and extend existing infrastructure wherever possible. Do not unnecessarily duplicate existing functionality or rebuild the application.

# 1. Main feature: AI Model Arena

Create a dedicated section called:

**Model Arena — AI Model Benchmarking and Comparison**

Suggested routes:

- `/models` — discover AI models.
- `/models/{slug}` — individual model profile.
- `/benchmarks` — benchmark catalogue.
- `/benchmarks/{slug}` — individual benchmark details.
- `/compare/models` — model comparison.
- `/arena` — model leaderboard and rankings.
- `/arena/evaluate` — custom model evaluation.
- `/arena/runs` — evaluation history and results.

Adapt routes to the existing routing architecture and avoid conflicts with existing pages.

# 2. Support all major AI model categories

Do not restrict the platform to LLMs.

Build an extensible system capable of handling the following model families.

## A. Language models
- General-purpose LLMs.
- Reasoning models.
- Instruction-tuned models.
- Chat models.
- Small language models.
- Large language models.
- Open-weight models.
- Proprietary models.
- Multilingual models.
- Long-context models.
- Domain-specific models.

## B. Coding and software engineering models
- Code generation models.
- Code completion models.
- Code debugging models.
- Code review models.
- Software engineering agents.
- Repository-level coding models.
- Code understanding models.
- SQL generation models.

## C. Vision and multimodal models
- Vision-language models.
- Image understanding models.
- Visual reasoning models.
- OCR models.
- Document understanding models.
- Image classification models.
- Object detection models.
- Image segmentation models.
- Depth estimation models.
- Video understanding models.
- Real-time multimodal models.

## D. Image generation models
- Text-to-image models.
- Image-to-image models.
- Image editing models.
- Inpainting models.
- Outpainting models.
- Super-resolution models.
- Image restoration models.
- 3D generation models.

## E. Video models
- Text-to-video models.
- Image-to-video models.
- Video-to-video models.
- Video editing models.
- Video understanding models.
- Video summarization models.

## F. Speech and audio models
- Automatic speech recognition.
- Text-to-speech.
- Speech-to-speech.
- Voice cloning.
- Speaker identification.
- Speaker diarization.
- Audio classification.
- Music generation.
- Audio understanding.
- Sound generation.
- Speech translation.
- Noise reduction.

## G. Embedding and retrieval models
- Text embeddings.
- Multilingual embeddings.
- Image embeddings.
- Multimodal embeddings.
- Reranking models.
- Semantic similarity models.
- Retrieval models.

## H. Specialized models
- Translation models.
- Summarization models.
- Classification models.
- Recommendation models.
- Time-series models.
- Forecasting models.
- Graph neural networks.
- Scientific models.
- Medical research models.
- Robotics models.
- Reinforcement learning models.
- Geospatial models.
- Weather prediction models.
- Protein and biological models.

The architecture must allow new model categories and benchmark types to be introduced without rewriting the core system.

# 3. Benchmark catalogue

Build a catalogue of established public benchmarks and evaluation datasets.

Investigate and integrate appropriate benchmarks, including but not limited to:

## General knowledge and reasoning
- MMLU
- MMLU-Pro
- GPQA
- BIG-bench
- BBH
- ARC
- HellaSwag
- WinoGrande
- DROP
- MuSR

## Mathematics
- GSM8K
- MATH
- AIME
- Omni-MATH
- MathVista
- FrontierMath, where access and licensing permit

## Coding
- HumanEval
- HumanEval+
- MBPP
- MBPP+
- LiveCodeBench
- SWE-bench
- SWE-bench Verified
- Aider Polyglot
- BigCodeBench

## Agent and tool-use evaluation
- BFCL
- τ-bench
- AgentBench
- GAIA
- WebArena
- OSWorld
- Terminal-Bench

## Vision and multimodal
- MMMU
- MMMU-Pro
- MathVista
- AI2D
- DocVQA
- TextVQA
- OCRBench
- ChartQA
- POPE

## Embeddings and retrieval
- MTEB
- BEIR
- MIRACL
- RAGBench
- Ragas

## Speech and audio
- LibriSpeech
- Common Voice
- FLEURS
- SUPERB
- VoiceBench
- Open ASR Leaderboard datasets, where licensing permits

## Translation and multilingual evaluation
- FLORES-200
- WMT
- COMET-based evaluations
- BLEU and chrF evaluation suites

## Image generation
- GenEval
- T2I-CompBench
- DrawBench
- PartiPrompts
- ImageReward evaluations
- Human preference evaluations

## Video generation
- VBench
- VBench-2.0
- Video generation quality and consistency evaluations.

## Other model categories
Identify appropriate public benchmarks for object detection, segmentation, depth estimation, forecasting, classification, recommendation, scientific AI and other specialized model types.

This is an initial seed list, not a limitation. Discover additional recognized benchmarks.

For every benchmark, store:
- Official name.
- Description.
- Model categories supported.
- Evaluation tasks.
- Metrics.
- Dataset size, if published.
- Official website.
- Official paper.
- GitHub repository, if available.
- Dataset location.
- Licensing conditions.
- Evaluation methodology.
- Version.
- Known limitations.
- Last verified date.

Never use benchmark datasets without checking their licenses, terms and usage restrictions.

# 4. Model benchmark profiles

Every model should have an individual profile.

Include:

## Model identity
- Model name.
- Model family.
- Developer or organization.
- Model version.
- Release date.
- Model architecture.
- Parameter count, if disclosed.
- Model size.
- Model card.
- Official documentation.
- Model repository.
- API availability.
- Open-weight or proprietary status.
- License.

## Capabilities
- Supported input modalities.
- Supported output modalities.
- Context window.
- Maximum input length.
- Maximum output length.
- Tool-calling capability.
- Structured output capability.
- Function calling.
- Reasoning capability.
- Multilingual support.
- Fine-tuning support.
- Quantization support.
- Local deployment support.

## Hardware requirements
- Minimum memory requirements, where known.
- Recommended hardware.
- GPU compatibility.
- CPU compatibility.
- Quantization formats.
- Supported inference engines.
- Local deployment options.

Unknown specifications must remain explicitly unknown. Do not invent parameter counts, hardware requirements or capabilities.

# 5. Benchmark results and performance tracking

For each model, display benchmark results using suitable metrics.

Examples:

- Accuracy.
- Exact match.
- F1.
- Precision.
- Recall.
- Pass@1.
- Pass@k.
- BLEU.
- chrF.
- COMET.
- WER.
- CER.
- NDCG.
- MRR.
- MAP.
- IoU.
- mAP.
- RMSE.
- Human preference scores.
- Elo ratings.
- Latency.
- Throughput.
- Memory usage.
- Cost per evaluation.

Do not force one universal score onto every model category.

Different tasks require different metrics. Preserve original benchmark scores and units.

Store the benchmark result with:
- Model identifier.
- Model version.
- Benchmark identifier.
- Benchmark version.
- Evaluation dataset version.
- Evaluation date.
- Score.
- Metric name.
- Metric direction (higher or lower is better).
- Evaluation method.
- Hardware.
- Inference configuration.
- Quantization.
- Provider.
- Evaluation source.
- Reproducibility information.
- Verification status.

Clearly distinguish:
1. Officially published benchmark results.
2. Independently reproduced results.
3. Community-submitted results.
4. Automatically estimated or inferred results.

Never present these as equivalent.

# 6. Model comparison engine

This is a core feature.

Allow users to select two or more models and compare them side by side.

Support comparisons across:

- Overall benchmark performance.
- Reasoning.
- General knowledge.
- Coding.
- Mathematics.
- Instruction following.
- Agent performance.
- Vision.
- Audio.
- Video.
- Multilingual performance.
- Embedding quality.
- Retrieval quality.
- Context window.
- Input and output limits.
- Inference speed.
- Time to first token.
- Tokens per second.
- Throughput.
- API cost.
- Estimated cost per task.
- Memory requirements.
- Hardware compatibility.
- Supported modalities.
- Open-source status.
- Licensing.
- Local deployment capability.

Comparison requirements:

- Side-by-side tables.
- Benchmark score charts.
- Radar charts where metric normalization is valid.
- Performance-versus-cost charts.
- Latency comparisons.
- Hardware requirement comparisons.
- Capability comparisons.
- Strengths and weaknesses.
- Missing-data indicators.
- Benchmark version information.

Only compare scores directly when the evaluation conditions are sufficiently compatible.

If benchmark versions, datasets, prompts, inference configurations or evaluation conditions differ, clearly indicate this.

Do not silently normalize incompatible results or treat missing scores as zero.

# 7. Specialized leaderboards

Build category-specific leaderboards.

Examples:

- Best general-purpose LLMs.
- Best reasoning models.
- Best coding models.
- Best mathematics models.
- Best agent models.
- Best vision-language models.
- Best image generation models.
- Best video generation models.
- Best speech recognition models.
- Best text-to-speech models.
- Best embedding models.
- Best reranking models.
- Best translation models.
- Best small language models.
- Best local models.
- Best open-weight models.
- Best models by price/performance.
- Best models by inference speed.
- Best models for limited hardware.

Allow filtering by:
- Model category.
- Organization.
- Model size.
- Open-weight status.
- License.
- Hardware.
- Benchmark.
- Release date.
- Pricing.
- Modality.
- Geographic availability.

Every leaderboard must show its methodology, source and last updated date.

Avoid creating a misleading overall leaderboard that ranks fundamentally different model types together.

# 8. Performance, cost and efficiency benchmarking

Model quality is not enough.

Create dedicated measurements for practical deployment.

Measure, when available:

- Time to first token.
- Time per output token.
- Tokens per second.
- Requests per second.
- Concurrent request handling.
- Total task completion time.
- Peak RAM.
- Peak VRAM.
- CPU usage.
- GPU utilization.
- Model loading time.
- Cold-start time.
- Power consumption, where measurable.
- API request cost.
- Cost per million tokens.
- Cost per completed task.
- Performance under different quantization levels.

Support testing on:
- CPU.
- NVIDIA GPUs.
- AMD GPUs.
- Apple Silicon.
- Other supported accelerators.
- Hosted API providers.

Record hardware, software versions, drivers, inference engine, batch size, context length, concurrency and other relevant configuration.

Do not compare raw performance figures from different hardware as though they were identical conditions.

# 9. Custom model evaluation playground

Allow users to evaluate models on their own tasks.

Possible workflows:

1. Select multiple models.
2. Choose an evaluation category.
3. Supply prompts or a test dataset.
4. Configure evaluation parameters.
5. Execute tests through supported providers or local models.
6. Collect outputs.
7. Evaluate the outputs.
8. Compare results.
9. Export reports.

Support:
- Custom prompt testing.
- JSON test datasets.
- CSV test datasets.
- Batch evaluation.
- Custom scoring functions.
- Exact-match evaluation.
- LLM-as-a-judge evaluation.
- Human evaluation.
- Code execution tests in isolated sandboxes.
- Structured-output validation.
- Regression testing.

LLM-as-a-judge results must be identified as judge-based estimates, not objective ground truth. Where possible, use multiple judges, calibration and human review.

Never execute untrusted model-generated code directly on the main application server.

Use sandboxed execution with resource limits, network restrictions and timeouts.

# 10. Model discovery and data ingestion

Use existing Fyndagent model discovery and catalogue infrastructure.

Investigate integration with:

- Hugging Face.
- OpenRouter.
- Artificial Analysis, where permitted.
- LMSYS Chatbot Arena / LMArena published data, subject to permitted access.
- Epoch AI.
- HELM.
- LiveBench.
- LiveCodeBench.
- Papers with Code.
- Official model developer benchmark reports.
- Official model repositories.
- Other legitimate benchmark providers.

Discover more benchmark sources beyond this list.

Use official APIs, public datasets and permitted data sources.

Respect source terms, licensing, API quotas and scraping restrictions.

For each result, preserve attribution and link to the original source.

Do not fabricate benchmark scores or scrape restricted services.

# 11. Benchmark automation and scheduling

Implement an extensible evaluation runner.

Support:
- Scheduled benchmark execution.
- New model release detection.
- Model version tracking.
- Benchmark regression detection.
- Result history.
- Reproducibility.
- Failure reporting.
- Retry handling.
- Evaluation queues.
- Resource-aware scheduling.

Allow different execution backends:
- Local execution.
- Cloud GPU execution.
- Hosted inference APIs.
- External benchmark result ingestion.

Do not assume every model is accessible through an API or can be downloaded locally.

Support different execution strategies depending on model architecture, access method, license and hardware requirements.

# 12. Data architecture

Extend the existing database instead of creating a disconnected model catalogue.

Design suitable entities for:

- Models.
- Model versions.
- Model capabilities.
- Model providers.
- Benchmarks.
- Benchmark versions.
- Benchmark datasets.
- Evaluation runs.
- Benchmark results.
- Hardware configurations.
- Evaluation configurations.
- Comparison sessions.
- Leaderboard definitions.
- Result sources.
- Verification records.

Keep benchmark results immutable or versioned so that historical performance remains available.

Support multiple results for the same model and benchmark under different configurations.

Build appropriate indexing and query optimization for large result collections.

# 13. User interface

The interface should feel like a professional AI research and engineering platform.

Use the existing Fyndagent design system.

Build:

- Model Arena landing page.
- Model discovery catalogue.
- Model profile pages.
- Benchmark explorer.
- Benchmark detail pages.
- Interactive comparison interface.
- Category-specific leaderboards.
- Performance charts.
- Cost-versus-performance charts.
- Evaluation playground.
- Evaluation history.
- Model version history.
- Benchmark methodology pages.

The experience should be easy to use for both developers and researchers.

Avoid a generic dashboard design.

Make data provenance, evaluation conditions and score interpretation visible rather than hiding them in tooltips.

# 14. Data accuracy and scientific integrity

This section is mandatory.

- Never invent benchmark scores.
- Never invent model specifications.
- Never mix different benchmark versions without disclosure.
- Never treat third-party claims as independently reproduced results.
- Never treat LLM-as-a-judge scores as ground truth.
- Never rank models with insufficient comparable data as if their ranking were reliable.
- Never show missing data as zero.
- Preserve original metric values.
- Record the evaluation date.
- Record model versions.
- Record evaluation configurations.
- Record source URLs.
- Clearly distinguish official, reproduced, community and estimated results.
- Display confidence intervals or uncertainty estimates where statistically appropriate.
- Explain benchmark limitations and possible data contamination.
- Provide a clear methodology for every ranking.

Where no trustworthy benchmark result exists, display `NOT EVALUATED` rather than manufacturing a score.

# 15. Execution plan

## Phase 1 — Repository audit
Inspect the complete project and identify:
- Existing model catalogue.
- Existing model comparison features.
- Existing benchmark-related data.
- Database schema.
- Ingestion pipelines.
- API architecture.
- Frontend architecture.
- Existing charting and visualization libraries.
- Authentication and permissions.

Do not duplicate existing implementations.

## Phase 2 — Benchmark research
Build a benchmark source catalogue.

Identify reliable sources, their licenses, evaluation methodologies and update mechanisms.

Discover additional recognized benchmarks beyond the supplied list.

## Phase 3 — Data model
Design and implement extensible schemas for models, benchmark definitions, evaluation runs, results and hardware configurations.

## Phase 4 — Benchmark ingestion
Import available historical benchmark results with full source attribution.

Do not claim that imported results were independently reproduced.

## Phase 5 — Comparison interface
Build the model comparison experience and category-specific leaderboards.

## Phase 6 — Evaluation engine
Implement secure, configurable model evaluation with local, API and external-result backends.

## Phase 7 — Testing
Test:
- Data correctness.
- Score normalization.
- Benchmark version compatibility.
- Model comparison.
- Ranking methodology.
- Missing-data handling.
- Evaluation isolation.
- API failures.
- Large result sets.
- Responsive UI.
- Existing project functionality.

## Phase 8 — Final report
Provide:
- Existing features reused.
- New features implemented.
- Model categories supported.
- Benchmarks integrated.
- Number of models indexed.
- Number of sourced results imported.
- Number of independently reproduced results.
- Number of runnable evaluation suites.
- Data sources and limitations.
- Tests executed.
- Remaining work.

# Final objective

I want Fyndagent to become a comprehensive AI model intelligence and evaluation platform.

A developer should be able to:

1. Discover practically any major AI model.
2. Understand what it can do.
3. See its published benchmark results.
4. Compare it against competing models.
5. Understand its speed, cost and hardware requirements.
6. Run their own evaluations.
7. See how its performance changes across versions.
8. Identify the best model for their specific use case.

Do not limit the system to today's popular LLMs. Build an extensible benchmarking architecture that can support current and future AI model categories.

**Start with a complete repository audit. Then implement the feature using the existing Fyndagent architecture. Do not stop at a plan, mockup or static leaderboard.**