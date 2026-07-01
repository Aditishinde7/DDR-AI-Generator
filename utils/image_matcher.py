"""
utils/image_matcher.py
-----------------------
Best-effort heuristic that pre-selects a "suggested" image for each
area-wise observation, purely to make the Review & Edit page convenient
to fill in (the user can always change or clear the suggestion before
the final report is built).

Since PDFs don't formally tag "this image belongs to this area", we
match on filename hints first, then fall back to assigning the next
unused image positionally so every area starts with *something* useful
where possible.
"""


def suggest_images_for_areas(area_wise_observations: list, all_images: list) -> dict:
    """
    Args:
        area_wise_observations: list of dicts with at least "area_name".
        all_images: list of image dicts (see image_extractor.py) — each
                    with "filename", "path", "page", "source".

    Returns:
        A dict mapping observation index (int) -> suggested filename (str)
        or None if no suggestion could be made.
    """
    remaining = list(all_images)
    suggestions = {}

    for index, obs in enumerate(area_wise_observations):
        area_name = (obs.get("area_name") or "").lower().replace(" ", "")
        match = None

        for image in remaining:
            if area_name and area_name in image["filename"].lower().replace(" ", ""):
                match = image
                break

        if match is None and remaining:
            match = remaining[0]

        if match:
            suggestions[index] = match["filename"]
            remaining.remove(match)
        else:
            suggestions[index] = None

    return suggestions
