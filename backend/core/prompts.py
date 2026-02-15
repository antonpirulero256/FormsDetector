from typing import List


def build_prompt_variants(prompt: str) -> List[str]:
    p = prompt.strip()
    if not p:
        return ["object"]
    variants = [p]
    lower = p.lower()
    if any(ch in "áéíóúñ" for ch in lower) or any(w in lower for w in ["el ", "la ", "una ", "perro", "coche"]):
        variants.append(f"{p} in english")
    variants.extend([f"{p} object", f"{p} item"])
    uniq = []
    for v in variants:
        if v not in uniq:
            uniq.append(v)
    return uniq[:5]
