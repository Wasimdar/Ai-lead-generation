"""
Embedding service for generating vector embeddings from text using Ollama.
"""
from typing import List, Optional
import json
from app.services.ollama_service import ollama_service


class EmbeddingService:
    """Service for generating text embeddings using Ollama."""
    
    def generate_embedding(self, text: str) -> Optional[List[float]]:
        """
        Generate embedding vector for text using Ollama.
        Note: Ollama's generate API doesn't directly support embeddings,
        so we use a workaround with a prompt that returns structured data.
        """
        if not text or len(text.strip()) < 10:
            return None
        
        # Truncate text if too long (Ollama has token limits)
        max_chars = 2000
        if len(text) > max_chars:
            text = text[:max_chars] + "..."
        
        # Use Ollama to generate a semantic representation
        # Since Ollama doesn't have a direct embedding endpoint,
        # we'll use a prompt-based approach to get a structured representation
        prompt = f"""
You are an embedding generator. Convert the following company website content into a semantic representation.

Content:
{text}

Return ONLY a JSON array of 384 numbers (floats between -1 and 1) representing the semantic embedding of this content.
Format: [0.123, -0.456, 0.789, ...]

Only return the JSON array, no explanation.
"""
        
        try:
            response = ollama_service.generate_text(prompt, max_tokens=2000)
            
            # Try to extract JSON array from response
            # Remove markdown code blocks if present
            response = response.strip()
            if response.startswith('```'):
                response = response.split('```')[1]
                if response.startswith('json'):
                    response = response[4:]
            response = response.strip()
            
            # Parse JSON array
            embedding = json.loads(response)
            
            # Validate it's a list of numbers
            if isinstance(embedding, list) and len(embedding) > 0:
                # Normalize to ensure floats
                embedding = [float(x) for x in embedding[:384]]  # Limit to 384 dims
                # Pad or truncate to exactly 384 dimensions
                while len(embedding) < 384:
                    embedding.append(0.0)
                embedding = embedding[:384]
                return embedding
            else:
                # Fallback: generate a simple hash-based embedding
                return self._fallback_embedding(text)
                
        except Exception as e:
            print(f"[EmbeddingService] Embedding generation failed: {e}")
            # Fallback to simple hash-based embedding
            return self._fallback_embedding(text)
    
    def _fallback_embedding(self, text: str) -> List[float]:
        """
        Fallback embedding using simple text hashing.
        Creates a 384-dimensional vector based on text characteristics.
        """
        import hashlib
        
        # Create a deterministic embedding based on text hash
        text_hash = hashlib.md5(text.encode()).hexdigest()
        
        # Convert hash to numbers
        embedding = []
        for i in range(0, len(text_hash), 2):
            hex_pair = text_hash[i:i+2]
            num = int(hex_pair, 16) / 255.0  # Normalize to 0-1
            embedding.append(num * 2 - 1)  # Scale to -1 to 1
        
        # Pad to 384 dimensions
        while len(embedding) < 384:
            embedding.append(0.0)
        
        return embedding[:384]
    
    def batch_embed(self, texts: List[str]) -> List[Optional[List[float]]]:
        """Generate embeddings for multiple texts."""
        return [self.generate_embedding(text) for text in texts]


# Global singleton instance
embedding_service = EmbeddingService()
