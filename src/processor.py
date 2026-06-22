import os
import logging
from datetime import datetime, timezone

logger = logging.getLogger(__name__)

class DocumentProcessor:
    def __init__(self):
        pass

    def process_document(self, filename, text_content):
        """
        Processes document content locally.
        Counts words and extracts keywords longer than 5 characters as tags.
        """
        logger.info(f"Processing document '{filename}' with content length: {len(text_content)}")

        # Split text into words
        words = text_content.split()
        word_count = len(words)

        # Basic keyword extraction: words > 5 chars, lowercase, clean punctuation, exclude common stop words
        stop_words = {
            "about", "above", "after", "again", "against", "all", "and", "any", "because",
            "before", "being", "below", "between", "both", "but", "could", "did", "does",
            "doing", "down", "during", "each", "few", "for", "from", "further", "had",
            "has", "have", "having", "here", "how", "into", "itself", "more", "most",
            "other", "ought", "our", "ours", "ourselves", "out", "over", "own", "same",
            "should", "some", "such", "than", "that", "the", "their", "theirs", "them",
            "themselves", "then", "there", "these", "they", "this", "those", "through",
            "under", "until", "very", "was", "were", "what", "when", "where", "which",
            "while", "who", "whom", "why", "with", "would", "you", "your", "yours",
            "yourself", "yourselves"
        }

        tags = []
        for word in words:
            # Strip punctuation
            cleaned = word.strip(".,!?\"'()[]{}<>;:").lower()
            if len(cleaned) > 5 and cleaned not in stop_words:
                tags.append(cleaned)

        # Get unique tags, limit to top 5
        unique_tags = []
        for tag in tags:
            if tag not in unique_tags:
                unique_tags.append(tag)
            if len(unique_tags) >= 5:
                break

        # Fallback tags if none found
        if not unique_tags:
            unique_tags = ["text", "document"]

        metadata = {
            "filename": filename,
            "processed_at": datetime.now(timezone.utc).isoformat(),
            "tags": unique_tags,
            "word_count": word_count
        }

        logger.info(f"Successfully processed. Results: {metadata}")
        return metadata
