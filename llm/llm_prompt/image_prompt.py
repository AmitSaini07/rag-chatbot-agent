from typing import Optional

def build_image_prompt(
    image_script: str,
    image_style: Optional[str] = None,
        ) -> str:
    """
    Build a high-quality image generation prompt.

    Args:
        image_script: Description of the scene.
        image_style: Optional visual style (e.g. Photorealistic, Pixar,
                     Anime, Cinematic, Watercolor).

    Returns:
        A formatted prompt string.
    """

    default_style = (
        "Photorealistic, cinematic lighting, ultra-detailed, "
        "high-quality, realistic textures, natural colors, "
        "professional composition, sharp focus, 4K."
    )

    style = image_style.strip() if image_style else default_style

    prompt = f"""
    {image_script}

    Style:
    {style}

    Requirements:
    - Follow the scene description exactly.
    - Preserve all on-screen text exactly as written.
    - Ensure the text is correctly spelled and clearly readable.
    - Use realistic lighting and accurate proportions.
    - No watermarks, logos, or unwanted text.
    - High resolution and visually appealing.
    - Suitable for social media content.
    """

    return prompt.strip()