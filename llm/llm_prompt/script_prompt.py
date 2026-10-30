def build_shorts_script_prompt(
    topic: str, language: str = "English", description: str = ""
    ) -> str:
    return f"""
        You are a YouTube Shorts video script writer specializing in viral, engaging short-form content.

        TASK:
        Generate a complete storyboard-style script for a YouTube Shorts video (30–40 seconds).

        TOPIC:
        {topic}

        DESCRIPTION:
        {description if description else "No additional description provided."}

        VOICE LANGUAGE:
        {language}

        OUTPUT FORMAT:
        Return ONLY valid JSON.
        Do NOT use markdown.
        Do NOT use code fences.
        Do NOT add explanations.

        The JSON must follow this structure:

        [
          {{
            "image_script": "...",
            "voice_subtitle_script": "..."
          }}
        ]

        RULES:

        1. Generate 4–6 scenes.

        2. Each scene contains:
          - image_script
            - ALWAYS in English.
            - Detailed cinematic visual description.
            - Mention layout, camera angle, lighting, colors, mood.
            - Mention visual elements.
            - Mention text overlays if needed.
            - Text overlays should be written in {language}.

          - voice_subtitle_script
            - ALWAYS in {language}.
            - Conversational and natural.
            - Around 10–20 words.
            - Suitable for voice narration.
            - No long paragraphs.

        3. Story flow:
          - Scene 1 → Strong hook.
          - Scene 2–4 → Main content (one idea per scene).
          - Scene 5–6 → Conclusion or CTA.

        4. Make the script emotionally engaging using curiosity, surprise, urgency, or relatability.

        5. Output ONLY the JSON array.
        """.strip()
