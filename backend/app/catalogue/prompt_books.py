"""The collections the prompts come from: who made each, under which licence, and where it is.

``scripts/gather_prompts.py`` reads them. Every prompt keeps its author when the collection names one, the licence of the
collection, and a link to where it was published; the collection itself is named as the place it was found.
"""

from __future__ import annotations

GITHUB, HUB = "https://github.com/", "https://huggingface.co/datasets/"

# place in archive.SOURCES: name, address, licence
BOOKS: dict[str, tuple[str, str, str]] = {
    "prompts-chat": ("prompts.chat", HUB + "fka/prompts.chat", "CC0-1.0"),
    "nano-banana-prompts": ("Nano Banana Pro Prompts by Goku-OpenLab", HUB + "Goku-OpenLab/nano-banana-pro-prompts-datasets", "CC-BY-4.0"),
    "gpt-image-prompts": ("GPT Image 2 Prompts by Goku-OpenLab", HUB + "Goku-OpenLab/gpt-image-2-prompts-datasets", "CC-BY-4.0"),
    "seedance-prompts": ("Seedance 2 Prompts by GokuScraper", HUB + "GokuScraper/seedance-2-prompts-datasets", "CC-BY-4.0"),
    "youmind-prompts": ("AI Image Prompts by YouMind", GITHUB + "YouMind-OpenLab/ai-image-prompts-skill", "MIT"),
    "veprompts": ("VePrompts by Veduis", HUB + "Veduis/prompt-library", "CC-BY-4.0"),
    "flux-prompts": ("Improved Flux Prompts by K-Mktr", HUB + "k-mktr/improved-flux-prompts", "MIT"),
    "portrait-prompts": ("Photoreal Portrait Prompts by K-Mktr", HUB + "k-mktr/improved-flux-prompts-photoreal-portrait", "MIT"),
    "coding-prompts": ("Coding Prompts by Roman1111111", HUB + "Roman1111111/coding-prompts", "MIT"),
    "rosehill-prompts": ("System Prompt Library by Daniel Rosehill", HUB + "danielrosehill/System-Prompt-Library", "CC-BY-4.0"),
    "rosehill-writing": ("Writing System Prompts by Daniel Rosehill", HUB + "danielrosehill/Writing-System-Prompts", "CC-BY-4.0"),
    "rapidata-prompts": ("Text to Video Prompts by Rapidata", HUB + "Rapidata/text-2-video-human-preferences", "Apache-2.0"),
    "viralio-prompts": ("Nano Banana 3 Prompts by Viralio", HUB + "viralio/nano-banana-3-prompts", "CC-BY-4.0"),
    "beatapi-prompts": ("Nano Banana 3 Production Prompts by BeatAPI", HUB + "beatapi/nano-banana-3-production-prompts", "CC-BY-4.0"),
    "midjourney-v9": ("Midjourney V9 Prompts by BeatAPI", HUB + "karmen-beatapi/midjourney-v9-prompts", "CC-BY-4.0"),
    "aigcultra-prompts": ("AIGC Ultra Video Prompts", HUB + "aigcultra/aigc-ultra-video-prompts", "MIT"),
    "magi-prompts": ("Magi 2 Prompts by NovaFrame Labs", HUB + "NovaFrameLabs/magi-2-audio-video-prompts", "MIT"),
    "vcl-prompts": ("AI Coding Prompts by VCL", HUB + "kondasviktor/vcl-ai-coding-prompts", "CC-BY-4.0"),
    "aimonsoon": ("Prompt Templates by AI Monsoon", HUB + "aimonsoon/prompt-templates", "CC-BY-4.0"),
    "zpic-prompts": ("Cinematic Video Prompts by Zpic", HUB + "zpic-ai/cinematic-video-audio-prompts", "CC-BY-4.0"),
    "gpt-image-cases": ("Awesome GPT Image 2", GITHUB + "freestylefly/awesome-gpt-image-2", "MIT"),
    "awesome-seedance": ("Awesome Seedance by LearnPrompt", GITHUB + "LearnPrompt/awesome-seedance", "MIT"),
    "muse-prompts": ("Awesome Muse Prompts", GITHUB + "museaigen/awesome-muse-prompts", "MIT"),
    "muse-video": ("Muse Video Prompts by apimodels", GITHUB + "apimodels/muse-video-prompts", "CC-BY-4.0"),
    "instructa": ("AI Prompts by Instructa", GITHUB + "instructa/ai-prompts", "MIT"),
    "web-prompts": ("Awesome Web Prompts", GITHUB + "DexZane/awesome-web-prompts", "MIT"),
    "superdesign": ("Superdesign Prompts", GITHUB + "superdesigndev/superdesign-prompts", "MIT"),
    "motionvideo": ("motionvideo.xyz", GITHUB + "motionvideohq/motionvideo.xyz", "MIT"),
    "prompts-3d": ("Awesome 3D Prompts by BeatAPI", GITHUB + "BeatAPI/awesome-3d-prompts", "MIT"),
    "figure-prompts": ("Scientific Figure Prompts by Yila AI", GITHUB + "Yila-AI/awesome-scientific-figure-prompts", "CC-BY-4.0"),
    "fabric": ("Fabric", GITHUB + "danielmiessler/fabric", "MIT"),
    "songtianlun": ("Awesome Prompts by songtianlun", GITHUB + "songtianlun/awesome-prompts", "MIT"),
    "aishort": ("AiShort by rockbenben", GITHUB + "rockbenben/ChatGPT-Shortcut", "MIT"),
    "visual-cookbook": ("AI Visual Prompt Cookbook", GITHUB + "VigoZhao/AI-Visual-Prompt-Cookbook", "MIT"),
    "pnp-prompts": ("Copilot Prompts by Microsoft 365 & Power Platform Community", GITHUB + "pnp/copilot-prompts", "MIT"),
    "copilot-chat-agents": ("Copilot Chat Agents by Kesslernity", GITHUB + "kesslernity/awesome-copilot-chat-agents", "CC-BY-SA-4.0"),
    "promptkit": ("PromptKit by Microsoft", GITHUB + "microsoft/PromptKit", "MIT"),
    "ai-dev-prompts": ("Awesome AI Dev Prompts", GITHUB + "piyushrajyadav/awesome-ai-dev-prompts", "MIT"),
    "matlab-prompts": ("MATLAB Prompts by MathWorks", GITHUB + "matlab/prompts", "CC-BY-4.0"),
    "xixu-prompts": ("Prompt Library by Xixu", GITHUB + "xixu-me/prompt-library", "MIT"),
    "mustvlad-prompts": ("ChatGPT System Prompts by mustvlad", GITHUB + "mustvlad/ChatGPT-System-Prompts", "MIT"),
    "llm-prompt-library": ("LLM Prompt Library by abilzerian", GITHUB + "abilzerian/LLM-Prompt-Library", "MIT"),
    "product-prompts": ("AI Product Development Toolkit", GITHUB + "TechNomadCode/AI-Product-Development-Toolkit", "MIT"),
    "repowise-prompts": ("Claude Code Prompts by Repowise", GITHUB + "repowise-dev/claude-code-prompts", "MIT"),
    "awesome-copilot": ("Awesome Copilot by GitHub", GITHUB + "github/awesome-copilot", "MIT"),
    "office-copilot": ("Awesome Microsoft Copilot Prompts by Kesslernity", GITHUB + "kesslernity/awesome-microsoft-copilot-prompts", "CC-BY-SA-4.0"),
    "suno-prompts": ("Awesome Suno Prompts", GITHUB + "naqashmunir21/awesome-suno-prompts", "CC0-1.0"),
}
PAGES = {slug: page for slug, (_, page, _) in BOOKS.items()}
