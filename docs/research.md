# Andaaz Se: landscape and problem research (no solutions)
Date: 2026-12-19. Vendor claims are marked (vendor).

## 1. What already exists
**Video-to-recipe apps** (Cooked, Pluck, Video2Recipe, Reel2Recipe, Vidcipe, Clip To Cook, Cooking.guru, App Store "Video to Recipe")
- Input is a pasted YouTube/TikTok/Instagram URL for a public video made by a creator who already talks in a recipe format.
- Cooked reads transcript, description and timestamps. Languages: EN, JA, KO, ES, FR, DE, PT, IT, ZH. No Hindi or Hinglish. Invite-only beta.
- Pluck combines frame analysis, audio transcript, on-screen text, captions and metadata. Vague amounts ("a handful", "enough to coat") are kept as-is and flagged, and the user fills them in.
- None of them document handling of gestures, a missing ingredient list, or a non-creator speaker such as a grandmother cooking by feel.

**Typical pipeline** (Nutrola blog, vendor): Whisper speech-to-text, OCR on on-screen text, CLIP/ViT visual recognition, LLM fusion, then database matching.
- Claims 85-92% ingredient accuracy and 75-85% quantity accuracy against creator-written recipes (vendor, uncited).

**Research and datasets**
- YouCook2, HowTo100M, Tasty: English, mostly creator or YouTube content.
- "How Does India Cook Biryani?" (ICVGIP 2025): 120 YouTube videos, 12 regional biryanis, a VLM labels 10-second clips. The authors report weak performance on Indian cooking: the model is poor at recognising "no difference" (45.7%) and sometimes invents differences. Its "canonical" recipes were GPT-4 generated.
- "What's Not on the Plate?" (2025): about 1,060 recipes in 10 endangered languages, collected with a mobile app, mostly from rural women. It argues existing Indian food datasets lack oral and hyperlocal knowledge.
- Implicit-VidSRL (2025): GPT-4o and Qwen2-VL do poorly at tracking implicit ingredients across steps. Video-only input scored below text-only. Quantities and tools were not modelled.
- Narration alignment (2020): narration is noisy, includes non-instructional chat, and uses different wording and order than written recipes. Video recipes lack ingredient lists.

## 2. AWS building blocks and their documented limits
**Amazon Transcribe**
- Hindi (hi-IN) and en-IN are supported. Multi-language identification handles code-switching, for example en-US plus hi-IN.
- Multi-language ID needs at least 30 seconds of speech for best results. Options must be 2 or more. If no listed language matches, it picks the closest one and the transcript can be wrong.
- Custom language models and redaction are not supported with multi-language ID. Custom vocabulary works but accuracy is not guaranteed.
- Output is a transcript only. Translation needs Amazon Translate.

**Amazon Nova (Bedrock) video understanding**
- One video per request. Up to 25 MB as base64, or up to 1 GB per file from S3.
- Frames are sampled at 1 FPS for videos up to 16 minutes, resized to 672x672. Lower rates apply to longer videos.
- **No audio understanding.** Only visual information is used.
- Weak at temporal causality, counting, spatial reasoning and small text. Limited and possibly hallucinated understanding of multilingual frames.

**Strands Agents**
- Open source (Apache 2.0). Model-driven agent loop, MCP and Python tools. Works with Bedrock and other providers.
- Needs a model with tool use and reasoning. Reliability drops with very large tool sets.

## 3. Problems and gaps (what the research shows)
1. **Vague quantities.** "Thoda sa", "andaaz se" and "a handful" carry no number. Existing apps keep the vague wording and ask the user. Visual quantity estimates are about 20-30% off (vendor).
2. **Gestures are not in the audio.** Pronouns like "this much" or "aise" (like this) only make sense from the video. Transcription alone loses them.
3. **Speech and video are out of sync.** Narration is loose, mixes in chat, and may come before or after the action.
4. **Visual cues carry the recipe.** Examples: carrot colour or texture, oil shimmer, dough feel. Vision models are weak at fine state changes, counting, and temporal ordering.
5. **Hinglish and dialect speech.** Hinglish WER ranges 27-70% across models (Deepgram, vendor). Switching can happen inside a word. There is no standard script (Devanagari or Roman). Regional dialects and noisy kitchens add errors. Domain terms (masala names, utensils such as kadhai) can be misheard.
6. **Domain mismatch.** Models and datasets are mostly English and Western or creator-style. Models show weak exposure to Indian cooking.
7. **No ingredient list.** A home cook usually does not list ingredients, so they have to be inferred from speech and video. Models are weak at implicit ingredients.
8. **Audio and video tools do not overlap on AWS.** Nova ignores audio and Transcribe ignores video. Something has to join the two outputs on a timeline.
9. **LLM hallucination.** Reported cases of missing ingredients, loose batter, plagiarism. Users tend to over-trust the output. Safety concerns (food safety, allergens) apply.
10. **Low-quality source video.** A phone recording of a relative has noise, poor angles, hands out of frame and long pauses. Existing apps assume clean creator videos.
11. **Evaluation is hard.** No ground truth for "andaaz" recipes. BLEU, ROUGE and BERTScore are weak proxies. Vendor accuracy numbers are unverified.
12. **Cultural and consent issues.** Oral recipe knowledge, privacy of the family member recorded, and attribution.

## 4. Hackathon constraints that interact with the above
- Deadline Dec 20 midnight IST. Only work after Dec 17 counts. The demo video must show AWS in use.
- Build is judged on idea and impact, "built on AWS", design, execution and a 3-minute demo.
- No hard limit found on non-AWS services, but the rules do not address paid third-party APIs.

## 5. Not verified
- No Hindi-specific or Hinglish-specific Transcribe accuracy figures found.
- Cooked and Pluck internals are from marketing pages.
- Nova 2 or newer models may differ from the Nova v1 limits quoted above.

## Sources
- https://www.trycooked.ai/ · https://pluckrecipes.com/convert-cooking-video-to-recipe/
- https://nutrola.app/en/blog/science-behind-ai-recipe-extraction-nlp-computer-vision
- https://arxiv.org/html/2601.06198v1 · https://arxiv.org/html/2509.16286v1
- https://arxiv.org/html/2505.21068v1 · https://arxiv.org/pdf/2005.09606v1.pdf
- https://docs.aws.amazon.com/transcribe/latest/dg/lang-id-batch.html
- https://docs.aws.amazon.com/nova/latest/userguide/modalities-video.html
- https://docs.aws.amazon.com/nova/latest/userguide/prompting-vision-limitations.html
- https://aws.amazon.com/blogs/opensource/introducing-strands-agents-an-open-source-ai-agents-sdk/
- https://deepgram.com/blog/hinglish-voice-ai-speech-recognition
- https://futurism.com/artificial-intelligence/cooking-actual-ai-generated-recipes
