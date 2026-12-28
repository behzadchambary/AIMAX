"""TITAN's from-scratch model core.

This package intentionally contains no pretrained weights or external inference
client. Neural parameters are initialized locally and trained from user-authorized
datasets.
"""

from .config import ModelConfig
from .model import TitanLanguageModel
from .tokenizer import ByteTokenizer
from .unified import TitanUnifiedModel

__all__ = [
    "ByteTokenizer",
    "ModelConfig",
    "TitanLanguageModel",
    "TitanUnifiedModel",
]
