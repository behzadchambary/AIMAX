"""TITAN's from-scratch model core.

This package intentionally contains no pretrained weights or external inference
client. Stage 1 starts with randomly initialized parameters and local training.
"""

from .config import ModelConfig
from .model import TitanLanguageModel
from .tokenizer import ByteTokenizer

__all__ = ["ByteTokenizer", "ModelConfig", "TitanLanguageModel"]
