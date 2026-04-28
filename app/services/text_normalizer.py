from dataclasses import replace
import re


class TextNormalizer:
    @staticmethod
    def normalize(text: str) -> str:
        normalized_chars = []
        for char in text:
            if char == "\u3000":
                normalized_chars.append(" ")
            elif "\uff01" <= char <= "\uff5e":
                normalized_chars.append(chr(ord(char) - 0xFEE0))
            else:
                normalized_chars.append(char)

        normalized = "".join(normalized_chars)
        normalized = re.sub(r" +", " ", normalized)
        return normalized.strip()

    def normalize_segments(self, segments: list) -> list:
        normalized_segments = []
        for segment in segments:
            normalized_segments.append(replace(segment, text=self.normalize(segment.text)))
        return normalized_segments
