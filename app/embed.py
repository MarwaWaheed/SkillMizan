"""Sentence embeddings from multilingual-e5-small (MIT), running on the CPU."""
import os
import re
from pathlib import Path

import numpy as np

MODELS = Path(__file__).parents[1] / "models"


class Embedder:
    def __init__(self):
        import onnxruntime
        from tokenizers import Tokenizer
        self.tokenizer = Tokenizer.from_file(str(MODELS / "tokenizer.json"))
        self.tokenizer.enable_truncation(256)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        options = onnxruntime.SessionOptions()
        options.intra_op_num_threads = min(6, os.cpu_count() or 1)  # more threads were not faster
        options.add_session_config_entry("session.intra_op.allow_spinning", "0")  # idle threads must not hold the CPU
        self.session = onnxruntime.InferenceSession(str(MODELS / "model_quantized.onnx"), options, providers=["CPUExecutionProvider"])
        self.inputs = {i.name for i in self.session.get_inputs()}

    def many(self, texts, batch=4):
        order, out = sorted(range(len(texts)), key=lambda i: len(texts[i])), [None] * len(texts)
        for start in range(0, len(order), batch):
            index = order[start:start + batch]
            coded = self.tokenizer.encode_batch(["query: " + " ".join(texts[i].split()) for i in index])
            ids, mask = np.array([c.ids for c in coded]), np.array([c.attention_mask for c in coded])
            feed = {"input_ids": ids, "attention_mask": mask, "token_type_ids": np.zeros_like(ids)}
            hidden = self.session.run(None, {k: v for k, v in feed.items() if k in self.inputs})[0]
            mean = (hidden * mask[..., None]).sum(1) / mask.sum(1, keepdims=True)
            for i, vector in zip(index, mean / np.linalg.norm(mean, axis=1, keepdims=True)):
                out[i] = vector.astype("float32")
        return np.array(out)

    def one(self, text):
        """None for mostly Arabic text: the 0-1 scale was measured on English only, so Arabic would score unfairly low."""
        if len(re.findall("[\u0621-\u064a]", text)) > len(re.findall("[A-Za-z]", text)):
            return None
        return self.many([text])[0]


def load():
    """None when the model files are missing: the score then works without the meaning part."""
    return Embedder() if (MODELS / "model_quantized.onnx").exists() and (MODELS / "tokenizer.json").exists() else None
