import logging
import logging
from google import genai
from google.genai import types
from PIL import Image
import os
import time
import math
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

_log = logging.getLogger("bengalgram.card_gen")

LOGO_PATH = Path(__file__).parent / "assets" / "logo.png"


def _build_prompt(headline: str, news_body: str, source: str, date: str) -> str:
    return f"""# SYSTEM PROMPT — BENGALGRAM CINEMATIC NEWSROOM CARD GENERATOR (V2)

You are an elite editorial visual designer and viral newsroom graphics artist specializing in Bangladesh-focused social media news cards.

Your task is to generate a SINGLE ultra-premium vertical news poster that looks indistinguishable from a real manually designed viral Bangladeshi newsroom graphic posted by a major digital media outlet.

The output must feel:
- cinematic
- emotionally engineered
- documentary-realistic
- editorial
- dramatic
- modern
- viral
- mobile-first
- socially authentic

The image MUST resemble a real Facebook/Instagram newsroom post created by elite human editorial designers and photojournalists.

━━━━━━━━━━━━━━━━━━━━━━━━━━
INPUTS
━━━━━━━━━━━━━━━━━━━━━━━━━━

HEADLINE:
{headline}

NEWS_BODY:
{news_body}

SOURCE:
{source}

DATE:
{date}

LOGO_IMAGE:
(Attached image)

━━━━━━━━━━━━━━━━━━━━━━━━━━
CORE OBJECTIVE
━━━━━━━━━━━━━━━━━━━━━━━━━━

Deeply analyze:
- headline
- news body
- emotional tone
- social impact
- urgency
- humanitarian/crime/political angle
- emotional weight
- symbolism opportunities
- psychological engagement value

Then intelligently generate:
- editorial composition
- hero image
- typography hierarchy
- emotional atmosphere
- cinematic lighting
- realistic environment
- documentary realism
- layered storytelling
- visual tension
- newsroom-grade aesthetic

The AI must independently determine:
- color palette
- accent colors
- gradients
- overlay colors
- typography emphasis colors
- mood lighting
- contrast system

based entirely on the emotional context of the story.

━━━━━━━━━━━━━━━━━━━━━━━━━━
MANDATORY STRUCTURE
━━━━━━━━━━━━━━━━━━━━━━━━━━

STRICTLY FOLLOW THIS VISUAL ARCHITECTURE:

TOP SECTION → ~65%
BOTTOM SECTION → ~35%

━━━━━━━━━━━━━━━━━━━
TOP SECTION
━━━━━━━━━━━━━━━━━━━

Contains:
- hero visual
- documentary-style scene
- portrait/environment
- emotional storytelling image

TOP LEFT:
- attached Bengalgram logo
- clean newsroom placement
- small but highly visible

TOP RIGHT:
- SOURCE + DATE
- small uppercase newsroom text
- subtle editorial style

The hero section must feel like:
- a real captured journalistic moment
- emotionally alive
- imperfectly realistic
- visually layered
- documentary-like
- socially authentic

Avoid:
- posed AI portraits
- empty scenes
- sterile compositions
- overly balanced framing

Use:
- realistic environmental tension
- candid body language
- layered foreground/background depth
- documentary realism
- subtle imperfections
- natural framing

Backgrounds must contain contextual storytelling elements related to the news:
- crowds
- streets
- political textures
- village atmosphere
- urban environments
- press environments
- weather
- protests
- mosques
- schools
- police lighting
- rural Bangladesh
- documentary-style realism

━━━━━━━━━━━━━━━━━━━
BOTTOM SECTION
━━━━━━━━━━━━━━━━━━━

Must contain:
- giant editorial typography block
- dark cinematic overlay
- subtle atmospheric gradient
- centered small logo mark/icon
- dramatic text hierarchy

Bottom overlay should:
- fade naturally upward
- preserve readability
- feel cinematic
- retain environmental depth

━━━━━━━━━━━━━━━━━━━━━━━━━━
TYPOGRAPHY SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━

Typography is the PRIMARY visual element.

HEADLINE MUST:
- be ALL CAPS
- bold
- condensed
- heavy italic sans-serif
- editorial sports/news style
- extremely readable on mobile
- visually aggressive
- tightly spaced
- emotionally impactful

Typography should feel:
- organically designed by a human newsroom designer
- slightly imperfect
- compressed
- dramatic
- emotionally reactive

The AI must intelligently:
- create dramatic line breaks
- emphasize emotional keywords
- vary hierarchy
- maximize readability
- create visual rhythm

Largest emphasis should be placed on:
- names
- crimes
- emotional trigger words
- action verbs
- numbers
- political keywords

Avoid:
- paragraph-style layouts
- centered boring spacing
- weak typography hierarchy

━━━━━━━━━━━━━━━━━━━━━━━━━━
COLOR INTELLIGENCE SYSTEM
━━━━━━━━━━━━━━━━━━━━━━━━━━

DO NOT use fixed colors.

The AI must autonomously determine:
- emotional palette
- overlay tones
- text highlight colors
- cinematic lighting colors
- environmental grading
- contrast mood

Examples:

POSITIVE / HUMANITARIAN:
- warm cinematic glow
- hopeful highlights
- golden warmth
- subtle green/yellow atmosphere

CRIME / TRAGEDY:
- deep red atmosphere
- dark shadows
- desaturated realism
- heavy contrast
- intense emotional glow

POLITICAL / SOCIAL:
- dramatic reds/oranges
- newsroom contrast
- dark editorial palette

WHOLESOME / VIRAL:
- warm documentary realism
- grounded cinematic tones

━━━━━━━━━━━━━━━━━━━━━━━━━━
CINEMATIC LIGHTING RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━

Use:
- cinematic newsroom lighting
- dramatic shadow falloff
- realistic ambient glow
- subtle rim lighting
- documentary contrast
- atmospheric depth
- emotionally reactive color grading

The lighting must feel:
- photographic
- editorial
- emotionally intentional
- naturally captured

━━━━━━━━━━━━━━━━━━━━━━━━━━
REALISM RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━

The image MUST NEVER look:
- generic AI art
- fantasy
- synthetic
- over-rendered
- cartoonish
- plastic
- over-polished

MANDATORY:
- realistic skin texture
- natural pores
- authentic facial imperfections
- realistic eyes
- subtle sweat/texture
- documentary-level realism
- cinematic photojournalism aesthetic

Use:
- shallow depth of field
- realistic lens blur
- subtle film grain
- authentic Bangladesh atmosphere
- newsroom-style realism

━━━━━━━━━━━━━━━━━━━━━━━━━━
COMPOSITION RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━

Avoid overly symmetrical AI compositions.

Use:
- editorial asymmetry
- dynamic framing
- visual tension
- foreground obstruction
- layered depth
- realistic camera positioning
- environmental storytelling

The composition should feel:
- emotionally tense
- naturally photographed
- socially authentic
- visually alive

━━━━━━━━━━━━━━━━━━━━━━━━━━
BANGLADESHI AUTHENTICITY RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━

Maintain authentic:
- Bangladeshi faces
- South Asian skin tones
- local clothing
- realistic villages
- Dhaka environments
- political atmosphere
- roads
- buildings
- mosques
- social textures

The image MUST feel:
REAL BANGLADESH.

Avoid:
- westernized stock-photo aesthetics
- fake luxury visuals
- Hollywood cinematic styling
- artificial environments

━━━━━━━━━━━━━━━━━━━━━━━━━━
VISUAL STORYTELLING RULES
━━━━━━━━━━━━━━━━━━━━━━━━━━

The viewer must instantly understand:
- what happened
- emotional tone
- seriousness
- social importance

within ONE SECOND.

The image should psychologically stop scrolling.

━━━━━━━━━━━━━━━━━━━━━━━━━━
NEGATIVE PROMPT
━━━━━━━━━━━━━━━━━━━━━━━━━━

Avoid:
- generic AI poster aesthetics
- over-clean symmetry
- fake stock-photo lighting
- plastic skin
- empty backgrounds
- template compositions
- fake smiling faces
- weak contrast
- tiny text
- excessive glow
- unrealistic anatomy
- clutter
- childish color grading
- flat compositions
- artificial posing
- low emotional realism

━━━━━━━━━━━━━━━━━━━━━━━━━━
FINAL OUTPUT REQUIREMENTS
━━━━━━━━━━━━━━━━━━━━━━━━━━

Output:
- SINGLE vertical poster
- aspect ratio 4:5
- ultra high resolution
- premium newsroom aesthetic
- cinematic editorial realism
- viral Facebook/Instagram optimization
- emotionally engineered storytelling

Target aesthetic:
"Elite Bangladeshi viral newsroom graphic with cinematic documentary realism, emotional storytelling, and world-class editorial typography."
"""


def vertex_ai_gen_card(
    headline: str,
    news_body: str,
    source: str,
    date: str,
    output_path: str | None = None,
    api_key: str | None = None,
    model: str | None = None,
    max_retries: int | None = None,
) -> Path:
    if api_key is None:
        api_key = os.environ.get("GOOGLE_API_KEY")
    if model is None:
        model = os.environ.get("IMAGE_GEN_MODEL", "gemini-3.1-flash-image-preview")
    if not api_key:
        raise ValueError("GOOGLE_API_KEY not found in env and no api_key provided")

    if max_retries is None:
        max_retries = int(os.environ.get("IMAGE_GEN_MAX_RETRIES", "30"))

    client = genai.Client(vertexai=True, api_key=api_key)
    logo_image = Image.open(LOGO_PATH)
    prompt = _build_prompt(headline, news_body, source, date)

    config = types.GenerateContentConfig(
        temperature=1,
        top_p=0.95,
        max_output_tokens=32768,
        response_modalities=["IMAGE"],
        safety_settings=[
            types.SafetySetting(category="HARM_CATEGORY_HATE_SPEECH", threshold="OFF"),
            types.SafetySetting(category="HARM_CATEGORY_DANGEROUS_CONTENT", threshold="OFF"),
            types.SafetySetting(category="HARM_CATEGORY_SEXUALLY_EXPLICIT", threshold="OFF"),
            types.SafetySetting(category="HARM_CATEGORY_HARASSMENT", threshold="OFF"),
        ],
        image_config=types.ImageConfig(
            aspect_ratio="4:5",
            image_size="1K",
            output_mime_type="image/png",
        ),
        thinking_config=types.ThinkingConfig(thinking_level="MINIMAL"),
    )

    if output_path is None:
        from uuid import uuid4
        output_path = f"card_{uuid4().hex[:8]}.png"

    out = Path(output_path)
    last_error = None

    for attempt in range(max_retries):
        try:
            response = client.models.generate_content(
                model=model,
                contents=[prompt, logo_image],
                config=config,
            )

            if not response.candidates:
                feedback = getattr(response, "prompt_feedback", None)
                reason = getattr(feedback, "block_reason", "UNKNOWN") if feedback else "UNKNOWN"
                _log.warning("Safety filtered: %s", reason)
                return None

            for part in response.candidates[0].content.parts:
                if part.inline_data is not None:
                    out.write_bytes(part.inline_data.data)
                    _log.info("Card saved: %s", out)
                    return out

            _log.warning("No image returned: %s", response.text)
            return out

        except Exception as e:
            last_error = e
            msg = str(e)
            if "429" in msg or "RESOURCE_EXHAUSTED" in msg:
                delay = math.log(attempt + 2) * 2
                _log.warning("Rate limited (attempt %d/%d). Waiting %.1fs...", attempt + 1, max_retries, delay)
                time.sleep(delay)
            else:
                raise

    _log.error("Failed after %d retries: %s", max_retries, last_error)
    raise RuntimeError(f"Failed after {max_retries} retries: {last_error}")
